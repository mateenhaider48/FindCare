"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CaseSensitive,
  Mic,
  MicOff,
  Pause,
  Phone,
  Play,
  Send,
} from "lucide-react";
import DoctorAvatar, {
  type DoctorAvatarProps,
  type DoctorAvatarState,
} from "@/components/brand/DoctorAvatar";
import { Wordmark } from "@/components/landing/LandingNav";
import { RED_FLAGS, REVIEW_FLAGS } from "@/lib/consultations";
import { API_URL } from "@/lib/auth";
import { doctorFor } from "@/lib/doctors";

const needsReview = (t: string) => [...RED_FLAGS, ...REVIEW_FLAGS].some((f) => t.toLowerCase().includes(f));
import { site } from "@/lib/site";
import { cn } from "@/lib/utils";
import { useMicrophone, useSpeech } from "./useVoice";
import AppBackdrop from "@/components/app/AppBackdrop";

export type SessionDoctor = {
  name: string;
  short: string;
  role: string;
  field: string;
  /** Agent specialty of a chosen specialist (e.g. "cardiology"); none for the junior doctor. */
  specialty?: string;
  avatar: DoctorAvatarProps;
};

type Msg = {
  id: number;
  from: "doctor" | "patient" | "handoff";
  text: string;
  at: number;
  /** Who wrote a doctor reply; who joined, for a handoff. */
  doctor?: SessionDoctor;
};
type Reply = { content: string; specialty?: string | null };

/** The session's view of the doctor who answered as a specialty. */
function sessionDoctor(specialty: string | null | undefined): SessionDoctor {
  const d = doctorFor(specialty);
  const general = !specialty || specialty === "general";
  return {
    name: d.name,
    short: d.name.startsWith("Dr. ") ? d.name.split(" ").slice(0, 2).join(" ") : d.name,
    role: general ? "General Physician · AI doctor" : `${d.field} · AI specialist`,
    field: d.field,
    specialty: general ? undefined : (specialty ?? undefined),
    avatar: d.avatar ?? {},
  };
}
type Noted = { text: string; at: number };
type Triage = "assessing" | "routine" | "review";

const hhmm = (ms: number) =>
  new Date(ms).toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
  });
