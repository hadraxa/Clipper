"""Block 2: faster-whisper (CPU, int8, word timestamps) + cache. Output: transcript.json"""
import gc

import config
import store
from utils import AppError, write_json


def run(pid: str, language: str = "auto", force: bool = False, progress=lambda p, m=None: None):
    store.need(pid, "block01", "Pehle video add karein (Block 1).")
    pdir = config.project_dir(pid)
    tpath = pdir / "transcript.json"
    if tpath.exists() and not force:
        progress(100, "Transcript cache se mil gaya")
        store.set_block(pid, "block02", "done")
        return {"cached": True}
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise AppError("faster-whisper install nahi hai: pip install faster-whisper")

    progress(2, "Whisper model load ho raha hai (pehli baar download hoga)")
    model = WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8",
                         download_root=str(config.MODELS_DIR))
    lang = None if language in ("auto", "", None) else language
    segments, info = model.transcribe(str(pdir / "video.mp4"), language=lang, word_timestamps=True,
                                      vad_filter=True, beam_size=1)
    total = max(info.duration, 1.0)
    out = []
    for s in segments:
        words = [{"word": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2)}
                 for w in (s.words or [])]
        out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(), "words": words})
        progress(5 + 93 * min(1.0, s.end / total), f"Transcribe: {int(s.end)}s / {int(total)}s")
    write_json(tpath, {"language": info.language, "duration": round(info.duration, 2), "segments": out})
    del model
    gc.collect()
    store.set_block(pid, "block02", "done")
    return {"cached": False, "language": info.language, "segments": len(out)}
