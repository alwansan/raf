"""Fixed count-only schema and exact same-lock joins. No per-draw or offset-value claim."""
import argparse,json,re,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_live_template_generation.verify import parse as parse39
TYPES="SAMPLER COMBINED_IMAGE_SAMPLER SAMPLED_IMAGE STORAGE_IMAGE UNIFORM_TEXEL_BUFFER STORAGE_TEXEL_BUFFER UBO SSBO DYNAMIC_UBO DYNAMIC_SSBO INPUT_ATTACHMENT UNKNOWN".split()
NAMES=["ROW_"+k for k in TYPES]+["DECLARED_"+k for k in TYPES]+"BIND_CALLS BIND_SET_COUNT BIND_OFFSET_COUNT BIND_FIRST_NONZERO BIND_MULTI_SET BIND_MATCH BIND_UNKNOWN BIND_UNSUPPORTED BIND_EXTENT BIND_MISMATCH MATCH_OFFSET_COUNT MATCH_UBO MATCH_SSBO ERROR".split()
def need(v,m):
    if not v:raise ValueError(m)
def parse(s):
    ls=s.splitlines()
    need(0<len(s)<=8192 and s.endswith("\n") and len(ls)==len(NAMES)+2 and ls[0]=="GT_SH_SLOT_AGGREGATE_V1" and ls[-1]=="END 1","boundary")
    q={}
    for k,l in zip(NAMES,ls[1:-1],strict=True):
        need(re.fullmatch(k+r" [0-9]{1,10}",l) is not None,"schema")
        q[k]=int(l.split()[1]);need(q[k]<=2147483647,"count")
    need(q["ERROR"]==0,"observer")
    need(q["BIND_CALLS"]==sum(q[k] for k in ("BIND_MATCH","BIND_UNKNOWN","BIND_UNSUPPORTED","BIND_EXTENT","BIND_MISMATCH")),"bind_partition")
    need(max(q["BIND_FIRST_NONZERO"],q["BIND_MULTI_SET"])<=q["BIND_CALLS"],"bind_bounds")
    need(q["MATCH_OFFSET_COUNT"]==q["MATCH_UBO"]+q["MATCH_SSBO"]<=q["BIND_OFFSET_COUNT"],"slot_partition")
    return q
def join(q,g):
    need(sum(q["ROW_"+k] for k in TYPES)==g["ENTRY_ROWS"],"rows")
    need(sum(q["DECLARED_"+k] for k in TYPES)==g["ELEMENTS"],"declared")
    for a,b in (("UBO","UBO"),("SSBO","STORAGE"),("DYNAMIC_UBO","DYNAMIC_UBO"),("DYNAMIC_SSBO","DYNAMIC_STORAGE")):
        need(q["ROW_"+a]==g["ENTRY_"+b],"type_join")
    need(sum(q["ROW_"+k] for k in TYPES if k not in ("UBO","SSBO","DYNAMIC_UBO","DYNAMIC_SSBO"))==g["ENTRY_OTHER"],"other")
def authored(q):
    expected={prefix+k:(0 if k=="UNKNOWN" else 2 if k=="DYNAMIC_UBO" else 1) for prefix in ("ROW_","DECLARED_") for k in TYPES}
    expected.update(BIND_CALLS=4,BIND_SET_COUNT=6,BIND_OFFSET_COUNT=18,BIND_FIRST_NONZERO=4,BIND_MULTI_SET=2,BIND_MATCH=4,MATCH_OFFSET_COUNT=18,MATCH_UBO=9,MATCH_SSBO=9)
    need(q=={k:expected.get(k,0) for k in NAMES},"authored_exact")
def text(q):
    return "GT_SH_SLOT_AGGREGATE_V1\n"+"".join(k+" "+str(q.get(k,0))+"\n" for k in NAMES)+"END 1\n"
class Controls(unittest.TestCase):
    def bad(self,q):
        with self.assertRaises(ValueError):parse(text(q))
    def test_zero(self):self.assertEqual(parse(text({}))["BIND_CALLS"],0)
    def test_unknown(self):self.assertEqual(parse(text(dict(BIND_CALLS=1,BIND_UNKNOWN=1)))["BIND_UNKNOWN"],1)
    def test_unsupported(self):self.assertEqual(parse(text(dict(BIND_CALLS=1,BIND_UNSUPPORTED=1)))["BIND_UNSUPPORTED"],1)
    def test_extent(self):self.assertEqual(parse(text(dict(BIND_CALLS=1,BIND_EXTENT=1)))["BIND_EXTENT"],1)
    def test_mismatch(self):self.assertEqual(parse(text(dict(BIND_CALLS=1,BIND_MISMATCH=1)))["BIND_MISMATCH"],1)
    def test_bad_partition(self):self.bad(dict(BIND_CALLS=1))
    def test_bad_multi(self):self.bad(dict(BIND_MULTI_SET=1))
    def test_bad_match(self):self.bad(dict(MATCH_UBO=1))
    def test_bad_count(self):self.bad(dict(ROW_UBO=2147483648))
    def test_bad_error(self):self.bad(dict(ERROR=1))
    def test_bad_boundary(self):
        with self.assertRaises(ValueError):parse(text({})[:-1])
    def test_bad_join(self):
        g={k:0 for k in ("ENTRY_ROWS","ELEMENTS","ENTRY_UBO","ENTRY_STORAGE","ENTRY_DYNAMIC_UBO","ENTRY_DYNAMIC_STORAGE","ENTRY_OTHER")}
        join(parse(text({})),g)
        with self.assertRaises(ValueError):join(parse(text(dict(ROW_UNKNOWN=1))),g)
    def test_other_join(self):
        g=dict(ENTRY_ROWS=1,ELEMENTS=1,ENTRY_UBO=0,ENTRY_STORAGE=0,ENTRY_DYNAMIC_UBO=0,ENTRY_DYNAMIC_STORAGE=0,ENTRY_OTHER=1)
        join(parse(text(dict(ROW_UNKNOWN=1,DECLARED_UNKNOWN=1))),g)
        with self.assertRaises(ValueError):join(parse(text(dict(ROW_UBO=1,DECLARED_UBO=1))),g)
def read(p):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=8192,"file")
    return p.read_text(encoding="ascii")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path);p.add_argument("--generation",type=Path);p.add_argument("--authored",action="store_true");p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_SLOT_AGGREGATE_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    q=parse(read(a.raw));g=parse39(read(a.generation));join(q,g)
    if a.authored:authored(q)
    r=dict(scope="authored_cpu_vulkan_slot_aggregate_preflight" if a.authored else "original_derived_isolated_ninth_capture_slot_aggregate",metrics=q,metric_count=len(NAMES),same_lock_generation_type_partition_verified=True,layout_derived_count_only=True,declared_counts_not_payload_elements_for_unknown_types=True,unknown_unsupported_are_observer_categories=True,core_snapshot_atomic=False,per_draw_attribution_verified=False,offset_values_read=False,descriptor_payload_read=False,mapped_memory_bytes_read=False,original_identifiers_exported=False,original_binding_verified=False,zero_counts_prove_absence=False,complete_api_coverage_verified=False,full_lifetime_census_verified=False,production=False,device=False,XAPK=False)
    with a.out.open("x") as f:json.dump(r,f,sort_keys=True)
    print("GT_SH_SLOT_AGGREGATE "+json.dumps(r,sort_keys=True))
if __name__=="__main__":main()
