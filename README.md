# FindCare

FindCare is an AI junior doctor. It listens to a patient's symptoms, assesses them, and gives clear medical guidance, the way a junior doctor would at a first consultation.

## The problem

Getting a first opinion is slow. Many people wait, guess, or search online when something feels wrong. They get unreliable answers, and sometimes miss warning signs that need urgent care.

## What FindCare does

A patient describes their symptoms in their own words. FindCare then:

1. **Listens and asks follow-up questions:** it gathers the details a doctor would ask about.
2. **Checks for red flags:** anything that sounds urgent is flagged straight away.
3. **Brings in a specialist AI doctor when needed:** the case goes to the AI agent for the relevant field, such as cardiology, neurology or dermatology, which gives guidance based on that field's medical knowledge.

The doctors on FindCare are AI agents. There are no human doctor accounts, and every user is a patient.

> FindCare gives guidance only. It is not a replacement for a real doctor and is not for emergencies.

## Who it is for

Anyone who wants quick, clear first-level medical guidance about their symptoms.

## Project structure

| Folder | Purpose |
| --- | --- |
| `frontend/` | The web app patients use. |
| `backend/` | The API that handles users, conversations and messages, and stores the data. |
| `agents/` | The AI system: red-flag check, symptom analysis and the specialist AI doctors. |

Each folder has its own README with details and setup steps.

## Status

Working end to end: sign-up and login (Firebase), the patient dashboard and
history, and live consultations by chat or by voice.

- **Chat:** every patient first sees the General Physician, who asks about
  the problem and refers them to one of 37 specialist AI doctors when it
  belongs to a field; emergencies go straight to emergency medicine. Replies
  stream in, match the patient's language (Roman Urdu, English or Urdu), and
  every turn is saved to the conversation.
- **Voice:** tap the mic in a consultation and talk. Speech is transcribed
  with Groq Whisper, and the doctor's reply is read aloud by the browser.
- 22 specialties have a reference book (PDF + index in `agents/data/`, which
  is not in git) and 12 more borrow related books; see `agents/README.md`.

