"""Ollama se baat karne ka code (local, free)."""
import json
import re
import urllib.error
import urllib.request

import config
from utils import AppError


def _call(prompt: str, num_ctx: int) -> str:
    body = json.dumps({
        "model": config.OLLAMA_MODEL, "prompt": prompt, "stream": False, "format": "json",
        "options": {"temperature": 0.3, "num_ctx": num_ctx},
    }).encode()
    req = urllib.request.Request(f"{config.OLLAMA_URL}/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            return json.loads(r.read())["response"]
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:200]
        raise AppError(f"Ollama error: {detail}. Model pull kiya? 'ollama pull {config.OLLAMA_MODEL}'")
    except (urllib.error.URLError, ConnectionError, TimeoutError):
        raise AppError("Ollama chal nahi raha. Ollama app kholein (ya 'ollama serve') aur "
                       f"'ollama pull {config.OLLAMA_MODEL}' karein.")


def _parse(text: str):
    text = re.sub(r"```(?:json)?", "", text).strip()
    a, b = text.find("{"), text.rfind("}")
    if a == -1 or b == -1:
        return None
    try:
        return json.loads(text[a:b + 1])
    except json.JSONDecodeError:
        return None


def generate_json(prompt: str, retries: int = 2, num_ctx: int = 6144) -> dict:
    for _ in range(retries + 1):
        data = _parse(_call(prompt, num_ctx))
        if isinstance(data, dict):
            return data
    raise AppError("AI ka jawab valid JSON nahi tha (3 baar try kiya). Dobara koshish karein.")
