import unittest
from pathlib import Path
from tools.gt_fft_factory_dispatch.audit import patch,PATCHES

class BridgePatchTests(unittest.TestCase):
    def setUp(self):
        self.source=(Path(__file__).resolve().parents[1]/"gt_fft_original_dispatch"/"GTFFTOriginalDispatch.cs").read_text()
    def test_actual_authored_source(self):
        got=patch(self.source)
        self.assertIn("bridge.Create(shader,c.resolution,c.third,c.fourth",got)
        self.assertIn("ExecuteOriginalPair(t,asm,o,virtualSlot",got)
        self.assertNotIn("ctor.Invoke(new object[]{shader,c.resolution,c.third,c.fourth})",got)
    def test_missing_anchor(self):
        with self.assertRaises(ValueError):patch(self.source.replace(PATCHES[0][0],"",1))
    def test_duplicate_anchor(self):
        with self.assertRaises(ValueError):patch(self.source+"\n"+PATCHES[0][0])
    def test_double_patch(self):
        with self.assertRaises(ValueError):patch(patch(self.source))
