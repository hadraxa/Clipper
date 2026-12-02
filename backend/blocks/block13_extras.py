"""Block 13: hook title (pehle 3 sec), progress bar, background music (volume 10%). final.mp4 -> final.mp4 (naya)"""
import os
import shutil

import config
import store
from blocks import block12_captions as b12
from utils import AppError, probe, run_ffmpeg


def build_extras_ass(W, H, dur, hook_text, progress_bar, fonts):
    font, _ = b12._font_for([{"w": hook_text or ""}], fonts)
    size = int(min(W, H) * 0.085)
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2",
             "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
             "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
             "Alignment, MarginL, MarginR, MarginV, Encoding",
             f"Style: Hook,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,6,2,8,"
             f"{int(W * 0.08)},{int(W * 0.08)},{int(H * (0.12 if H > W else 0.06))},1",
             "", "[Events]",
             "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    if hook_text:
        lines.append(f"Dialogue: 1,{b12._t(0)},{b12._t(min(3.0, dur))},Hook,,0,0,0,,"
                     f"{{\\fad(250,350)}}{b12._esc(hook_text)}")
    if progress_bar:
        bar_h = max(8, int(H * 0.007))
        ms = int(dur * 1000)
        lines.append(f"Dialogue: 0,{b12._t(0)},{b12._t(dur)},Hook,,0,0,0,,"
                     f"{{\\an7\\pos(0,{H - bar_h})\\bord0\\shad0\\1c&H34B1F2&\\p1\\fscx0"
                     f"\\t(0,{ms},\\fscx100)}}m 0 0 l {W} 0 {W} {bar_h} 0 {bar_h}")
    return "\n".join(lines) + "\n"


def run(pid: str, n: int, hook: bool = False, hook_text: str = "", progress_bar: bool = False,
        music: str = "", progress=lambda p, m=None: None):
    cdir = config.clip_dir(pid, n)
    final, base = cdir / "final.mp4", cdir / "final_base.mp4"
    if not final.exists() and not base.exists():
        raise AppError("Pehle Captions (Block 12) chalayein.")
    if not base.exists():
        shutil.copy(final, base)              # captions wala asli version safe
    pr = probe(base)
    text = (hook_text or store.load_meta(pid, n)["title"]) if hook else ""
    music_path = None
    if music:
        music_path = (config.MUSIC_DIR / os.path.basename(music))
        if not music_path.exists():
            raise AppError(f"Music file nahi mili: data/music/{os.path.basename(music)}")
    if not (text or progress_bar or music_path):
        shutil.copy(base, final)
        progress(100)
        return {"extras": False}

    args = ["-i", base]
    if music_path:
        args += ["-stream_loop", "-1", "-i", music_path]
    vf = "null"
    if text or progress_bar:
        ass = cdir / "extras.ass"
        ass.write_text(build_extras_ass(pr["width"], pr["height"], pr["duration"], text, progress_bar,
                                        b12.load_styles()["fonts"]), encoding="utf-8")
        config.FONTS_DIR.mkdir(parents=True, exist_ok=True)
        vf = b12.burn_filter(ass)
    fc = f"[0:v]{vf}[v]"
    maps = ["-map", "[v]"]
    if music_path and pr["has_audio"]:
        fc += (";[1:a]volume=0.10[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0,"
               "volume=2,alimiter=limit=0.95[a]")
        maps += ["-map", "[a]"]
    else:
        maps += ["-map", "0:a?"]
    tmp = cdir / "final_tmp.mp4"
    run_ffmpeg(args + ["-filter_complex", fc] + maps +
               ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k", "-shortest", tmp], duration=pr["duration"], progress=progress)
    os.replace(tmp, final)
    store.mark_step(pid, n, "extras")
    store.set_block(pid, "block13", "done")
    return {"extras": True}
