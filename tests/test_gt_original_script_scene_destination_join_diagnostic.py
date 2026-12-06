"""Authored-only G4 controls. Unity verifier is stubbed, actual YAML/pins are not."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts import gt_original_script_scene_destination_join as old
from scripts import gt_original_script_scene_destination_join_diagnostic as new

def put(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data if isinstance(data,bytes) else data.encode())
def write(p,q):put(p,json.dumps(q,sort_keys=True))
def read(p):return json.loads(p.read_text())
def pin(p):return list(old.fingerprint(p))

class Controls(unittest.TestCase):
    def fixture(self,same=False):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        root=Path(t.name)
        a=SimpleNamespace(**{k:root/k for k in ("source","project","stage","private","backup","scratch","trace","suffix")},run="1-1-"+"a"*40,outcome="success")
        for p in (a.project,a.stage,a.private,a.scratch,a.backup/"private"):p.mkdir(parents=True)
        b=a.backup/"private"
        target="Assets/Target.cs";edit=target if same else "Assets/Other.cs"
        for rel in {target,edit}:
            put(a.project/rel,("original "+rel).encode());put(a.project/(rel+".meta"),b"synthetic meta")
        g="a"*32;gs=[c*32 for c in "bcdef01"]
        targets={x:"Assets/Compute/c"+str(i)+".asset" for i,x in enumerate(gs)}
        for rel in targets.values():
            put(a.project/rel,b"authored resource");put(a.project/(rel+".meta"),b"authored meta")
        rows=[]
        for i in range(3):
            rel=f"Assets/Scene{i}.unity"
            s="%YAML 1.1\n"
            for j in range(3):
                n=3*i+j
                s+=f"--- !u!114 &{n+1}\nMonoBehaviour:\n  m_Script: {{fileID: 11500000, guid: {g}, type: 3}}\n  f{n}: {{fileID: 7200000, guid: {gs[0]}, type: 2}}\n"
            put(a.project/rel,s)
            h=old.header_census(a.project/rel,set(targets))
            rr=old.script_rows(a.project/rel,old.scene_rows(a.project/rel,set(targets),2,max_documents=h["headers"]),set(targets))
            rows.extend(dict(v,scene_rel=rel) for v in rr)
        q=dict(runId=a.run,path=target,sha=pin(a.project/target)[1],metaSha=pin(a.project/(target+".meta"))[1],assembly="Assembly-CSharp",guid=g,fullName="Synthetic.Target",fields=[v["field"] for v in rows])
        tr=dict(schema_version=1,export_instance="a"*32,objects=[dict(export=dict(file_id=7200000,guid=gs[0],type=2),class_id=72,exportable=True)])
        write(a.trace,tr)
        inp={rel:pin(a.project/rel) for rel in {target,edit,target+".meta",edit+".meta"}}
        write(a.private/"query.json",q)
        st=dict(run=a.run,query_pin=pin(a.private/"query.json"),inputs=inp)
        write(a.private/"stage-state.json",st)
        before=({p.relative_to(a.project).as_posix():old.fingerprint(p) for p in a.project.rglob("*") if p.is_file()}, {})
        receipt=dict(tools_full_exact_named_pointer_rows=9,tools_full_phase_counts=[0]*11+[9],original_consumer_join_categories=[0,0,0,0,9],original_consumer_named_field_categories=[9,0,0,0,0])
        old.capture(a,rows,[dict(v,source_owner="synthetic",source_path_id=1) for v in rows],("Assembly-CSharp.dll","Synthetic","Target"),targets,before,tr,receipt)
        (a.private/"query.json").rename(b/"query.json");(a.private/"stage-state.json").rename(b/"stage-state.json")
        for rel in inp:put(a.stage/rel,(a.project/rel).read_bytes())
        put(b/"surgical-candidate.cs",b"authored changed candidate");put(a.stage/edit,b"authored changed candidate")
        trial=dict(q,sha=pin(a.stage/target)[1]);write(a.private/"query.json",trial)
        write(a.private/"trial-state.json",dict(run=a.run,path=edit,edits=2,baseline_query_unchanged=True,original_pin=inp[edit],trial_pin=pin(a.stage/edit),trial_query_pin=pin(a.private/"query.json")))
        dll=a.stage/"Library/ScriptAssemblies/Assembly-CSharp.dll";put(dll,b"authored assembly placeholder")
        size,digest=pin(dll);write(a.private/"compiled-assembly-pin.json",dict(runId=a.run,bytes=size,sha256=digest))
        write(a.suffix,old.prior())
        return a,q,edit
    def observe(self,a,editor=True):
        result=dict(trial_script_identity_observed=editor,editor_flags=[True]*13,editor_counts=[9]*4,trial_code_and_meta_pins_exact=True)
        with patch.object(new,"verify_trial",return_value=result):return new.observe(a)
    def reject(self,a,stage,editor=True):
        q=self.observe(a,editor)
        self.assertEqual(q,dict(status="INCONCLUSIVE_SAME_EXPORT_SCENE_DESTINATION_SCRIPT_TUPLE_JOIN",failure_stage=stage,production=False,device=False,XAPK=False))
    def trial_change(self,a,**changes):
        p=a.private/"query.json";q=read(p);q.update(changes);write(p,q)
        p2=a.private/"trial-state.json";t=read(p2);t["trial_query_pin"]=pin(p);write(p2,t)
    def test_same_file_full_join(self):
        a,q,e=self.fixture(True);self.assertEqual(new.query_join(a,q),1)
        self.assertEqual(self.observe(a)["scene_pointer_replayed_rows"],9)
    def test_separate_file_full_join_and_old_false_rejection(self):
        a,q,e=self.fixture();self.assertEqual(new.query_join(a,q),2)
        with self.assertRaisesRegex(ValueError,"^join_trial_query$"):old.actual(a)
        self.assertEqual(self.observe(a)["exact_compiled_script_tuple_rows"],9)
    def test_same_file_unchanged_sha_rejected(self):
        a,q,e=self.fixture(True);self.trial_change(a,sha=q["sha"]);self.reject(a,"trial_query")
    def test_separate_file_changed_sha_rejected(self):
        a,q,e=self.fixture();self.trial_change(a,sha=pin(a.stage/e)[1]);self.reject(a,"trial_query")
    def test_nonsha_query_change_rejected(self):
        a,q,e=self.fixture();self.trial_change(a,fullName="PRIVATE_SENTINEL");self.reject(a,"trial_query")
    def test_staged_edit_drift_rejected(self):
        a,q,e=self.fixture();put(a.stage/e,b"private changed");self.reject(a,"trial_query")
    def test_staged_target_drift_rejected(self):
        a,q,e=self.fixture();put(a.stage/q["path"],b"private changed");self.reject(a,"trial_query")
    def test_staged_meta_drift_rejected(self):
        a,q,e=self.fixture();put(a.stage/(e+".meta"),b"private changed");self.reject(a,"trial_query")
    def test_candidate_drift_rejected(self):
        a,q,e=self.fixture();put(a.backup/"private/surgical-candidate.cs",b"private changed");self.reject(a,"trial_query")
    def test_trial_run_rejected(self):
        a,q,e=self.fixture();p=a.private/"trial-state.json";t=read(p);t["run"]="PRIVATE_SENTINEL";write(p,t);self.reject(a,"trial_query")
    def test_missing_capture(self):
        a,q,e=self.fixture();(a.scratch/"gt-private-scene-destination-join.json").unlink();self.reject(a,"capture")
    def test_capture_rows_rejected(self):
        a,q,e=self.fixture();p=a.scratch/"gt-private-scene-destination-join.json";t=read(p);t["rows"].pop();write(p,t);self.reject(a,"row_partition")
    def test_export_pin_drift(self):
        a,q,e=self.fixture();put(a.project/q["path"],b"private changed");self.reject(a,"export_pins")
    def test_trace_drift(self):
        a,q,e=self.fixture();put(a.trace,b"private changed");self.reject(a,"trace_pin")
    def test_editor_failure(self):
        a,q,e=self.fixture();self.reject(a,"editor",False)
    def test_loaded_pin_drift(self):
        a,q,e=self.fixture();put(a.stage/"Library/ScriptAssemblies/Assembly-CSharp.dll",b"private changed");self.reject(a,"loaded_assembly")
    def test_suffix_drift(self):
        a,q,e=self.fixture();write(a.suffix,{"secret":"PRIVATE_SENTINEL"});self.reject(a,"suffix")
    def test_replayed_scene_different_despite_repin(self):
        a,q,e=self.fixture();p=a.scratch/"gt-private-scene-destination-join.json";t=read(p)
        rel=t["rows"][0]["scene_rel"];s=a.project/rel
        put(s,s.read_text().replace("  f0:","  privateOther:"));t["files"][rel]=pin(s);write(p,t);self.reject(a,"scene_replay")

if __name__=="__main__":unittest.main()
