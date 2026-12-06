"""Generate a 20 second demo video from licensed real traffic footage.

Footage source (see README for full credit):
  Moving vehicles in Link road, Cuttack, Odisha, by Subhashish Panigrahi
  (26 December 2013), CC BY-SA 3.0, Wikimedia Commons. Realtime daytime
  traffic from a fixed elevated roadside camera with bright even lighting.
  File page: https://commons.wikimedia.org/wiki/File:Moving_vehicles_in_Link_road,_Cuttack,_Odisha.webm
  Direct file: https://upload.wikimedia.org/wikipedia/commons/6/6d/Moving_vehicles_in_Link_road%2C_Cuttack%2C_Odisha.webm
  Local copy is expected at assets/footage.webm (git ignored, not bundled).
  If the local file is missing, this script downloads it from the URL above.

All tracking boxes, plate text and seatbelt panels are illustrative
overlays drawn for this demo. Plate and seatbelt values come from the
synthetic fallbacks in app/pipeline.py and are labelled as such.
They do not come from real model inference on the footage.

Usage: python tools/make_demo_video.py
Output: assets/demo.mp4 and assets/poster.png
"""
from __future__ import annotations

import io
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw, ImageFont
from app.pipeline import synthetic_plate, SyntheticPlateReader, SyntheticSeatbeltChecker

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets"
FOOTAGE_URL = "https://upload.wikimedia.org/wikipedia/commons/6/6d/Moving_vehicles_in_Link_road%2C_Cuttack%2C_Odisha.webm"
FOOTAGE_FILE = OUT_DIR / "footage.webm"
FOOTAGE_START = 30.0
W, H = 1280, 720
FPS = 24
SECONDS = 20
TOTAL_FRAMES = FPS * SECONDS

PURPLE = (139, 108, 255)
AMBER = (255, 179, 71)
WHITE = (244, 241, 255)
MUTED = (201, 194, 232)
GREEN = (125, 255, 168)
RED = (255, 112, 112)


def font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def interp(waypoints, t):
    if t <= waypoints[0][0]:
        return tuple(waypoints[0][1:])
    for i in range(1, len(waypoints)):
        if t <= waypoints[i][0]:
            t0 = waypoints[i - 1][0]
            v0 = waypoints[i - 1][1:]
            t1 = waypoints[i][0]
            v1 = waypoints[i][1:]
            span = max(t1 - t0, 0.001)
            f = (t - t0) / span
            return tuple(v0[k] + (v1[k] - v0[k]) * f for k in range(4))
    return tuple(waypoints[-1][1:])


# Fixed elevated roadside view: main road runs horizontally across frame.
# Cars cross left to right and right to left in realtime at natural speed.
TRACKS = [
    {
        "id": 6,  # focus track. synthetic checker returns not worn for 6
        "conf": 0.93,
        "points": [(0, 560, 540, 78, 36), (6, 720, 530, 84, 38), (13.5, 980, 520, 92, 42)],
        "visible": (0, 13.5),
    },
    {
        "id": 4,
        "conf": 0.90,
        "points": [(0, 780, 430, 86, 30), (8, 620, 440, 80, 28), (15, 340, 450, 70, 24)],
        "visible": (0, 15),
    },
    {
        "id": 9,
        "conf": 0.88,
        "points": [(0, 300, 480, 72, 30), (6, 480, 485, 78, 32), (12, 700, 490, 84, 34)],
        "visible": (0, 12),
    },
    {
        "id": 2,
        "conf": 0.86,
        "points": [(0, 950, 440, 90, 32), (5, 760, 445, 84, 30), (10, 520, 455, 78, 28)],
        "visible": (0, 10),
    },
]

ZONE = [(120, 400), (1160, 400), (1160, 620), (120, 620)]
EXIT_Y = 595


def rounded_label(d, x, y, text, fill, fg, txt_font):
    box = [x, y, x + d.textlength(text, font=txt_font) + 18, y + 30]
    d.rounded_rectangle(box, radius=8, fill=fill)
    d.text((x + 9, y + 5), text, fill=fg, font=txt_font)
    return box


