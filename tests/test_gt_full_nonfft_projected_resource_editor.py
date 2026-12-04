import unittest
from scripts.gt_full_nonfft_projected_resource_editor import editor_results,COUNTS7,COUNTS10,COUNTS5,FLAGS,RESTART7,RESTART5
RUN="1-1-"+"a"*40
def fixture():
    common=dict(runId=RUN,unityVersion="2021.3.45f2",phase="complete")
    r=dict(common,**dict.fromkeys(COUNTS7,7),**dict.fromkeys(COUNTS10,10),**dict.fromkeys(COUNTS5,5),**dict.fromkeys(FLAGS,True),singletonExact=4,multiExact=6)
    z=dict(common,guardVerified=True,targetsAbsent=True,**dict.fromkeys(RESTART7,7),**dict.fromkeys(RESTART5,5))
    return r,z
class Controls(unittest.TestCase):
    def test_exact(self):
        r,z=fixture();self.assertEqual(editor_results(r,z,RUN)["sameImportedObject"],5)
    def test_missing_key(self):
        r,z=fixture();r["sourceKeyLoads"]=4
        with self.assertRaisesRegex(ValueError,"editor_count"):editor_results(r,z,RUN)
    def test_stale_resource(self):
        r,z=fixture();z["sourceKeyNull"]=4
        with self.assertRaisesRegex(ValueError,"editor_count"):editor_results(r,z,RUN)
    def test_wrong_run(self):
        r,z=fixture();z["runId"]="2-1-"+"b"*40
        with self.assertRaisesRegex(ValueError,"editor_phase"):editor_results(r,z,RUN)
    def test_extra_private_field(self):
        r,z=fixture();r["unexpected"]="private"
        with self.assertRaisesRegex(ValueError,"editor_schema"):editor_results(r,z,RUN)
