"""Background jobs + progress. Ek time par sirf ek bhari kaam (6GB RAM ke liye)."""
import threading
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor

from utils import AppError

JOBS: dict = {}
_EXEC = ThreadPoolExecutor(max_workers=1)
_LOCK = threading.Lock()


def submit(fn, **kwargs) -> str:
    jid = uuid.uuid4().hex[:10]
    JOBS[jid] = {"id": jid, "status": "queued", "percent": 0, "message": "Queue mein hai",
                 "result": None, "error": None}

    def progress(pct, msg=None):
        with _LOCK:
            JOBS[jid]["percent"] = round(max(0, min(100, pct)), 1)
            if msg:
                JOBS[jid]["message"] = msg

    def work():
        JOBS[jid]["status"] = "running"
        JOBS[jid]["message"] = "Shuru ho gaya"
        try:
            res = fn(progress=progress, **kwargs)
            JOBS[jid].update(status="done", percent=100, result=res, message="Mukammal")
        except AppError as e:
            JOBS[jid].update(status="error", error=str(e), message="Error")
        except Exception as e:  # noqa
            traceback.print_exc()
            JOBS[jid].update(status="error", error=f"{type(e).__name__}: {e}", message="Error")

    _EXEC.submit(work)
    return jid


def get(jid: str) -> dict:
    if jid not in JOBS:
        raise AppError("Job nahi mili.", 404)
    return JOBS[jid]
