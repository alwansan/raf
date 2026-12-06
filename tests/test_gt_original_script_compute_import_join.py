"""Source-free authored fixtures: actual YAML/byte/meta/pin controls.
Editor receipts are synthetic, not evidence of Unity or original execution.
"""
import json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_original_script_compute_import_join as j
from test_gt_full_nonfft_projected_resource_editor import fixture as editor_fixture

def put(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(v if isinstance(v,bytes) else v.encode())
def write(p,v):put(p,json.dumps(v,sort_keys=True))
def read(p):return json.loads(p.read_text())
def pin(p):return list(j.fingerprint(p))
def meta(g):
    return ("fileFormatVersion: 2\nguid: "+g+"\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 7200000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()

class Controls(unittest.TestCase):
    def fixture(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name)
        a=SimpleNamespace(**{k:root/k for k in ("project","scratch","trace","script_result","resource_private","resource_state","resource_editor")},run="1-1-"+"a"*40,resource_outcome="success",restart_outcome="success")
        for p in (a.project,a.scratch,a.resource_private,a.resource_editor/"Assets"):p.mkdir(parents=True)
        g="a"*32;gs=[c*32 for c in "bcdef"]+["1a"*16,"2a"*16]
        target="Assets/Target.cs"
        put(a.project/target,b"synthetic script");put(a.project/(target+".meta"),b"synthetic meta")
        targets={v:f"Assets/Compute/c{i}.asset" for i,v in enumerate(gs)}
        objects=[]
        for i,(v,rel) in enumerate(targets.items()):
            put(a.project/rel,b"synthetic resource")
            raw=meta(v);put(a.project/(rel+".meta"),raw)
            f=str(i)+".compute";put(a.resource_private/f,b"authored compute "+str(i).encode())
            put(a.resource_private/(f+".meta"),j.importer_meta(raw,v))
            objects.append(dict(file=f,guid=v,target=f"c{i}.compute",sha=pin(a.resource_private/f)[1],
                 metaSha=pin(a.resource_private/(f+".meta"))[1],kernels=["k0","k1"] if i<3 else ["k0"],
                 keyJoined=i<5,sourceKey=f"key{i}" if i<5 else "",exportedKey=f"Key{i}" if i<5 else ""))
        rows=[]
        for i in range(3):
            rel=f"Assets/Scene{i}.unity";s="%YAML 1.1\n"
            for n in range(i*3,i*3+3):
                s+=f"--- !u!114 &{n+1}\nMonoBehaviour:\n  m_Script: {{fileID: 11500000, guid: {g}, type: 3}}\n  f{n}: {{fileID: 7200000, guid: {gs[0]}, type: 2}}\n"
            put(a.project/rel,s)
            h=j.header_census(a.project/rel,set(targets))
            rr=j.script_rows(a.project/rel,j.scene_rows(a.project/rel,set(targets),2,max_documents=h["headers"]),set(targets))
            rows.extend(dict(r,scene_rel=rel) for r in rr)
        q=dict(runId=a.run,guid=g,path=target,fields=[v["field"] for v in rows])
        write(a.trace,{"authored":"trace"})
        files={v.relative_to(a.project).as_posix():pin(v) for v in a.project.rglob("*") if v.is_file()}
        cap=dict(run=a.run,query=q,rows=rows,targets=targets,files=files,trace_pin=pin(a.trace))
        write(a.scratch/"gt-private-scene-destination-join.json",cap)
        write(a.script_result,j.prior())
        write(a.resource_private/"query.json",{"objects":objects})
        inputs={p.name:pin(p) for p in a.resource_private.iterdir()}
        write(a.resource_state,dict(run=a.run,inputs=inputs))
        r,z=editor_fixture()
        write(a.resource_private/"result.json",r);write(a.resource_private/"cleanup-result.json",z)
        put(a.resource_private/"editor-output-private",a.run)
        return a
    def reject(self,a,stage):
        self.assertEqual(j.observe(a),dict(status="INCONCLUSIVE_SAME_EXPORT_SCRIPT_COMPUTE_IMPORT_REMAP_JOIN",
             failure_stage=stage,production=False,device=False,XAPK=False))
    def repin(self,a,n):
        s=read(a.resource_state);s["inputs"][n]=pin(a.resource_private/n);write(a.resource_state,s)
    def edit_query(self,a,fn):
        p=a.resource_private/"query.json";q=read(p);fn(q["objects"]);write(p,q);self.repin(a,p.name)
    def test_exact_join_and_original_unchanged(self):
        a=self.fixture();q=j.observe(a)
        self.assertEqual(q["exact_type2_to_type3_bytes"],9)
        self.assertEqual(q["exact_type3_script_and_field_rows"],9)
        self.assertFalse(q["scene_loaded"]);self.assertFalse(q["original_runtime_binding_verified"])
        self.assertFalse(any(a.scratch.glob("gt-compute-join-*")))
        p=read(a.scratch/"gt-private-scene-destination-join.json")
        self.assertTrue(all(pin(a.project/k)==v for k,v in p["files"].items()))
    def test_wrong_run(self):
        a=self.fixture();s=read(a.resource_state);s["run"]="private";write(a.resource_state,s);self.reject(a,"resource_state")
    def test_capture_pin(self):
        a=self.fixture();put(a.project/"Assets/Target.cs",b"changed");self.reject(a,"capture")
    def test_trace_pin(self):
        a=self.fixture();put(a.trace,b"changed");self.reject(a,"capture")
    def test_script_receipt_drift(self):
        a=self.fixture();q=read(a.script_result);q["scene_pointer_replayed_rows"]=8;write(a.script_result,q);self.reject(a,"script_receipt")
    def test_resource_pin_drift(self):
        a=self.fixture();put(a.resource_private/"0.compute",b"changed");self.reject(a,"resource_state")
    def test_duplicate_guid(self):
        a=self.fixture();self.edit_query(a,lambda rows:rows[1].update(guid=rows[0]["guid"]));self.reject(a,"resource_query")
    def test_wrong_target(self):
        a=self.fixture();self.edit_query(a,lambda rows:rows[0].update(target="other.compute"));self.reject(a,"resource_query")
    def test_wrong_candidate_digest(self):
        a=self.fixture();self.edit_query(a,lambda rows:rows[0].update(sha="0"*64));self.reject(a,"resource_query")
    def test_wrong_meta_even_if_repinned(self):
        a=self.fixture();p=a.resource_private/"0.compute.meta";put(p,p.read_bytes()+b"# different\n");self.repin(a,p.name)
        self.edit_query(a,lambda rows:rows[0].update(metaSha=pin(p)[1]));self.reject(a,"resource_query")
    def test_key_partition(self):
        a=self.fixture();self.edit_query(a,lambda rows:rows[0].update(keyJoined=False,sourceKey="",exportedKey=""));self.reject(a,"resource_query")
    def test_editor_import_failure(self):
        a=self.fixture();p=a.resource_private/"result.json";q=read(p);q["localFileIdMatches"]=6;write(p,q);self.reject(a,"resource_editor")
    def test_editor_restart_stale(self):
        a=self.fixture();p=a.resource_private/"cleanup-result.json";q=read(p);q["assetDatabaseNull"]=6;write(p,q);self.reject(a,"resource_editor")
    def test_editor_asset_still_present(self):
        a=self.fixture();put(a.resource_editor/"Assets/Stale.compute",b"stale");self.reject(a,"resource_editor")
    def test_editor_wrong_outcome(self):
        a=self.fixture();a.resource_outcome="failure";self.reject(a,"resource_editor")
    def test_scene_tuple_drift_even_if_repinned(self):
        a=self.fixture();p=a.scratch/"gt-private-scene-destination-join.json";q=read(p);rel=q["rows"][0]["scene_rel"]
        f=a.project/rel;put(f,f.read_text().replace("  f0:","  other:"));q["files"][rel]=pin(f);write(p,q);self.reject(a,"scene_remap")

if __name__=="__main__":unittest.main()
