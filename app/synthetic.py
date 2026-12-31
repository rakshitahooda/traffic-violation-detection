"""Synthetic scene helpers shared by tests and the demo video."""
from app.pipeline import Detection, ViolationPipeline


def run_synthetic_scene(frames: int = 60):
    if isinstance(frames, bool) or not isinstance(frames, int) or frames < 0:
        raise ValueError("frames must be a nonnegative integer")
    pipe = ViolationPipeline()
    for step in range(frames):
        dets = []
        for i, start in enumerate([40, 180, 320]):
            x = start + step * 22
            dets.append(Detection(x=x, y=260 + i * 90, w=150, h=80))
        pipe.process_frame(step, dets)
    return pipe
