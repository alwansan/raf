"""Targeted original EyeHistogram source kernel diagnosis after failed admission.
No original names other than pinned public vendor name, identifiers or binaries leave runner.
"""
import argparse,contextlib,hashlib,io,json,math,tempfile,unittest
from pathlib import Path
from scripts.gt_compute_typed_program_census import OWNERS,PINS,entries
from scripts.gt_zip2_payloads import fingerprint,manifest,safe
from scripts.probe_directx_shader_bridge import inspect_dxbc
from scripts.gt_compute_typed_program_census import program_blob

VENDOR=("KEyeHistogram","KEyeHistogramClear")
GROUPS=([16,16,1],[16,1,1])
def need(x,c):
    if not x:raise ValueError(c)
def diagnose(ks):
    names=[k["name"] for k in ks]
    need(0<len(ks)<=64 and all(isinstance(n,str) and 0<len(n)<=256 for n in names),"kernel_names")
    exact=[names.count(n) for n in VENDOR]
    case_only=[sum(n.casefold()==v.casefold() and n!=v for n in names) for v in VENDOR]
    unknown=sum(n not in VENDOR and n.casefold() not in {v.casefold() for v in VENDOR} for n in names)
    need(sum(exact)+sum(case_only)+unknown==len(ks),"partition")
    group_counts=[0,0,0,0];programs=0;named_group_matches=[0,0]
    for k in ks:
        vm=k["variantMap"];need(len(vm)==1 and isinstance(vm[0],(list,tuple)) and len(vm[0])==2 and isinstance(vm[0][1],dict),"kernel_variant")
        e=vm[0][1]
        gs=[list(v) for v in e.values() if isinstance(v,(tuple,list)) and len(v)==3 and all(type(x) is int and 1<=x<=1024 for x in v) and math.prod(v)<=1024]
        if len(gs)!=1:group_counts[3]+=1
        elif gs[0] in GROUPS:
            j=GROUPS.index(gs[0]);group_counts[j]+=1
            if k["name"]==VENDOR[j]:named_group_matches[j]+=1
        else:group_counts[2]+=1
        bs=[b for v in e.values() if (b:=program_blob(v)) is not None]
        if len(bs)==1 and inspect_dxbc(bs[0])["executable_shader_chunk"]:programs+=1
    need(sum(group_counts)==len(ks),"group_partition")
    return dict(original_kernel_count=len(ks),distinct_kernel_names=len(set(names)),exact_vendor_name_counts=exact,case_only_vendor_name_counts=case_only,unmatched_name_count=unknown,ordered_exact_vendor_names=names==list(VENDOR),exact_vendor_name_set=set(names)==set(VENDOR),prior_strict_admission_would_pass=len(ks)==2 and set(names)==set(VENDOR),workgroup_columns=["16x16x1","16x1x1","other_unique","absent_or_ambiguous"],workgroup_counts=group_counts,exact_named_workgroup_matches=named_group_matches,valid_direct_dxbc_entries=programs)
def run(root,zip2):
    import UnityPy
    records=manifest(zip2);seen=set();found=[]
    for owner,pin in OWNERS.items():
        p=root/owner;safe(p)
        need(records.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(p)==pin,"owner_pin")
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p))
            for o in env.file.objects.values():
                if o.type.name!="ComputeShader":continue
                key=(owner,int(o.path_id));need(key in PINS and key not in seen,"object_population");seen.add(key)
                digest,n=PINS[key];need(hashlib.sha256(o.get_raw_data()).hexdigest()==digest,"object_pin")
                t=o.read_typetree();ks=entries(t,n)
                if t.get("m_Name")=="EyeHistogram":found.append(diagnose(ks))
            del env
        need(fingerprint(p)==pin,"owner_rehash")
    need(seen==set(PINS) and len(found)==1,"target_population")
    q=found[0];need(not q["prior_strict_admission_would_pass"],"prior_failure_not_reproduced")
    return dict(q,status="OBSERVED_POSTFX_HISTOGRAM_ORIGINAL_KERNEL_DIAGNOSTIC",original_owners=3,original_source_bytes=236709884,original_objects_authenticated=9,exact_named_source_objects=1,source_rehashed=True,original_identifiers_exported=False,kernel_alias_admitted=False,migration=False,unity=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def k(self,n,g):return dict(name=n,variantMap=[["",dict(threadGroupSize=g)]])
    def test_exact(self):
        q=diagnose([self.k(n,g) for n,g in zip(VENDOR,GROUPS)])
        self.assertTrue(q["prior_strict_admission_would_pass"]);self.assertEqual(q["exact_named_workgroup_matches"],[1,1])
    def test_extra(self):
        q=diagnose([self.k(n,g) for n,g in zip(VENDOR,GROUPS)]+[self.k("fixture",[1,1,1])])
        self.assertFalse(q["prior_strict_admission_would_pass"]);self.assertEqual(q["unmatched_name_count"],1)
    def test_case(self):
        q=diagnose([self.k(VENDOR[0].lower(),GROUPS[0]),self.k(VENDOR[1],GROUPS[1])])
        self.assertEqual(q["case_only_vendor_name_counts"],[1,0]);self.assertFalse(q["exact_vendor_name_set"])
    def test_duplicates(self):
        q=diagnose([self.k(VENDOR[0],GROUPS[0]),self.k(VENDOR[0],GROUPS[0])])
        self.assertEqual(q["exact_vendor_name_counts"],[2,0]);self.assertFalse(q["prior_strict_admission_would_pass"])
    def test_reordered(self):
        q=diagnose([self.k(n,g) for n,g in reversed(list(zip(VENDOR,GROUPS)))])
        self.assertTrue(q["prior_strict_admission_would_pass"]);self.assertFalse(q["ordered_exact_vendor_names"])
    def test_wrong_group(self):
        q=diagnose([self.k(VENDOR[0],GROUPS[1])]);self.assertEqual(q["exact_named_workgroup_matches"],[0,0]);self.assertEqual(q["workgroup_counts"],[0,1,0,0])
    def test_ambiguous_group(self):
        k=self.k(VENDOR[0],GROUPS[0]);k["variantMap"][0][1]["another"]=[1,1,1]
        self.assertEqual(diagnose([k])["workgroup_counts"],[0,0,0,1])
    def test_variant(self):
        with self.assertRaisesRegex(ValueError,"kernel_variant"):diagnose([dict(name=VENDOR[0],variantMap=[])])
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--source",type=Path);p.add_argument("--zip2",type=Path);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_POSTFX_HISTOGRAM_KERNEL_DIAGNOSTIC_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        for p in (a.source,a.zip2,a.out):safe(p)
        need(not a.out.exists() and not a.out.is_relative_to(a.source),"output_scope")
        q=run(a.source,a.zip2)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_POSTFX_HISTOGRAM_KERNEL_DIAGNOSTIC "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        allowed={"kernel_names","partition","kernel_variant","group_partition","owner_pin","object_population","object_pin","owner_rehash","target_population","prior_failure_not_reproduced","output_scope"}
        print("GT_POSTFX_HISTOGRAM_KERNEL_DIAGNOSTIC_INCONCLUSIVE="+(str(e) if type(e) is ValueError and str(e) in allowed else type(e).__name__));return 2
if __name__=="__main__":raise SystemExit(main())
