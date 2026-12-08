"""Full finite Pass0 diagnostic route-mask and build-target equivalence census.

Reuse the proved original-derived draw windows and exact static pair provenance.
Enumerate the 16 public wrapper masks (8 paired, 8 projected), separately from
original game route identity. Publish only mask/target labels and counts.
"""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_sh_live_capture as old
from tools.gt_full_b46_native_arrays import sh_live_stage_pair_identity as pair
from tools.gt_full_b46_native_arrays import unity_variant_api_audit as api
from tools.gt_full_b46_native_arrays.sh_unity_live_graphics_canary import verify as live

MASKS=tuple(range(1,32,2))
KEYS=tuple((m,t) for m in MASKS for t in (0,1))
WINDOWS=old.WINDOWS
need=old.need

def patch_compile(s):
    a=s.index("    static bool shLiveStaticAttempted;")
    b=s.index("    static Color[] SHLiveDraw(",a)
    h=s[a:b]
    h=old.once(h,"static void SHLiveCompile(","static void SHLiveCompileExpanded(")
    need(h.count("shLiveStaticAttempted")==3,"compiler_guard")
    h=h.replace("shLiveStaticAttempted","shLiveExpandedAttempted")
    h=old.once(h,'"sh-live-static"','"sh-live-static-expanded"')
    h=old.once(h,"new[]{3,19}","new[]{"+",".join(map(str,MASKS))+"}")
    h=old.once(h,'x.mask==mask&&x.partition=="paired"','x.mask==mask')
    h=old.once(h,"r.rows.Count==4","r.rows.Count==32")
    return s[:b]+h+s[b:]

def patch_scope(s):
    return old.once(s,"            SHLiveCompile(native);","            SHLiveCompile(native);\n            SHLiveCompileExpanded(native);")

def source_plan(dp):
    _,sha=old.sources(dp)
    p=old.jread(dp/"engine-camera-plan.json")
    rows=p["routes"]
    need(len(rows)==16 and {r["mask"] for r in rows}==set(MASKS),"route_population")
    need(all(type(r["ordinal"]) is int and r["ordinal"]==i and r["partition"]==("projected_candidate" if r["mask"]&8 else "paired") for i,r in enumerate(rows)),"route_partition")
    return {r["mask"]:r["ordinal"] for r in rows},sha,old.digest(old.read(dp/"engine-camera-plan.json",65536))

def static_pairs(dp,decoder):
    routes,shader,plan=source_plan(dp)
    root=dp/"sh-live-static-expanded";r=old.jread(root/"report.json",1048576)
    need(r["shaderExact"] and r["planExact"] and r["complete"] and r["shaderSha"]==shader and r["planSha"]==plan,"expanded_source_pin")
    need(len(r["rows"])==32,"expanded_rows")
    pairs={};unavailable=[];seen={"report.json"}
    for q,(m,t) in zip(r["rows"],KEYS,strict=True):
        need((q["mask"],q["target"])==(m,t) and q["ordinal"]==routes[m],"expanded_route")
        fs=("preprocessed","markerExact","compiled","error","exception")
        need(all(type(q[k]) is bool for k in fs) and type(q["bytes"]) is int and 0<=q["bytes"]<=16*1024*1024,"expanded_schema")
        eligible=all(q[k] for k in fs[:3]) and not any(q[k] for k in fs[3:])
        if not q["bytes"]:
            unavailable.append((m,t));continue
        need(eligible,"expanded_compiler_gate")
        name=f"candidate-{m}-{t}.bin";seen.add(name)
        raw=old.read(root/name,16*1024*1024)
        need(len(raw)==q["bytes"] and old.digest(raw)==q["sha256"],"expanded_binary_pin")
        try:
            kind,mods=api.extract(raw)
            need(kind=="bare_snippet_table" and len(mods)==2,"expanded_container")
            found={}
            with tempfile.TemporaryDirectory(prefix="sh-expanded-decode-",dir=dp) as td:
                work=Path(td)
                for i,mod in enumerate(mods):
                    model=api.decode(mod,decoder,work,i)
                    need(model in (0,4) and model not in found,"expanded_stage")
                    p=work/("module-%d.spv"%i);b=old.read(p,old.LIMIT)
                    e=old.entry(b,model);old.validate(p);found[model]=(b,e)
            need(set(found)=={0,4},"expanded_stage")
            pairs[(m,t)]=(found[0],found[4])
        except (ValueError,KeyError,TypeError,struct.error,subprocess.SubprocessError):
            unavailable.append((m,t))
    need({p.name for p in root.iterdir()}==seen and set(pairs).isdisjoint(unavailable) and set(pairs)|set(unavailable)==set(KEYS),"expanded_population")
    return pairs,unavailable

