"""Count direct Uniform-block descriptor collisions, not semantic identities.
Immutable strict parser remains the admission gate. Count-only diagnostics.
"""
import collections,re,sys,unittest
from unittest.mock import patch
import priority_sh_structural_layout_actual as legacy
import priority_sh_structural_layout_rejection_diagnostic as rejection
import priority_sh_structural_layout_compiler_canary as strict
import priority_sh_structural_layout_controls as layout

PRIOR="priority-sh-structural-layout-rejection-actual-47576473170.json"
need=legacy.need

def census(text):
    roots_count=strict.strict_preflight(text)
    types={};roots={};dec={};names={}
    def put(d,k,v):
        need(k not in d,"collision_duplicate_annotation")
        d[k]=v
    def number(s):
        need(re.fullmatch(r"[0-9]{1,10}",s) is not None and int(s)<=2**32-1,"collision_unsigned")
        return int(s)
    for line in text.splitlines():
        a=line.strip().split()
        if not a or a[0].startswith(";"):continue
        if len(a)>=3 and a[1]=="=":
            if a[2] in {"OpTypePointer","OpTypeStruct"}:put(types,a[0],(a[2],a[3:]))
            if a[2]=="OpVariable" and len(a)>=5 and a[4] in {"Uniform","StorageBuffer"}:put(roots,a[0],a[3:])
        elif a[0]=="OpDecorate" and len(a)>=3 and a[2] in {"DescriptorSet","Binding","Block","BufferBlock"}:
            n=0 if a[2] in {"Block","BufferBlock"} else 1
            need(len(a)==3+n,"collision_annotation_arity")
            put(dec,(a[1],a[2]),number(a[3]) if n else True)
        elif a[0]=="OpMemberName":
            m=re.fullmatch(r'\s*OpMemberName (%[0-9]+) ([0-9]+) "([^"]*)"\s*',line)
            need(m is not None,"collision_member_name")
            put(names,(m[1],number(m[2])),m[3])
    need(len(roots)==roots_count<=256,"collision_root_population")
    groups=collections.defaultdict(list)
    for root,args in roots.items():
        need(len(args)==2 and args[1]=="Uniform","collision_not_direct_uniform")
        op,p=types.get(args[0],("",[]))
        need(op=="OpTypePointer" and len(p)==2 and p[0]=="Uniform","collision_pointer")
        t=p[1];op,v=types.get(t,("",[]))
        need(op=="OpTypeStruct" and (t,"Block") in dec and (t,"BufferBlock") not in dec,"collision_not_block")
        ds=dec.get((root,"DescriptorSet"));b=dec.get((root,"Binding"))
        need(type(ds) is int and type(b) is int,"collision_missing_descriptor")
        has_sh=any(names.get((t,j)) in layout.SH for j in range(len(v)))
        groups[ds,b].append((t,has_sh))
    collisions=[r for r in groups.values() if len(r)>1]
    return dict(uniform_roots=len(roots),descriptor_groups=len(groups),collision_groups=len(collisions),
                colliding_roots=sum(map(len,collisions)),same_struct_id_groups=sum(len({t for t,_ in r})==1 for r in collisions),
                distinct_struct_id_groups=sum(len({t for t,_ in r})>1 for r in collisions),
                named_sh_roots=sum(sh for r in groups.values() for _,sh in r),
                colliding_named_sh_roots=sum(sh for r in collisions for _,sh in r),
                max_group_size=max(map(len,groups.values()),default=0),semantic_identity_verified=False,runtime_binding_verified=False)

def compare(named,anonymous):
    r=rejection.compare(named,anonymous)
    a,b=census(named),census(anonymous)
    if r["cpu_layout_diagnostic"]["reason"]=="descriptor_duplicate":need(a["collision_groups"]>0,"cpu_collision_not_reproduced")
    if r["unity_layout_diagnostic"]["full_layout_parsed"]:need(b["collision_groups"]==0,"unity_collision_unexpected")
    return dict(**r,cpu_descriptor_census=a,unity_descriptor_census=b)

