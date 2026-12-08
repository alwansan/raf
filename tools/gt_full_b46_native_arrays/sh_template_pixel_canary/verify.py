"""Independent exact float framebuffer oracle for authored descriptor routes."""
import argparse,json,struct,unittest
from pathlib import Path
CLEAR=(-1.,-2.,-3.,-4.)
EXPECTED=(None,(2,4,6),(2,4,6),(2,4,6),(2,4,6),(2,4,6),(3,4,6),(2,5,6),(2,4,7),(2,5,7),(2,4,6),None)
def need(x,m):
    if not x:raise ValueError(m)
def pixel(v):return struct.pack("<4f",*v)*64
def expected():
    q={}
    for i,v in enumerate(EXPECTED):
        q[i,"a"]=pixel(CLEAR if v is None else (v[0],v[1],v[2],v[2]+.25))
        q[i,"b"]=pixel(CLEAR if v is None else tuple(v[2]+x for x in (0.,.25,.5,.75)))
    return q
def validate(q):
    e=expected();need(set(e)==set(q),"population");need(all(q[k]==v for k,v in e.items()),"pixel_or_range")
    for i in (2,3,4,5,10):need(all(q[i,t]==q[1,t] for t in ("a","b")),"route_equivalence_restore")
    for i in (6,7):need(q[i,"a"]!=q[1,"a"] and q[i,"b"]==q[1,"b"],"array_isolation")
    for i in (8,9):need(all(q[i,t]!=q[1,t] for t in ("a","b")),"push_response")
    return dict(scope="authored_cpu_vulkan_descriptor_template_push_pixel_parity",cases=12,draw_cases=10,clear_cases=2,exact_pixel_vectors=1536,exact_float_lanes=6144,regular_core_khr_direct_push_template_push_equivalent=True,nonzero_template_offset_and_padded_array_stride_verified=True,reversed_template_entry_order_verified=True,authored_payload_replacement_after_update_or_record_verified=True,array_element_isolation_verified=True,push_response_verified=True,restoration_verified=True,original_source_acquired=False,original_binding_verified=False,original_runtime_descriptor_values_verified=False,complete_api_coverage_verified=False,production=False,device=False,XAPK=False)
def abi(q):
    u=q["ubos"];need(len(u)==2 and {(r["set"],r["binding"]) for r in u}=={(0,2),(0,5)},"coordinates")
    for x in u:
        need(x["block_size"]==32 and x.get("array",[])==([2] if x["binding"]==2 else []),"block_array")
        need([(r["type"],r["offset"]) for r in q["types"][x["type"]]["members"]]==[("vec4",0),("vec4",16)],"member_abi")
    need({(r["location"],r["type"]) for r in q["outputs"]}=={(0,"vec4"),(1,"vec4")},"output_abi")
class Controls(unittest.TestCase):
    def test_exact(self):self.assertEqual(validate(expected())["exact_float_lanes"],6144)
    def wrong(self,i,t,j):
        q=expected();q[i,t]=q[j,t]
        with self.assertRaises(ValueError):validate(q)
    def test_core(self):self.wrong(2,"a",6)
    def test_khr(self):self.wrong(3,"a",7)
    def test_push(self):self.wrong(4,"b",8)
    def test_push_template(self):self.wrong(5,"b",9)
    def test_array0(self):self.wrong(6,"a",1)
    def test_array1(self):self.wrong(7,"a",1)
    def test_push_change(self):self.wrong(8,"b",1)
    def test_push_template_change(self):self.wrong(9,"a",1)
    def test_restore(self):self.wrong(10,"b",9)
    def test_clear(self):self.wrong(11,"a",1)
    def test_payload_replacement(self):
        q=expected();q[5,"b"]=pixel((8.,8.25,8.5,8.75))
        with self.assertRaises(ValueError):validate(q)
    def test_missing(self):
        q=expected();del q[1,"a"]
        with self.assertRaises(ValueError):validate(q)
    def test_truncated(self):
        q=expected();q[1,"a"]=q[1,"a"][:-1]
        with self.assertRaises(ValueError):validate(q)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path);p.add_argument("--reflection",type=Path);p.add_argument("--report",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_TEMPLATE_PIXEL_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    abi(json.loads(a.reflection.read_text()));rows={}
    for i,t in expected():
        f=a.raw/f"case-{i}-{t}.bin";need(f.is_file() and not f.is_symlink() and f.stat().st_size==1024,"file_extent");rows[i,t]=f.read_bytes()
    need({p.name for p in a.raw.iterdir()}=={f"case-{i}-{t}.bin" for i,t in rows},"file_population")
    q=validate(rows);q["authored_spirv_abi_verified"]=True
    with a.report.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SH_TEMPLATE_PIXEL "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
