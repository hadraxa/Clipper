# Clipper

Clipper is a personal, free, offline video clipping tool. It turns long videos
into short, captioned clips with AI-found highlights, speaker tracking and
exports.

The repository has two apps:

- `frontend/` — Next.js 14 (App Router) + React 18 + TypeScript + Tailwind CSS UI.
- `backend/` — Python FastAPI service that does all the real work: download
  (yt-dlp), transcription (faster-whisper), AI clip finding (Ollama), ffmpeg
  processing, speaker tracking, captions and exports.

The frontend only talks to the backend at `http://localhost:8000`.

## Quick start (Windows)

1. `backend/setup.bat` once — checks/installs Python, ffmpeg and Ollama, installs
   packages, pulls the AI and Whisper models.
2. `frontend/setup.bat` once — checks/installs Node.js, installs packages, builds.
3. Start `backend/run.bat`, then `frontend/run.bat`.
   - UI: http://localhost:3000
   - API health: http://localhost:8000/api/health

## Quick start (macOS / Linux / dev)

```bash
npm run setup          # root + frontend deps, backend venv + requirements
npm run dev            # backend on :8000 and frontend on :3000 together
```

Or run each app separately:

```bash
# Backend
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Frontend
cd frontend
npm install
npm run dev            # or: npm run build && npm start
```

> The backend has heavy native dependencies (`opencv-python`, `mediapipe`,
> `faster-whisper`). For a light API-only dev environment you can install just
> `fastapi uvicorn python-multipart` — those heavy imports are lazy and only run
> when a job uses them.

## Configuration

Frontend (`frontend/.env.local`, see `.env.example`):

| Variable | Default | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend base URL. Inlined at build time; rebuild after changing. |

Backend (environment variables):

| Variable | Default | Purpose |
| --- | --- | --- |
| `CLIPPER_DATA_DIR` | `backend/data` | Where projects, clips, exports, models, music and fonts live |
| `WHISPER_MODEL` | `small` | faster-whisper model (`base` is faster, `small` better) |
| `OLLAMA_MODEL` | `llama3.2:3b` | Ollama model used to find clips |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama API URL |
| `FFMPEG` / `FFPROBE` | `ffmpeg` / `ffprobe` | Paths to the ffmpeg binaries |
| `CLIPPER_CORS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated allowed origins |

Runtime data is stored in `backend/data/` and is git-ignored except for the
empty folder `.gitkeep` files. Add background music (`.mp3`) to `data/music/`
and Urdu/Hindi fonts (`.ttf`) to `data/fonts/`.

## Architecture

```
frontend/                       # UI only, never processes video/AI in the browser
├── app/
│   ├── page.tsx                # Home: new project + project cards
│   └── project/[id]/page.tsx   # 5 steps: Input → Transcribe → Find Clips → Edit → Export
├── components/                 # Stepper, ProjectCard, ClipCard, VideoPlayer,
│                               # TimeRangeSlider, CaptionStylePicker, JobProgress
└── lib/
    ├── api.ts                  # All backend calls + shared TS types
    └── ui.ts                   # Shared Tailwind classes + fmtTime

backend/
├── main.py                     # FastAPI app and all /api routes
├── config.py                   # Paths and environment settings
├── store.py                    # project.json / clips.json / meta.json helpers
├── jobs.py                     # Single-worker background job queue
├── process.py                  # Full clip chain (cut → clean → format → captions → extras)
├── llm.py                      # Ollama JSON generation
├── utils.py                    # ffmpeg/ffprobe helpers, AppError, JSON IO
├── caption_styles.json         # Caption style definitions served by /api/styles
├── blocks/
│   ├── block01_input.py        # Download/upload video, probe, thumbnail
│   ├── block02_transcribe.py   # faster-whisper transcript + cache
│   ├── block03_analyse.py      # Chunk transcript for the LLM
│   ├── block04_05_find.py      # Auto/Custom clip finding
│   ├── block06_select.py       # Clip selection/time updates + invalidation
│   ├── block07_preview.py      # Low-quality preview
│   ├── block08_cut.py          # Cut raw clip
│   ├── block09_clean.py        # Silence/filler removal, loudness
│   ├── block10_format.py       # Crop/blur to aspect ratio
│   ├── block11_speaker.py      # Face-tracking crop (mediapipe/opencv)
│   ├── block12_captions.py     # Word captions and styles
│   ├── block13_extras.py       # Hook, progress bar, music
│   ├── block14_meta.py         # Title + hashtags
│   └── block15_export.py       # Copy final clips to data/exports
├── tests/
│   └── test_smoke.py           # Light API smoke tests (no heavy deps)
└── data/                       # Runtime data (git-ignored)
```

## API

Long-running actions return `{ job_id }`; poll `GET /api/jobs/{id}` for
progress. Failures return HTTP 400/404 with `{ detail }` in Roman Urdu.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | `{ status, data_dir }` |
| GET/POST | `/api/projects` | List projects / create (multipart `link`, `name`, `file`) |
| GET/DELETE | `/api/projects/{id}` | Project detail / delete |
| POST | `/api/projects/{id}/transcribe` | Start transcription (`language`, `force`) |
| POST | `/api/projects/{id}/find-clips` | Find clips (`mode`, `instruction`, `length`) |
| PATCH | `/api/projects/{id}/clips/{n}` | Update `start`, `end`, `selected`, `title` |
| POST | `/api/projects/{id}/clips/{n}/preview` | Low-quality preview job |
| POST | `/api/projects/{id}/clips/{n}/process` | Full clip pipeline job |
| GET/PUT | `/api/projects/{id}/clips/{n}/captions` | Read/save caption words |
| POST | `/api/projects/{id}/export` | Export processed clips |
| GET | `/api/jobs/{id}` | Job status/progress/result |
| GET | `/api/styles` | Caption styles |
| GET | `/api/music` | Available music files |

Static files are served from `backend/data` under `/files`.

## Tests and checks

```bash
npm test           # backend smoke tests (pytest)
npm run lint       # frontend lint + backend compile check
npm run build      # production build of the frontend
```

The backend smoke tests avoid the heavy pipeline dependencies so they run on
any machine with `fastapi`, `uvicorn` and `httpx` installed.