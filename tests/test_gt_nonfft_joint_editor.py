import unittest
from scripts.gt_nonfft_joint_editor import verify_result,COUNTERS,FLAGS

RUN="1-1-"+"a"*40
def result():
    r=dict(runId=RUN,unityVersion="2021.3.45f2",phase="complete")
    r.update({k:22 for k in COUNTERS});r.update({k:i<4 for i,k in enumerate(FLAGS)})
    r.update(uniqueAdmitted=10,repeatedAdmitted=12,uniqueExact=10,repeatedExact=12,flagAdmitted=14,flagExact=14,
        route0Admitted=16,route1Admitted=5,route2Admitted=1,route0Exact=16,route1Exact=5,route2Exact=1)
    return r
class Controls(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(verify_result(result(),RUN)["workgroupExact"],22)
    def test_partial_observation(self):
        r=result();r.update(workgroupReturned=20,workgroupExact=20,uniqueExact=8,flagExact=13,route0Exact=14)
        self.assertEqual(verify_result(r,RUN)["workgroupExact"],20)
    def test_route_partition_rejected(self):
        r=result();r["route1Exact"]=4
        with self.assertRaises(ValueError):verify_result(r,RUN)
    def test_dispatch_rejected(self):
        r=result();r["dispatchExecuted"]=True
        with self.assertRaises(ValueError):verify_result(r,RUN)
    def test_flag_partition_rejected(self):
        r=result();r["flagExact"]=13
        with self.assertRaises(ValueError):verify_result(r,RUN)
