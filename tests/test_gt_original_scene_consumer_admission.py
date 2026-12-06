"""Source-free controls for the static dependency census, not Unity proof."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_original_scene_consumer_admission as a
from scripts import gt_original_script_compute_import_join as j
from test_gt_original_script_compute_import_join import Controls as Earlier

SCRIPT="a"*32
TARGET="b"*32
OTHER="c"*32
EXTERNAL="d"*32
def doc(i,owner=None,extra="",stripped=False):
    if owner is None:owner=100+i
    return (f"--- !u!114 &{i}"+(" stripped" if stripped else "")+"\nMonoBehaviour:\n"
        f"  m_GameObject: {{fileID: {owner}}}\n"
        f"  m_Script: {{fileID: 11500000, guid: {SCRIPT}, type: 3}}\n"
        f"  f{i}: {{fileID: 7200000, guid: {TARGET}, type: 2}}\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"+extra)
def go(i,component=None,kind=1,stripped=False):
    if component is None:component=i-100
    return (f"--- !u!{kind} &{i}"+(" stripped" if stripped else "")+
            f"\nGameObject:\n  m_Component:\n  - component: {{fileID: {component}}}\n")
def row(i):
    return dict(scene_local_id=i,field=f"f{i}",field_path=["MonoBehaviour",f"f{i}"],
                field_shape="direct",target_guid=TARGET,script_pointer=[SCRIPT,11500000,3])
class Admission(unittest.TestCase):
    def path(self,text):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        p=Path(t.name)/"authored.unity";p.write_text("%YAML 1.1\n"+text,encoding="utf-8")
        return p
    def check(self,text,rows=None):
        p=self.path(text);old=p.read_bytes()
        r=a.census_scene(p,rows or [row(1)],{TARGET:"unused",OTHER:"unused"},SCRIPT)
        self.assertEqual(p.read_bytes(),old)
        return r
    def reject(self,text,rows=None):
        with self.assertRaises(ValueError):self.check(text,rows)
    def test_minimal(self):
        r=self.check(doc(1)+go(101))
        self.assertEqual(r["pointer_partition"],[1,1,0,1,1,0])
        self.assertEqual(r["owner_partition"],[0,0,0,0,1])
        self.assertEqual(r["minimal_direct_dependency_candidates"],1)
    def test_other_external(self):
        r=self.check(doc(1,extra=f"  unknown: {{fileID: 42, guid: {EXTERNAL}, type: 3}}\n")+go(101))
        self.assertEqual(r["documents_with_other_external"],1)
        self.assertEqual(r["minimal_direct_dependency_candidates"],0)
    def test_other_local(self):
        r=self.check(doc(1,extra="  more: [{fileID: 102}, {fileID: 999}]\n")+go(101)+go(102))
        self.assertEqual(r["local_link_partition"],[2,1])
        self.assertEqual(r["documents_with_other_local"],1)
        self.assertEqual(r["minimal_direct_dependency_candidates"],0)
    def test_owner_missing(self):
        self.assertEqual(self.check(doc(1))["owner_partition"],[1,0,0,0,0])
    def test_owner_wrong_class(self):
        self.assertEqual(self.check(doc(1)+go(101,kind=4))["owner_partition"],[0,1,0,0,0])
    def test_owner_stripped(self):
        self.assertEqual(self.check(doc(1)+go(101,stripped=True))["owner_partition"],[0,0,1,0,0])
    def test_owner_backlink_missing(self):
        r=self.check(doc(1)+go(101,component=99))
        self.assertEqual(r["owner_partition"],[0,0,0,1,0])
        self.assertEqual(r["minimal_direct_dependency_candidates"],0)
    def test_stripped_consumer(self):
        r=self.check(doc(1,stripped=True)+go(101))
        self.assertEqual(r["stripped_consumers"],1)
        self.assertEqual(r["minimal_direct_dependency_candidates"],0)
    def test_multiple_documents(self):
        r=self.check(doc(1)+doc(2)+go(101)+go(102),[row(1),row(2)])
        self.assertEqual(r["documents"],2);self.assertEqual(r["reference_rows"],2)
    def test_multiple_fields_one_doc(self):
        r2=dict(row(1),field="second",field_path=["MonoBehaviour","second"])
        r=self.check(doc(1,extra=f"  second: {{fileID: 7200000, guid: {TARGET}, type: 2}}\n")+go(101),[row(1),r2])
        self.assertEqual(r["documents"],1);self.assertEqual(r["reference_rows"],2)
    def test_duplicate_header(self):
        self.reject(doc(1)+go(101)+go(101))
    def test_wrong_type(self):
        self.reject(doc(1).replace("type: 2","type: 3")+go(101))
    def test_missing_selected(self):
        self.reject(doc(2)+go(102))
    def test_extra_target_pointer(self):
        self.reject(doc(1,extra=f"  surprise: {{fileID: 7200000, guid: {OTHER}, type: 2}}\n")+go(101))
    def test_malformed_pointer(self):
        self.reject(doc(1,extra="  malformed: {fileID: 4, type: 3}\n")+go(101))
    def test_wrong_script(self):
        self.reject(doc(1).replace(SCRIPT,EXTERNAL)+go(101))
    def test_owner_external(self):
        self.reject(doc(1).replace("{fileID: 101}",f"{{fileID: 101, guid: {EXTERNAL}, type: 3}}")+go(101))
    def test_duplicate_owner_component(self):
        self.reject(doc(1)+go(101)+"  - component: {fileID: 1}\n")
    def test_duplicate_field(self):
        self.reject(doc(1,extra="  m_GameObject: {fileID: 101}\n")+go(101))
    def test_yaml_anchor(self):
        self.reject(doc(1,extra="  bad: &x 1\n")+go(101))
    def test_bound(self):
        self.reject(doc(1,extra="  oversized: "+"x"*(a.LIMIT+1)+"\n")+go(101))
    def fixture(self):
        f=Earlier.fixture(self)
        cap=f.scratch/"gt-private-scene-destination-join.json"
        p=json.loads(cap.read_text());rows=p["rows"];guid=p["query"]["guid"]
        for rel in sorted({r["scene_rel"] for r in rows}):
            src=f.project/rel;old=src.read_text()
            # The authored predecessor uses component IDs n+1 and field f{n}.
            for r in (r for r in rows if r["scene_rel"]==rel):
                local=r["scene_local_id"];owner=1000+local
                head=f"--- !u!114 &{local}\nMonoBehaviour:\n"
                self.assertEqual(old.count(head),1)
                old=old.replace(head,head+f"  m_GameObject: {{fileID: {owner}}}\n",1)
                old+=go(owner,component=local)
            src.write_text(old);p["files"][rel]=list(j.fingerprint(src))
        cap.write_text(json.dumps(p,sort_keys=True));return f
    def test_combined_capture_replay(self):
        f=self.fixture();q=a.observe(f)
        self.assertEqual(q["status"],"OBSERVED_ORIGINAL_SCENE_CONSUMER_DEPENDENCY_ADMISSION_CENSUS")
        self.assertEqual(q["reference_rows"],9)
        self.assertEqual([x["owner_partition"] for x in q["scene_aggregates"]],[[0,0,0,0,3]]*3)
        self.assertFalse(q["projection_authorized"]);self.assertFalse(q["original_scene_loaded"])
    def test_capture_drift(self):
        f=self.fixture();p=next(f.project.glob("Assets/*.unity"));p.write_bytes(p.read_bytes()+b"\n")
        self.assertEqual(a.observe(f)["failure_stage"],"capture")
if __name__=="__main__":unittest.main()
