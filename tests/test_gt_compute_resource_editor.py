import unittest
from scripts.gt_compute_resource_editor import verify_row
class Controls(unittest.TestCase):
    def row(self):
        return {"runId":"123-1-"+"a"*40,"unityVersion":"2021.3.45f2","phase":"complete",
        "guardVerified":True,"pairsAdmitted":6,"baselineNullLoads":6,"importedComputeAssets":6,
        "guidMatches":6,"localFileIdMatches":6,"exactPathLoads":6,"caseVariantLoads":6,
        "sameAssetLoads":6,"pairBytesUnchanged":6,"folderMetasGenerated":True,
        "targetsRemoved":True,"postRemovalNullLoads":6,"gamePlayerBuilt":False,
        "deviceTested":False,"dispatchExecuted":False}
    def test_pass(self):
        r=self.row();verify_row(r,r["runId"])
    def test_fail_closed(self):
        for k in ("guardVerified","caseVariantLoads","localFileIdMatches","postRemovalNullLoads","pairBytesUnchanged","folderMetasGenerated","dispatchExecuted"):
            r=self.row();r[k]=not r[k]
            with self.assertRaises(ValueError):verify_row(r,r["runId"])
    def test_wrong_run(self):
        with self.assertRaises(ValueError):verify_row(self.row(),"other")
    def test_extra_private_field(self):
        r=self.row();r["key"]="fixture"
        with self.assertRaises(ValueError):verify_row(r,r["runId"])
