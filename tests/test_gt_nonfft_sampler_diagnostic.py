import unittest
from scripts.gt_nonfft_sampler_diagnostic import partition,row

def diag(exact=False,mask=0,state=3):
    return dict(apiState=state,errors=int(bool(mask)),warnings=0,other=0,errorMask=mask,workgroupExact=exact)

def fixture():
    base=dict(pairs=3,pair_counts=[0,0,1,2],pair_category_order=["both_exact","only_A_exact","only_B_exact","neither_exact"])
    detail=dict(runId="r",positive=diag(True),negative=diag(False,1),rows=[diag(False,1),diag(True),diag(False,1),diag(False,2),diag(False,1),diag(False,128)])
    return detail,base

class Controls(unittest.TestCase):
    def test_calibrated(self):
        d,b=fixture();r=partition(d,b,"r")
        self.assertTrue(r["calibration_verified"])
        self.assertEqual(r["error_kind_presence"][0][1][0],3)
        self.assertEqual(r["error_kind_presence"][1][1],[0,1,0,0,0,0,0,1])
    def test_negative_not_detected(self):
        d,b=fixture();d["negative"]=diag(False)
        self.assertFalse(partition(d,b,"r")["calibration_verified"])
    def test_positive_error(self):
        d,b=fixture();d["positive"]=diag(True,2)
        self.assertFalse(partition(d,b,"r")["calibration_verified"])
    def test_api_unavailable(self):
        d,b=fixture();d["rows"][3]=diag(False,0,1)
        r=partition(d,b,"r")
        self.assertEqual(r["api_counts"][1][1][1],1)
    def test_pair_mismatch(self):
        d,b=fixture();b["pair_counts"]=[1,0,0,2]
        with self.assertRaises(ValueError):partition(d,b,"r")
    def test_bad_mask(self):
        d=diag(False);d["errorMask"]=1
        with self.assertRaises(ValueError):row(d)