const mmss = (s: number) =>
  `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;

/** Turns "I've had a fever for three days" into "Fever for three days". */
function toSymptom(text: string) {
  const t = (text.trim().split(/(?<=[.!?])\s+/)[0] ?? text)
    .trim()
    .replace(
      /^(i('ve| have)( had)?|i am|i'm|i feel|it('s| is)|my|also|and|yes,?)\s+/i,
      "",
    )
    .replace(/[.!]+$/, "");
  const s = t.charAt(0).toUpperCase() + t.slice(1);
  return s;
}

function Rich({ text }: { text: string }) {
  return (
    <>
      {text.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
        part.startsWith("**") ? (
          <span key={i} className="text-primary">
            {part.slice(2, -2)}
          </span>
        ) : (
          part
        ),
      )}
    </>
  );
}

export default function SessionScreen({
  doctor,
  patient,
  opening,
  startedAt,
  conversationId,
  autoVoice = false,
}: {
  doctor: SessionDoctor;
  patient: string;
  opening?: string;
  startedAt: number;
  conversationId?: number;
  /** Start with voice on (the patient chose "Just talk"). */
  autoVoice?: boolean;
}) {
  const router = useRouter();
  const first = patient.split(" ")[0];
  const idRef = useRef(2);
  // The doctor in charge: the GP until she refers the patient on, or the
  // specialist the patient chose.
  const [current, setCurrent] = useState<SessionDoctor>(doctor);
  const [msgs, setMsgs] = useState<Msg[]>(() => [
    {
      id: 1,
      from: "doctor",
      doctor,
      text: doctor.specialty
        ? `Assalam o alaikum ${first}, I'm ${doctor.short}, the **${doctor.field} specialist**. What's **bothering you** today?`
        : `Assalam o alaikum ${first}, I'm ${doctor.short}, your **General Physician**. Tell me what's **bothering you**, and if you need a specialist I'll refer you.`,
      at: startedAt,
    },
    ...(opening
      ? [
          {
            id: 2,
            from: "patient" as const,
            text: opening,
            at: startedAt + 20_000,
          },
        ]
      : []),
  ]);
  const [noted, setNoted] = useState<Noted[]>(() =>
    opening
      ? [
          {
            text: toSymptom(opening.replace(/\s*\(for .*\)$/, "")),
            at: startedAt + 20_000,
          },
        ]
      : [],
  );
  const [state, setState] = useState<DoctorAvatarState>("speaking");
  const [triage, setTriage] = useState<Triage>(() =>
    opening && needsReview(opening)
      ? "review"
      : "assessing",
  );
  const [reviewAt, setReviewAt] = useState<number | null>(null);
  // The real agent decides the flow; the patient ends the session manually.
  const done = false;
  // Voice mode: the microphone listens hands-free and replies are read aloud.
  const [voiceOn, setVoiceOn] = useState(autoVoice);
  const [transcribing, setTranscribing] = useState(false);
  const [voiceNote, setVoiceNote] = useState<string | null>(null);
  const voiceRef = useRef(autoVoice);
  const { speak, stop: stopSpeaking } = useSpeech();
  const [paused, setPaused] = useState(false);
  const [input, setInput] = useState("");
  const [now, setNow] = useState(startedAt);

  const inputRef = useRef<HTMLInputElement>(null);
  const bottom = useRef<HTMLDivElement>(null);
  const timers = useRef<number[]>([]);

  useEffect(() => {
    const tick = window.setInterval(() => setNow(Date.now()), 1000);
    const t = window.setTimeout(() => setState("listening"), 2400);
    const pending = timers.current;
    return () => {
      window.clearInterval(tick);
      window.clearTimeout(t);
      pending.forEach(window.clearTimeout);
    };
  }, []);
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [msgs, state]);

  const later = (fn: () => void, ms: number) =>
    timers.current.push(window.setTimeout(fn, ms));

  // Send one patient turn to the real agent and append its reply. The message
  // (and the agent's answer) are persisted to the conversation by the backend.
  const askAgent = async (text: string) => {
    setState("thinking");
    if (!conversationId) {
      setMsgs((m) => [
        ...m,
        {
          id: ++idRef.current,
          from: "doctor",
          text: "This session isn't linked to a record, so I can't reply. Please start again from the consultation page.",
          at: Date.now(),
        },
      ]);
      setState("listening");
      return;
    }
    // Everything added for this turn, so a failed turn can be taken back.
    const before = current;
    const added: number[] = [];
    const push = (m: Omit<Msg, "id">) => {
      const id = ++idRef.current;
      added.push(id);
      setMsgs((list) => [...list, { ...m, id }]);
      return id;
    };
    try {
      // The reply streams in as Server-Sent Events: who answers (and, on a
      // referral, the GP's handover), then the reply piece by piece, then the
      // saved and cleaned replies.
      const response = await fetch(`${API_URL}/api/conversations/${conversationId}/messages/stream`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: text, specialty: doctor.specialty ?? null }),
      });
      if (!response.ok || !response.body) {
        const detail = (await response.json().catch(() => null))?.detail;
        throw new Error(typeof detail === "string" ? detail : "");
      }

      let who = current;
      let live: number | null = null;
      let streamed = "";
      let replies: Reply[] | null = null;
      let failure: string | null = null;

      const handle = (event: string, data: Record<string, unknown>) => {
        if (event === "doctor") {
          const next = sessionDoctor(data.specialty as string);
          if (typeof data.handoff === "string") {
            push({ from: "doctor", text: data.handoff, at: Date.now(), doctor: who });
          }
          if (next.name !== who.name) {
            push({ from: "handoff", text: `${next.name} (${next.field}) joined the consultation`, at: Date.now(), doctor: next });
          }
          who = next;
          setCurrent(next);
        } else if (event === "token") {
          // Shown as it arrives, without markdown marks; replaced by the
          // cleaned reply when the turn is saved.
          streamed += String(data.text ?? "");
          const shown = streamed.replace(/[*#_`]+/g, "");
          if (live === null) {
            live = push({ from: "doctor", text: shown, at: Date.now(), doctor: who });
            setState("speaking");
          } else {
            const id = live;
            setMsgs((list) => list.map((m) => (m.id === id ? { ...m, text: shown } : m)));
          }
        } else if (event === "done") {
          replies = (data.agent_messages as Reply[]) ?? [];
        } else if (event === "error") {
          failure = typeof data.detail === "string" ? data.detail : "";
        }
      };

      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += value;
        let cut: number;
        while ((cut = buffer.indexOf("\n\n")) !== -1) {
          const block = buffer.slice(0, cut);
          buffer = buffer.slice(cut + 2);
          const event = /^event: (.*)$/m.exec(block)?.[1];
          const data = /^data: (.*)$/m.exec(block)?.[1];
          if (event && data) handle(event, JSON.parse(data));
        }
      }

      if (failure !== null) throw new Error(failure);
      const saved: Reply[] = replies ?? [];
      const last = saved[saved.length - 1];
      if (!last) throw new Error("");
      if (live === null) {
        push({ from: "doctor", text: last.content, at: Date.now(), doctor: who });
      } else {
        const id = live;
        setMsgs((list) => list.map((m) => (m.id === id ? { ...m, text: last.content } : m)));
      }
      const reply = saved.map((r) => r.content).join(" ");
      setState("speaking");
      if (voiceRef.current) {
        // Listen again only once the doctor has finished talking.
        speak(reply, { onDone: () => setState("listening") });
      } else {
        later(() => setState("listening"), Math.min(5000, 1200 + reply.length * 20));
      }
    } catch (error) {
      // Nothing of this turn was saved: take back what was shown for it.
      setMsgs((m) => m.filter((x) => !added.includes(x.id)));
      setCurrent(before);
      const detail = error instanceof Error && error.message ? error.message : "I'm having trouble reaching the clinic right now.";
      setMsgs((m) => [
        ...m,
        {
          id: ++idRef.current,
          from: "doctor",
          text: `${detail} Your message wasn't saved. It's back in the box, so you can send it again.`,
          at: Date.now(),
        },
      ]);
      setInput(text);
      setState("listening");
    }
  };

  // If the consultation opened with a symptom description, send it for the first reply.
  const openingSent = useRef(false);
  useEffect(() => {
    if (opening && !openingSent.current) {
      openingSent.current = true;
      askAgent(opening);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const send = (raw: string) => {
    const text = raw.trim();
    if (!text || state === "thinking" || done || paused) return;
    const at = Date.now();
    setInput("");
    setMsgs((m) => [...m, { id: ++idRef.current, from: "patient", text, at }]);
    if (!/^(no|nope|none|nothing)\b/i.test(text))
      setNoted((n) => [...n, { text: toSymptom(text), at }]);
    if (needsReview(text) && triage !== "review") {
      setTriage("review");
      setReviewAt(at);
    }
    askAgent(text);
  };

  // One recorded utterance -> text -> a normal chat message.
  const handleUtterance = async (audio: Blob) => {
    setTranscribing(true);
    setVoiceNote(null);
    try {
      const response = await fetch(`${API_URL}/api/voice/transcribe`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": audio.type.split(";")[0] || "audio/webm" },
        body: audio,
      });
      const data = await response.json().catch(() => null);
      if (!response.ok) throw new Error(typeof data?.detail === "string" ? data.detail : "");
      const text = typeof data?.text === "string" ? data.text.trim() : "";
      if (text) send(text);
      else setVoiceNote("I didn't catch that. Please say it again.");
    } catch (error) {
      setVoiceNote(
        error instanceof Error && error.message ? error.message : "I couldn't hear you clearly. Please try again or type.",
      );
    } finally {
      setTranscribing(false);
    }
  };

  const mic = useMicrophone({
    enabled: voiceOn,
    active: voiceOn && state === "listening" && !paused && !transcribing,
    onUtterance: handleUtterance,
  });

  const toggleVoice = () => {
    const on = !voiceOn;
    voiceRef.current = on;
    setVoiceOn(on);
    setVoiceNote(null);
    if (!on) {
      stopSpeaking();
      if (state === "speaking") setState("listening");
    }
  };

  const togglePause = () => {
    if (!paused) {
      stopSpeaking();
      if (state === "speaking") setState("listening");
    }
    setPaused((p) => !p);
  };

  // The transcript is already saved in the DB turn by turn, so ending just
  // opens the saved consultation.
  const end = () => {
    if (conversationId) {
      router.push(`${site.routes.history}/${conversationId}`);
    } else {
      router.push(site.routes.history);
    }
  };

  const elapsed = Math.max(0, Math.floor((now - startedAt) / 1000));
  const caption = paused
    ? "Paused"
    : state === "thinking"
      ? `${current.short} is thinking…`
      : state === "speaking"
        ? `${current.short} is speaking`
        : transcribing
          ? "Got it, one moment…"
          : !voiceOn
            ? "Tap the mic to talk, or type in the chat"
            : mic === "blocked"
              ? "Microphone blocked. Allow it in your browser, then tap the mic again."
              : mic === "unsupported"
                ? "Voice isn't supported in this browser. Please type instead."
                : mic === "starting"
                  ? "Turning on the microphone…"
                  : mic === "hearing"
                    ? "Listening… go on"
                    : (voiceNote ?? "Listening… speak whenever you're ready");
  const micLive = voiceOn && (mic === "waiting" || mic === "hearing");

  return (
    <div className="relative isolate grid h-dvh gap-3 overflow-hidden p-3 lg:grid-cols-[270px_1fr_380px]">
      <AppBackdrop />
      {/* Left: session details */}
      <aside className="glass-strong hidden min-h-0 flex-col overflow-hidden rounded-3xl lg:flex">
        <div className="min-h-0 flex-1 overflow-y-auto p-5 [scrollbar-width:thin]">
          <Link href={site.routes.dashboard} aria-label="Back to dashboard">
            <Wordmark className="text-[17px]" />
          </Link>

          <div className="mt-6">
            <p className="flex items-center gap-2 text-xs font-medium text-primary">
              <span className="size-2 animate-pulse rounded-full bg-primary" />
              {done ? "Session ended" : "Session in progress"}
            </p>
            <p
              className="mt-1 text-[34px] leading-none font-bold tracking-[-0.03em] text-ink tabular-nums"
              suppressHydrationWarning
            >
              {mmss(elapsed)}
            </p>
            <p className="mt-1.5 text-xs text-muted" suppressHydrationWarning>
              {new Date(startedAt).toLocaleDateString("en-GB", {
                weekday: "long",
                day: "numeric",
                month: "long",
                year: "numeric",
              })}{" "}
              · started {hhmm(startedAt)}
            </p>
          </div>

          <div className="mt-5 flex items-center gap-3">
            <div className="size-12 shrink-0 overflow-hidden rounded-full bg-primary-soft">
              <DoctorAvatar
                {...current.avatar}
                framing="headshot"
                state="idle"
                animated={false}
                label=""
              />
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-ink">
                {current.name}
              </p>
              <p className="text-xs text-muted">{current.role}</p>
            </div>
          </div>

          <div className="mt-4 rounded-2xl bg-white/60 p-3.5 ring-1 ring-white">
            <p className="text-[11px] font-medium text-muted">Patient</p>
            <div className="mt-2 flex items-center gap-3">
              <span className="flex size-9 items-center justify-center rounded-full bg-primary-soft text-xs font-semibold text-primary">
                {patient
                  .split(" ")
                  .map((w) => w[0]?.toUpperCase())
                  .slice(0, 2)
                  .join("")}
              </span>
              <div>
                <p className="text-sm font-semibold text-ink capitalize">
                  {patient}
                </p>
                <Link
                  href={site.routes.settings}
                  className="text-xs text-muted hover:text-primary"
                >
                  Add age &amp; details
                </Link>
              </div>
            </div>
          </div>

          <div className="mt-4">
            <p className="text-[11px] font-medium text-muted">Triage level</p>
            <div
              className={cn(
                "mt-2 rounded-2xl border p-3.5",
                triage === "review"
                  ? "border-[#f3d3a4] bg-[#fff6e8]"
                  : triage === "routine"
                    ? "border-success/30 bg-success-soft"
                    : "border-white bg-white/60",
              )}
            >
              <p className="flex items-center gap-2 text-sm font-semibold text-ink">
                <span
                  className={cn(
                    "size-2 rounded-full",
                    triage === "review"
                      ? "bg-[#e08a1e]"
                      : triage === "routine"
                        ? "bg-success"
                        : "animate-pulse bg-primary",
                  )}
                />
                {triage === "review"
                  ? "Needs attention"
                  : triage === "routine"
                    ? "Routine · self-care"
                    : "Assessing"}
              </p>
              <p className="mt-1 text-xs text-slate" suppressHydrationWarning>
                {triage === "review"
                  ? `Possible warning sign${reviewAt ? ` noted at ${hhmm(reviewAt)}` : ""}`
                  : triage === "routine"
                    ? "No red flags found"
                    : "Checking for red flags"}
              </p>
            </div>
          </div>

          <div className="mt-4">
            <p className="text-[11px] font-medium text-muted">
              Symptoms noted so far
            </p>
            {noted.length === 0 ? (
              <p className="mt-2 text-xs text-muted">
                Nothing yet. Describe how you feel.
              </p>
            ) : (
              <ul className="mt-2 space-y-1">
                {noted.map((s, i) => {
                  const fresh = i === noted.length - 1;
                  return (
                    <li
                      key={i}
                      className={cn(
                        "flex items-start justify-between gap-2 rounded-lg px-2 py-1.5 text-[13px]",
                        fresh
                          ? "bg-white/70 font-semibold text-ink"
                          : "text-primary",
                      )}
                    >
                      <span className="line-clamp-2">{s.text}</span>
                      <span
                        className={cn(
                          "shrink-0 text-[11px]",
                          fresh ? "text-primary" : "text-muted",
                        )}
                        suppressHydrationWarning
                      >
                        {fresh ? "New" : hhmm(s.at)}
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        </div>
        <div className="shrink-0 border-t border-white/70 p-4">
          <button
            type="button"
            onClick={end}
            className="w-full rounded-2xl border border-ink/80 py-3 text-sm font-semibold text-ink transition-colors hover:bg-ink hover:text-white"
          >
            End consultation
          </button>
        </div>
      </aside>

      {/* Centre: the doctor */}
      <section className="relative flex min-h-0 flex-col items-center overflow-hidden rounded-3xl max-lg:h-[46vh] max-lg:glass">
        <div className="flex w-full items-center justify-between gap-3 px-2 pt-1">
          <span className="hidden rounded-full bg-white/80 px-3 py-1.5 text-xs text-slate sm:inline">
            You&apos;re talking to an AI doctor
          </span>
          <a
            href="tel:1122"
            className="flex items-center gap-1.5 text-xs font-medium text-ink hover:text-danger"
          >
            <Phone className="size-3.5" />
            Emergency? Call <span className="font-bold text-danger">1122</span>
          </a>
        </div>

        <div className="relative flex w-full min-h-0 flex-1 items-end justify-center">
          <div
            aria-hidden
            className="absolute bottom-[8%] left-1/2 aspect-square h-[78%] -translate-x-1/2 rounded-full bg-[radial-gradient(circle,#c3e1ff_0%,rgba(195,225,255,0.45)_45%,transparent_70%)]"
          />
          <div className="relative h-full w-full max-w-[460px]">
            <DoctorAvatar
              key={current.name}
              {...current.avatar}
              state={paused ? "idle" : state}
              animated={!paused}
              label={`${current.name}, ${current.field}`}
            />
            {state === "thinking" && (
              <div
                aria-hidden
                className="absolute top-[14%] right-[20%] flex flex-col items-start gap-1"
              >
                <span
                  data-motion
                  className="size-6 rounded-full bg-primary-soft"
                  style={{ animation: "fcBob 1.6s ease-in-out infinite" }}
                />
                <span
                  data-motion
                  className="ml-[-10px] size-3.5 rounded-full bg-primary-soft"
                  style={{ animation: "fcBob 1.6s ease-in-out -.4s infinite" }}
                />
                <span
                  data-motion
                  className="ml-[-18px] size-2 rounded-full bg-primary-soft"
                  style={{ animation: "fcBob 1.6s ease-in-out -.8s infinite" }}
                />
              </div>
            )}
          </div>
        </div>

        <div className="flex flex-col items-center pt-3 pb-2">
          <p className="text-lg font-bold text-ink">{current.name}</p>
          <p className="text-xs font-medium text-primary">{current.field}</p>
          <p className="text-sm text-muted" aria-live="polite">
            {caption}
          </p>
          <div className="mt-4 flex items-center gap-5">
            <button
              type="button"
              onClick={() => inputRef.current?.focus()}
              aria-label="Type a message"
              className="flex size-11 items-center justify-center rounded-full bg-white text-slate shadow-sm hover:text-primary"
            >
              <CaseSensitive className="size-5" />
            </button>
            <button
              type="button"
              onClick={toggleVoice}
              aria-pressed={voiceOn}
              aria-label={voiceOn ? "Turn voice off" : "Talk to the doctor"}
              className={cn(
                "relative flex size-16 items-center justify-center rounded-full text-white shadow-[0_14px_30px_-10px_rgba(62,142,222,0.8)] transition-colors",
                micLive ? "bg-primary hover:bg-primary-hover" : "bg-slate hover:bg-ink",
              )}
            >
              {mic === "hearing" && !paused && (
                <span aria-hidden className="absolute inset-0 animate-ping rounded-full bg-primary/40" />
              )}
              {voiceOn ? (
                <Mic className="relative size-6" />
              ) : (
                <MicOff className="relative size-6" />
              )}
            </button>
            <button
              type="button"
              onClick={togglePause}
              aria-pressed={paused}
              aria-label={paused ? "Resume consultation" : "Pause consultation"}
              className="flex size-11 items-center justify-center rounded-full bg-white text-slate shadow-sm hover:text-primary"
            >
              {paused ? (
                <Play className="size-4" />
              ) : (
                <Pause className="size-4" />
              )}
            </button>
          </div>
          <p className="mt-2.5 text-xs text-muted">
            {voiceOn ? "Tap the mic to turn voice off" : "Tap the mic to talk or type in the chat"}
          </p>
        </div>
      </section>

      {/* Right: conversation */}
      <section className="glass-strong flex min-h-0 flex-col rounded-3xl">
        <div className="flex items-center justify-between border-b border-white/70 px-5 py-4">
          <h2 className="font-semibold text-ink">Conversation</h2>
          <span className="text-xs text-muted">Saved to your record</span>
        </div>

        {triage === "review" && (
          <div
            role="alert"
            className="mx-4 mt-3 flex items-start gap-2 rounded-xl bg-[#fff6e8] p-3 text-xs text-[#8a5200]"
          >
            <AlertTriangle className="mt-0.5 size-4 shrink-0" />This may need a
            doctor in person. If it gets worse, call 1122 now.
          </div>
        )}

        <div
          className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 [scrollbar-width:thin]"
          aria-live="polite"
        >
          {msgs.map((m) =>
            m.from === "handoff" ? (
              <div key={m.id} role="status" className="flex items-center gap-3 py-1">
                <span className="h-px flex-1 bg-gradient-to-r from-transparent to-primary/30" />
                <span className="flex items-center gap-2 rounded-full bg-white/80 py-1 pr-3 pl-1 text-[11.5px] font-medium text-primary shadow-sm ring-1 ring-white">
                  <span className="size-6 overflow-hidden rounded-full bg-primary-soft">
                    <DoctorAvatar {...m.doctor?.avatar} framing="headshot" state="idle" animated={false} label="" />
                  </span>
                  {m.text}
                </span>
                <span className="h-px flex-1 bg-gradient-to-l from-transparent to-primary/30" />
              </div>
            ) : (
            <div
              key={m.id}
              className={cn(
                "flex flex-col",
                m.from === "patient" ? "items-end" : "items-start",
              )}
            >
              <p
                className={cn(
                  "max-w-[85%] rounded-2xl px-4 py-3 text-[13.5px] leading-relaxed",
                  m.from === "doctor"
                    ? "rounded-tl-sm bg-white/90 text-ink shadow-sm ring-1 ring-white"
                    : "rounded-tr-sm bg-gradient-to-br from-primary to-primary-hover text-white shadow-[0_10px_24px_-14px_rgb(62_142_222/0.9)]",
                )}
              >
                {m.from === "doctor" ? <Rich text={m.text} /> : m.text}
              </p>
              <span
                className="mt-1 text-[11px] text-muted"
                suppressHydrationWarning
              >
                {m.from === "doctor" ? (m.doctor ?? current).short : "You"} · {hhmm(m.at)}
              </span>
            </div>
            ),
          )}
          {state === "thinking" && (
            <p
              className="flex w-fit gap-1 rounded-2xl rounded-tl-sm bg-white/90 px-4 py-4 ring-1 ring-white"
              aria-label={`${current.short} is thinking`}
            >
              {[0, 1, 2].map((i) => (
                <span
                  key={i}
                  className="size-1.5 animate-pulse rounded-full bg-muted"
                  style={{ animationDelay: `${i * 160}ms` }}
                />
              ))}
            </p>
          )}
          {done && (
            <div className="rounded-2xl border border-primary/20 bg-primary-soft/50 p-4 text-sm">
              <p className="font-semibold text-ink">Your summary is ready</p>
              <p className="mt-1 text-xs text-slate">
                End the consultation to see your assessment, medicine and
                advice.
              </p>
              <button
                type="button"
                onClick={end}
                className="mt-3 rounded-full bg-primary px-4 py-2 text-xs font-semibold text-white hover:bg-primary-hover"
              >
                End &amp; view summary
              </button>
            </div>
          )}
          <div ref={bottom} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
          className="flex items-center gap-2 border-t border-white/70 p-3"
        >
          <input
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={done || paused}
            placeholder={
              paused
                ? "Paused"
                : done
                  ? "Consultation finished"
                  : "Type a message…"
            }
            aria-label="Message"
            className="h-11 min-w-0 flex-1 rounded-xl border border-white bg-white/70 px-4 text-sm focus-visible:border-primary focus-visible:outline-2 focus-visible:outline-primary/30 disabled:opacity-60"
          />
          <button
            type="submit"
            aria-label="Send"
            disabled={!input.trim() || state === "thinking" || done || paused}
            className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-primary text-white transition-colors hover:bg-primary-hover disabled:opacity-50"
          >
            <Send className="size-4" />
          </button>
        </form>
        <button
          type="button"
          onClick={end}
          className="mx-3 mb-3 rounded-xl border border-ink/70 py-2.5 text-sm font-semibold text-ink lg:hidden"
        >
          End consultation
        </button>
      </section>
    </div>
  );
}
