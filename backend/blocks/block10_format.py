"""Block 10: 9:16 / 1:1 / 16:9, center crop ya blur background. cleaned.mp4 -> formatted.mp4"""
import config
import store
from utils import AppError, probe, run_ffmpeg


def run(pid: str, n: int, aspect: str = "9:16", fit: str = "crop", progress=lambda p, m=None: None):
    if aspect not in config.ASPECTS:
        raise AppError("Aspect sirf 9:16, 1:1 ya 16:9 ho sakta hai.")
    cdir = config.clip_dir(pid, n)
    src = cdir / "cleaned.mp4"
    if not src.exists():
        raise AppError("Pehle Clean (Block 9) chalayein.")
    W, H = config.ASPECTS[aspect]
    dur = probe(src)["duration"]
    out = cdir / "formatted.mp4"
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "copy"]
    if fit == "blur":
        fc = (f"[0:v]split[a][b];"
              f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"scale=iw/6:ih/6,boxblur=4:2,scale={W}:{H}[bg];"
              f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v]")
        args = ["-i", src, "-filter_complex", fc, "-map", "[v]", "-map", "0:a?"] + enc + [out]
    else:
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
        args = ["-i", src, "-vf", vf] + enc + [out]
    run_ffmpeg(args, duration=dur, progress=progress)
    for stale in ("final.mp4", "final_base.mp4"):
        (cdir / stale).unlink(missing_ok=True)
    store.mark_step(pid, n, "format")
    store.set_block(pid, "block10", "done")
    return {"aspect": aspect, "fit": fit}
