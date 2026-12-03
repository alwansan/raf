"""Authored in-memory and temporary-file controls, no original input."""
import copy,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import terrain_cohort_binary as v
def fixture():
    suffix="123456789abcdef"*2
    t=[dict(index=i,guid=f"{i+1:02x}"+suffix,file_id=2800000,selected=i<6) for i in range(13)]
    seq=[i%6 for i in range(145)]+[6+i%7 for i in range(51)]
    d=[]
    for i in range(33):
        rows=seq[i::27] if i<27 else []
        d.append(dict(index=i,guid=f"{i+32:02x}"+suffix,file_id=15600000,prototype_indices=rows,
            preload_indices=list(rows),exact_type_tokens=2*sum(x<6 for x in rows)))
    return dict(run_id="1-1-"+"a"*40,textures=t,terrains=d)
def tree(m,row,phase):
    ext=[SimpleNamespace(guid=v.encoded(x["guid"],"swap_nibbles"),
        type=2 if phase=="B" and x["selected"] else 3) for x in m["textures"]]
    def p(i):return dict(m_FileID=i+1,m_PathID=2800000)
    return dict(m_DetailDatabase=dict(m_DetailPrototypes=[dict(prototypeTexture=p(i)) for i in row["prototype_indices"]],
        m_PreloadTextureAtlasData=[p(i) for i in row["preload_indices"]])),ext
def write(root,m):
    raw=json.dumps(m).encode();(root/"input.json").write_bytes(raw)
    (root/"editor-output-private").write_text(m["run_id"])
    r=dict(run_id=m["run_id"],input_sha256=v.sha(raw),private_guard=True,public_setter_used=False,
        rollback_bytes_exact=True,source_export_rehash_exact=True,backend="Vulkan",unity_version="2021.3.45f2",
        device=False,production_integration=False,XAPK=False,full_dependency_closure_proven=False,snapshots={})
    for phase in v.PHASES:
        r["snapshots"][phase]=[]
        for row in m["terrains"]:
            i=row["index"];b=f"{phase}:{i}".encode();name=f"{phase}_d{i:02d}.terrain.bytes"
            (root/name).write_bytes(b)
            r["snapshots"][phase].append(dict(index=i,blob=name,bytes=len(b),sha256=v.sha(b)))
    (root/"cohort-editor-receipt.json").write_text(json.dumps(r));return r
class Controls(unittest.TestCase):
    def setUp(self):self.m=fixture();self.t,self.d=v.manifest(self.m)
    def check(self,data,ext,phase="B",row=0):return v.observe(data,ext,self.t,self.d[row],phase,"swap_nibbles")
    def test_full_99_snapshot_cohort(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);write(root,self.m)
            def read(raw,row):
                phase,i=raw.decode().split(":");self.assertEqual(int(i),row["index"]);return tree(self.m,row,phase)
            q=v.verify(root,self.m["run_id"],read)
            self.assertEqual(q["snapshots"],99)
            self.assertEqual(q["phase_counts"]["B"],dict(prototype_rows=196,preload_rows=196,type2_rows=290))
            self.assertFalse(q["runtime_preload_semantics_proven"])
    def test_missing_empty_preload(self):
        data,ext=tree(self.m,self.d[32],"B");del data["m_DetailDatabase"]["m_PreloadTextureAtlasData"]
        with self.assertRaises(v.Reject):self.check(data,ext,row=32)
    def test_dropped_preload(self):
        data,ext=tree(self.m,self.d[0],"B");data["m_DetailDatabase"]["m_PreloadTextureAtlasData"]=[]
        with self.assertRaises(v.Reject):self.check(data,ext)
    def test_order(self):
        data,ext=tree(self.m,self.d[0],"B");l=data["m_DetailDatabase"]["m_PreloadTextureAtlasData"];l[0],l[1]=l[1],l[0]
        with self.assertRaises(v.Reject):self.check(data,ext)
    def test_candidate_type(self):
        data,ext=tree(self.m,self.d[0],"A")
        with self.assertRaises(v.Reject):self.check(data,ext)
    def test_restore_type(self):
        data,ext=tree(self.m,self.d[0],"B")
        with self.assertRaises(v.Reject):self.check(data,ext,"A_prime")
    def test_wrong_id(self):
        data,ext=tree(self.m,self.d[0],"B");data["m_DetailDatabase"]["m_DetailPrototypes"][0]["prototypeTexture"]["m_PathID"]=1
        with self.assertRaises(v.Reject):self.check(data,ext)
    def test_wrong_guid(self):
        data,ext=tree(self.m,self.d[0],"B");ext[0].guid=b"x"*16
        with self.assertRaises(v.Reject):self.check(data,ext)
    def test_duplicate_guid(self):
        m=copy.deepcopy(self.m);m["textures"][1]["guid"]=m["textures"][0]["guid"]
        with self.assertRaises(v.Reject):v.manifest(m)
    def test_token_count(self):
        m=copy.deepcopy(self.m);m["terrains"][0]["exact_type_tokens"]+=1
        with self.assertRaises(v.Reject):v.manifest(m)
    def test_setter_forbidden(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=write(Path(tmp),self.m);r["public_setter_used"]=True
            with self.assertRaises(v.Reject):v.descriptors(r,self.m["run_id"],r["input_sha256"])
    def test_snapshot_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=write(Path(tmp),self.m);r["snapshots"]["B"][0]["blob"]="../bad"
            with self.assertRaises(v.Reject):v.descriptors(r,self.m["run_id"],r["input_sha256"])
    def test_snapshot_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);write(root,self.m);(root/"A_d00.terrain.bytes").write_bytes(b"wrong")
            with self.assertRaises(v.Reject):v.verify(root,self.m["run_id"],lambda *_:self.fail("reader invoked"))
    def test_mode_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);write(root,self.m)
            def read(raw,row):
                phase=raw.decode().split(":")[0];data,ext=tree(self.m,row,phase)
                if phase=="B":
                    for i,e in enumerate(ext):e.guid=v.encoded(self.t[i]["guid"],"direct")
                return data,ext
            with self.assertRaises(v.Reject):v.verify(root,self.m["run_id"],read)
if __name__=="__main__":unittest.main()
