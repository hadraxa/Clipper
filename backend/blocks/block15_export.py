"""Block 15: final.mp4 -> data/exports/<title>.mp4 (single ya batch)"""
import re
import shutil

import config
import store
from utils import AppError


def safe_name(title: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", title).strip(" .")
    return (name or "clip")[:80]


def run(pid: str, clip_ids: list, progress=lambda p, m=None: None):
    if not clip_ids:
        raise AppError("Export ke liye kam az kam ek clip chunein.")
    config.EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    done = []
    for i, n in enumerate(clip_ids):
        progress(100 * i / len(clip_ids), f"Export: clip {i + 1}/{len(clip_ids)}")
        src = config.clip_dir(pid, n) / "final.mp4"
        if not src.exists():
            raise AppError(f"Clip {n} abhi tayyar nahi (final.mp4 nahi hai). Pehle 'Clip banao' chalayein.")
        m = store.load_meta(pid, n)
        base = safe_name(m["title"] or store.get_clip(pid, n)["title"])
        dest, k = config.EXPORTS_DIR / f"{base}.mp4", 2
        while dest.exists():
            dest = config.EXPORTS_DIR / f"{base}_{k}.mp4"
            k += 1
        shutil.copy(src, dest)
        if m["hashtags"]:
            dest.with_suffix(".txt").write_text(m["title"] + "\n\n" + " ".join(m["hashtags"]), encoding="utf-8")
        done.append({"clip": n, "file": dest.name, "url": f"/files/exports/{dest.name}"})
    store.set_block(pid, "block15", "done")
    progress(100, "Export mukammal")
    return {"exported": done}
