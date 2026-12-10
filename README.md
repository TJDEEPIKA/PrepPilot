# PrepPilot

PrepPilot is a local-first placement interview sidekick. It gathers context before planning, locks the learner into a six-stage journey, evaluates answers with optional Groq/Gemini JSON agents, and records feedback-driven changes. With no key configured it remains usable through deterministic local fallbacks.

## Quick start (VS Code, Python 3.11+)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python run_demo.py
```

`run_demo.py` seeds synthetic Alex Demo history, starts FastAPI on `localhost:8000`, and Streamlit on `localhost:8501`. The demo contains four prior sessions and session 5 in Intake. Run the UI alone with `python -m streamlit run frontend/Home.py`; offline fallback works, while SSE features use the API started by `run_demo.py` or `uvicorn app.main:app --reload` in another terminal. SQLite data lives in `preppilot.db`.

Set `LLM_PROVIDER=groq` and `GROQ_API_KEY`, or `LLM_PROVIDER=gemini` and `GEMINI_API_KEY`, in `.env` for optional model evaluation. `LLM_PROVIDER=none` is the default and does not require network access. Each structured generation validates against Pydantic and retries up to three attempts before using its fallback.

## Journey and services

Stages are server-validated: Intake → Diagnostic → Plan → Practice → Review → Reflect. Intake confidence is recomputed on the server; Diagnostic requires five completed answers; Practice requires three separately typed practice answers; Review requires a scored practice answer; Reflect requires submitted feedback. Illegal and incomplete transitions return HTTP 409. `POST /sessions/{id}/intake` records intake; `POST /sessions/{id}/transition` advances a session. `/stream/clarifier`, `/stream/coach`, `/stream/plan`, and `/stream/reflect` emit SSE events.

```mermaid
flowchart LR
  UI[Streamlit journey and evidence] --> API[FastAPI transitions and SSE]
  UI --> Core[Agents and deterministic profile services]
  API --> Core
  Core --> DB[(SQLite learner memory)]
  Core --> LLM[Optional Groq or Gemini]
  Core --> Fallback[Validated offline fallback]
  DB --> Evidence[Prompt logs, mastery, adaptations]
  Resume[PDF, DOCX, TXT resume] --> Shield[Injection scanner]
  Shield --> Core
```

## Features mapped to Track 2

| Track 2 requirement | What to verify |
|---|---|
| Ask before assuming | On Home submit a vague goal. Targeted questions skip known profile fields; Intake cannot advance below server-computed confidence 0.8. |
| Guide step by step | Stage comes from the database; future stages are locked. Try `POST /sessions/{id}/transition` with an out-of-order target to see HTTP 409. |
| Learn from feedback | Rate coaching and choose tags. Reflector streams profile/adaptation events, shows a toast, and records reason/evidence. |
| Explain session 5 vs 1 | Learning Evidence compares metrics, mastery, exact prompt text/hash, a highlighted prompt diff, and an explanation based only on adaptation rows. |

Other included features: adaptive diagnostics using a 66-question bank across coding, SQL, HR, system design, and aptitude; rubric-based practice feedback; PDF/DOCX/TXT resume extraction with instruction-line and invisible-character scanning; resume project questions; readiness score breakdown; confidence calibration; misconception notebook; due review queue with 1/3/7/14-day mastery spacing; idle practice nudges; milestones and daily streaks; a sidebar self-check; downloadable PDF progress reports; Teach-Back mode; light/dark theme; and optional browser microphone recording with local Whisper small transcription, filler count, and pace estimate. Typed answers remain available when microphone access or transcription is unavailable. The first voice transcription downloads the Whisper model and needs internet access; later transcriptions run locally.

## Verify

```powershell
python -m pytest -q
python -m compileall -q app frontend scripts run_demo.py
python -m scripts.seed_demo
```

Then run `python run_demo.py`, open Learning Evidence, compare the first and fifth session metrics, replay both prompts, and inspect the adaptation reason. With API keys absent, the fallback path remains available. Tests cover the journey state machine, adaptation/profile updates, clarifier behavior, injection scanner, readiness score, and calibration calculation.

## Three-minute judge demo

1. **0:00–0:25:** Home shows Today's Mission, interview countdown, readiness score, and the six locked stages. Enter a vague goal and answer the Clarifier's missing-context questions. Toggle dark mode from the sidebar if desired.
2. **0:25–0:55:** Complete all five diagnostic answers. Point out rubric feedback and that Practice remains locked until diagnostic completion.
3. **0:55–1:25:** Show the seven-day plan, then answer three practice questions. Before one answer, set confidence; request a hint if useful.
4. **1:25–1:55:** Mark coaching “Too long” or “Explain simpler.” Watch the Reflector activity, profile update toast, and reason appear.
5. **1:55–2:25:** In My Profile upload `data/sample_resumes/alex_demo.txt`. Show detected skills/projects and the Shield line count; optionally use the microphone in practice and compare its transcription/pacing stats with Teach-Back mode.
6. **2:25–3:00:** Open Learning Evidence. Compare sessions 1 and 5, prompt diff/hash-backed replay, score and mastery trends, and adaptation explanation. Optionally export the PDF from My Profile. Use Run self-check to show DB/API/provider/fallback status.

## Six-slide pitch outline

1. **Problem:** Placement prep advice is generic and doesn't remember what a learner needs.
2. **Product:** PrepPilot leads six stages from intake through reflection.
3. **Sidekick behavior:** Clarifies unknowns, adapts diagnostic difficulty, and gives one-step coaching.
4. **Learning loop:** Feedback updates profile preferences and mastery; adaptations record evidence and reasons.
5. **Proof:** Session 1 vs 5 metrics, prompt diff, mastery trend, and replay.
6. **Reliability:** Local SQLite, Pydantic validation, provider-optional fallback, injection-safe synthetic resume support.

## Screenshots

Capture Home, Coach Session, My Profile, and Learning Evidence screenshots from a local demo run before publishing a submission deck.

## Credits

Python, Streamlit, streamlit-autorefresh, streamlit-mic-recorder, faster-whisper, PyAV, FastAPI, Uvicorn, SQLAlchemy, Pydantic, python-dotenv, Plotly, pandas, httpx, pypdf, python-docx, ReportLab, Ruff, pytest, and optional Groq or Google Gemini APIs. Demo data is synthetic.
