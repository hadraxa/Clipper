"""Block 1: link se download (yt-dlp) ya upload. Output: video.mp4, info.json"""
import shutil
import time
import uuid
from pathlib import Path

import config
import store
from utils import AppError, probe, run_ffmpeg, write_json


def new_project_id() -> str:
    return f"p_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}"


def _download(url: str, pdir: Path, progress):
    try:
        import yt_dlp
    except ImportError:
        raise AppError("yt-dlp install nahi hai: pip install yt-dlp")

    def hook(d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            if total:
                progress(d["downloaded_bytes"] / total * 85, "Video download ho rahi hai")
        elif d.get("status") == "finished":
            progress(88, "Download khatam, process ho raha hai")

    opts = {
        "format": "bv*[height<=1080]+ba/b[height<=1080]/b",
        "merge_output_format": "mp4",
        "outtmpl": str(pdir / "video.%(ext)s"),
        "progress_hooks": [hook], "noplaylist": True, "quiet": True, "no_warnings": True,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as e:
        raise AppError(f"Link se video download nahi hui. Link check karein. ({str(e)[:200]})")
    return {"title": info.get("title") or "Video", "source": url, "uploader": info.get("uploader")}


def _ensure_mp4(pdir: Path):
    target = pdir / "video.mp4"
    if target.exists():
        return
    others = [p for p in pdir.glob("video.*") if p.suffix != ".mp4"]
    if not others:
        raise AppError("Download ke baad video file nahi mili.")
    run_ffmpeg(["-i", others[0], "-c", "copy", target])
    others[0].unlink(missing_ok=True)


def run(pid: str, url: str | None = None, upload_path: str | None = None,
        name: str | None = None, progress=lambda p, m=None: None):
    pdir = config.project_dir(pid)
    store.get_project(pid)
    if url:
        extra = _download(url, pdir, progress)
        _ensure_mp4(pdir)
    elif upload_path:
        src = Path(upload_path)
        progress(10, "File save ho rahi hai")
        if src.suffix.lower() == ".mp4":
            shutil.move(str(src), pdir / "video.mp4")
        else:
            dur = probe(src)["duration"]
            run_ffmpeg(["-i", src, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                        "-c:a", "aac", pdir / "video.mp4"], duration=dur, progress=progress, lo=10, hi=85)
            src.unlink(missing_ok=True)
        extra = {"title": name or src.stem, "source": "upload"}
    else:
        raise AppError("Link ya file do.")

    pr = probe(pdir / "video.mp4")
    info = {**extra, "duration": round(pr["duration"], 2), "width": pr["width"], "height": pr["height"]}
    if name:
        info["title"] = name
    write_json(pdir / "info.json", info)
    try:
        run_ffmpeg(["-ss", min(1.0, pr["duration"] / 2), "-i", pdir / "video.mp4", "-frames:v", "1",
                    "-vf", "scale=480:-2", pdir / "thumb.jpg"])
    except AppError:
        pass
    store.update_project(pid, name=info["title"])
    store.set_block(pid, "block01", "done")
    progress(100, "Video tayyar")
    return {"project_id": pid, "title": info["title"]}
