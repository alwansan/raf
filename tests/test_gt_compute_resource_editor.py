import unittest
from scripts.gt_compute_resource_editor import verify_row,verify_restart,FIRST_COUNTS,FIRST_DIAGNOSTIC,FIRST_FLAGS,SECOND_COUNTS,SECOND_FLAGS
class Controls(unittest.TestCase):
    run_id="123-1-"+"a"*40
    def row(self):
        return {"runId":self.run_id,"unityVersion":"2021.3.45f2","phase":"awaiting_restart",
                **{k:6 for k in FIRST_COUNTS},**{k:0 for k in FIRST_DIAGNOSTIC},
                **{k:k in FIRST_FLAGS[:3] for k in FIRST_FLAGS},"postRemovalExistingGuidMissing":6}
    def fresh(self):
        return {"runId":self.run_id,"unityVersion":"2021.3.45f2","phase":"complete",
                **{k:6 for k in SECOND_COUNTS},**{k:k in SECOND_FLAGS[:2] for k in SECOND_FLAGS}}
    def test_runner_callable(self):self.assertTrue(callable(self.run))
    def test_pass(self):verify_row(self.row(),self.run_id)
    def test_fail_closed(self):
        for k in ("guardVerified","caseVariantLoads","localFileIdMatches","postRemovalExistingGuidMissing","pairBytesUnchanged","folderMetasGenerated","dispatchExecuted"):
            r=self.row();r[k]=not r[k]
            with self.assertRaises(ValueError):verify_row(r,self.run_id)
    def test_wrong_run(self):
        with self.assertRaises(ValueError):verify_row(self.row(),"other")
    def test_extra_private_field(self):
        r=self.row();r["key"]="fixture"
        with self.assertRaises(ValueError):verify_row(r,self.run_id)
    def test_fresh_pass(self):verify_restart(self.fresh(),self.run_id)
    def test_fresh_all_gates(self):
        for k in SECOND_COUNTS+SECOND_FLAGS:
            r=self.fresh();r[k]=not r[k]
            with self.assertRaises(ValueError):verify_restart(r,self.run_id)
    def test_missing_fresh(self):
        with self.assertRaises(ValueError):verify_restart(None,self.run_id)
    def test_wrong_fresh_phase(self):
        r=self.fresh();r["phase"]="restart"
        with self.assertRaises(ValueError):verify_restart(r,self.run_id)
    def test_invalid_same_session_diagnostic(self):
        r=self.row();r["postRemovalGuidMissing"]=7
        with self.assertRaises(ValueError):verify_row(r,self.run_id)
