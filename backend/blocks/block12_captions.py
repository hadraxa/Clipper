"""Block 12: word-by-word pop captions (ASS + ffmpeg). formatted.mp4 -> final.mp4
Urdu/Hindi/English, 4 styles (caption_styles.json), text edit (captions.json)."""
import re
import shutil

import config
import store
from utils import AppError, ff_esc, probe, read_json, run_ffmpeg, write_json

ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
DEVA = re.compile(r"[\u0900-\u097F]")


def load_styles() -> dict:
    return read_json(config.CAPTION_STYLES_FILE)


def get_caption_words(pid: str, n: int) -> list[dict]:
    """Edit ki hui captions.json (clip-relative time), warna transcript se bana do."""
    p = config.clip_dir(pid, n) / "captions.json"
    data = read_json(p)
    if data and data.get("words") is not None:
        return data["words"]
    words = store.clip_words(pid, n)
    config.clip_dir(pid, n).mkdir(parents=True, exist_ok=True)
    write_json(p, {"words": words})
    return words


def save_caption_words(pid: str, n: int, words: list[dict]) -> None:
    clean = [{"w": str(w["w"]), "s": float(w["s"]), "e": float(w["e"])} for w in words]
    write_json(config.clip_dir(pid, n) / "captions.json", {"words": clean})
    (config.clip_dir(pid, n) / "final.mp4").unlink(missing_ok=True)


def remap(words, cleanmap):
    """Clean ke baad ka naya timeline. Kate hue hisson ke words gir jate hain."""
    if not cleanmap:
        return words
    out = []
    for w in words:
        mid = (w["s"] + w["e"]) / 2
        for sg in cleanmap["segments"]:
            if sg["a"] <= mid <= sg["b"]:
                s = sg["out"] + max(w["s"], sg["a"]) - sg["a"]
                e = sg["out"] + min(w["e"], sg["b"]) - sg["a"]
                out.append({"w": w["w"], "s": round(s, 2), "e": round(max(e, s + 0.05), 2)})
                break
    return out


def _ass_color(hex_):
    h = hex_.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper().replace("&H", "&H", 1)


def _t(x):
    cs = int(round(max(0, x) * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _esc(text):
    return text.replace("{", "(").replace("}", ")").replace("\n", " ")


def _font_for(words, fonts):
    text = "".join(w["w"] for w in words)
    if len(ARABIC.findall(text)) > len(text) * 0.3:
        return fonts["arabic"], True
    if len(DEVA.findall(text)) > len(text) * 0.3:
        return fonts["devanagari"], False
    return fonts["latin"], False


def group_words(words, max_words, max_gap=0.8):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or w["s"] - cur[-1]["e"] > max_gap
                    or (cur[-1]["w"][-1:] or "x") in ".?!؟۔।"):
            groups.append(cur)
            cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def build_ass(words, style_name: str, W: int, H: int) -> str:
    cfg = load_styles()
    st = cfg["styles"].get(style_name) or cfg["styles"]["classic"]
    font, rtl = _font_for(words, cfg["fonts"])
    base = min(W, H)
    size = int(base * st["size"] * (1.25 if rtl else 1.0))
    margin_v = int(H * (0.20 if H > W else 0.08))
    prim, hi, oc = _ass_color(st["primary"]), _ass_color(st["highlight"]), _ass_color(st["outline_color"])
    border_style = 3 if st["box"] else 1
    back = "&H80000000"
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2",
        "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        f"Style: Cap,{font},{size},{prim},{prim},{oc},{back},{-1 if st['bold'] else 0},0,0,0,100,100,0,0,"
        f"{border_style},{st['outline']},{st['shadow']},2,{int(W * 0.06)},{int(W * 0.06)},{margin_v},1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    groups = group_words(words, 4 if H > W else 6)
    pop = st["pop"]
    for gi, g in enumerate(groups):
        nxt_start = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else None
        for wi, cur in enumerate(g):
            start = cur["s"]
            if wi + 1 < len(g):
                end = g[wi + 1]["s"]
            else:
                end = cur["e"] + 0.2
                if nxt_start is not None:
                    end = min(end, nxt_start)
            end = max(end, start + 0.06)
            parts = []
            for wj, w in enumerate(g):
                txt = _esc(w["w"].upper() if st["uppercase"] else w["w"])
                if wj == wi:
                    parts.append(f"{{\\c{hi}\\fscx{pop}\\fscy{pop}\\t(0,90,\\fscx100\\fscy100)}}{txt}"
                                 f"{{\\c{prim}\\fscx100\\fscy100}}")
                else:
                    parts.append(txt)
            lines.append(f"Dialogue: 0,{_t(start)},{_t(end)},Cap,,0,0,0,,{' '.join(parts)}")
    return "\n".join(lines) + "\n"


def burn_filter(ass_path) -> str:
    return f"ass='{ff_esc(ass_path)}':fontsdir='{ff_esc(config.FONTS_DIR)}'"


def run(pid: str, n: int, style: str = "classic", enabled: bool = True, progress=lambda p, m=None: None):
    cdir = config.clip_dir(pid, n)
    src = cdir / "formatted.mp4"
    if not src.exists():
        raise AppError("Pehle Format (Block 10/11) chalayein.")
    out = cdir / "final.mp4"
    (cdir / "final_base.mp4").unlink(missing_ok=True)
    pr = probe(src)
    words = remap(get_caption_words(pid, n), read_json(cdir / "cleanmap.json"))
    if not enabled or not words:
        shutil.copy(src, out)
        progress(100)
    else:
        config.FONTS_DIR.mkdir(parents=True, exist_ok=True)
        ass = cdir / "captions.ass"
        ass.write_text(build_ass(words, style, pr["width"], pr["height"]), encoding="utf-8")
        run_ffmpeg(["-i", src, "-vf", burn_filter(ass), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "copy", out], duration=pr["duration"], progress=progress)
    store.mark_step(pid, n, "captions")
    store.set_block(pid, "block12", "done")
    return {"final": f"/files/clips/{pid}/clip_{int(n):02d}/final.mp4"}
