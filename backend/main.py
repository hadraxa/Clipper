import os
import shutil
import uuid
from pathlib import Path

from fastapi import Body, FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import config
import jobs
import process
import store
from blocks import (block01_input, block02_transcribe, block03_analyse, block04_05_find, block06_select,
                    block07_preview, block08_cut, block09_clean, block10_format, block11_speaker,
                    block12_captions, block13_extras, block14_meta, block15_export)
from utils import AppError, read_json

config.ensure_dirs()
app = FastAPI(title="Clipper")
app.add_middleware(CORSMiddleware,
                   allow_origins=os.environ.get("CLIPPER_CORS", "http://localhost:3000,http://127.0.0.1:3000").split(","),
                   allow_methods=["*"], allow_headers=["*"])
app.mount("/files", StaticFiles(directory=config.DATA_DIR), name="files")


@app.exception_handler(AppError)
async def app_error_handler(_, exc: AppError):
    return JSONResponse(status_code=exc.status, content={"detail": str(exc)})


@app.get("/api/health")
def health():
    return {"status": "ok", "data_dir": str(config.DATA_DIR)}


# ---------------- projects ----------------
def _project_summary(pid: str) -> dict:
    p = store.get_project(pid)
    pdir = config.project_dir(pid)
    info = read_json(pdir / "info.json", {})
    clips = store.load_clips(pid)
    return {**p, "info": info, "clip_count": len(clips["clips"]),
            "thumb": f"/files/projects/{pid}/thumb.jpg" if (pdir / "thumb.jpg").exists() else None}


@app.post("/api/projects")
async def create_project(link: str = Form(""), name: str = Form(""), file: UploadFile | None = File(None)):
    link = link.strip()
    if not link and not file:
        raise AppError("Video ka link paste karein ya file chunein.")
    if link and not link.lower().startswith(("http://", "https://")):
        raise AppError("Link http:// ya https:// se shuru hona chahiye.")
    pid = block01_input.new_project_id()
    store.new_project(pid, name.strip() or "Naya project")
    if file:
        ext = Path(file.filename or "video.mp4").suffix or ".mp4"
        tmp = config.TEMP_DIR / f"upload_{uuid.uuid4().hex[:8]}{ext}"
        with open(tmp, "wb") as f:
            shutil.copyfileobj(file.file, f, 1024 * 1024)
        job = jobs.submit(block01_input.run, pid=pid, upload_path=str(tmp),
                          name=name.strip() or Path(file.filename or "video").stem)
    else:
        job = jobs.submit(block01_input.run, pid=pid, url=link, name=name.strip() or None)
    return {"project_id": pid, "job_id": job}


@app.get("/api/projects")
def list_projects():
    out = []
    for d in config.PROJECTS_DIR.iterdir():
        if (d / "project.json").exists():
            out.append(_project_summary(d.name))
    return sorted(out, key=lambda p: p["created"], reverse=True)


@app.get("/api/projects/{pid}")
def get_project(pid: str):
    s = _project_summary(pid)
    pdir = config.project_dir(pid)
    clips_data = store.load_clips(pid)
    clips = []
    for c in clips_data["clips"]:
        m = store.load_meta(pid, c["id"])
        final = config.clip_dir(pid, c["id"]) / "final.mp4"
        clips.append({**c, "meta": {"title": m["title"], "hashtags": m["hashtags"], "options": m["options"]},
                      "processed": final.exists(),
                      "final_url": f"/files/clips/{pid}/clip_{int(c['id']):02d}/final.mp4" if final.exists() else None})
    s.update({"has_video": (pdir / "video.mp4").exists(),
              "video_url": f"/files/projects/{pid}/video.mp4",
              "has_transcript": (pdir / "transcript.json").exists(),
              "language": (read_json(pdir / "transcript.json", {}) or {}).get("language"),
              "clips_status": clips_data["status"], "clips_mode": clips_data.get("mode"),
              "clips": clips})
    return s


@app.delete("/api/projects/{pid}")
def delete_project(pid: str):
    store.delete_project(pid)
    return {"ok": True}


# ---------------- long jobs ----------------
@app.post("/api/projects/{pid}/transcribe")
def transcribe(pid: str, body: dict = Body(default={})):
    store.need(pid, "block01", "Pehle video add karein.")
    return {"job_id": jobs.submit(block02_transcribe.run, pid=pid, language=body.get("language", "auto"),
                                  force=bool(body.get("force", False)))}


@app.post("/api/projects/{pid}/analyse")
def analyse(pid: str):
    store.need(pid, "block02", "Pehle Transcribe karein.")
    return {"job_id": jobs.submit(block03_analyse.run, pid=pid)}


