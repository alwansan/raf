"""Independent bit-exact authored Unity Vulkan readback and binding verifier."""
import argparse
import json
import re
import struct
import tempfile
import unittest
from pathlib import Path
N=64
CLEAR=(-1.,-2.,-3.,-4.)
BASE=(.125,.25,.5,.75)
CONTROL=(.875,.625,.375,.125)
FLAGS=("guardVerified","vulkan","softwareDevice","linear","shaderImported","shaderNoError","floatFormatExact","mrtSupported","activeRestored")
BINDINGS=[(0,1)]*7+[(1,0),(1,-1),(0,-1)]
def need(x,reason):
    if not x:raise ValueError(reason)
def encoded(v):
    return struct.pack("<4f",*v)*N
def expected():
    rows=[(CLEAR,CLEAR),(BASE,CONTROL)]
    for i in range(4):
        v=list(BASE);v[i]+=.0625;rows.append((tuple(v),CONTROL))
    return rows+[(BASE,CONTROL),(CONTROL,BASE),(CLEAR,BASE),(BASE,CLEAR)]
def bounded(p,n):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=n,"bounded_file")
    return p.read_bytes()
def metadata(root,run):
    need(re.fullmatch(r"\d+-\d+-[0-9a-f]{40}",run) is not None,"run_id")
    need(bounded(root/"editor-output-private",256).decode().strip()==run,"editor_guard")
    q=json.loads(bounded(root/"unity-attachment-result.json",65536))
    need(set(q)==set(FLAGS)|{"runId","phase","failureStage","cases"} and q["runId"]==run,"editor_schema")
    need(q["phase"]=="complete" and type(q["failureStage"]) is int and q["failureStage"]==0 and all(q[k] is True for k in FLAGS),"editor_incomplete")
    need(type(q["cases"]) is list and len(q["cases"])==10,"case_population")
    for i,r in enumerate(q["cases"]):
        need(type(r) is dict and set(r)=={"index","slot0","slot1","draw","readA","readB"},"case_schema")
        need(all(type(r[k]) is int for k in ("index","slot0","slot1")) and (r["index"],r["slot0"],r["slot1"])==(i,*BINDINGS[i]),"case_binding")
        need(r["draw"] is (i!=0) and r["readA"] is True and r["readB"] is True,"case_readback")
    return q
def validate(root,run):
    q=metadata(root,run);raw=root/"raw"
    names={f"case-{i}-{t}.bin" for i in range(10) for t in ("a","b")}
    need(raw.is_dir() and not raw.is_symlink() and {p.name for p in raw.iterdir()}==names,"raw_population")
    got=[tuple(bounded(raw/f"case-{i}-{t}.bin",N*16) for t in ("a","b")) for i in range(10)]
    for i,row in enumerate(expected()):
        for t in range(2):need(got[i][t]==encoded(row[t]),f"pixel_mismatch_{i}_{t}")
    need(got[0][0]!=got[1][0] and got[0][1]!=got[1][1],"nonclear")
    for lane in range(4):
        x=struct.unpack("<4f",got[2+lane][0][:16])
        need([i for i in range(4) if x[i]!=BASE[i]]==[lane] and got[2+lane][1]==got[1][1],"lane_isolation")
    need(got[6]==got[1] and got[7]==got[1][::-1],"restore_swap")
    need(got[8]==(got[0][0],got[1][0]) and got[9]==(got[1][0],got[0][1]),"single_attachment")
    return {"scope":"authored_unity_vulkan_explicit_rendertexture_attachment",
            "source_free":True,"original_source_acquired":False,"unity_editor":True,"software_vulkan":True,
            "cases":10,"physical_images_per_case":2,"pixels_per_image":N,"exact_pixel_vectors":1280,"exact_float_lanes":5120,
            "isolated_changed_lanes":4,"clear_only_rejected":True,"restoration_exact":True,"swapped_binding_exact":True,
            "single_physical_a_unchanged":True,"single_physical_b_unchanged":True,
            "authored_rendertexture_binding_verified":True,"authored_output_value_dependency_verified":True,
            "explicit_vulkan_slot0_hole_verified":False,"original_framebuffer_binding_verified":False,
            "original_output_causality_verified":False,"production":False,"device":False,"XAPK":False,
            "editor_flags":{k:q[k] for k in FLAGS},"case_bindings":[list(x) for x in BINDINGS]}
class Controls(unittest.TestCase):
    runid="123-1-"+"a"*40
    def make(self,root):
        (root/"raw").mkdir();(root/"editor-output-private").write_text(self.runid)
        q=dict(runId=self.runid,phase="complete",failureStage=0,**dict.fromkeys(FLAGS,True))
        q["cases"]=[dict(index=i,slot0=x,slot1=y,draw=i!=0,readA=True,readB=True) for i,(x,y) in enumerate(BINDINGS)]
        (root/"unity-attachment-result.json").write_text(json.dumps(q))
        for i,row in enumerate(expected()):
            for j,t in enumerate(("a","b")):(root/"raw"/f"case-{i}-{t}.bin").write_bytes(encoded(row[j]))
        return q
    def reject(self,i,t,data):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.make(root);(root/"raw"/f"case-{i}-{t}.bin").write_bytes(data)
            with self.assertRaises(ValueError):validate(root,self.runid)
    def mutate(self,fn):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);q=self.make(root);fn(q)
            (root/"unity-attachment-result.json").write_text(json.dumps(q))
            with self.assertRaises(ValueError):validate(root,self.runid)
    def test_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.make(root);self.assertEqual(validate(root,self.runid)["exact_float_lanes"],5120)
    def test_clear(self):self.reject(1,"a",encoded(CLEAR))
    def test_swap(self):self.reject(7,"a",encoded(BASE))
    def test_single(self):self.reject(8,"b",encoded(CONTROL))
    def test_untouched(self):self.reject(9,"b",encoded(CONTROL))
    def test_drift(self):self.reject(6,"a",encoded((.125,.25,.5,.8125)))
    def test_lane(self):self.reject(3,"a",encoded((.1875,.3125,.5,.75)))
    def test_truncated(self):self.reject(2,"a",encoded(BASE)[:-1])
    def test_one_pixel(self):self.reject(1,"a",encoded(BASE)[:-16]+struct.pack("<4f",*CLEAR))
    def test_api(self):self.mutate(lambda q:q.update(vulkan=False))
    def test_binding(self):self.mutate(lambda q:q["cases"][8].update(slot0=0))
    def test_guard(self):self.mutate(lambda q:q.update(runId="wrong"))
def main():
    p=argparse.ArgumentParser();p.add_argument("--private",type=Path);p.add_argument("--run-id");p.add_argument("--out",type=Path);p.add_argument("--selftest",action="store_true");a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_UNITY_ATTACHMENT_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:q=validate(a.private,a.run_id)
    except (ValueError,OSError,TypeError,KeyError) as e:
        reason=str(e)
        print("GT_SH_UNITY_ATTACHMENT_INCONCLUSIVE="+(reason if reason.isidentifier() else "other"))
        raise SystemExit(2) from None
    with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SH_UNITY_ATTACHMENT_CENSUS "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
