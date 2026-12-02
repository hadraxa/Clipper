# Clipper

Clipper turns long videos into short, captioned clips. It has two parts:

- `frontend/` — Next.js 14 (App Router) + React 18 + TypeScript + Tailwind CSS UI.
- `backend/` — Python FastAPI service. The UI expects the ClipTool backend
  (`http://localhost:8000`) with the `/api/projects`, `/api/jobs`,
  `/api/styles`, and `/api/music` endpoints.

## Frontend quick start

The frontend is a Windows-friendly package with `setup.bat` / `run.bat`, but it
works anywhere Node.js is available:

```bash
cd frontend
npm install
npm run dev      # or: npm run build && npm start
```

Open http://localhost:3000. On Windows, double-click `setup.bat` once, then
`run.bat`.

### Backend URL

Copy `.env.example` to `.env.local` and set `NEXT_PUBLIC_API_URL` if the backend
is not on `http://localhost:8000`. The value is inlined at build time, so rebuild
after changing it. If the backend runs on another host, add the UI origin to the
backend's CORS settings.

### Frontend structure

```
frontend/
├── app/
│   ├── page.tsx              # Home: create project, list projects
│   ├── project/[id]/page.tsx # 5-step workflow: Input → Transcribe → Find Clips → Edit → Export
│   ├── layout.tsx
│   └── globals.css
├── components/
│   ├── Stepper.tsx           # Workflow step navigation
│   ├── ProjectCard.tsx       # Project tile with thumbnail/delete
│   ├── ClipCard.tsx          # Clip selection card
│   ├── VideoPlayer.tsx       # Preview player bounded to a time range
│   ├── TimeRangeSlider.tsx   # Start/end trimming
│   ├── CaptionStylePicker.tsx
│   └── JobProgress.tsx       # Polls /api/jobs/{id} until done
├── lib/
│   ├── api.ts                # Typed backend client + shared types
│   └── ui.ts                 # Shared Tailwind class strings
├── setup.bat / run.bat       # Windows one-click setup/start
└── .env.example
```

## Backend (local scaffold)

`backend/` currently contains a minimal FastAPI app used during development of
this monorepo. The ClipTool UI requires the full ClipTool backend with the
project/transcription/clip endpoints listed in `frontend/lib/api.ts`.

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

## Root scripts

| Command | What it does |
| --- | --- |
| `npm run setup` | Install root + frontend deps, create backend venv |
| `npm run dev` | Run backend and frontend together |
| `npm run dev:frontend` | Next.js dev server on port 3000 |
| `npm run dev:backend` | FastAPI on port 8000 |
| `npm run build` | Production build of the frontend |
| `npm test` | Backend pytest suite |