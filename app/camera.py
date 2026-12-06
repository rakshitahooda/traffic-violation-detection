"""Live camera helper. Uses OpenCV when available, else explains fallback.

Browser live mode is in static/app.js with getUserMedia. This module is
the Python desktop path: python -m app.camera
On Windows it tries the DSHOW backend first, which is the backend that
usually opens a USB or built-in webcam at index 0. Without it many
Windows installs show a black screen or fail silently.

The desktop view draws a labelled synthetic overlay box and text, the
same honesty rule as the browser mode: this is a demo overlay, not
real YOLO, BoT-SORT, or PaddleOCR inference. If OpenCV or a camera is
missing it prints a clear fallback message and exits without error,
so the synthetic demo still works.
"""
from __future__ import annotations

import sys


def _open_capture(cv2):
    # Windows: CAP_DSHOW is the reliable webcam backend.
    if sys.platform.startswith("win"):
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if cap.isOpened():
            return cap
        cap.release()
    cap = cv2.VideoCapture(0)
    return cap


def _draw_synthetic_overlay(cv2, frame):
    h, w = frame.shape[:2]
    x1, y1 = int(w * 0.33), int(h * 0.33)
    x2, y2 = int(w * 0.63), int(h * 0.64)
    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 165, 255), 3)
    cv2.putText(
        frame,
        "SYNTHETIC OVERLAY - ID 1 - DEMO-123",
        (x1, max(y1 - 10, 24)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2,
    )
    cv2.putText(
        frame,
        "Synthetic prototype. Not real detection.",
        (x1, y2 + 24),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (0, 165, 255),
        1,
    )
    return frame


def open_live_camera():
    try:
        import cv2
    except Exception:
        print("OpenCV is not installed. Use the browser Live Camera mode instead.")
        print("Install with: py -m pip install opencv-python")
        print("Browser mode needs no extra install beyond requirements.txt.")
        return False
    cap = _open_capture(cv2)
    if not cap.isOpened():
        print("No webcam found at index 0. Check Windows Settings > Privacy and security > Camera is on.")
        print("Close other apps using the camera, then try again.")
        print("You can still use the browser Live Camera button on http://127.0.0.1:8000/")
        cap.release()
        return False
    print("Live camera open. Press q to quit.")
    print("Boxes shown are a labelled synthetic overlay, not real model output.")
    while True:
        ok, frame = cap.read()
        if not ok:
            print("Camera read failed. The camera may have been disconnected or is busy in another app.")
            break
        frame = _draw_synthetic_overlay(cv2, frame)
        cv2.imshow("Traffic Prototype Live Camera", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cap.release()
    cv2.destroyAllWindows()
    return True


if __name__ == "__main__":
    open_live_camera()
