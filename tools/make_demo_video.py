"""Generate a 20 second original demo video with Pillow and ffmpeg.

No real footage is used. All scenes are synthetic drawings created
for this prototype, with clear on screen labels.
Usage: python tools/make_demo_video.py
Output: assets/demo.mp4 and assets/poster.png
"""
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw, ImageFont
from app.pipeline import synthetic_plate

ROOT = Path(__file__).resolve().parent.parent
W, H = 1280, 720
FPS = 24
SECONDS = 20


def font(size, bold=False):
    # Pillow default font is small; use DejaVu if present for readability.
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_frame(frame_idx: int):
    t = frame_idx / FPS
    img = Image.new("RGB", (W, H), (22, 15, 54))
    d = ImageDraw.Draw(img)
    # Header
    d.rectangle([0, 0, W, 92], fill=(34, 22, 71))
    d.text((28, 18), "Traffic Violation Detection", fill=(244, 241, 255), font=font(34, True))
    d.text((28, 58), "Original synthetic prototype  |  ANPR + Seatbelt  |  Not for enforcement", fill=(201, 194, 232), font=font(18))
    # Time badge
    d.text((W - 180, 22), f"{t:04.1f}s / 20s", fill=(255, 179, 71), font=font(22, True))

    if t < 14:
        # Simulation scene
        entry_x, exit_x = 180, 980
        d.rectangle([entry_x, 110, exit_x, 640], outline=(139, 108, 255), width=6)
        d.text((entry_x + 16, 122), "MONITORING ZONE", fill=(244, 241, 255), font=font(20, True))
        d.rectangle([0, 470, W, H], fill=(42, 31, 82))
        # Cars moving across, staggered
        lanes = [250, 360, 470]
        colors = [(124, 92, 255), (58, 160, 255), (255, 107, 157)]
        for i in range(3):
            start = -200 + i * 260
            x = int(start + t * 95)
            y = lanes[i]
            if x < -220 or x > W + 40:
                continue
            tid = i + 1 + int(t // 5)
            plate = synthetic_plate(tid)
            belt = "not_worn" if tid % 3 == 0 else "worn"
            d.rectangle([x, y, x + 150, y + 80], fill=colors[i], outline=(255, 255, 255), width=3)
            d.rectangle([x + 22, y + 14, x + 66, y + 48], fill=(13, 8, 32))
            d.text((x + 10, y + 58), f"ID {tid}", fill=(255, 255, 255), font=font(16, True))
            # Plate zoom
            d.rectangle([x, y - 64, x + 150, y - 16], fill=(255, 255, 255))
            d.text((x + 18, y - 50), plate, fill=(22, 15, 54), font=font(22, True))
            # Seatbelt zoom
            d.rectangle([x + 82, y + 92, x + 232, y + 140], fill=(22, 15, 54))
            col = (125, 255, 168) if belt == "worn" else (255, 112, 112)
            d.text((x + 92, y + 106), f"Belt: {belt}", fill=col, font=font(16, True))
        # Evidence panel
        d.rectangle([880, 540, 1260, 700], fill=(20, 12, 45))
        d.text((900, 556), "Evidence at exit", fill=(244, 241, 255), font=font(20, True))
        d.text((900, 588), "Plate + seatbelt linked", fill=(201, 194, 232), font=font(16))
        d.text((900, 616), "Full frame + plate close-up", fill=(201, 194, 232), font=font(16))
        d.text((900, 644), "Saved as JSON record", fill=(201, 194, 232), font=font(16))
        if t > 10:
            d.text((900, 672), "Example: ID 3, seatbelt violation", fill=(255, 179, 71), font=font(16, True))
    else:
        # Live camera mode UI
        d.text((40, 130), "LIVE CAMERA MODE", fill=(255, 179, 71), font=font(28, True))
        # Fake webcam frame with synthetic overlay, labelled clearly
        d.rectangle([60, 180, 780, 620], fill=(13, 8, 32), outline=(139, 108, 255), width=4)
        d.text((80, 200), "Webcam preview (browser or OpenCV)", fill=(201, 194, 232), font=font(18))
        d.rectangle([300, 300, 560, 470], outline=(255, 179, 71), width=5)
        d.text((310, 280), "SYNTHETIC OVERLAY - ID 1 - " + synthetic_plate(1), fill=(255, 255, 255), font=font(18, True))
        d.text((80, 560), "No camera? Synthetic simulation still runs.", fill=(201, 194, 232), font=font(16))
        # Side steps
        steps = [
            "1. Vehicle enters zone",
            "2. Track ID assigned",
            "3. Plate zoom + OCR",
            "4. Seatbelt zoom check",
            "5. Exit verification",
            "6. Evidence JSON saved",
        ]
        y = 200
        for s in steps:
            d.text((830, y), s, fill=(244, 241, 255), font=font(20, True))
            y += 52
        d.text((830, y + 10), "Try it: python run.py", fill=(139, 108, 255), font=font(20, True))
        d.text((830, y + 42), "Then open Live Camera", fill=(139, 108, 255), font=font(20, True))

    d.text((28, H - 26), "Synthetic prototype. Plate and seatbelt results are fallbacks, not real model accuracy.", fill=(160, 150, 200), font=font(14))
    return img


def main():
    out_dir = ROOT / "assets"
    out_dir.mkdir(exist_ok=True)
    out_mp4 = out_dir / "demo.mp4"
    poster = out_dir / "poster.png"
    total = FPS * SECONDS
    cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe", "-vcodec", "png", "-r", str(FPS), "-i", "-",
        "-vcodec", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-movflags", "+faststart", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for i in range(total):
        img = draw_frame(i)
        if i == 120:
            img.save(poster)
        buf = img.tobytes()
        # Write PNG bytes via pipe: encode to memory
        import io
        bio = io.BytesIO()
        img.save(bio, format="PNG")
        proc.stdin.write(bio.getvalue())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed with code {proc.returncode}")
    print(f"Wrote {out_mp4} ({total} frames, {SECONDS}s)")
    print(f"Wrote {poster}")


if __name__ == "__main__":
    main()
