"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/* ------------------------------------------------------------------ */
/* Listening: microphone + voice activity detection                    */
/* ------------------------------------------------------------------ */

export type MicStatus = "off" | "starting" | "waiting" | "hearing" | "blocked" | "unsupported";

/** Speech louder than the room's noise floor by this factor counts as talking. */
const SPEECH_FACTOR = 3;
const MIN_THRESHOLD = 0.015;
/** Talking for at least this long starts an utterance (ignores clicks, coughs). */
const SPEECH_START_MS = 200;
/** This much silence after talking ends the utterance and sends it. */
const SILENCE_END_MS = 1300;
/** Shortest utterance worth transcribing. */
const MIN_SPEECH_MS = 400;
/** Hard cap on one utterance. */
const MAX_UTTERANCE_MS = 30_000;
/** With nobody talking, restart the recorder this often so it never grows large. */
const IDLE_RESTART_MS = 15_000;
const TICK_MS = 50;

const MIME_TYPES = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"];

function pickMimeType() {
  if (typeof MediaRecorder === "undefined") return null;
  return MIME_TYPES.find((t) => MediaRecorder.isTypeSupported(t)) ?? "";
}

const micSupported = () =>
  typeof navigator !== "undefined" && !!navigator.mediaDevices?.getUserMedia && pickMimeType() !== null;

/**
 * Keeps the microphone open while `enabled`, and while `active` records the
 * patient, detects when they stop talking, and hands each utterance to
 * `onUtterance`. Not active (doctor thinking or speaking, paused) means
 * nothing is recorded, so the doctor's own voice is never picked up.
 */
export function useMicrophone({
  enabled,
  active,
  onUtterance,
}: {
  enabled: boolean;
  active: boolean;
  onUtterance: (audio: Blob) => void;
}) {
  // Set only from async callbacks; the status is derived from them below.
  const [opened, setOpened] = useState<"pending" | "open" | "blocked">("pending");
  const [hearing, setHearing] = useState(false);
  const streamRef = useRef<MediaStream | null>(null);
  const contextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const callback = useRef(onUtterance);

  useEffect(() => {
    callback.current = onUtterance;
  }, [onUtterance]);

  // Open the microphone when voice is turned on; release it when turned off.
  useEffect(() => {
    if (!enabled || !micSupported()) return;
    let cancelled = false;
    navigator.mediaDevices
      .getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } })
      .then((stream) => {
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        const context = new AudioContext();
        const analyser = context.createAnalyser();
        analyser.fftSize = 1024;
        context.createMediaStreamSource(stream).connect(analyser);
        streamRef.current = stream;
        contextRef.current = context;
        analyserRef.current = analyser;
        setOpened("open");
      })
      .catch(() => !cancelled && setOpened("blocked"));

    return () => {
      cancelled = true;
      setOpened("pending");
      streamRef.current?.getTracks().forEach((t) => t.stop());
      contextRef.current?.close().catch(() => {});
      streamRef.current = null;
      contextRef.current = null;
      analyserRef.current = null;
    };
  }, [enabled]);

  const ready = enabled && opened === "open";

  // Record and watch the level while active.
  useEffect(() => {
    const stream = streamRef.current;
    const analyser = analyserRef.current;
    if (!active || !ready || !stream || !analyser) return;

    void contextRef.current?.resume();
    const mimeType = pickMimeType() || undefined;
    const samples = new Float32Array(analyser.fftSize);
    // Each recorder keeps its own chunks, so a late final chunk from a stopped
    // recorder never lands in the next one's audio.
    let current: { recorder: MediaRecorder; chunks: Blob[] } | null = null;
    let noiseFloor = 0.01;
    let loudMs = 0;
    let quietMs = 0;
    let speechMs = 0;
    let talking = false;
    let startedAt = 0;
    let stopped = false;

    const startRecorder = () => {
      const chunks: Blob[] = [];
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      recorder.ondataavailable = (e) => {
        if (e.data.size) chunks.push(e.data);
      };
      recorder.start(250);
      current = { recorder, chunks };
      loudMs = quietMs = speechMs = 0;
      talking = false;
      startedAt = performance.now();
    };

    // Stop the recorder; hand the audio on only if someone actually spoke.
    const finish = (send: boolean) => {
      const done = current;
      current = null;
      if (!done || done.recorder.state === "inactive") return;
      done.recorder.onstop = () => {
        if (send) callback.current(new Blob(done.chunks, { type: done.recorder.mimeType || mimeType || "audio/webm" }));
      };
      done.recorder.stop();
    };

    startRecorder();

    const timer = window.setInterval(() => {
      if (stopped || !current) return;
      analyser.getFloatTimeDomainData(samples);
      let sum = 0;
      for (const s of samples) sum += s * s;
      const rms = Math.sqrt(sum / samples.length);
      const threshold = Math.max(MIN_THRESHOLD, noiseFloor * SPEECH_FACTOR);

      if (rms > threshold) {
        loudMs += TICK_MS;
        quietMs = 0;
        if (talking) speechMs += TICK_MS;
        else if (loudMs >= SPEECH_START_MS) {
          talking = true;
          speechMs = loudMs;
          setHearing(true);
        }
      } else {
        // Track the room's background level while nobody is talking.
        if (!talking) noiseFloor = noiseFloor * 0.95 + rms * 0.05;
        loudMs = Math.max(0, loudMs - TICK_MS);
        quietMs += TICK_MS;
      }

      const age = performance.now() - startedAt;
      if (talking && (quietMs >= SILENCE_END_MS || age >= MAX_UTTERANCE_MS)) {
        const worthSending = speechMs >= MIN_SPEECH_MS;
        finish(worthSending);
        setHearing(false);
        // Sending makes the caller transcribe (and stop listening); a blip too
        // short to send just starts a fresh recording.
        startRecorder();
      } else if (!talking && age >= IDLE_RESTART_MS) {
        finish(false);
        startRecorder();
      }
    }, TICK_MS);

    return () => {
      stopped = true;
      window.clearInterval(timer);
      finish(false);
      setHearing(false);
    };
  }, [active, ready]);

  const status: MicStatus = !enabled
    ? "off"
    : !micSupported()
      ? "unsupported"
      : opened === "blocked"
        ? "blocked"
        : opened === "pending"
          ? "starting"
          : hearing && active
            ? "hearing"
            : "waiting";
  return status;
}