def draw_overlay(img: Image.Image, t: float) -> Image.Image:
    d = ImageDraw.Draw(img, "RGBA")
    # Header bar
    d.rectangle([0, 0, W, 52], fill=(18, 10, 42, 220))
    d.text((18, 13), "CAM 01  |  TRAFFIC VIOLATION DETECTION", fill=WHITE, font=font(20, True))
    ss = int(t)
    d.text((W - 260, 14), f"00:{ss:02d} / 00:20", fill=AMBER, font=font(20, True))
    d.ellipse([W - 100, 18, W - 84, 34], fill=(255, 60, 60, 255))
    d.text((W - 78, 14), "REC", fill=(255, 120, 120), font=font(18, True))

    # Monitoring zone (dashed purple)
    for i in range(len(ZONE)):
        x1, y1 = ZONE[i]
        x2, y2 = ZONE[(i + 1) % len(ZONE)]
        length = max(abs(x2 - x1), abs(y2 - y1))
        steps = int(length / 18)
        for s in range(steps):
            f = s / steps
            fx = x1 + (x2 - x1) * f
            fy = y1 + (y2 - y1) * f
            gx = x1 + (x2 - x1) * min(f + 0.5 / steps * 6, 1)
            gy = y1 + (y2 - y1) * min(f + 0.5 / steps * 6, 1)
            d.line([fx, fy, gx, gy], fill=PURPLE + (255,), width=3)
    rounded_label(d, 498, 382, "MONITORING ZONE", (70, 40, 140, 230), WHITE, font(15, True))

    # Exit line
    for x in range(498, 735, 28):
        d.line([x, EXIT_Y, x + 16, EXIT_Y], fill=AMBER + (255,), width=3)
    d.text((500, EXIT_Y - 24), "EXIT LINE", fill=AMBER, font=font(14, True))

    # Tracks
    for tr in TRACKS:
        a, b = tr["visible"]
        if t < a or t > b:
            continue
        cx, cy, bw, bh = interp(tr["points"], t)
        x0, y0 = int(cx - bw / 2), int(cy - bh / 2)
        x1, y1 = int(cx + bw / 2), int(cy + bh / 2)
        color = AMBER if tr["id"] == 6 else PURPLE
        d.rectangle([x0, y0, x1, y1], outline=color + (255,), width=3)
        # Stagger labels so close tracks do not overlap in the aerial view.
        label_lift = {"6": 62, "2": 34, "9": 34, "4": 34}.get(str(tr["id"]), 34)
        label_x = x0 + (16 if tr["id"] in (9,) else 0)
        rounded_label(d, label_x, max(y0 - label_lift, 56), f"ID {tr['id']}  car {tr['conf']:.2f}",
                      (18, 10, 42, 220), color, font(14, True))

    # Plate zoom inset
    if 3 <= t < 14:
        px, py, pw, ph = 920, 72, 340, 168
        d.rectangle([px, py, px + pw, py + ph], fill=(10, 6, 28, 225), outline=WHITE + (255,), width=2)
        d.text((px + 12, py + 8), "PLATE ZOOM", fill=WHITE, font=font(15, True))
        plate = synthetic_plate(6)
        bx = px + 30
        by = py + 42
        d.rectangle([bx, by, bx + 240, by + 62], fill=(245, 245, 245, 255), outline=(20, 20, 120, 255), width=3)
        d.text((bx + 55, by + 12), plate, fill=(20, 20, 60), font=font(32, True))
        _, conf, src = SyntheticPlateReader().read(6)
        d.text((px + 12, py + 116), f"PADDLEOCR  conf {conf:.2f}", fill=MUTED, font=font(15))
        d.text((px + 12, py + 138), "synthetic fallback (labelled)", fill=AMBER, font=font(13))

    # Seatbelt inset
    if 7 <= t < 16:
        sx, sy, sw, sh = 920, 500, 340, 150
        status, sconf = SyntheticSeatbeltChecker().check(6)
        d.rectangle([sx, sy, sx + sw, sy + sh], fill=(10, 6, 28, 225), outline=WHITE + (255,), width=2)
        d.text((sx + 12, sy + 8), "SEATBELT ZOOM", fill=WHITE, font=font(15, True))
        # driver silhouette: head circle and shoulders, belt diagonal
        d.ellipse([sx + 170, sy + 42, sx + 200, sy + 72], outline=WHITE + (255,), width=3)
        d.line([sx + 140, sy + 116, sx + 225, sy + 76], fill=RED + (255,), width=5)
        d.text((sx + 32, sy + 86), "Driver", fill=MUTED, font=font(14))
        d.text((sx + 12, sy + 112), f"{status.replace('_', ' ').upper()}  conf {sconf:.2f}", fill=RED, font=font(16, True))
        d.text((sx + 12, sy + 134), "synthetic checker (labelled)", fill=AMBER, font=font(13))

    # Credits during main section
    if t < 14:
        d.text((18, H - 26), "Footage: Moving vehicles in Link road, Cuttack by Subhashish Panigrahi, CC BY-SA 3.0, Wikimedia Commons. Overlays are illustrative.",
               fill=(220, 220, 235, 220), font=font(13))
    else:
        d.text((18, H - 26), "Synthetic OCR and seatbelt fallbacks. Prototype only, not for enforcement.",
               fill=(220, 220, 235, 220), font=font(13))

    # Evidence footer at exit
    if t >= 14:
        d.rectangle([0, H - 70, W, H], fill=(18, 10, 42, 235))
        plate = synthetic_plate(6)
        d.text((18, H - 56), f"EXIT VERIFIED   ID 6   |   PLATE {plate}   |   SEATBELT NOT WORN   |   EVIDENCE RECORD SAVED (DEMO)",
               fill=AMBER, font=font(18, True))
        d.text((18, H - 28), "Plate and seatbelt status linked for one track, as in the pipeline.",
               fill=MUTED, font=font(14))

    # End card
    if t >= 18:
        d.rectangle([0, 0, W, H], fill=(14, 8, 36, 200))
        d.text((440, 220), "Traffic Violation Detection", fill=WHITE, font=font(38, True))
        d.text((410, 282), "Python  |  YOLO  |  BoT-SORT  |  PaddleOCR  |  OpenCV", fill=MUTED, font=font(22))
        d.text((330, 330), "Prototype only. Synthetic OCR and seatbelt fallbacks.", fill=WHITE, font=font(19))
        d.text((360, 362), "Not for fines or legal evidence.", fill=AMBER, font=font(19, True))
        d.text((250, 410), "Footage: Moving vehicles in Link road, Cuttack by Subhashish Panigrahi, CC BY-SA 3.0, via Wikimedia Commons.", fill=MUTED, font=font(15))
        d.text((470, 452), "Try it:  python run.py  then Live camera", fill=PURPLE, font=font(18, True))

    return img