def equivalence(pairs):
    groups=[]
    for k in KEYS:
        if k not in pairs:continue
        hits=[i for i,(_,v) in enumerate(groups) if v==pairs[k]]
        need(len(hits)<=1,"equivalence_overlap")
        if hits:groups[hits[0]][0].append(k)
        else:groups.append(([k],pairs[k]))
    result=[dict(group=i+1,members=[list(k) for k in ks],mask_count=len({k[0] for k in ks}),target_count=len({k[1] for k in ks})) for i,(ks,_) in enumerate(groups)]
    return groups,result

def draw_pair(d):
    return tuple((d["stages"][k][1],d["stages"][k][2]) for k in pair.STAGES)

def partition(rows,counts,pairs):
    need(set(rows)==set(counts)==WINDOWS and set(pairs)<=set(KEYS),"partition_population")
    groups,classes=equivalence(pairs)
    windows=[]
    for w in range(3):
        for a in (0,1):
            prefix=f"w{w}-a{a}";cl=rows[prefix+"-clear"];dr=rows[prefix+"-draw"]
            admitted=old.admitted(cl,dr,counts[prefix+"-draw"])
            report=[]
            for d in dr:
                p=draw_pair(d);hits=[i+1 for i,(_,v) in enumerate(groups) if v==p]
                need(len(hits)<=1,"live_equivalence")
                k=groups[hits[0]-1][0] if hits else []
                vertex=sum(p[0]==v[0] for v in pairs.values());fragment=sum(p[1]==v[1] for v in pairs.values())
                report.append(dict(group=hits[0] if hits else 0,pair_matches=len(k),vertex_matches=vertex,fragment_matches=fragment,
                    same_expected_mask_only=bool(k) and {x[0] for x in k}=={(3,19)[a]},expected_mask_in_matches=(3,19)[a] in {x[0] for x in k}))
            windows.append(dict(witness=w,arm=a,expected_mask=(3,19)[a],admitted=admitted,draws=report))
    admitted=[d for w in windows if w["admitted"] for d in w["draws"]]
    complete=len(pairs)==32
    scoped=complete and len(windows)==6 and all(w["admitted"] and w["draws"] and all(d["same_expected_mask_only"] for d in w["draws"]) for w in windows)
    per_arm=[{d["group"] for w in windows if w["arm"]==a and w["admitted"] for d in w["draws"]} for a in (0,1)]
    return dict(candidate_equivalence_classes=classes,windows=windows,admitted_draws=len(admitted),
        exact_pair_match_draws=sum(d["group"]!=0 for d in admitted),
        expected_mask_only_draws=sum(d["same_expected_mask_only"] for d in admitted),
        expected_mask_in_match_draws=sum(d["expected_mask_in_matches"] for d in admitted),
        complete_finite_wrapper_candidate_population=complete,
        scoped_diagnostic_mask_class_verified=bool(scoped),
        admitted_arm_pair_classes_disjoint=bool(all(per_arm) and 0 not in per_arm[0]|per_arm[1] and per_arm[0].isdisjoint(per_arm[1])))

def audit(a):
    prior=old.jread(a.prior)
    actual=old.jread(a.replay)
    need(prior["run"]==48030728519 and prior["conclusion"]=="success" and prior["cleanup_pass"] and prior["independent_aggregate_pass"] and actual==prior["observed"],"prior_live_replay")
    dp=a.private/"priority-native-draw-private"
    plan=old.jread(dp/"draw-geometry-plan.json",64*1024*1024);counts={}
    need(len(plan["meshes"])==3,"geometry_population")
    for i,m in enumerate(plan["meshes"]):
        n=m["submeshes"][m["selectedSubmesh"]]["indexCount"]
        need(m["index"]==i and type(n) is int and 0<n<=1000000,"geometry_count")
        for arm in (0,1):
            for k in ("clear","draw"):counts[f"w{i}-a{arm}-{k}"]=n
    rows=old.read_capture(a.private/"vktrace",counts)
    # Compare original four compiler API candidates to their independently
    # repeated expanded calls before allowing the finite population census.
    pairs,missing=static_pairs(dp,a.decoder)
    with tempfile.TemporaryDirectory(prefix="sh-prior-candidates-",dir=a.private) as td:
        root=Path(td);c,unavailable=old.candidates(dp,root,a.decoder)
        need(unavailable==0 and len(c)==6,"prior_candidate_population")
        for r in c:
            if r["family"]!="unity_static":continue
            m=re.fullmatch(r"unity-(3|19)-([01])",r["route"]);need(m is not None,"prior_candidate_label")
            key=(int(m[1]),int(m[2]))
            need(key in pairs and pair.load_pair(root,r["stages"])==pairs[key],"prior_candidate_binary_replay")
    for r in rows.values():
        for d in r:
            for f,b,e in d["stages"].values():old.validate(f)
    q=partition(rows,counts,pairs)
    need(q["admitted_draws"]==actual["admitted_indexed_draws"],"draw_replay")
    q.update(scope="original_derived_pass0_finite_diagnostic_wrapper_route_equivalence",
        prior_live_aggregate_exact=True,prior_four_static_candidates_exact=True,
        candidate_provenance_verified=True,expanded_static_candidates=len(pairs),
        unavailable_static_candidates=[list(x) for x in missing],
        paired_source_mask_candidates=sum(not(m&8) for m,t in pairs),
        projected_mask_candidates=sum(bool(m&8) for m,t in pairs),
        original_runtime_keyword_route_verified=False,original_binary_module_identity_verified=False,
        original_projected_fragment_identity_verified=False,actual_runtime_descriptor_values_verified=False,
        complete_gpu_submission_coverage_verified=False,production=False,device=False,XAPK=False)
    return q

