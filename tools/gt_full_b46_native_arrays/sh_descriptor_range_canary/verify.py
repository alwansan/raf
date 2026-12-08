"""Independent authored expected pixel vectors and descriptor ABI; no private game data."""
import argparse
import json
import struct
import unittest
from pathlib import Path
CLEAR=(-1.,-2.,-3.,-4.)
# Independently specified expected effective slot indices after Vulkan update/bind.
EXPECTED=(None,(1,5),(2,5),(2,5),(3,5),(1,6),(3,5),(4,5),(1,7),(4,6),(1,5),None)
def value(i):return (i+1.,i+1.25,i+1.5,i+1.75)
def pixels(v):return struct.pack("<4f",*v)*64
def require(ok,why):
    if not ok:raise ValueError(why)
def expected():
    return {(i,t):pixels(CLEAR if slots is None else value(slots[j]))
            for i,slots in enumerate(EXPECTED) for j,t in enumerate(("a","b"))}
def validate(rows):
    e=expected();require(set(rows)==set(e),"case_population")
    require(all(rows[k]==v for k,v in e.items()),"wrong_effective_range_or_pixel")
    require(rows[1,"a"]==rows[10,"a"] and rows[1,"b"]==rows[10,"b"],"restoration")
    require(rows[2,"a"]==rows[3,"a"] and rows[2,"b"]==rows[3,"b"],"static_dynamic_equivalence")
    require(rows[6,"a"]==rows[4,"a"] and rows[7,"a"]==rows[9,"a"],"copy_overwrite_equivalence")
    for i in (2,3,4,6,7):require(rows[i,"b"]==rows[1,"b"] and rows[i,"a"]!=rows[1,"a"],"first_isolation")
    for i in (5,8):require(rows[i,"a"]==rows[1,"a"] and rows[i,"b"]!=rows[1,"b"],"second_isolation")
    return dict(cases=12,draw_cases=10,clear_cases=2,exact_pixel_vectors=1536,exact_float_lanes=6144,
        authored_dynamic_offset_verified=True,authored_static_offset_verified=True,authored_descriptor_copy_verified=True,
        authored_descriptor_overwrite_verified=True,authored_isolation_verified=True,authored_restore_verified=True,
        original_source_acquired=False,original_runtime_descriptor_values_verified=False,original_binding_verified=False,
        production=False,device=False,XAPK=False)
def abi(path):
    q=json.loads(path.read_text());u=q["ubos"]
    require(len(u)==2 and {(x["set"],x["binding"]) for x in u}=={(0,2),(0,5)},"descriptor_coordinates")
    for x in u:
        t=q["types"][x["type"]];m=t["members"]
        require(x["block_size"]==32 and [(r["type"],r["offset"]) for r in m]==[("vec4",0),("vec4",16)],"member_abi")
    require({(x["location"],x["type"]) for x in q["outputs"]}=={(0,"vec4"),(1,"vec4")},"output_abi")
class Controls(unittest.TestCase):
    def test_expected(self):self.assertEqual(validate(expected())["exact_float_lanes"],6144)
    def change(self,k,v):
        r=expected();r[k]=v
        with self.assertRaises(ValueError):validate(r)
    def test_wrong_dynamic_offset(self):self.change((2,"a"),expected()[1,"a"])
    def test_wrong_base_offset(self):self.change((3,"a"),expected()[1,"a"])
    def test_wrong_copy(self):self.change((6,"a"),expected()[1,"a"])
    def test_wrong_overwrite(self):self.change((7,"a"),expected()[1,"a"])
    def test_wrong_second_copy(self):self.change((8,"b"),expected()[1,"b"])
    def test_swapped_binding(self):self.change((1,"a"),expected()[1,"b"])
    def test_wrong_member_offset(self):self.change((1,"a"),pixels((-33.,-33.,-34.,-35.)))
    def test_stale_restore(self):self.change((10,"a"),expected()[9,"a"])
    def test_clear_draw(self):self.change((0,"a"),expected()[1,"a"])
    def test_missing(self):
        r=expected();del r[1,"a"]
        with self.assertRaises(ValueError):validate(r)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path);p.add_argument("--reflection",type=Path);p.add_argument("--report",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_DESCRIPTOR_RANGE_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    abi(a.reflection);rows={}
    for k in expected():
        i,t=k;p=a.raw/f"case-{i}-{t}.bin";require(p.is_file() and not p.is_symlink() and p.stat().st_size==1024,"raw_extent");rows[k]=p.read_bytes()
    require({p.name for p in a.raw.iterdir()}=={f"case-{i}-{t}.bin" for i,t in rows},"file_population")
    q=validate(rows);q["authored_spirv_abi_verified"]=True
    with a.report.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SH_DESCRIPTOR_RANGE_CENSUS "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