@app.post("/api/projects/{pid}/find-clips")
def find_clips(pid: str, body: dict = Body(default={})):
    store.need(pid, "block02", "Pehle Transcribe karein.")
    mode = body.get("mode", "auto")
    if mode not in ("auto", "custom"):
        raise AppError("Mode auto ya custom hona chahiye.")
    if mode == "custom" and not str(body.get("instruction", "")).strip():
        raise AppError("Custom mode mein instruction likhna zaroori hai.")
    length = int(body.get("length", 30))
    if length not in (15, 30, 60):
        raise AppError("Clip length 15, 30 ya 60 second ho sakti hai.")
    return {"job_id": jobs.submit(block04_05_find.run, pid=pid, mode=mode,
                                  instruction=str(body.get("instruction", "")), length=length)}


@app.patch("/api/projects/{pid}/clips/{n}")
def patch_clip(pid: str, n: int, body: dict = Body(...)):
    return block06_select.update(pid, n, body)


@app.post("/api/projects/{pid}/clips/{n}/preview")
def preview(pid: str, n: int):
    store.get_clip(pid, n)
    return {"job_id": jobs.submit(block07_preview.run, pid=pid, n=n)}


@app.post("/api/projects/{pid}/clips/{n}/cut")
def cut(pid: str, n: int):
    store.get_clip(pid, n)
    return {"job_id": jobs.submit(block08_cut.run, pid=pid, n=n)}


@app.post("/api/projects/{pid}/clips/{n}/clean")
def clean(pid: str, n: int, body: dict = Body(default={})):
    c = store.merge_options(pid, n, {"clean": body} if body else None)["clean"]
    return {"job_id": jobs.submit(block09_clean.run, pid=pid, n=n, silence=c["silence"],
                                  filler=c["filler"], loudnorm=c["loudnorm"])}


@app.post("/api/projects/{pid}/clips/{n}/format")
def format_clip(pid: str, n: int, body: dict = Body(default={})):
    o = store.merge_options(pid, n, {k: v for k, v in body.items() if k in ("aspect", "fit", "speaker_tracking")})
    if o["speaker_tracking"]:
        job = jobs.submit(block11_speaker.run, pid=pid, n=n, aspect=o["aspect"])
    else:
        job = jobs.submit(block10_format.run, pid=pid, n=n, aspect=o["aspect"], fit=o["fit"])
    return {"job_id": job}


@app.get("/api/projects/{pid}/clips/{n}/captions")
def get_captions(pid: str, n: int):
    store.need(pid, "block02", "Pehle Transcribe karein.")
    return {"words": block12_captions.get_caption_words(pid, n)}


@app.put("/api/projects/{pid}/clips/{n}/captions")
def put_captions(pid: str, n: int, body: dict = Body(...)):
    block12_captions.save_caption_words(pid, n, body.get("words", []))
    return {"ok": True}


@app.post("/api/projects/{pid}/clips/{n}/captions")
def captions(pid: str, n: int, body: dict = Body(default={})):
    o = store.merge_options(pid, n, {k: v for k, v in body.items() if k in ("caption_style", "captions")})
    return {"job_id": jobs.submit(block12_captions.run, pid=pid, n=n, style=o["caption_style"], enabled=o["captions"])}


@app.post("/api/projects/{pid}/clips/{n}/extras")
def extras(pid: str, n: int, body: dict = Body(default={})):
    e = store.merge_options(pid, n, {"extras": body} if body else None)["extras"]
    return {"job_id": jobs.submit(block13_extras.run, pid=pid, n=n, hook=e["hook"], hook_text=e["hook_text"],
                                  progress_bar=e["progress_bar"], music=e["music"])}


@app.post("/api/projects/{pid}/clips/{n}/meta")
def meta(pid: str, n: int):
    return {"job_id": jobs.submit(block14_meta.run, pid=pid, n=n)}


@app.post("/api/projects/{pid}/clips/{n}/process")
def process_one(pid: str, n: int, body: dict = Body(default={})):
    store.need(pid, "block05", "Pehle clips dhoondein.")
    store.get_clip(pid, n)
    return {"job_id": jobs.submit(process.process_clip, pid=pid, n=n, options=body)}


@app.post("/api/projects/{pid}/export")
def export(pid: str, body: dict = Body(default={})):
    ids = body.get("clip_ids")
    if ids is None:
        ids = [c["id"] for c in store.load_clips(pid)["clips"] if c.get("selected")]
    return {"job_id": jobs.submit(block15_export.run, pid=pid, clip_ids=ids)}


# ---------------- misc ----------------
@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    return jobs.get(job_id)


@app.get("/api/styles")
def styles():
    cfg = read_json(config.CAPTION_STYLES_FILE)
    return {k: {"label": v["label"], "primary": v["primary"], "highlight": v["highlight"],
                "uppercase": v["uppercase"], "box": v["box"]} for k, v in cfg["styles"].items()}


@app.get("/api/music")
def music():
    return [p.name for p in sorted(config.MUSIC_DIR.glob("*")) if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")]