class Controls(unittest.TestCase):
    def data(self):
        return (((b"v","v"),(b"f","f")),((b"v2","v"),(b"f2","f")))
    def make(self):
        a,b=self.data()
        pairs={k:((str(k).encode(),"v"),(str(k).encode(),"f")) for k in KEYS}
        for t in (0,1):pairs[(3,t)]=a;pairs[(19,t)]=b
        rows={k:[] for k in WINDOWS};counts={k:6 for k in WINDOWS}
        for w in range(3):
            for arm,p in enumerate((a,b)):
                rows[f"w{w}-a{arm}-draw"]=[dict(kind="draw_indexed",count=6,instances=2,stages={k:(None,*v) for k,v in zip(pair.STAGES,p)})]
        return rows,counts,pairs
    def test_patch_compile(self):
        p=Path("tools/gt_full_b46_native_arrays/PriorityNativeSHLiveCapture.cs")
        s=patch_compile(p.read_text());self.assertEqual(s.count("static void SHLiveCompile("),1);self.assertIn("SHLiveCompileExpanded(",s);self.assertIn("r.rows.Count==32",s)
    def test_patch_scope(self):
        self.assertIn("SHLiveCompileExpanded(native);",patch_scope("            SHLiveCompile(native);"))
    def test_same_mask_target_alias(self):
        q=partition(*self.make());self.assertTrue(q["scoped_diagnostic_mask_class_verified"]);self.assertEqual(q["expected_mask_only_draws"],6)
    def test_cross_mask_alias(self):
        r,c,p=self.make();p[(1,0)]=p[(3,0)];q=partition(r,c,p);self.assertFalse(q["scoped_diagnostic_mask_class_verified"]);self.assertEqual(q["expected_mask_only_draws"],3)
    def test_projected_alias(self):
        r,c,p=self.make();p[(11,1)]=p[(3,0)];self.assertFalse(partition(r,c,p)["scoped_diagnostic_mask_class_verified"])
    def test_missing_other_mask(self):
        r,c,p=self.make();del p[(31,1)];q=partition(r,c,p);self.assertFalse(q["complete_finite_wrapper_candidate_population"]);self.assertFalse(q["scoped_diagnostic_mask_class_verified"])
    def test_wrong_arm(self):
        r,c,p=self.make();r["w0-a0-draw"]=r["w0-a1-draw"];self.assertFalse(partition(r,c,p)["scoped_diagnostic_mask_class_verified"])
    def test_clear(self):
        r,c,p=self.make();r["w0-a0-clear"]=r["w0-a0-draw"];q=partition(r,c,p);self.assertEqual(q["admitted_draws"],5);self.assertFalse(q["scoped_diagnostic_mask_class_verified"])
    def test_no_pair(self):
        r,c,p=self.make();r["w0-a0-draw"][0]["stages"]["vertex"]=(None,b"other","v");self.assertEqual(partition(r,c,p)["exact_pair_match_draws"],5)
    def test_classes(self):
        _,_,p=self.make();_,g=equivalence(p);self.assertEqual(sum(len(x["members"]) for x in g),32);self.assertEqual(len(g),30)
    def test_wrong_population(self):
        r,c,p=self.make();p[(2,0)]=self.data()[0]
        with self.assertRaisesRegex(ValueError,"partition_population"):partition(r,c,p)
    def test_no_arm_disjoint(self):
        r,c,p=self.make();p[(19,0)]=p[(3,0)];r["w0-a1-draw"]=r["w0-a0-draw"];self.assertFalse(partition(r,c,p)["admitted_arm_pair_classes_disjoint"])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","patch","audit"))
    for k in ("compile","scope","private","decoder","prior","replay","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_LIVE_ROUTE_EQUIVALENCE_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        if a.mode=="patch":
            need(old.swap.blob(old.read(a.compile,1048576))=="6493bcd6395f72f5536e4946bec53a27e7805f59","compile_pin")
            a.compile.write_text(patch_compile(a.compile.read_text()));a.scope.write_text(patch_scope(a.scope.read_text()))
            print("GT_SH_LIVE_ROUTE_EQUIVALENCE_PATCH_PASS");return
        q=audit(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_LIVE_ROUTE_EQUIVALENCE_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        s=str(e);print("GT_SH_LIVE_ROUTE_EQUIVALENCE_INCONCLUSIVE="+(s if re.fullmatch(r"[a-z0-9_]{1,80}",s) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
