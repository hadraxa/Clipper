"""Block 9: lambi khamoshi (>0.7s) aur fillers hatao + loudnorm. raw.mp4 -> cleaned.mp4
Original raw.mp4 nahi bigarti. Time-map cleanmap.json mein save hota hai (captions ke liye)."""
import shutil

import config
import store
from utils import AppError, probe, run_ffmpeg, write_json

FILLERS = {"um", "umm", "uh", "uhh", "hmm", "hmmm", "mm", "mmm", "erm", "er", "ah", "aa", "aaa", "aah",
           "ummm", "uhm", "huh", "आ", "अं", "हम्म", "ام", "امم", "آ", "آں"}


def _is_filler(word: str) -> bool:
    return word.strip(" .,!?؟،।…-").lower() in FILLERS


def compute_keep(words, dur, silence=True, filler=True, gap=0.7, pad=0.15):
    """Wo hisse jo rakhne hain: [(a, b), ...] (clip-relative seconds)."""
    ivs, brk = [], False
    for w in words:
        if filler and _is_filler(w["w"]):
            brk = True
            continue
        if ivs and not brk and (not silence or w["s"] - ivs[-1][1] <= gap):
            ivs[-1][1] = w["e"]
        else:
            ivs.append([w["s"], w["e"]])
        brk = False
    if not ivs:
        return None
    padded = [[max(0.0, a - pad), min(dur, b + pad)] for a, b in ivs]
    merged = [padded[0]]
    for a, b in padded[1:]:
        if a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    # shuru aur aakhir ki chhoti khamoshi bhi na kaato jab kuch na ho
    merged = [(round(a, 3), round(b, 3)) for a, b in merged if b - a >= 0.2]
    return merged or None


def run(pid: str, n: int, silence: bool = True, filler: bool = True, loudnorm: bool = True,
        progress=lambda p, m=None: None):
    cdir = config.clip_dir(pid, n)
    raw = cdir / "raw.mp4"
    if not raw.exists():
        raise AppError("Pehle clip Cut karein (Block 8).")
    out = cdir / "cleaned.mp4"
    pr = probe(raw)
    dur = pr["duration"]
    words = store.clip_words(pid, n)
    keep = compute_keep(words, dur, silence, filler) if (silence or filler) and words else None
    if keep and len(keep) == 1 and keep[0][0] <= 0.05 and keep[0][1] >= dur - 0.05:
        keep = None
    (cdir / "cleanmap.json").unlink(missing_ok=True)
    loud = "loudnorm=I=-16:TP=-1.5:LRA=11"
    if keep:
        out_t, segs = 0.0, []
        for a, b in keep:
            segs.append({"a": a, "b": b, "out": round(out_t, 3)})
            out_t += b - a
        write_json(cdir / "cleanmap.json", {"segments": segs})
        parts = []
        for i, s in enumerate(segs):
            parts.append(f"[0:v]trim=start={s['a']}:end={s['b']},setpts=PTS-STARTPTS[v{i}];")
            parts.append(f"[0:a]atrim=start={s['a']}:end={s['b']},asetpts=PTS-STARTPTS[a{i}];")
        parts.append("".join(f"[v{i}][a{i}]" for i in range(len(segs))) +
                     f"concat=n={len(segs)}:v=1:a=1[v][a0];")
        parts.append(f"[a0]{loud}[a]" if loudnorm else "[a0]anull[a]")
        run_ffmpeg(["-i", raw, "-filter_complex", "".join(parts), "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", out], duration=out_t, progress=progress)
    elif loudnorm and pr["has_audio"]:
        run_ffmpeg(["-i", raw, "-af", loud, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", out],
                   duration=dur, progress=progress)
    else:
        shutil.copy(raw, out)
        progress(100)
    for stale in ("formatted.mp4", "final.mp4", "final_base.mp4"):
        (cdir / stale).unlink(missing_ok=True)
    store.mark_step(pid, n, "clean")
    store.set_block(pid, "block09", "done")
    return {"kept_segments": len(keep) if keep else 1}
