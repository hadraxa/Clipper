"""Block 11: Speaker tracking. MediaPipe face detection (CPU), crop window smoothly face ke saath.
2+ chehre hon to jis ke mooh ki harkat zyada ho (bol raha ho) us par focus.
cleaned.mp4 -> formatted.mp4"""
import subprocess
import tempfile

import config
import store
from blocks import block10_format
from utils import AppError, probe


def _make_detector(cv2):
    """MediaPipe (CPU) agar mojood ho, warna OpenCV ka built-in face detector.
    Dono 'small BGR frame' lete hain aur relative boxes (x, y, w, h) dete hain."""
    try:
        import mediapipe as mp
        fd = mp.solutions.face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.5)

        def mp_detect(frame):
            res = fd.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            out = []
            for d in (res.detections or []):
                bb = d.location_data.relative_bounding_box
                out.append((bb.xmin, bb.ymin, bb.width, bb.height))
            return out
        return mp_detect
    except Exception:       # mediapipe nahi ya naya version (solutions hat gaya)
        casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if casc.empty():
            raise AppError("Face detector load nahi hua. 'pip install mediapipe==0.10.14' karein.")

        def cv_detect(frame):
            h, w = frame.shape[:2]
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = casc.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(40, 40))
            return [(x / w, y / h, fw / w, fh / h) for (x, y, fw, fh) in faces]
        return cv_detect


def _smooth(targets, cw, W):
    """Deadzone + exponential smoothing: camera jhatke se nahi hilta."""
    out, cur = [], targets[0]
    dead, alpha = cw * 0.06, 0.07
    for t in targets:
        if abs(t - cur) > dead:
            cur += alpha * (t - cur)
        out.append(cur)
    return out


def run(pid: str, n: int, aspect: str = "9:16", progress=lambda p, m=None: None):
    try:
        import cv2
        import numpy as np
    except ImportError:
        raise AppError("Speaker tracking ke liye: pip install opencv-python numpy mediapipe==0.10.14")
    cdir = config.clip_dir(pid, n)
    src = cdir / "cleaned.mp4"
    out = cdir / "formatted.mp4"
    if not src.exists():
        raise AppError("Pehle Clean (Block 9) chalayein.")
    tw, th = config.ASPECTS[aspect]
    pr = probe(src)
    W, H, fps = pr["width"], pr["height"], pr["fps"]
    ratio = tw / th
    if W / H <= ratio + 0.01:      # source pehle se narrow hai, crop ki zaroorat nahi
        progress(5, "Source pehle se narrow hai, blur-fit lagaya")
        return block10_format.run(pid, n, aspect, "blur", progress)
    cw = int(H * ratio) // 2 * 2

    cap = cv2.VideoCapture(str(src))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or int(pr["duration"] * fps)
    detect = _make_detector(cv2)
    step = max(2, int(fps * 0.5))
    sx = 640.0 / W
    idxs, xs, last_x, last_score = [], [], W / 2.0, 0.0

    def mouth_motion(f1, f2, box):
        bx, by, bw, bh = box
        x0, x1 = int(max(0, bx) * W * sx), int(min(1, bx + bw) * W * sx)
        y0, y1 = int(max(0, by + bh * 0.6) * H * sx), int(min(1, by + bh) * H * sx)
        if x1 <= x0 or y1 <= y0 or f2 is None:
            return 0.0
        a = cv2.cvtColor(f1[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        b = cv2.cvtColor(f2[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        return float(np.mean(cv2.absdiff(a, b)))

    i = 0
    while True:
        if not cap.grab():
            break
        if i % step == 0:
            ok, frame = cap.retrieve()
            if ok:
                small = cv2.resize(frame, (640, int(H * sx)))
                boxes = detect(small)
                if len(boxes) == 1:
                    last_x = (boxes[0][0] + boxes[0][2] / 2) * W
                elif len(boxes) > 1:
                    nxt = None
                    for _ in range(3):           # thori der baad ka frame, harkat naapne ke liye
                        if cap.grab():
                            i += 1
                            ok2, f2 = cap.retrieve()
                            nxt = cv2.resize(f2, (640, int(H * sx))) if ok2 else nxt
                    scores = [mouth_motion(small, nxt, b) for b in boxes]
                    best = int(np.argmax(scores))
                    if scores[best] > 1.0 or last_score == 0.0:      # kisi ne bola to hi badlo
                        last_x = (boxes[best][0] + boxes[best][2] / 2) * W
                        last_score = scores[best]
                idxs.append(i)
                xs.append(last_x)
            progress(45 * min(1.0, i / max(1, total)), "Chehre dhoondh raha hoon")
        i += 1
    cap.release()
    if not xs:
        xs, idxs = [W / 2.0], [0]
    if len(xs) >= 3:        # median filter (ekdum ke jump hatao)
        xs = [float(np.median(xs[max(0, k - 1):k + 2])) for k in range(len(xs))]
    n_frames = max(total, idxs[-1] + 1)
    targets = np.interp(np.arange(n_frames), idxs, xs)
    track = _smooth(list(targets), cw, W)

    # pass 2: crop karke ffmpeg ko bhejo
    cap = cv2.VideoCapture(str(src))
    errf = tempfile.TemporaryFile()
    cmd = [config.FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", f"{tw}x{th}", "-r", f"{fps}", "-i", "-", "-i", str(src), "-map", "0:v", "-map", "1:a?",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=errf)
    k = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            cx = track[min(k, len(track) - 1)]
            x0 = int(min(max(cx - cw / 2, 0), W - cw))
            crop = frame[:, x0:x0 + cw]
            proc.stdin.write(cv2.resize(crop, (tw, th), interpolation=cv2.INTER_AREA).tobytes())
            k += 1
            if k % 15 == 0:
                progress(45 + 55 * min(1.0, k / max(1, total)), "Crop ho raha hai")
    except BrokenPipeError:
        pass
    finally:
        cap.release()
        try:
            proc.stdin.close()
        except Exception:
            pass
        proc.wait()
    if proc.returncode != 0:
        errf.seek(0)
        raise AppError("Speaker crop ffmpeg error: " + errf.read().decode("utf-8", "ignore")[-800:])
    for stale in ("final.mp4", "final_base.mp4"):
        (cdir / stale).unlink(missing_ok=True)
    store.mark_step(pid, n, "format")
    store.set_block(pid, "block11", "done")
    return {"aspect": aspect, "tracked_samples": len(xs)}
