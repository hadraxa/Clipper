"""Block 4+5: Auto / Custom mode se clips dhoondna. Output: clips.json
Start/end sentence (segment) boundary par snap hote hain."""
import config
import llm
import store
from blocks import block03_analyse as b3
from utils import read_json


def snap(start, end, segs, target):
    """Start/end ko sentence boundary par lao, length target ke qareeb rakho."""
    if not segs:
        return start, end
    starts = [s["start"] for s in segs]
    ends = [s["end"] for s in segs]
    si = min(range(len(segs)), key=lambda i: abs(starts[i] - start))
    ei = min(range(len(segs)), key=lambda i: abs(ends[i] - end))
    ei = max(ei, si)
    # bohat chhota ho to aage barhao
    while ei + 1 < len(segs) and ends[ei] - starts[si] < target * 0.7:
        ei += 1
    # bohat lamba ho to peeche karo (kam az kam ek segment)
    while ei > si and ends[ei] - starts[si] > target * 1.4:
        ei -= 1
    return starts[si], ends[ei]


def _overlap(a, b):
    inter = max(0.0, min(a["end"], b["end"]) - max(a["start"], b["start"]))
    return inter / max(1e-6, min(a["end"] - a["start"], b["end"] - b["start"]))


def build_prompt(text, mode, instruction, length):
    lang = "Write title and reason in the same language as the transcript."
    schema = ('Reply ONLY with JSON: {"clips":[{"start":<seconds>,"end":<seconds>,"title":"short title",'
              '"reason":"why","score":<1-10>}]}')
    rng = f"Each clip should be about {length} seconds long (between {int(length * 0.6)} and {int(length * 1.4)}). "
    ts = "start and end must be timestamps taken from the transcript (the numbers in square brackets). "
    if mode == "custom":
        return (f"You find parts of a video transcript. Find ONLY the part where the speaker talks about: "
                f'"{instruction}". {rng}{ts}If this topic is NOT discussed in the text, reply {{"clips": []}}. '
                f"At most 2 clips. {lang} {schema}\n\nTRANSCRIPT:\n{text}")
    return (f"You are a viral short-video editor. Find up to 3 of the most interesting, emotional, funny or "
            f"surprising moments in this transcript. {rng}{ts}Score viral potential from 1 to 10. "
            f"{lang} {schema}\n\nTRANSCRIPT:\n{text}")


def run(pid: str, mode: str = "auto", instruction: str = "", length: int = 30,
        progress=lambda p, m=None: None):
    store.need(pid, "block02", "Pehle Transcribe karein (Block 2).")
    pdir = config.project_dir(pid)
    if mode == "custom" and not instruction.strip():
        from utils import AppError
        raise AppError("Custom mode mein instruction likhna zaroori hai.")
    length = int(length)
    if not (pdir / "analysis.json").exists():
        b3.run(pid, progress=lambda p, m=None: progress(p * 0.4, m))
    base = 40
    tr = read_json(pdir / "transcript.json")
    chunks = b3.make_chunks(tr["segments"])
    found = []
    for i, segs in enumerate(chunks):
        progress(base + (100 - base) * i / max(1, len(chunks)), f"Clips dhoondh raha hoon: {i + 1}/{len(chunks)}")
        data = llm.generate_json(build_prompt(b3.chunk_text(segs), mode, instruction, length))
        lo, hi = segs[0]["start"], segs[-1]["end"]
        for c in data.get("clips", []) or []:
            try:
                s, e = float(c["start"]), float(c["end"])
            except (KeyError, TypeError, ValueError):
                continue
            if e <= s or s < lo - 5 or e > hi + 5:
                continue
            s, e = snap(s, e, tr["segments"], length)
            try:
                score = max(1, min(10, int(float(c.get("score", 5)))))
            except (TypeError, ValueError):
                score = 5
            found.append({"start": round(s, 2), "end": round(e, 2), "title": str(c.get("title", "Clip"))[:100],
                          "reason": str(c.get("reason", ""))[:300], "score": score})
    # overlap hatao (zyada score rakho)
    found.sort(key=lambda c: -c["score"])
    final = []
    for c in found:
        if all(_overlap(c, f) < 0.4 for f in final):
            final.append(c)
    final = final[:8 if mode == "auto" else 4]
    for i, c in enumerate(final, 1):
        c["id"] = i
        c["selected"] = False
    status = "ok" if final else "not_found"
    store.save_clips(pid, {"status": status, "mode": mode, "instruction": instruction,
                           "length": length, "clips": final})
    store.set_block(pid, "block04", "done")
    store.set_block(pid, "block05", "done")
    progress(100, "Clips mil gaye" if final else "Not found")
    return {"status": status, "count": len(final)}
