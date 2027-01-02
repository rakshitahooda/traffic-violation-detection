"""Core pipeline: tracking, plate reading, seatbelt check, evidence.

Inspired by the public LinkedIn post summary: YOLO and BoT-SORT style
tracking, PaddleOCR style plate reading, seatbelt check, exit verification.

This is an original synthetic prototype. The plate and seatbelt readers
below are deterministic synthetic fallbacks, clearly labelled as such.
They do not claim real model accuracy. When real PaddleOCR or YOLO
weights are supplied, they can replace these fallbacks through the
reader interfaces without changing the evidence flow.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class Detection:
    x: int
    y: int
    w: int
    h: int
    label: str = "car"
    confidence: float = 0.9

    def __post_init__(self):
        for name in ("x", "y", "w", "h"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"Detection {name} must be an integer")
        if self.w <= 0 or self.h <= 0:
            raise ValueError("Detection w and h must be positive")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Detection label must be a nonempty string")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)):
            raise ValueError("Detection confidence must be a number")
        if not 0.0 <= float(self.confidence) <= 1.0:
            raise ValueError("Detection confidence must be between 0 and 1")


@dataclass
class VehicleTrack:
    track_id: int
    plate: str = ""
    plate_confidence: float = 0.0
    plate_source: str = "synthetic_fallback"
    seatbelt_status: str = "unknown"
    seatbelt_confidence: float = 0.0
    state: str = "inside"
    entered_frame: int = 0
    exited_frame: int | None = None
    last_detection: Detection | None = None
    evidence: dict = field(default_factory=dict)

    def __post_init__(self):
        _validate_track_id(self.track_id)
        if not isinstance(self.plate, str):
            raise ValueError("VehicleTrack plate must be a string")
        if not isinstance(self.plate_source, str) or not self.plate_source.strip():
            raise ValueError("VehicleTrack plate_source must be a nonempty string")
        if self.seatbelt_status not in ("worn", "not_worn", "unknown"):
            raise ValueError("VehicleTrack seatbelt_status must be worn, not_worn or unknown")
        if self.state not in ("inside", "exited"):
            raise ValueError("VehicleTrack state must be inside or exited")
        for name in ("plate_confidence", "seatbelt_confidence"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"VehicleTrack {name} must be a number between 0 and 1")
            if not 0.0 <= float(value) <= 1.0:
                raise ValueError(f"VehicleTrack {name} must be a number between 0 and 1")
        if isinstance(self.entered_frame, bool) or not isinstance(self.entered_frame, int) or self.entered_frame < 0:
            raise ValueError("VehicleTrack entered_frame must be a nonnegative integer")
        if self.exited_frame is not None and (
            isinstance(self.exited_frame, bool)
            or not isinstance(self.exited_frame, int)
            or self.exited_frame < 0
        ):
            raise ValueError("VehicleTrack exited_frame must be None or a nonnegative integer")
        if self.state == "exited" and self.exited_frame is None:
            raise ValueError("VehicleTrack exited_frame is required when state is exited")
        if self.state == "exited" and self.exited_frame < self.entered_frame:
            raise ValueError("VehicleTrack exited_frame must not be before entered_frame")
        if self.state == "inside" and self.exited_frame is not None:
            raise ValueError("VehicleTrack inside tracks must not have an exited_frame")
        if not isinstance(self.evidence, dict):
            raise ValueError("VehicleTrack evidence must be a dict")
        if self.last_detection is not None and not isinstance(self.last_detection, Detection):
            raise ValueError("VehicleTrack last_detection must be a Detection or None")

    def to_dict(self):
        d = asdict(self)
        d.pop("last_detection", None)
        return d


class MonitoringZone:
    def __init__(self, entry_x: int = 180, exit_x: int = 980, y_min: int = 120, y_max: int = 620):
        for name, value in (("entry_x", entry_x), ("exit_x", exit_x), ("y_min", y_min), ("y_max", y_max)):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"MonitoringZone {name} must be an integer")
        if entry_x >= exit_x:
            raise ValueError("MonitoringZone entry_x must be less than exit_x")
        if y_min > y_max:
            raise ValueError("MonitoringZone y_min must not exceed y_max")
        self.entry_x = entry_x
        self.exit_x = exit_x
        self.y_min = y_min
        self.y_max = y_max

    def contains(self, det: Detection) -> bool:
        if not isinstance(det, Detection):
            raise ValueError("det must be a Detection")
        cx = det.x + det.w // 2
        cy = det.y + det.h // 2
        return self.entry_x <= cx <= self.exit_x and self.y_min <= cy <= self.y_max

    def has_exited(self, det: Detection) -> bool:
        if not isinstance(det, Detection):
            raise ValueError("det must be a Detection")
        cx = det.x + det.w // 2
        return cx > self.exit_x


def _validate_track_id(track_id: int) -> int:
    if isinstance(track_id, bool) or not isinstance(track_id, int):
        raise ValueError("track_id must be a positive integer")
    if track_id < 1:
        raise ValueError("track_id must be a positive integer")
    return track_id


def synthetic_plate(track_id: int) -> str:
    """Deterministic synthetic plate for tests and demo, labelled synthetic."""
    track_id = _validate_track_id(track_id)
    alphabet = "ABCDEFGHJKLMNPRSTUVWXYZ"
    digest = hashlib.sha256(f"track-{track_id}".encode()).hexdigest()
    letters = "".join(alphabet[int(digest[i], 16) % len(alphabet)] for i in range(3))
    digits = str(100 + (int(digest[3:7], 16) % 900))
    return f"{letters}-{digits}"


class SyntheticPlateReader:
    source = "synthetic_fallback"

    def read(self, track_id: int):
        plate = synthetic_plate(track_id)
        # Deterministic confidence in a plausible range, marked synthetic.
        digest = hashlib.sha256(f"conf-{track_id}".encode()).hexdigest()
        conf = 0.82 + (int(digest[:4], 16) % 17) / 100.0
        return plate, round(min(conf, 0.99), 2), self.source


class SyntheticSeatbeltChecker:
    source = "synthetic_fallback"

    def check(self, track_id: int) -> tuple[str, float]:
        track_id = _validate_track_id(track_id)
        # Every third synthetic vehicle is flagged not worn for demo variety.
        status = "not_worn" if track_id % 3 == 0 else "worn"
        return status, 0.88


class ViolationPipeline:
    """End to end synthetic pipeline linking plate to seatbelt at exit."""

    def __init__(self, zone: MonitoringZone | None = None, plate_reader=None, seatbelt_checker=None):
        if zone is None:
            zone = MonitoringZone()
        elif not isinstance(zone, MonitoringZone):
            raise ValueError("zone must be a MonitoringZone")
        if plate_reader is None:
            plate_reader = SyntheticPlateReader()
        elif not callable(getattr(plate_reader, "read", None)):
            raise ValueError("plate_reader must provide a callable read method")
        if seatbelt_checker is None:
            seatbelt_checker = SyntheticSeatbeltChecker()
        elif not callable(getattr(seatbelt_checker, "check", None)):
            raise ValueError("seatbelt_checker must provide a callable check method")
        self.zone = zone
        self.plate_reader = plate_reader
        self.seatbelt_checker = seatbelt_checker
        self.tracks: dict[int, VehicleTrack] = {}
        self._next_id = 1
        self._last_frame_index: int | None = None
        self.evidence_log: list[dict] = []

    def _new_track(self, det: Detection, frame_index: int) -> VehicleTrack:
        tid = self._next_id
        self._next_id += 1
        plate, conf, source = self.plate_reader.read(tid)
        status, sconf = self.seatbelt_checker.check(tid)
        track = VehicleTrack(
            track_id=tid, plate=plate, plate_confidence=conf, plate_source=source,
            seatbelt_status=status, seatbelt_confidence=sconf,
            entered_frame=frame_index, last_detection=det,
        )
        self.tracks[tid] = track
        return track

    def _match(self, det: Detection, exclude_ids=()):
        best = None
        best_dist = 10**9
        for track in self.tracks.values():
            if track.state != "inside" or track.last_detection is None or track.track_id in exclude_ids:
                continue
            last = track.last_detection
            dx = (det.x + det.w // 2) - (last.x + last.w // 2)
            dy = (det.y + det.h // 2) - (last.y + last.h // 2)
            dist = (dx * dx + dy * dy) ** 0.5
            if dist < best_dist:
                best_dist = dist
                best = track
        # Only match nearby detections to avoid ID switches in dense traffic.
        if best is not None and best_dist < 60:
            return best
        return None

    def process_frame(self, frame_index: int, detections: list[Detection]) -> list[VehicleTrack]:
        if isinstance(frame_index, bool) or not isinstance(frame_index, int):
            raise ValueError("frame_index must be an integer")
        if frame_index < 0:
            raise ValueError("frame_index must be at least 0")
        # Frames may repeat (equal is allowed) but never move backwards:
        # a rewound index would corrupt entered/exited frame evidence.
        if self._last_frame_index is not None and frame_index < self._last_frame_index:
            raise ValueError("frame_index must not decrease within a pipeline")
        # Validate every detection before advancing the frame index or
        # mutating any track, so a bad element cannot leave a half-run frame.
        if detections is None or isinstance(detections, (str, bytes)):
            raise ValueError("detections must be an iterable of Detection values")
        try:
            detections = list(detections)
        except TypeError:
            raise ValueError("detections must be an iterable of Detection values") from None
        for det in detections:
            if not isinstance(det, Detection):
                raise ValueError("detections must contain only Detection values")
        self._last_frame_index = frame_index
        updated = []
        matched = set()
        for det in detections:
            if not self.zone.contains(det) and not self.zone.has_exited(det):
                continue
            # One track serves at most one detection per frame, so two
            # nearby detections cannot both claim the same vehicle.
            track = self._match(det, exclude_ids=matched)
            if track is not None:
                matched.add(track.track_id)
            if track is None:
                if self.zone.contains(det):
                    track = self._new_track(det, frame_index)
                else:
                    continue
            track.last_detection = det
            if self.zone.has_exited(det):
                track.state = "exited"
                track.exited_frame = frame_index
                record = self._make_evidence(track, frame_index)
                # Prevent duplicate evidence for the same track.
                if not any(r["track_id"] == track.track_id for r in self.evidence_log):
                    self.evidence_log.append(record)
                    track.evidence = record
            updated.append(track)
        return updated

    def _make_evidence(self, track: VehicleTrack, frame_index: int) -> dict:
        violation = track.seatbelt_status == "not_worn"
        return {
            "track_id": track.track_id,
            "plate_number": track.plate,
            "plate_confidence": track.plate_confidence,
            "plate_source": track.plate_source,
            "seatbelt_status": track.seatbelt_status,
            "seatbelt_confidence": track.seatbelt_confidence,
            "violation": "seatbelt_not_worn" if violation else "none",
            "entered_frame": track.entered_frame,
            "exited_frame": track.exited_frame or frame_index,
            "zone": {"entry_x": self.zone.entry_x, "exit_x": self.zone.exit_x},
            "note": "Synthetic prototype evidence. Not for enforcement.",
        }

    def export_evidence(self, out_dir: str | Path) -> Path:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        path = out / "evidence.json"
        path.write_text(json.dumps(self.evidence_log, indent=2), encoding="utf-8")
        return path

    def sample_evidence(self) -> list[dict]:
        # Small deterministic sample for the web UI and API, no files needed.
        if self.evidence_log:
            return list(self.evidence_log)
        pipe = ViolationPipeline()
        frame = 0
        for step in range(60):
            dets = []
            for i, start in enumerate([40, 180, 320]):
                x = start + step * 22
                dets.append(Detection(x=x, y=260 + i * 90, w=150, h=80))
            pipe.process_frame(frame, dets)
            frame += 1
        return pipe.evidence_log
