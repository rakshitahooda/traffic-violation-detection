"""Live camera helper. Uses OpenCV when available, else explains fallback.

Browser live mode is implemented in static/app.js with getUserMedia.
This module is for the Python desktop path: python -m app.camera
It opens webcam index 0 if OpenCV and a camera are present.
If either is missing it prints a clear fallback message and exits
without error, so the synthetic demo still works.
"""
from __future__ import annotations


def open_live_camera():
    try:
        import cv2
    except Exception:
        print("OpenCV is not installed. Use the browser Live Camera mode instead.")
        print("Install with: pip install opencv-python")
        return False
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("No webcam found. Use the browser Live Camera mode or synthetic demo.")
        cap.release()
        return False
    print("Live camera open. Press q to quit.")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        cv2.imshow("Traffic Prototype Live Camera", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cap.release()
    cv2.destroyAllWindows()
    return True


if __name__ == "__main__":
    open_live_camera()