def ensure_footage():
    OUT_DIR.mkdir(exist_ok=True)
    if FOOTAGE_FILE.exists() and FOOTAGE_FILE.stat().st_size > 1000000:
        return
    print(f"Downloading footage from {FOOTAGE_URL}")
    urllib.request.urlretrieve(FOOTAGE_URL, FOOTAGE_FILE)


def main():
    ensure_footage()
    out_mp4 = OUT_DIR / "demo.mp4"
    poster = OUT_DIR / "poster.png"
    import tempfile
    frame_dir = Path(tempfile.mkdtemp(prefix="demo_frames_"))
    extract = [
        "ffmpeg", "-y", "-v", "error",
        "-ss", str(FOOTAGE_START), "-i", str(FOOTAGE_FILE),
        "-t", str(SECONDS), "-vf", f"scale={W}:{H},fps={FPS}",
        str(frame_dir / "f%04d.png"),
    ]
    subprocess.run(extract, check=True)
    raw_frames = sorted(frame_dir.glob("f*.png"))
    if len(raw_frames) < TOTAL_FRAMES - 2:
        raise SystemExit(f"Only extracted {len(raw_frames)} frames, expected {TOTAL_FRAMES}")
    encode = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "image2pipe", "-vcodec", "png", "-r", str(FPS), "-i", "-",
        "-vcodec", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-movflags", "+faststart", str(out_mp4),
    ]
    writer = subprocess.Popen(encode, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert writer.stdin is not None
    frames_written = 0
    for raw_path in raw_frames:
        img = Image.open(raw_path).convert("RGB")
        t = frames_written / FPS
        img = draw_overlay(img, t)
        if frames_written == 8 * FPS:
            img.save(poster)
        bio = io.BytesIO()
        img.save(bio, format="PNG")
        writer.stdin.write(bio.getvalue())
        frames_written += 1
    writer.stdin.close()
    writer.wait()
    subprocess.run(["rm", "-rf", str(frame_dir)])
    if writer.returncode != 0:
        raise SystemExit(f"ffmpeg encode failed with code {writer.returncode}")
    if frames_written < TOTAL_FRAMES - 2:
        raise SystemExit(f"Only extracted {frames_written} frames, expected {TOTAL_FRAMES}")
    print(f"Wrote {out_mp4} ({frames_written} frames, {SECONDS}s)")
    print(f"Wrote {poster}")


if __name__ == "__main__":
    main()
