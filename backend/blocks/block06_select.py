"""Block 6: clip chunein aur start/end aage peeche karein. clips.json update."""
import shutil

import config
import store
from utils import AppError, read_json


def update(pid: str, n: int, patch: dict) -> dict:
    store.need(pid, "block05", "Pehle clips dhoondein (Block 4-5).")
    data = store.load_clips(pid)
    dur = read_json(config.project_dir(pid) / "info.json", {}).get("duration", 0)
    for c in data["clips"]:
        if int(c["id"]) != int(n):
            continue
        times_changed = False
        if "start" in patch or "end" in patch:
            s = float(patch.get("start", c["start"]))
            e = float(patch.get("end", c["end"]))
            if dur:
                s, e = max(0.0, s), min(float(dur), e)
            if e - s < 1.0:
                raise AppError("Clip kam az kam 1 second ka hona chahiye.")
            times_changed = (round(s, 2), round(e, 2)) != (c["start"], c["end"])
            c["start"], c["end"] = round(s, 2), round(e, 2)
        if "selected" in patch:
            c["selected"] = bool(patch["selected"])
        if "title" in patch:
            c["title"] = str(patch["title"])[:100]
        store.save_clips(pid, data)
        if times_changed:
            _invalidate(pid, n)
        store.set_block(pid, "block06", "done")
        return c
    raise AppError(f"Clip {n} nahi mili.", 404)


def _invalidate(pid: str, n: int) -> None:
    """Time badla to purani bani files ghalat hain."""
    d = config.clip_dir(pid, n)
    if d.exists():
        for f in d.iterdir():
            if f.name != "meta.json":
                if f.is_dir():
                    shutil.rmtree(f, ignore_errors=True)
                else:
                    f.unlink(missing_ok=True)
        m = store.load_meta(pid, n)
        m["steps"] = {}
        store.save_meta(pid, n, m)
