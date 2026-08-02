# SentinelX AI — Autonomous Disaster Intelligence Platform

A working end-to-end implementation: FastAPI backend with a Gemini-powered
multi-agent pipeline, React + Tailwind frontend, Firebase persistence, and
Google Maps integration.

## Quickstart: GitHub Codespaces (no local install needed)

The repo includes a `.devcontainer/` config that auto-installs Python,
Node, and ffmpeg for you.

1. Push this folder to a new GitHub repo (or upload it via
   `github.com/new` → "uploading an existing file" for a quick test).
2. On the repo page: **Code → Codespaces → Create codespace on main**.
3. Wait for the container to build (~2 min) — `postCreateCommand` runs
   `pip install` and `npm install` automatically.
4. Open `backend/.env` (already created from `.env.example`) and add your
   `GEMINI_API_KEY`. Get one free at https://aistudio.google.com/apikey
5. Open two terminals in the Codespace:
   ```bash
   # Terminal 1
   cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
   ```bash
   # Terminal 2
   cd frontend && npm run dev
   ```
6. VS Code will pop up a notification for port 5173 — click **Open in
   Browser**. Port 8000 forwards automatically too.
7. In the forwarded frontend's browser tab, open dev tools if the app
   can't reach the backend — the frontend needs `VITE_API_BASE_URL` set
   to the **forwarded** backend URL, not `localhost`. Find it in the
   Codespace's **Ports** tab (right-click port 8000 → Copy Local
   Address, or use the "Open in Browser" URL). Put that in
   `frontend/.env.local`, e.g.:
   ```
   VITE_API_BASE_URL=https://your-codespace-name-8000.app.github.dev
   ```
   Also make sure port 8000's visibility is set to **Public** in the
   Ports tab (right-click → Port Visibility) or the frontend's requests
   will get blocked by Codespaces auth. Then restart `npm run dev`.
8. Upload a test photo on the Report Incident page — you're testing the
   real Gemini-powered pipeline end to end.

Firebase and Google Maps aren't required to test — both fall back to
in-memory storage / demo data automatically. Only `GEMINI_API_KEY` is
required for anything to work.

## Architecture

```
frontend (React+Tailwind)  ──HTTP──>  backend (FastAPI)
                                          │
                                          ├─ DetectionAgent   (Gemini Vision)
                                          ├─ SeverityAgent    (Gemini Vision)
                                          ├─ RescueAgent      (Gemini text)
                                          ├─ TranslationAgent (Gemini text, N languages)
                                          ├─ MapsService      (Google Places API)
                                          ├─ PDFService        (reportlab)
                                          └─ Firebase          (Firestore + Storage)
```

**Pipeline flow** (`backend/app/agents/orchestrator.py`):
1. Image uploaded → **DetectionAgent** identifies disaster type + hazards.
2. **SeverityAgent** scores severity 0–100 using the detection + image.
3. **RescueAgent**, **MapsService** (nearby hospitals/shelters), and
   **TranslationAgent** all run concurrently since they don't depend on
   each other, only on steps 1–2.
4. **PDFService** assembles a professional incident report PDF.
5. Everything is saved to Firestore (or an in-memory mock if Firebase
   credentials aren't configured, so you can run this immediately).

This mirrors a real multi-agent system: each agent has one job, a strict
JSON contract, and the orchestrator composes them — rather than one giant
prompt trying to do everything at once.

## Project structure

```
sentinelx-ai/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app entrypoint
│   │   ├── config.py               # env-based settings
│   │   ├── agents/                 # the 4 AI agents + orchestrator
│   │   ├── services/                # gemini, firebase, maps, pdf
│   │   ├── models/schemas.py        # Pydantic request/response models
│   │   └── routers/                 # /api/incidents, /api/dashboard
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── render.yaml
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── pages/  (ReportIncident, IncidentDetail, Dashboard)
    │   ├── components/ (SeverityBadge, LanguageSelector)
    │   └── services/api.js
    ├── package.json
    ├── vercel.json
    └── .env.example
```

## 1. Backend setup (local)

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and add:
#   GEMINI_API_KEY        (from https://aistudio.google.com/apikey)
#   GOOGLE_MAPS_API_KEY   (enable "Places API" in Google Cloud Console)
#   FIREBASE_STORAGE_BUCKET (optional — see step below)

uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` for interactive Swagger API docs.

**Note:** if you don't configure Firebase yet, the backend automatically
falls back to an in-memory store so you can test the full pipeline
immediately — nothing blocks you on setup order.

### Firebase setup (for persistence across restarts)
1. Create a project at https://console.firebase.google.com
2. Enable **Firestore Database** and **Storage**.
3. Project Settings → Service Accounts → *Generate new private key* →
   save the JSON as `backend/firebase-service-account.json`.
4. Set `FIREBASE_STORAGE_BUCKET` in `.env` to `<project-id>.appspot.com`.

### Google Maps setup
1. In Google Cloud Console, enable the **Places API**.
2. Create an API key, restrict it to Places API, put it in
   `GOOGLE_MAPS_API_KEY`.
3. Without this key, the backend returns clearly-labeled demo data so the
   UI still works end-to-end.

