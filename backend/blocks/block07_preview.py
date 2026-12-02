"""Block 7: chhota low-quality preview. Output: data/temp/preview_<project>_<n>.mp4"""
import config
import store
from utils import run_ffmpeg


def run(pid: str, n: int, progress=lambda p, m=None: None):
    clip = store.get_clip(pid, n)
    out = config.TEMP_DIR / f"preview_{pid}_{int(n)}.mp4"
    dur = clip["end"] - clip["start"]
    run_ffmpeg(["-ss", clip["start"], "-i", config.project_dir(pid) / "video.mp4", "-t", dur,
                "-vf", "scale=-2:360", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "32",
                "-c:a", "aac", "-b:a", "64k", out], duration=dur, progress=progress)
    store.set_block(pid, "block07", "done")
    return {"url": f"/files/temp/{out.name}"}