def prior():
    p=legacy.read(legacy.BASE/PRIOR);q=p["observed"]
    need(p["run"]==47576473170 and p["conclusion"]=="success" and p["new_controls_passed"]==8,"collision_prior")
    need(q["admitted_layout_stages"]==0 and q["cpu_rejected_stage_pairs"]==8 and q["unity_rejected_stage_pairs"]==0 and q["full_prior_interface_routes_reproduced"]==16,"collision_prior_counts")
    need(all(r["cpu_layout_diagnostic"]["reason"]=="descriptor_duplicate" and r["unity_layout_diagnostic"]["full_layout_parsed"] for r in q["stage_reports"]),"collision_prior_reasons")
    return q

def actual(a,out):
    q=prior()
    with patch.object(legacy,"compare_pair",compare):rejection.original_actual(a,out)
    rows=out["stage_reports"];old={(r["arm"],r["mask"],r["stage"]):r for r in q["stage_reports"]}
    fields={"cpu_descriptor_census","unity_descriptor_census"}
    need(len(rows)==len(old)==8,"collision_population")
    for r in rows:
        need({k:v for k,v in r.items() if k not in fields}==old[r["arm"],r["mask"],r["stage"]],"collision_replay")
        need(r["cpu_descriptor_census"]["collision_groups"]>0 and r["unity_descriptor_census"]["collision_groups"]==0,"collision_partition")
    for m in legacy.MASKS:
        for label in legacy.LABELS.values():
            ds=[r["cpu_descriptor_census"] for r in rows if r["mask"]==m and r["stage"]==label]
            need(len(ds)==2 and ds[0]==ds[1],"collision_cpu_drift")
    need(out["admitted_layout_stages"]==0 and out["unsupported_layout_stages"]==8,"collision_no_admission")
    out.update(status="OBSERVED_AUTHENTICATED_SH_DESCRIPTOR_COLLISION_CENSUS",prior_rejection_reproduced=True,full_layout_gate_unchanged=True,collision_stage_pairs=8)

EXTRA="OpDecorate %13 DescriptorSet 0\nOpDecorate %13 Binding 2\n%13 = OpVariable %11 Uniform\n"
DISTINCT="OpDecorate %20 Block\nOpMemberDecorate %20 0 Offset 0\n%20 = OpTypeStruct %1\n%21 = OpTypePointer Uniform %20\n"+EXTRA.replace("%11 Uniform","%21 Uniform")
class Controls(unittest.TestCase):
    def test_single(self):
        q=census(layout.FIX);self.assertEqual((q["uniform_roots"],q["collision_groups"],q["named_sh_roots"]),(1,0,1))
    def test_same_struct(self):
        q=census(layout.FIX+EXTRA);self.assertEqual((q["collision_groups"],q["colliding_roots"],q["same_struct_id_groups"],q["colliding_named_sh_roots"]),(1,2,1,2))
    def test_distinct_struct(self):
        q=census(layout.FIX+DISTINCT);self.assertEqual((q["distinct_struct_id_groups"],q["colliding_named_sh_roots"]),(1,1))
    def test_different_set(self):
        self.assertEqual(census(layout.FIX+EXTRA.replace("DescriptorSet 0","DescriptorSet 1"))["collision_groups"],0)
    def test_different_binding(self):
        self.assertEqual(census(layout.FIX+EXTRA.replace("Binding 2","Binding 3"))["collision_groups"],0)
    def test_stripped(self):
        q=census(layout.stripped(layout.FIX+DISTINCT));self.assertEqual((q["collision_groups"],q["named_sh_roots"]),(1,0))
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"collision_missing_descriptor"):census(layout.FIX+EXTRA.replace("OpDecorate %13 Binding 2\n",""))
    def test_duplicate_annotation(self):
        with self.assertRaisesRegex(ValueError,"collision_duplicate_annotation"):census(layout.FIX+"OpDecorate %12 Binding 2\n")
    def test_no_admission(self):
        q=compare(layout.FIX+EXTRA,layout.stripped(layout.FIX));self.assertIsNone(q["candidate_counts"]);self.assertEqual(q["cpu_layout_diagnostic"]["reason"],"descriptor_duplicate")
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls)).wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
