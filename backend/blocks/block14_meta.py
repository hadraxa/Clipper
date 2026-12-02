"""Block 14: Ollama se title + 5-8 hashtags (clip ki language mein). Output: meta.json"""
import config
import llm
import store
from utils import read_json


def run(pid: str, n: int, progress=lambda p, m=None: None):
    clip = store.get_clip(pid, n)
    words = store.clip_words(pid, n)
    text = " ".join(w["w"] for w in words)[:3500]
    lang = (read_json(config.project_dir(pid) / "transcript.json", {}) or {}).get("language", "")
    progress(10, "Title aur hashtags bana raha hoon")
    prompt = (f"Write a catchy short-video title (max 8 words) and 5 to 8 hashtags for this clip. "
              f"Use the same language as the transcript (language code: {lang or 'auto'}). "
              'Reply ONLY with JSON: {"title": "...", "hashtags": ["#tag1", "#tag2"]}\n\n'
              f"TRANSCRIPT:\n{text or clip['title']}")
    data = llm.generate_json(prompt, num_ctx=4096)
    tags = []
    for t in data.get("hashtags", []) or []:
        t = "#" + str(t).strip().lstrip("#").replace(" ", "")
        if len(t) > 1 and t not in tags:
            tags.append(t)
    m = store.load_meta(pid, n)
    m["title"] = str(data.get("title") or clip["title"])[:100]
    m["hashtags"] = tags[:8]
    store.save_meta(pid, n, m)
    store.mark_step(pid, n, "meta")
    store.set_block(pid, "block14", "done")
    progress(100)
    return {"title": m["title"], "hashtags": m["hashtags"]}
