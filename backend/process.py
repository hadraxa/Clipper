"""Ek clip ki poori chain: Cut -> Clean -> Format/Speaker -> Captions -> Title -> Extras."""
import shutil

import config
import store
from blocks import (block08_cut, block09_clean, block10_format, block11_speaker, block12_captions,
                    block13_extras, block14_meta)


def _sub(progress, lo, hi):
    return lambda p, m=None: progress(lo + (hi - lo) * p / 100, m)


def process_clip(pid: str, n: int, options: dict | None = None, progress=lambda p, m=None: None):
    opts = store.merge_options(pid, n, options)
    cdir = config.clip_dir(pid, n)
    progress(1, "Clip kat raha hai")
    block08_cut.run(pid, n, progress=_sub(progress, 1, 15))
    c = opts["clean"]
    if c["silence"] or c["filler"] or c["loudnorm"]:
        progress(15, "Safai (khamoshi/filler/awaz)")
        block09_clean.run(pid, n, c["silence"], c["filler"], c["loudnorm"], progress=_sub(progress, 15, 35))
    else:
        shutil.copy(cdir / "raw.mp4", cdir / "cleaned.mp4")
        (cdir / "cleanmap.json").unlink(missing_ok=True)
    progress(35, "Format")
    if opts["speaker_tracking"]:
        block11_speaker.run(pid, n, opts["aspect"], progress=_sub(progress, 35, 70))
    else:
        block10_format.run(pid, n, opts["aspect"], opts["fit"], progress=_sub(progress, 35, 70))
    progress(70, "Captions")
    block12_captions.run(pid, n, opts["caption_style"], opts["captions"], progress=_sub(progress, 70, 85))
    m = store.load_meta(pid, n)
    ex = opts["extras"]
    if not m["hashtags"] or ex["hook"]:
        progress(85, "Title aur hashtags")
        try:
            if not m["hashtags"]:
                block14_meta.run(pid, n)
        except Exception as e:       # AI band ho to bhi clip ban jaye
            progress(88, f"Title AI se nahi bana ({str(e)[:60]}), purana title rakha")
    if ex["hook"] or ex["progress_bar"] or ex["music"]:
        progress(90, "Extras")
        block13_extras.run(pid, n, ex["hook"], ex["hook_text"], ex["progress_bar"], ex["music"],
                           progress=_sub(progress, 90, 100))
    store.mark_step(pid, n, "final")
    progress(100, "Clip tayyar")
    return {"final": f"/files/clips/{pid}/clip_{int(n):02d}/final.mp4"}
