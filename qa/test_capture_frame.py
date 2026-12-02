import io
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from capture_frame import ATTEMPTS, capture_frame


def png(left, right):
    image = Image.new("RGB", (8, 8), left)
    image.paste(right, (4, 0, 8, 8))
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.wrong = png((73, 93, 146), (48, 48, 48))
        self.baseline = png((255, 0, 0), (0, 255, 0))
        self.tapped = png((0, 255, 0), (255, 0, 0))

    def run_frames(self, name, frames):
        stream = iter(frames)
        capture_frame(self.root, name, lambda: next(stream), pause=lambda _: None)

    def records(self, name):
        return [json.loads(x) for x in (self.root / f"{name}-capture-attempts.jsonl").read_text().splitlines()]

    def test_delayed_baseline(self):
        self.run_frames("baseline", [self.wrong, self.baseline])
        self.assertEqual([r["matched"] for r in self.records("baseline")], [False, True])
        self.assertEqual((self.root / "baseline-first-mismatch.png").read_bytes(), self.wrong)
        self.assertEqual((self.root / "baseline.png").read_bytes(), self.baseline)

    def test_tapped_cannot_accept_baseline(self):
        self.run_frames("tapped", [self.baseline, self.tapped])
        self.assertEqual([r["matched"] for r in self.records("tapped")], [False, True])

    def test_permanent_mismatch_fails(self):
        with self.assertRaises(RuntimeError):
            self.run_frames("baseline", [self.wrong] * ATTEMPTS)
        self.assertEqual(len(self.records("baseline")), ATTEMPTS)
        self.assertFalse(any(r["matched"] for r in self.records("baseline")))

    def test_invalid_png_fails_closed(self):
        with self.assertRaises(OSError):
            self.run_frames("baseline", [b"not png", self.baseline])
        self.assertEqual(self.records("baseline"), [])

    def test_capture_error_fails_closed(self):
        def fail():
            raise TimeoutError("mock capture error")
        with self.assertRaises(TimeoutError):
            capture_frame(self.root, "baseline", fail, pause=lambda _: None)
        self.assertEqual(self.records("baseline"), [])

    def test_thresholds_unchanged(self):
        boundary = png((200, 0, 0), (0, 255, 0))
        self.run_frames("baseline", [boundary, self.baseline])
        self.assertEqual([r["matched"] for r in self.records("baseline")], [False, True])


if __name__ == "__main__":
    unittest.main()
