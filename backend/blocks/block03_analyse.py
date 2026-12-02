"""Block 3: transcript ~5 minute ke tukron mein, LLM se summary + topics. Output: analysis.json"""
import config
import llm
import store
from utils import read_json, write_json

MAX_CHARS = 5500


def make_chunks(segments, chunk_sec=300):
    chunks, cur, chars = [], [], 0
    for s in segments:
        if cur and (s["end"] - cur[0]["start"] > chunk_sec or chars + len(s["text"]) > MAX_CHARS):
            chunks.append(cur)
            cur, chars = [], 0
        cur.append(s)
        chars += len(s["text"]) + 8
    if cur:
        chunks.append(cur)
    return chunks


def chunk_text(segs) -> str:
    return "\n".join(f"[{s['start']:.1f}] {s['text']}" for s in segs)


def run(pid: str, progress=lambda p, m=None: None):
    store.need(pid, "block02", "Pehle Transcribe karein (Block 2).")
    pdir = config.project_dir(pid)
    tr = read_json(pdir / "transcript.json")
    chunks = make_chunks(tr["segments"])
    res = []
    for i, segs in enumerate(chunks):
        progress(100 * i / max(1, len(chunks)), f"Analyse: hissa {i + 1}/{len(chunks)}")
        prompt = (
            "Summarize this part of a video transcript. Write the summary in the same language as the transcript.\n"
            'Reply ONLY with JSON: {"summary": "2 sentences", "topics": ["topic1", "topic2", "topic3"]}\n\n'
            f"TRANSCRIPT:\n{chunk_text(segs)}"
        )
        data = llm.generate_json(prompt)
        res.append({"start": segs[0]["start"], "end": segs[-1]["end"],
                    "summary": str(data.get("summary", "")), "topics": list(data.get("topics", []))[:5]})
    write_json(pdir / "analysis.json", {"chunks": res, "summary": " ".join(c["summary"] for c in res)})
    store.set_block(pid, "block03", "done")
    return {"chunks": len(res)}
