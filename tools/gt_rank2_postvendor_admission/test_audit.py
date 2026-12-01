import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tools.gt_rank2_postvendor_admission import audit as a

def refs():
    return dict(shared_source_texenv_plan_exact=True,shared_source_texenv_occurrences=42,typed_importer_pptrs=57,
        additional_typed_occurrences=15,additional_distinct_targets=12,additional_consumer_source_status={"source_texenv_exact":15},
        unclassified_ascii_occurrences=0,own_meta_declarations=42)
class Controls(unittest.TestCase):
    def test_history(self):
        self.assertEqual(a.history()["candidate_sha256"],a.bundle.DIAGNOSTIC_SHA)
    def test_reject_bad_admission(self):
        h=json.loads(a.HISTORY.read_text())
        for k,v in (("editor_error_count",1),("used_keyword_flag_mismatches",1),("fragment_routes_by_pass",[8,13,8,3]),("candidate_sha256","0"*64)):
            bad=copy.deepcopy(h);bad["actual_report"][k]=v
            with self.assertRaisesRegex(ValueError,"android_bundle_history"):a.validate_history(bad)
    def test_consumer_closure(self):a.consumer_scope(refs())
    def test_consumer_drift(self):
        for k,v in (("typed_importer_pptrs",56),("additional_typed_occurrences",14),("unclassified_ascii_occurrences",1),("additional_consumer_source_status",{"unresolved":15})):
            r=refs();r[k]=v
            with self.assertRaisesRegex(ValueError,"consumer_scope_drift"):a.consumer_scope(r)
    def test_snapshot_changed_only_target(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);assets=p/"Assets";assets.mkdir()
            target=assets/"a.shader";other=assets/"b.mat"
            target.write_bytes(b"A");other.write_bytes(b"B")
            snapshot={target:a.digest(b"A"),other:a.digest(b"B")}
            a.check_snapshot(p,snapshot);target.write_bytes(b"C")
            a.check_snapshot(p,snapshot,(target,a.digest(b"C")))
            other.write_bytes(b"X")
            with self.assertRaisesRegex(ValueError,"protected_file_bytes"):a.check_snapshot(p,snapshot,(target,a.digest(b"C")))
    def test_snapshot_new_file_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);assets=p/"Assets";assets.mkdir();f=assets/"a";f.write_bytes(b"a")
            snap={f:a.digest(b"a")};(assets/"b").write_bytes(b"b")
            with self.assertRaisesRegex(ValueError,"protected_file_population"):a.check_snapshot(p,snap)
    def test_fanout_delta_and_scope(self):
        before=dict(material_documents=500,renderer_documents=1000,dummy_shader_guid_targets=2,counts=dict(material_dummy=495,slot_dummy=3263,renderer_slots=4000))
        after=copy.deepcopy(before);after["dummy_shader_guid_targets"]=1;after["counts"].update(material_dummy=481,slot_dummy=3009)
        group=dict(material_documents=14,renderer_slots=254,scene_slots=121,prefab_slots=133,other_slots=0,renderer_objects=92)
        other=dict(group);a.fanout_delta(before,[("selected",group),("other",other)],after,[("other",other)],"selected")
        after["counts"]["slot_dummy"]=3010
        with self.assertRaisesRegex(ValueError,"consumer_fanout_delta"):
            a.fanout_delta(before,[("selected",group),("other",other)],after,[("other",other)],"selected")
if __name__=="__main__":unittest.main()
