from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from io import BytesIO
import os
import tempfile
import unittest

import raft_smolv_sources as sources


def failure(code):
    return HTTPError("fixture", code, "fixture", {}, None)


class SourceChecks(unittest.TestCase):
    def test_offline_stages_and_failures(self):
        cache = Path(os.environ["RUNNER_TEMP"]) / ("raft-smolv-" + sources.REV)
        originals = sources.read_pair(cache)
        name = "smolv.cpp"
        with patch.object(sources.time, "sleep"), patch.object(sources.request, "urlopen") as get:
            get.side_effect = [failure(503), BytesIO(originals[name])]
            self.assertEqual(sources.fetch(name), originals[name])
            self.assertEqual(get.call_count, 2)
            get.reset_mock()
            get.side_effect = failure(503)
            with self.assertRaises(HTTPError):
                sources.fetch(name)
            self.assertEqual(get.call_count, 5)
            get.reset_mock()
            get.side_effect = failure(404)
            with self.assertRaises(HTTPError):
                sources.fetch(name)
            self.assertEqual(get.call_count, 1)
            get.reset_mock()
            get.side_effect = AssertionError("unexpected network")
            sources.prepare(cache)
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                for i in range(20):
                    dest = root / str(i)
                    dest.mkdir()
                    sources.stage(cache, dest)
                    self.assertEqual(sources.read_pair(dest), originals)
                (dest / "smolv.h").write_bytes(b"corrupt")
                with self.assertRaises(ValueError):
                    sources.stage(dest, root)
                self.assertFalse((root / name).exists())
                get.assert_not_called()
                get.side_effect = [BytesIO(originals[name]), BytesIO(b"bad")]
                with self.assertRaises(ValueError):
                    sources.prepare(root / "broken")
                self.assertFalse((root / "broken").exists())

    def test_wiring(self):
        text = Path(".github/workflows/raft-unity-editor-android-import.yml").read_text()
        self.assertEqual(text.count("raft_smolv_sources.py --prepare"), 1)
        self.assertEqual(text.count('raft_smolv_sources.py "$work"'), 9)
        self.assertEqual(text.count('raft_smolv_sources.py "$smolv"'), 11)
        self.assertNotIn("$upstream/smolv", text)
        self.assertEqual(text.count("scripts/gt_decode_smolv.cpp"), 20)


if __name__ == "__main__":
    unittest.main()
