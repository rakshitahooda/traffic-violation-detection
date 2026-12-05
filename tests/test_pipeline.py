import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.pipeline import Detection, MonitoringZone, SyntheticPlateReader, ViolationPipeline, synthetic_plate


class TestPipeline(unittest.TestCase):
    def test_zone_contains_and_exit(self):
        zone = MonitoringZone(entry_x=180, exit_x=980)
        inside = Detection(x=400, y=300, w=150, h=80)
        outside = Detection(x=1100, y=300, w=150, h=80)
        self.assertTrue(zone.contains(inside))
        self.assertTrue(zone.has_exited(outside))
        self.assertFalse(zone.contains(outside))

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

    def test_sample_evidence_shape(self):
        pipe = ViolationPipeline()
        sample = pipe.sample_evidence()
        self.assertTrue(len(sample) >= 1)
        for rec in sample:
            self.assertIn("violation", rec)
            self.assertIn("note", rec)


if __name__ == "__main__":
    unittest.main()
