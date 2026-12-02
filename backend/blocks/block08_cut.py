"""Block 8: ffmpeg se accurate cut (re-encode). Output: clips/<project>/clip_XX/raw.mp4"""
import config
import store
from utils import run_ffmpeg


def run(pid: str, n: int, progress=lambda p, m=None: None):
    store.need(pid, "block05", "Pehle clips dhoondein (Block 4-5).")
    clip = store.get_clip(pid, n)
    cdir = config.clip_dir(pid, n)
    cdir.mkdir(parents=True, exist_ok=True)
    dur = clip["end"] - clip["start"]
    for stale in ("cleaned.mp4", "formatted.mp4", "final.mp4", "final_base.mp4", "cleanmap.json", "captions.ass", "extras.ass"):
        (cdir / stale).unlink(missing_ok=True)
    run_ffmpeg(["-ss", clip["start"], "-i", config.project_dir(pid) / "video.mp4", "-t", dur,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", cdir / "raw.mp4"],
               duration=dur, progress=progress)
    m = store.load_meta(pid, n)
    if not m["title"]:
        m["title"] = clip["title"]
    m["steps"] = {"cut": True}
    store.save_meta(pid, n, m)
    store.set_block(pid, "block08", "done")
    return {"raw": f"/files/clips/{pid}/clip_{int(n):02d}/raw.mp4"}
