import unittest
from scripts.gt_nonfft_kernel_editor import validate,BOUNDS,FLAGS

class Controls(unittest.TestCase):
    def row(self):
        r=dict(runId="run",unityVersion="2021.3.45f2",phase="complete",**BOUNDS)
        r.update({k:k in FLAGS[:2] for k in FLAGS})
        return r
    def test_full(self):
        self.assertEqual(validate(self.row(),"run"),BOUNDS)
    def test_incomplete_api_is_valid_observation(self):
        r=self.row()
        for k in ("indexReturned","indexExactWorkgroup","hasTrue","findReturned","findInExpectedGroup",
                  "findGroupWorkgroupMatch","singletonFindExact","repeatedFindInExpectedGroup"):r[k]=0
        self.assertEqual(validate(r,"run")["indexReturned"],0)
    def test_incomplete_admission_rejected(self):
        r=self.row();r["guidMatches"]=7
        with self.assertRaises(ValueError):validate(r,"run")
    def test_wrong_partition_rejected(self):
        r=self.row();r["indexReturned"]=21
        with self.assertRaises(ValueError):validate(r,"run")
    def test_find_partition_rejected(self):
        r=self.row();r["repeatedFindInExpectedGroup"]=3
        with self.assertRaises(ValueError):validate(r,"run")
    def test_proof_claim_and_extra_rejected(self):
        r=self.row();r["dispatchExecuted"]=True
        with self.assertRaises(ValueError):validate(r,"run")
        r=self.row();r["privateIdentifier"]="fixture"
        with self.assertRaises(ValueError):validate(r,"run")
