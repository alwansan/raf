"""All inputs are authored bytes; actual Unity/source callbacks are not run."""
import json,tempfile,unittest,copy
from pathlib import Path
import terrain_cohort_binary as binary
from test_terrain_cohort_binary import fixture
import terrain_cohort_post_editor as post
def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);return binary.sha(b)
def make(root):
    priv=root/"priv";proj=root/"project";priv.mkdir();proj.mkdir()
    m=fixture();protected={}
    for key,ext,field,prefix in (("terrains",".asset","before","d"),("textures",".png","png","t")):
        for row in m[key]:
            i=row["index"];rel=f"Assets/{prefix}{i:02d}"+ext
            a=write(proj/rel,f"{key}:{i}".encode());b=write(proj/(rel+".meta"),f"{key}:{i}:meta".encode())
            row[field]={"sha256":a};row["meta"]={"sha256":b};protected[rel]=a;protected[rel+".meta"]=b
    raw=json.dumps(m).encode();(priv/"input.json").write_bytes(raw)
    (priv/"editor-output-private").write_text(m["run_id"])
    (priv/"protected.json").write_text(json.dumps(protected))
    r=dict(status="OBSERVED_EDITOR_PUBLIC_COHORT_ABA",phase="complete",failure_category="",run_id=m["run_id"],
        input_sha256=binary.sha(raw),private_guard=True,rollback_attempted=True,rollback_bytes_exact=True,
        backend="Vulkan",unity_version="2021.3.45f2",public_setter_used=False,device=False,production_integration=False,
        XAPK=False,full_dependency_closure_proven=False,baseline_links=196,candidate_links=196,restored_links=196,
        native_storage_exact=6,restored_textures=13)
    for phase in binary.PHASES:
        r[phase]=[]
        for i in range(33):
            b=f"{phase}:{i}".encode();name=f"{phase}_d{i:02d}.terrain.bytes"
            h=write(priv/name,b);r[phase].append(dict(index=i,blob=name,bytes=len(b),sha256=h))
    (priv/"editor-cohort-raw.json").write_text(json.dumps(r))
    return priv,proj,m,r,protected
class Controls(unittest.TestCase):
    def test_complete(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,_=make(Path(td));calls=[]
            out=post.finalize(p,q,m["run_id"],lambda:calls.append("owners"),lambda *_:True)
            self.assertEqual(calls,["owners"]);self.assertEqual(out["protected_export_files"],92)
            self.assertFalse(out["binary_order_type_proven"])
            self.assertTrue(json.loads((p/"cohort-editor-receipt.json").read_text())["source_export_rehash_exact"])
    def test_export_changed(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,_=make(Path(td));(q/"Assets/d00.asset").write_bytes(b"changed")
            with self.assertRaises(ValueError):post.finalize(p,q,m["run_id"],lambda:None,lambda *_:True)
            self.assertFalse((p/"cohort-editor-receipt.json").exists())
    def test_owner_failure(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,_=make(Path(td))
            def fail():raise ValueError("owner")
            with self.assertRaises(ValueError):post.finalize(p,q,m["run_id"],fail,lambda *_:True)
            self.assertFalse((p/"cohort-editor-receipt.json").exists())
    def test_private_blobs_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,_=make(Path(td))
            with self.assertRaises(ValueError):post.finalize(p,q,m["run_id"],lambda:self.fail("owners"),lambda *_:False)
    def test_editor_cannot_attest_source(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,_=make(Path(td));r["source_export_rehash_exact"]=True
            with self.assertRaises(ValueError):post.raw_receipt(r,m["run_id"],r["input_sha256"])
    def test_count_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,_=make(Path(td));r["candidate_links"]=195
            with self.assertRaises(ValueError):post.raw_receipt(r,m["run_id"],r["input_sha256"])
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,protected=make(Path(td));protected["../bad"]=protected.pop("Assets/d00.asset")
            with self.assertRaises(ValueError):post.protected_rehash(q,protected,m)
    def test_crossed_meta_pairs(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,protected=make(Path(td));a=q/"Assets/d00.asset.meta";b=q/"Assets/d01.asset.meta"
            x,y=a.read_bytes(),b.read_bytes();a.write_bytes(y);b.write_bytes(x)
            protected["Assets/d00.asset.meta"],protected["Assets/d01.asset.meta"]=binary.sha(y),binary.sha(x)
            with self.assertRaises(ValueError):post.protected_rehash(q,protected,m)
    def test_snapshot_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,_=make(Path(td));(p/"B_d00.terrain.bytes").write_bytes(b"tampered")
            with self.assertRaises(ValueError):post.finalize(p,q,m["run_id"],lambda:None,lambda *_:True)
            self.assertFalse((p/"cohort-editor-receipt.json").exists())
    def test_receipt_not_overwritten(self):
        with tempfile.TemporaryDirectory() as td:
            p,q,m,r,_=make(Path(td));f=p/"cohort-editor-receipt.json";f.write_text("existing")
            with self.assertRaises(FileExistsError):post.finalize(p,q,m["run_id"],lambda:None,lambda *_:True)
            self.assertEqual(f.read_text(),"existing")
if __name__=="__main__":unittest.main()