/* ------------------------------------------------------------------ */
/* Speaking: browser text-to-speech                                    */
/* ------------------------------------------------------------------ */

const URDU_SCRIPT = /[\u0600-\u06FF]/;
/** Roman Urdu reads most naturally in a South Asian English voice. */
const LATIN_LANGS = ["en-PK", "en-IN", "hi-IN", "en-GB", "en-US", "en"];
const URDU_LANGS = ["ur-PK", "ur-IN", "ur"];

function pickVoice(text: string) {
  const voices = window.speechSynthesis.getVoices();
  const langs = URDU_SCRIPT.test(text) ? URDU_LANGS : LATIN_LANGS;
  // Hindi voices can't read Latin letters well, so only use them as a fallback.
  for (const lang of langs) {
    const matches = voices.filter((v) => v.lang.replace("_", "-").toLowerCase().startsWith(lang.toLowerCase()));
    if (matches.length) {
      // Prefer the neural voices Edge and Chrome ship ("Natural", "Google").
      return matches.find((v) => /natural|neural|google/i.test(v.name)) ?? matches[0];
    }
  }
  return null;
}

/** Splits text into sentences: Chrome cuts off utterances longer than ~15s. */
const sentences = (text: string) => text.match(/[^.!?؟۔]+[.!?؟۔]*/g)?.map((s) => s.trim()).filter(Boolean) ?? [text];

export function useSpeech() {
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;
  const runRef = useRef(0);

  useEffect(() => {
    if (!supported) return;
    // Voices load asynchronously in Chrome; ask early so they are ready.
    window.speechSynthesis.getVoices();
    const synth = window.speechSynthesis;
    return () => synth.cancel();
  }, [supported]);

  const stop = useCallback(() => {
    runRef.current++;
    if (supported) window.speechSynthesis.cancel();
  }, [supported]);

  /** Reads `text` aloud; `onDone` runs when it finishes, fails or is stopped. */
  const speak = useCallback(
    (text: string, { onStart, onDone }: { onStart?: () => void; onDone?: () => void } = {}) => {
      if (!supported || !text.trim()) {
        onDone?.();
        return;
      }
      const synth = window.speechSynthesis;
      synth.cancel();
      const run = ++runRef.current;
      const voice = pickVoice(text);
      const parts = sentences(text);
      let finished = false;
      const done = () => {
        if (finished) return;
        finished = true;
        window.clearTimeout(guard);
        // Replaced by a newer reply or stopped on purpose: the caller has
        // already moved on, so don't report this one as finished.
        if (run === runRef.current) onDone?.();
      };
      // Safety net: some browsers never fire onend.
      const guard = window.setTimeout(done, 4000 + text.length * 120);

      parts.forEach((part, i) => {
        const u = new SpeechSynthesisUtterance(part);
        if (voice) {
          u.voice = voice;
          u.lang = voice.lang;
        }
        u.rate = 1;
        if (i === 0) u.onstart = () => run === runRef.current && onStart?.();
        if (i === parts.length - 1) u.onend = done;
        u.onerror = done;
        synth.speak(u);
      });
    },
    [supported],
  );

  return { supported, speak, stop };
}
