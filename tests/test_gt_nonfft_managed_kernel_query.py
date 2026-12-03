import unittest
from scripts.gt_nonfft_managed_kernel_query import partition,admit,PINS,FFT
def fixture():
    return {k:[str(i) for i in range(n)] if n!=12 else [str(i//3) for i in range(n)] for k,(_,n) in PINS.items()}
class Controls(unittest.TestCase):
    def test_partition(self):
        rows=partition(fixture());self.assertEqual(sum(r["category"]==1 for r in rows),10);self.assertEqual(sum(r["category"]==2 for r in rows),4)
        self.assertEqual([r["ordinals"] for r in rows if r["category"]==2],[[0,1,2],[3,4,5],[6,7,8],[9,10,11]])
    def test_missing(self):
        d=fixture();d.pop(FFT)
        with self.assertRaises(ValueError):partition(d)
    def test_bad_name(self):
        d=fixture();d[FFT][0]="bad\n"
        with self.assertRaises(ValueError):partition(d)
    def test_invalid_repeat(self):
        d=fixture();k=next(k for k,v in PINS.items() if v[1]==12);d[k]=["same"]*12
        with self.assertRaises(ValueError):partition(d)
    def test_wrong_receipt(self):
        with self.assertRaises(ValueError):admit({"actual_run":0})
