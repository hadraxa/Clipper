"""Project.json, clips.json, clip meta.json ka kaam. Sab JSON files."""
import shutil
import time

import config
from utils import AppError, read_json, write_json

BLOCKS = [f"block{i:02d}" for i in range(1, 16)]
DEFAULT_OPTIONS = {
    "aspect": "9:16",
    "fit": "crop",                 # crop | blur
    "speaker_tracking": False,
    "clean": {"silence": True, "filler": True, "loudnorm": True},
    "captions": True,
    "caption_style": "classic",
    "extras": {"hook": False, "hook_text": "", "progress_bar": False, "music": ""},
}


def new_project(pid: str, name: str) -> dict:
    data = {"id": pid, "name": name, "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "blocks": {b: "pending" for b in BLOCKS}}
    config.project_dir(pid).mkdir(parents=True, exist_ok=True)
    write_json(config.project_dir(pid) / "project.json", data)
    return data


def get_project(pid: str) -> dict:
    data = read_json(config.project_dir(pid) / "project.json")
    if data is None:
        raise AppError("Project nahi mila.", 404)
    return data


def update_project(pid: str, **fields) -> None:
    data = get_project(pid)
    data.update(fields)
    write_json(config.project_dir(pid) / "project.json", data)


def set_block(pid: str, block: str, status: str = "done") -> None:
    data = get_project(pid)
    data["blocks"][block] = status
    write_json(config.project_dir(pid) / "project.json", data)


def need(pid: str, block: str, hint: str = "") -> None:
    data = get_project(pid)
    if data["blocks"].get(block) != "done":
        raise AppError(hint or f"Pehle {block} mukammal karein.")


def delete_project(pid: str) -> None:
    get_project(pid)
    shutil.rmtree(config.project_dir(pid), ignore_errors=True)
    shutil.rmtree(config.CLIPS_DIR / pid, ignore_errors=True)


# ---- clips.json ----
def load_clips(pid: str) -> dict:
    return read_json(config.project_dir(pid) / "clips.json", {"status": "none", "clips": []})


def save_clips(pid: str, data: dict) -> None:
    write_json(config.project_dir(pid) / "clips.json", data)


def get_clip(pid: str, n: int) -> dict:
    for c in load_clips(pid)["clips"]:
        if int(c["id"]) == int(n):
            return c
    raise AppError(f"Clip {n} nahi mili.", 404)


# ---- clip meta.json ----
def meta_path(pid: str, n: int):
    return config.clip_dir(pid, n) / "meta.json"


def load_meta(pid: str, n: int) -> dict:
    m = read_json(meta_path(pid, n), {})
    m.setdefault("title", "")
    m.setdefault("hashtags", [])
    m.setdefault("steps", {})
    opts = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULT_OPTIONS.items()}
    saved = m.get("options", {})
    for k, v in saved.items():
        if isinstance(v, dict) and isinstance(opts.get(k), dict):
            opts[k].update(v)
        else:
            opts[k] = v
    m["options"] = opts
    return m


def save_meta(pid: str, n: int, meta: dict) -> None:
    write_json(meta_path(pid, n), meta)


def mark_step(pid: str, n: int, step: str, done: bool = True) -> None:
    m = load_meta(pid, n)
    m["steps"][step] = done
    save_meta(pid, n, m)


def merge_options(pid: str, n: int, patch: dict | None) -> dict:
    m = load_meta(pid, n)
    for k, v in (patch or {}).items():
        if isinstance(v, dict) and isinstance(m["options"].get(k), dict):
            m["options"][k].update(v)
        elif k in m["options"]:
            m["options"][k] = v
    save_meta(pid, n, m)
    return m["options"]


# ---- transcript helpers ----
def clip_words(pid: str, n: int) -> list[dict]:
    """Clip ke andar ke words, clip start se relative time mein."""
    tr = read_json(config.project_dir(pid) / "transcript.json")
    if not tr:
        return []
    clip = get_clip(pid, n)
    s, e = float(clip["start"]), float(clip["end"])
    out = []
    for seg in tr["segments"]:
        if seg["end"] < s or seg["start"] > e:
            continue
        for w in seg.get("words", []):
            mid = (w["start"] + w["end"]) / 2
            if s <= mid <= e and w["word"]:
                out.append({"w": w["word"], "s": round(w["start"] - s, 2), "e": round(w["end"] - s, 2)})
    return out
