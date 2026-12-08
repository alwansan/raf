"""Independent expected pixels and SPIR-V ABI."""
import argparse,json,struct,unittest
from pathlib import Path
CLEAR=(-1.,-2.,-3.,-4.)
EXPECTED=(None,(2,7,12,17),(2,7,12,17),(2,7,12,18),(3,6,12,17),(2,7,12,17),(2,7,12,17),(2,7,12,18),(4,6,11,19),None)
def need(ok,why):
    if not ok:raise ValueError(why)
def pixels(v):return struct.pack("<4f",*v)*64
def expected():
    rows={}
    for i,v in enumerate(EXPECTED):
        rows[i,"a"]=pixels(CLEAR if v is None else v)
        rows[i,"b"]=pixels(CLEAR if v is None else tuple(v[3]+x for x in (0.,.25,.5,.75)))
    return rows
def validate(rows):
    e=expected();need(set(rows)==set(e),"population")
    need(all(rows[k]==v for k,v in e.items()),"pixel_or_order")
    for i in (2,5,6):need(all(rows[i,t]==rows[1,t] for t in ("a","b")),"split_restore_secondary")
    need(all(rows[3,t]==rows[7,t] for t in ("a","b")),"secondary_rebind")
    need(rows[3,"a"]!=rows[1,"a"] and rows[3,"b"]!=rows[1,"b"],"firstset_response")
    need(rows[4,"a"]!=rows[1,"a"] and rows[4,"b"]==rows[1,"b"],"array_order_isolation")
    need(all(rows[8,t]!=rows[1,t] for t in ("a","b")),"post_reset_not_stale")
    return dict(scope="authored_cpu_vulkan_multiset_secondary_pixels",cases=10,draw_cases=8,clear_cases=2,exact_pixel_vectors=1280,exact_float_lanes=5120,ordered_dynamic_array_verified=True,split_vs_joint_bind_verified=True,nonzero_firstset_rebind_verified=True,secondary_draw_equivalence_verified=True,secondary_pool_reset_rerecord_pixels_verified=True,restoration_verified=True,original_source_acquired=False,original_binding_verified=False,original_runtime_descriptor_values_verified=False,general_command_lifetime_verified=False,complete_api_coverage_verified=False,production=False,device=False,XAPK=False)
def abi(q):
    u=q["ubos"]
    need(len(u)==3 and {(r["set"],r["binding"]) for r in u}=={(0,2),(0,5),(1,3)},"descriptor_coordinates")
    for x in u:
        need(x["block_size"]==32,"block_size")
        need(x.get("array",[])==([2] if (x["set"],x["binding"])==(0,2) else []),"descriptor_array")
        need([(r["type"],r["offset"]) for r in q["types"][x["type"]]["members"]]==[("vec4",0),("vec4",16)],"member_abi")
    need({(x["location"],x["type"]) for x in q["outputs"]}=={(0,"vec4"),(1,"vec4")},"output_abi")
class Controls(unittest.TestCase):
    def test_exact(self):self.assertEqual(validate(expected())["exact_float_lanes"],5120)
    def change(self,i,t,j):
        r=expected();r[i,t]=r[j,t]
        with self.assertRaises(ValueError):validate(r)
    def test_firstset(self):self.change(3,"b",1)
    def test_array_order(self):self.change(4,"a",1)
    def test_secondary_stale(self):self.change(8,"a",1)
    def test_secondary_rebind(self):self.change(7,"b",6)
    def test_restore(self):self.change(5,"a",4)
    def test_clear(self):self.change(9,"a",6)
    def test_missing(self):
        r=expected();del r[2,"b"]
        with self.assertRaises(ValueError):validate(r)
    def test_split(self):self.change(2,"a",4)
    def test_extra(self):
        r=expected();r[10,"a"]=r[1,"a"]
        with self.assertRaises(ValueError):validate(r)
    def test_wrong_second(self):self.change(1,"b",8)
    def test_truncated(self):
        r=expected();r[1,"a"]=r[1,"a"][:-1]
        with self.assertRaises(ValueError):validate(r)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path);p.add_argument("--reflection",type=Path);p.add_argument("--report",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_MULTISET_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    abi(json.loads(a.reflection.read_text()))
    rows={}
    for i,t in expected():
        f=a.raw/f"case-{i}-{t}.bin";need(f.is_file() and not f.is_symlink() and f.stat().st_size==1024,"file_extent");rows[i,t]=f.read_bytes()
    need({p.name for p in a.raw.iterdir()}=={f"case-{i}-{t}.bin" for i,t in rows},"file_population")
    q=validate(rows);q["authored_spirv_abi_verified"]=True
    with a.report.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SH_MULTISET_SECONDARY "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
