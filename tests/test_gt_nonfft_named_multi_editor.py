import unittest
from scripts.gt_nonfft_named_multi_editor import validate_metrics,validate
from scripts.gt_nonfft_singleton_editor import FLAGS

def fixture():
    return dict(runId="r",unityVersion="2021.3.45f2",phase="complete",admitted=18,imported=18,importerMatches=18,
        hasKernel=18,findIndexZero=18,workgroupReturned=16,workgroupExact=15,sourceUnchanged=18,
        uniqueAdmitted=6,repeatedAdmitted=12,uniqueExact=5,repeatedExact=10,**{k:i<4 for i,k in enumerate(FLAGS)})

class Controls(unittest.TestCase):
    def test_metrics(self):
        validate_metrics([60,56,12,0,44,44,44,44])
    def test_metric_mismatch(self):
        with self.assertRaises(ValueError):validate_metrics([60,56,12,0,44,44,43,44])
    def test_valid_partition(self):
        self.assertEqual(validate(fixture(),"r")["workgroupExact"],15)
    def test_wrong_repeated_population(self):
        r=fixture();r["repeatedAdmitted"]=11
        with self.assertRaises(ValueError):validate(r,"r")
    def test_wrong_exact_partition(self):
        r=fixture();r["repeatedExact"]=11
        with self.assertRaises(ValueError):validate(r,"r")
    def test_dispatch_rejected(self):
        r=fixture();r["dispatchExecuted"]=True
        with self.assertRaises(ValueError):validate(r,"r")
    def test_noninteger(self):
        r=fixture();r["uniqueExact"]=True
        with self.assertRaises(ValueError):validate(r,"r")
