import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.pipeline import Detection, MonitoringZone, VehicleTrack, SyntheticPlateReader, SyntheticSeatbeltChecker, ViolationPipeline, synthetic_plate
from app.synthetic import run_synthetic_scene


class TestPipeline(unittest.TestCase):
    def test_zone_contains_and_exit(self):
        zone = MonitoringZone(entry_x=180, exit_x=980)
        inside = Detection(x=400, y=300, w=150, h=80)
        outside = Detection(x=1100, y=300, w=150, h=80)
        self.assertTrue(zone.contains(inside))
        self.assertTrue(zone.has_exited(outside))
        self.assertFalse(zone.contains(outside))
        for bad in (None, "car", 42, object()):
            with self.assertRaisesRegex(ValueError, "must be a Detection"):
                zone.contains(bad)
            with self.assertRaisesRegex(ValueError, "must be a Detection"):
                zone.has_exited(bad)

    def test_tracker_assigns_unique_ids(self):
        pipe = ViolationPipeline()
        pipe.process_frame(0, [Detection(x=200, y=260, w=150, h=80), Detection(x=200, y=360, w=150, h=80)])
        self.assertEqual(len(pipe.tracks), 2)
        self.assertEqual(sorted(pipe.tracks.keys()), [1, 2])

    def test_exit_creates_linked_evidence(self):
        pipe = ViolationPipeline()
        # Vehicle 1 moves across and exits.
        for step in range(60):
            x = 100 + step * 22
            pipe.process_frame(step, [Detection(x=x, y=260, w=150, h=80)])
        self.assertTrue(len(pipe.evidence_log) >= 1)
        rec = pipe.evidence_log[0]
        self.assertIn("plate_number", rec)
        self.assertIn("seatbelt_status", rec)
        self.assertEqual(rec["track_id"], 1)
        self.assertTrue(rec["plate_number"])

    def test_synthetic_plate_deterministic_and_labelled(self):
        self.assertEqual(synthetic_plate(1), synthetic_plate(1))
        reader = SyntheticPlateReader()
        plate, conf, source = reader.read(7)
        self.assertEqual(source, "synthetic_fallback")
        self.assertTrue(0.5 <= conf <= 0.99)
        self.assertIn("-", plate)

    def test_synthetic_readers_reject_invalid_track_ids(self):
        reader = SyntheticPlateReader()
        checker = SyntheticSeatbeltChecker()
        for bad in (0, -1, True, 1.5, "1", None):
            with self.assertRaises(ValueError):
                synthetic_plate(bad)
            with self.assertRaises(ValueError):
                reader.read(bad)
            with self.assertRaises(ValueError):
                checker.check(bad)
        self.assertEqual(checker.check(3), ("not_worn", 0.88))
        self.assertEqual(checker.check(1)[0], "worn")

    def test_no_duplicate_evidence_for_same_track(self):
        pipe = ViolationPipeline()
        for step in range(70):
            x = 100 + step * 22
            pipe.process_frame(step, [Detection(x=x, y=260, w=150, h=80)])
        ids = [r["track_id"] for r in pipe.evidence_log]
        self.assertEqual(len(ids), len(set(ids)))

    def test_export_writes_json(self):
        pipe = ViolationPipeline()
        for step in range(60):
            x = 100 + step * 22
            pipe.process_frame(step, [Detection(x=x, y=260, w=150, h=80)])
        with tempfile.TemporaryDirectory() as td:
            out = pipe.export_evidence(td)
            data = json.loads(Path(out).read_text())
            self.assertEqual(data, pipe.evidence_log)

    def test_invalid_zone_and_detection_are_rejected(self):
        with self.assertRaises(ValueError):
            MonitoringZone(entry_x=900, exit_x=100)
        with self.assertRaises(ValueError):
            MonitoringZone(y_min=700, y_max=100)
        with self.assertRaises(ValueError):
            Detection(x=200, y=260, w=0, h=80)
        with self.assertRaises(ValueError):
            Detection(x=200, y=260, w=150, h=80, confidence=1.5)
        with self.assertRaises(ValueError):
            Detection(x=200, y=260, w=True, h=80)

    def test_one_track_matches_at_most_once_per_frame(self):
        pipe = ViolationPipeline()
        pipe.process_frame(0, [Detection(x=200, y=260, w=150, h=80)])
        updated = pipe.process_frame(1, [
            Detection(x=210, y=260, w=150, h=80),
            Detection(x=212, y=260, w=150, h=80),
        ])
        ids = [t.track_id for t in updated]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(pipe.tracks), 2)

    def test_process_frame_rejects_invalid_frame_index(self):
        pipe = ViolationPipeline()
        det = [Detection(x=200, y=260, w=150, h=80)]
        for bad in (True, 1.5, "3", None, -1):
            with self.assertRaises(ValueError):
                pipe.process_frame(bad, det)
        # Rejected calls must not advance or poison the pipeline state.
        pipe.process_frame(0, det)
        self.assertEqual(len(pipe.tracks), 1)

    def test_process_frame_rejects_decreasing_index_but_allows_equal(self):
        pipe = ViolationPipeline()
        det = [Detection(x=200, y=260, w=150, h=80)]
        pipe.process_frame(5, det)
        pipe.process_frame(5, det)  # equal is allowed
        with self.assertRaises(ValueError):
            pipe.process_frame(4, det)
        # The rejected rewind did not move the remembered index backwards.
        pipe.process_frame(5, det)
        pipe.process_frame(6, det)

    def test_process_frame_rejects_wrong_typed_detections_without_mutating(self):
        pipe = ViolationPipeline()
        good = Detection(x=200, y=260, w=150, h=80)
        for bad in (None, "cars", 7):
            with self.assertRaisesRegex(ValueError, "iterable of Detection"):
                pipe.process_frame(0, bad)
        with self.assertRaisesRegex(ValueError, "only Detection values"):
            pipe.process_frame(0, [good, "not-a-detection"])
        # Rejected frames created no tracks and did not advance the index.
        self.assertEqual(len(pipe.tracks), 0)
        pipe.process_frame(0, [good])
        self.assertEqual(len(pipe.tracks), 1)
        # An empty frame and a one-shot iterable still work.
        self.assertEqual(pipe.process_frame(1, []), [])
        updated = pipe.process_frame(2, iter([good]))
        self.assertEqual([t.track_id for t in updated], [1])

    def test_detection_rejects_blank_or_non_string_label(self):
        for bad in ("", "   ", 7, None):
            with self.assertRaisesRegex(ValueError, "label must be a nonempty string"):
                Detection(x=0, y=0, w=10, h=10, label=bad)
        det = Detection(x=0, y=0, w=10, h=10, label="truck")
        self.assertEqual(det.label, "truck")

    def test_vehicle_track_rejects_invalid_fields(self):
        good = VehicleTrack(track_id=1, plate="ABC-123", plate_confidence=0.9,
                            seatbelt_status="worn", entered_frame=3)
        self.assertEqual(good.track_id, 1)
        bad_kwargs = [
            {"track_id": 0}, {"track_id": True}, {"track_id": 1.5}, {"track_id": "1"},
            {"plate": 7}, {"plate_source": ""}, {"plate_source": "  "},
            {"seatbelt_status": "maybe"}, {"state": "parked"},
            {"plate_confidence": 1.5}, {"seatbelt_confidence": -0.1},
            {"plate_confidence": True}, {"seatbelt_confidence": "high"},
            {"entered_frame": -1}, {"entered_frame": 0.5},
            {"exited_frame": -1}, {"exited_frame": "9"},
            {"evidence": []}, {"last_detection": "car"},
        ]
        for kwargs in bad_kwargs:
            with self.assertRaises(ValueError):
                VehicleTrack(**{"track_id": 1, **kwargs})

    def test_vehicle_track_rejects_inconsistent_exit_state(self):
        with self.assertRaisesRegex(ValueError, "exited_frame is required"):
            VehicleTrack(track_id=1, state="exited", entered_frame=3)
        with self.assertRaisesRegex(ValueError, "must not be before entered_frame"):
            VehicleTrack(track_id=1, state="exited", entered_frame=3, exited_frame=2)
        with self.assertRaisesRegex(ValueError, "inside tracks must not have an exited_frame"):
            VehicleTrack(track_id=1, entered_frame=3, exited_frame=4)
        exited = VehicleTrack(track_id=1, state="exited", entered_frame=3, exited_frame=3)
        self.assertEqual(exited.exited_frame, 3)

    def test_pipeline_rejects_invalid_zone_and_readers(self):
        with self.assertRaisesRegex(ValueError, "zone must be a MonitoringZone"):
            ViolationPipeline(zone="zone")
        with self.assertRaisesRegex(ValueError, "zone must be a MonitoringZone"):
            ViolationPipeline(zone=0)
        with self.assertRaisesRegex(ValueError, "callable read"):
            ViolationPipeline(plate_reader=object())
        class BadReader:
            read = 42
        with self.assertRaisesRegex(ValueError, "callable read"):
            ViolationPipeline(plate_reader=BadReader())
        with self.assertRaisesRegex(ValueError, "callable check"):
            ViolationPipeline(seatbelt_checker=object())
        class FakePlateReader:
            def read(self, track_id):
                return ("FAKE-1", 0.5, "fake")
        class FakeSeatbeltChecker:
            def check(self, track_id):
                return ("worn", 0.5)
        pipe = ViolationPipeline(plate_reader=FakePlateReader(), seatbelt_checker=FakeSeatbeltChecker())
        self.assertEqual(pipe.plate_reader.read(1), ("FAKE-1", 0.5, "fake"))
        self.assertEqual(pipe.seatbelt_checker.check(1), ("worn", 0.5))
        self.assertIsInstance(pipe.zone, MonitoringZone)

    def test_run_synthetic_scene_rejects_invalid_frame_counts(self):
        for bad in (True, 1.5, "60", -1, None):
            with self.assertRaisesRegex(ValueError, "frames must be a nonnegative integer"):
                run_synthetic_scene(bad)
        empty = run_synthetic_scene(0)
        self.assertEqual(empty.tracks, {})
        self.assertEqual(empty.evidence_log, [])
        short = run_synthetic_scene(2)
        self.assertEqual(short.evidence_log, [])

    def test_sample_evidence_shape(self):
        pipe = ViolationPipeline()
        sample = pipe.sample_evidence()
        self.assertTrue(len(sample) >= 1)
        for rec in sample:
            self.assertIn("violation", rec)
            self.assertIn("note", rec)


if __name__ == "__main__":
    unittest.main()
