import json
import os
import subprocess
import tempfile
from pathlib import Path

import config


class AppError(Exception):
    """Saaf, user ko dikhane wala error."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def read_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path, data) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def ff_esc(path) -> str:
    """ffmpeg filter ke andar path ke liye (Windows safe)."""
    return str(path).replace("\\", "/").replace(":", "\\:")


def run_ffmpeg(args, duration=None, progress=None, lo=0.0, hi=100.0):
    cmd = [config.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-nostats",
           "-progress", "pipe:1"] + [str(a) for a in args]
    errf = tempfile.TemporaryFile()
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errf, text=True)
    except FileNotFoundError:
        raise AppError("ffmpeg nahi mila. ffmpeg install karein aur PATH mein add karein.")
    for line in p.stdout:
        if progress and duration and line.startswith("out_time_ms="):
            try:
                sec = int(line.split("=")[1]) / 1_000_000
                progress(lo + (hi - lo) * min(1.0, sec / duration))
            except ValueError:
                pass
    p.wait()
    if p.returncode != 0:
        errf.seek(0)
        msg = errf.read().decode("utf-8", "ignore")[-1200:]
        raise AppError(f"ffmpeg fail hua: {msg}")
    errf.close()


def probe(path) -> dict:
    cmd = [config.FFPROBE, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    except FileNotFoundError:
        raise AppError("ffprobe nahi mila. ffmpeg install karein.")
    except subprocess.CalledProcessError as e:
        raise AppError(f"Video file parh nahi sakay: {e.stderr[-300:]}")
    data = json.loads(out)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not v:
        raise AppError("Is file mein video stream nahi hai.")
    num, _, den = (v.get("r_frame_rate") or "30/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    dur = float(data.get("format", {}).get("duration") or v.get("duration") or 0)
    return {"duration": dur, "width": int(v["width"]), "height": int(v["height"]),
            "fps": fps or 30.0, "has_audio": a is not None}
