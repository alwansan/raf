"""Independent bit-exact verifier of authored Vulkan attachment readbacks."""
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
def need(ok,reason):
    if not ok:raise ValueError(reason)
def encoded(v):
    return struct.pack("<4f",*v)*N
def expected():
    rows=[(CLEAR,CLEAR),(BASE,CONTROL)]
    for lane in range(4):
        v=list(BASE);v[lane]+=.0625
        rows.append((tuple(v),CONTROL))
    rows.extend([(BASE,CONTROL),(CONTROL,BASE),(CLEAR,CONTROL),(BASE,CLEAR)])
    return rows
def interface(text):
    entries=re.findall(r'^\s*OpEntryPoint\s+Fragment\s+(%\S+)\s+"main"\s+(.+)$',text,re.M)
    need(len(entries)==1,"fragment_entry")
    interface_ids=entries[0][1].split()
    need(len(interface_ids)==len(set(interface_ids)),"entry_duplicates")
    for name,loc in (("color0",0),("color1",1)):
        ids=re.findall(r'^\s*OpName\s+(%\S+)\s+"'+name+r'"\s*$',text,re.M)
        need(len(ids)==1 and ids[0] in interface_ids,"entry_output")
        i=re.escape(ids[0])
        need(re.findall(r'^\s*OpDecorate\s+'+i+r'\s+Location\s+(\d+)\s*$',text,re.M)==[str(loc)],"location")
        indices=re.findall(r'^\s*OpDecorate\s+'+i+r'\s+Index\s+(\d+)\s*$',text,re.M)
        need(indices in ([],["0"]),"index")
        need(not re.search(r'^\s*OpDecorate\s+'+i+r'\s+(Component|BuiltIn)\b',text,re.M),"output_decoration")
        need(len(re.findall(r'^\s*'+i+r'\s*=\s*OpVariable\s+%\S+\s+Output\s*$',text,re.M))==1,"output_storage")
    return True
def read(root,i,target):
    p=root/f"case-{i}-{target}.bin"
    need(p.is_file() and not p.is_symlink() and p.stat().st_size==N*16,"readback_bound")
    return p.read_bytes()
def validate(root):
    names={f"case-{i}-{t}.bin" for i in range(10) for t in ("a","b")}
    need({p.name for p in root.iterdir()}==names,"readback_population")
    got=[(read(root,i,"a"),read(root,i,"b")) for i in range(10)]
    for i,row in enumerate(expected()):
        for t in range(2):need(got[i][t]==encoded(row[t]),f"pixel_mismatch_{i}_{t}")
    need(got[0][0]!=got[1][0] and got[0][1]!=got[1][1],"nonclear")
    for lane in range(4):
        x=struct.unpack("<4f",got[2+lane][0][:16])
        need([j for j in range(4) if x[j]!=BASE[j]]==[lane] and got[2+lane][1]==got[1][1],"lane_isolation")
    need(got[6]==got[1],"restoration")
    need(got[7][0]!=got[1][0] and got[7]==got[1][::-1],"wrong_attachment")
    need(got[8][0]==got[0][0] and got[8][1]==got[1][1],"unused_slot0")
    need(got[9][1]==got[0][1] and got[9][0]==got[1][0],"unused_slot1")
    return {"scope":"authored_cpu_vulkan_explicit_fragment_attachments","source_free":True,
            "original_source_acquired":False,"cpu_vulkan":True,"cases":10,"attachments_per_case":2,
            "pixels_per_attachment":N,"exact_pixel_vectors":10*2*N,"exact_float_lanes":10*2*N*4,
            "isolated_changed_lanes":4,"restoration_exact":True,"wrong_attachment_rejected":True,
            "unbound_slot0_unchanged":True,"unbound_slot1_unchanged":True,"clear_only_rejected":True,
            "authored_attachment_binding_verified":True,"authored_output_value_dependency_verified":True,
            "original_framebuffer_binding_verified":False,"original_output_causality_verified":False,
            "production":False,"device":False,"XAPK":False}
class Controls(unittest.TestCase):
    def make(self,root):
        for i,row in enumerate(expected()):
            for j,t in enumerate(("a","b")):(root/f"case-{i}-{t}.bin").write_bytes(encoded(row[j]))
    def reject(self,i,t,data):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.make(root);(root/f"case-{i}-{t}.bin").write_bytes(data)
            with self.assertRaises(ValueError):validate(root)
    def test_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.make(root);self.assertEqual(validate(root)["exact_pixel_vectors"],1280)
    def test_clear(self):self.reject(1,"a",encoded(CLEAR))
    def test_wrong_slot(self):self.reject(1,"a",encoded(CONTROL))
    def test_unused(self):self.reject(8,"a",encoded(BASE))
    def test_drift(self):self.reject(6,"a",encoded((.125,.25,.5,.8125)))
    def test_truncated(self):self.reject(2,"a",encoded(BASE)[:-1])
    def test_one_pixel(self):self.reject(1,"a",encoded(BASE)[:-16]+struct.pack("<4f",*CLEAR))
    def fixture(self):
        return """OpEntryPoint Fragment %main "main" %color0 %color1
OpName %color0 "color0"
OpName %color1 "color1"
OpDecorate %color0 Location 0
OpDecorate %color1 Location 1
%color0 = OpVariable %ptr Output
%color1 = OpVariable %ptr Output
"""
    def test_interface(self):self.assertTrue(interface(self.fixture()))
    def test_location(self):
        with self.assertRaises(ValueError):interface(self.fixture().replace("Location 0","Location 1"))
    def test_index(self):
        with self.assertRaises(ValueError):interface(self.fixture()+"OpDecorate %color0 Index 1\n")
    def test_missing_entry(self):
        with self.assertRaises(ValueError):interface(self.fixture().replace('%main "main" %color0 %color1','%main "main" %color1'))
def main():
    p=argparse.ArgumentParser();p.add_argument("--raw",type=Path);p.add_argument("--assembly",type=Path);p.add_argument("--report",type=Path);p.add_argument("--selftest",action="store_true");a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_ATTACHMENT_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    interface(a.assembly.read_text())
    q=validate(a.raw);q["authored_spirv_interface_verified"]=True
    with a.report.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SH_ATTACHMENT_CENSUS "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