## 2. Frontend setup (local)

```bash
cd frontend
npm install
cp .env.example .env.local   # VITE_API_BASE_URL=http://localhost:8000
npm run dev
```

Visit `http://localhost:5173`.

## 3. Using the app

1. Go to **Report Incident**, upload a photo of a disaster scene (or any
   test image), optionally add a text note and location.
2. Submit — the backend runs all 4 agents and returns a full report in a
   few seconds (time depends on Gemini API latency).
3. You're redirected to the **Incident Detail** page: detection summary,
   severity score, prioritized rescue plan, nearby hospitals/shelters,
   and emergency guidance in every language you selected. A PDF download
   link is at the top.
4. **Admin Dashboard** shows aggregated stats across all incidents,
   polling every 15s for a "real-time" feel.

## 4. Deployment

### Backend → Render
1. Push `backend/` to a GitHub repo.
2. In Render: New → Web Service → connect the repo, pick `backend/` as
   root, it will detect `render.yaml` and the `Dockerfile`.
3. Add the env vars flagged `sync: false` in `render.yaml`
   (`GEMINI_API_KEY`, `FIREBASE_STORAGE_BUCKET`, `GOOGLE_MAPS_API_KEY`)
   in the Render dashboard, plus upload your Firebase service-account
   JSON as a **Secret File** at
   `/opt/render/project/src/firebase-service-account.json` and set
   `FIREBASE_CREDENTIALS_PATH` to that path.
4. Deploy. Note the resulting URL, e.g. `https://sentinelx-backend.onrender.com`.

### Frontend → Vercel
1. Push `frontend/` to GitHub (or the same repo, different root).
2. In Vercel: New Project → import repo → set root directory to
   `frontend/`.
3. Add env var `VITE_API_BASE_URL` = your Render backend URL.
4. Deploy. Update `ALLOWED_ORIGINS` on the backend to include the
   resulting Vercel URL, then redeploy the backend.

## 5. Video support (now included)

Upload an MP4/MOV/WebM/MKV instead of a photo and the backend will:
1. Save it to a temp file, use `ffprobe` to get its duration.
2. `ffmpeg` grabs a single JPEG frame from the midpoint of the clip
   (see `app/utils/video.py`).
3. That frame flows through the exact same DetectionAgent → SeverityAgent
   → RescueAgent → TranslationAgent pipeline as a photo upload — no
   separate code path needed downstream.

**This requires `ffmpeg` on the host.** It's already added to the
`Dockerfile` (`apt-get install ffmpeg`). If you run the backend outside
Docker, install it yourself: `brew install ffmpeg` (Mac) or
`apt install ffmpeg` (Linux).

If a single midpoint frame might miss a brief event, `app/utils/video.py`
also has `extract_frame_sequence()` which pulls N evenly-spaced frames —
not wired into the default pipeline, but ready to loop `DetectionAgent`
over for a "deep scan" mode.

## 6. Async job queue (now included)

The old synchronous flow (`POST /api/incidents/analyze` waits ~10-30s for
Gemini) still exists for simple integrations, but the frontend now uses
the async flow by default:

1. `POST /api/incidents/analyze-async` — validates the upload, extracts a
   video keyframe if needed, saves a `status: "new"` record, kicks off
   `run_pipeline` as a FastAPI `BackgroundTask`, and **returns
   immediately** with `{ incident_id, status }`.
2. Frontend polls `GET /api/incidents/{id}/status` every 2s (see
   `pollIncidentStatus()` in `src/services/api.js`) — this is a cheap
   endpoint that only returns status, not the full report.
3. Once status is `"analyzed"`, the frontend fetches the full report via
   `GET /api/incidents/{id}` and navigates to the detail page. If status
   is `"failed"`, the error is shown inline instead.

This is still single-process (`BackgroundTasks` runs in the same worker,
not a separate queue) — good enough for one Render instance, but for real
horizontal scaling swap `BackgroundTasks` for Celery/RQ + Redis so jobs
survive a restart and can be picked up by any worker.

## 7. Extending this further
- **Real job queue**: swap `BackgroundTasks` for Celery/RQ + Redis if you
  need jobs to survive a server restart or scale across workers.
- **Auth**: add Firebase Auth on the frontend and verify ID tokens in a
  FastAPI dependency before allowing dashboard access.
- **Real-time dashboard**: swap the 15s polling for a Firestore
  `onSnapshot` listener via the Firebase JS SDK for true real-time push.
- **Deep video scan**: loop `extract_frame_sequence()` output through
  DetectionAgent and take the highest-confidence frame, instead of only
  ever looking at the midpoint.

## Known limitations of this implementation
- `BackgroundTasks` is in-process — if the server restarts mid-job, that
  job is lost (the record stays at `status: "new"`). Fine for a demo;
  use a real queue (see above) for production.
- Video analysis looks at exactly one frame by default. A disaster that's
  only visible briefly in the clip could be missed — see the "deep scan"
  note above.
- Google Places API has no dedicated "shelter" type; it's approximated
  with `local_government_office`. Swap in a curated shelters dataset for
  production accuracy.
- No authentication is included yet — add it before exposing this
  publicly, especially the admin dashboard.
