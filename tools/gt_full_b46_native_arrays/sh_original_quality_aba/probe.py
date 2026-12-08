"""Private source-derived quality intervention, no shader/payload export.
Reuse existing exact source/material/context admission. Raw pixel readbacks
remain runner-private, independent result is a bounded aggregate.
"""
import argparse,json,math,re,struct,tempfile,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.priority_native_sh_pass0_target_swap import blob,pixels,coverage,delta,effect,same,N,SIDE,TOL
BASE="tools/gt_full_b46_native_arrays/PriorityNativeSHPass0Scope.cs"
PINS={
"clients/GT/sessions/20261208-sh-original-state-pass0-target-swap-actual-47995353167.json":"3ae563e7475a7e9bac27feac694d17262fd2f544",
"clients/GT/sessions/20261209-sh-live-stage-layout-prefix-actual-48170907552.json":"f1e14e2a2326c85b9df541add41605adfe020e53",
"clients/GT/sessions/20261209-sh-named-resource-quality-aba-actual-48175619222.json":"7a0edd43394cc9d1debfd46e732a749dfcd8c297"}
A1="    static void SHIntervene(Camera cam,MeshRenderer a,MeshRenderer b,Material mat,Shader[] shaders,Texture2D read,Row row,Color[] clear,Color[] geometry,Color[][] baseline){"
A2="                    frame.nativeRepeat=Delta(output[step],DualPixels(cam,a,b,native,read),false);"
TAGS=("clear","geometry","first","changed","changed-repeat","restore")
def need(ok,reason):
    if not ok:raise ValueError(reason)
def history():
    out=[]
    for name,pin in PINS.items():
        b=Path(name).read_bytes();need(0<len(b)<=262144 and blob(b)==pin,"history_pin");out.append(json.loads(b))
    a,b,c=out
    need([v["run"] for v in out]==[47995353167,48170907552,48175619222] and all(v["actual_observed"] and v["independent_aggregate_pass"] for v in out),"history_runs")
    need(a["cleanup_pass"] and a["observed"]["frames"]==36 and a["observed"]["bit_exact_comparison_vectors"]==737280,"target_prior")
    need(b["private_cleanup_pass"] and b["observed"]["metrics"]["ROOT_MATCH"]==123 and b["reflection"]["all_declared_root_counts_cross_checked"] and not b["original_binding_verified"],"stage_prior")
    q=c["observed"];need(c["cleanup_pass"] and q["causal_quality_correction_verified"] and q["numerical_binding_witness_recovered"] and [x["matched_channels"] for x in q["arms"]]==[96,192,96] and q["max_restore_error"]==0 and not c["original_binding_verified"],"quality_prior")
def patch(s,inc):
    need(s.count(A1)==s.count(A2)==1 and "SHQualityProbe(" not in s and inc.count("static void SHQualityProbe(")==1,"anchors")
    return s.replace(A1,inc+"\n"+A1+"\n        SHQualityWitness++;",1).replace(A2,A2+"\n                    if(passes==1)SHQualityProbe(cam,a,b,native,read,band,arm,step,output[step],clear,geometry);",1)
def meta(s):
    need(re.fullmatch(r"[0-9]{1,3}( [0-9]{1,3}){10}",s) is not None,"frame_marker")
    x=list(map(int,s.split()));a,b,n,t,p,l,tr,o,z,one,hi=x
    need(a in (0,1,2) and b==(2 if a==0 else 0) and 0<=t<=n<=128 and p+l+tr+o==t==z+one+hi,"sampler_partition")
    return x
def frame(root,key,expected):
    p=root/(key+"-done.txt");need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=128,"marker_extent")
    m=meta(p.read_text());v={k:pixels(root/(key+"-"+k+".bin")) for k in TAGS}
    clear=v["clear"][1];geo=v["geometry"][1];a=v["first"][1];b=v["changed"][1];c=v["restore"][1]
    need(coverage(a,clear)==expected and min(expected)>0,"baseline_coverage")
    need(delta(a,c)==0 and delta(b,v["changed-repeat"][1])==0,"repeat_restore")
    bit_a=sum(x==y for x,y in zip(struct.iter_unpack("<4I",v["first"][0]),struct.iter_unpack("<4I",v["restore"][0]),strict=True))
    bit_b=sum(x==y for x,y in zip(struct.iter_unpack("<4I",v["changed"][0]),struct.iter_unpack("<4I",v["changed-repeat"][0]),strict=True))
    rgb=rgba=removed=added=outside=0;maxerr=0.
    for x,y,z,g in zip(a,b,clear,geo,strict=True):
        cov_a=not same(x,z);cov_b=not same(y,z)
        rgba+=int(not same(x,y));rgb+=int(not same(x,y,3))
        removed+=int(cov_a and not cov_b);added+=int(cov_b and not cov_a)
        outside+=int(cov_b and same(g,z));maxerr=max(maxerr,max(abs(i-j) for i,j in zip(x,y,strict=True)))
    return dict(meta=m,rgba_changed=rgba,rgb_changed=rgb,coverage_removed=removed,coverage_added=added,changed_coverage_outside_geometry=outside,max_error=maxerr,bit_exact_restore_vectors=bit_a,bit_exact_repeat_vectors=bit_b),a,clear
def audit(root,out):
    need(root.is_dir() and not root.is_symlink(),"root")
    need(out["phase"]=="complete" and out["sh_pass0_accepted_arms"]==12 and out["sh_band_all_12_arms_admitted"] and out["all_context_controls_exact"] and out["settings_restored"] and out["public_keywords_unchanged"],"base_admission")
    need(out["all_507_same_instance_native_mips_sampler_identity_exact"] and out["all_201_native_material_saved_texture_links_and_uv_exact"],"resource_admission")
    rows=out["sh_pass0_rows"];need(len(rows)==3,"witness_count")
    names=set();n=effects=0;records=[];hist=[0]*3
    for i,r in enumerate(rows):
        need(r["witness"]==i and r["isolated"]["trusted"] and len(r["isolated"]["arms"])==len(r["comparisons"])==4,"witness")
        for j,(a,c) in enumerate(zip(r["isolated"]["arms"],r["comparisons"],strict=True)):
            band,arm=j//2+1,j%2;mask=(3,19)[arm]
            need(a["accepted"] and a["state"]=="rgb_response_observed" and c["accepted"] and c["state"]=="pass0_full_rgba_and_effect_equal" and a["band"]==band and a["mask"]==mask and c["band"]==band and c["mask"]==mask,"prior_replay")
            q=a["observed"];need(len(q["frames"])==3,"frames")
            pp=[];cc=[];prev=None
            for step,f in enumerate(q["frames"]):
                need(f["step"]==step and f["expectedMask"]==mask and f["vertexMask"]==f["fragmentMask"]==mask,"route")
                key=f"{i}-{band}-{arm}-{step}";names.update({key+"-"+k+".bin" for k in TAGS}|{key+"-done.txt"})
                t,v,cl=frame(root,key,(f["nativeLeft"],f["nativeRight"]))
                need(prev is None or prev==t["meta"],"settings_drift");prev=t["meta"]
                hist[prev[0]]+=1;records.append(t);pp.append(v);cc.append(cl);n+=1
            need(delta(cc[0],cc[1])==delta(cc[0],cc[2])==0 and delta(pp[0],pp[2])==0,"coefficient_restore")
            e=effect(pp[0],pp[1],cc[0]);need(e==(q["rgbChangedLeft"],q["rgbChangedRight"],q["rgbChangedOutside"]) and min(e[:2])>0 and e[2]==0,"coefficient_effect")
            effects+=1
    need({p.name for p in root.iterdir()}==names and n==36 and effects==12,"population")
    sums={k:sum(r[k] for r in records) for k in ("rgba_changed","rgb_changed","coverage_removed","coverage_added","changed_coverage_outside_geometry","bit_exact_restore_vectors","bit_exact_repeat_vectors")}
    return dict(scope="original_derived_exact_state_pass0_isolated_quality_intervention",witnesses=3,arms=12,frames=36,readback_vectors=36*6*N,comparison_vectors=36*2*N,repeat_restore_within_historical_tolerance_vectors=36*2*N,original_quality_histogram=hist,changed_frames=sum(r["rgba_changed"]>0 for r in records),rgb_changed_frames=sum(r["rgb_changed"]>0 for r in records),max_quality_intervention_error=max(r["max_error"] for r in records),texture_property_occurrence_counts=[sum(r["meta"][i] for r in records) for i in range(2,11)],**sums,coefficient_response_arms=effects,exact_managed_texture_state_restored=True,original_source_packet_replayed=True,original_material_packet_replayed=True,original_quality_setting_changed_in_production=False,actual_vulkan_sampler_descriptor_observed=False,actual_vulkan_descriptor_binding_observed=False,original_binary_module_identity_verified=False,original_resource_binding_verified=False,original_output_causality_verified=False,game_render_verified=False,original_identifiers_exported=False,original_payload_exported=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def make(self,root,change=True):
        c=[(0.,0.,0.,0.)]*N;a=list(c);b=list(c)
        for i in (0,SIDE-1):a[i]=(1.,.5,.25,1.);b[i]=(2.,.5,.25,1.) if change else a[i]
        key="0-1-0-0"
        for k in TAGS:
            v=c if k=="clear" else b if k in ("changed","changed-repeat") else a
            (root/(key+"-"+k+".bin")).write_bytes(b"".join(struct.pack("<4f",*x) for x in v))
        (root/(key+"-done.txt")).write_text("2 0 4 3 1 1 1 0 0 2 1");return key
    def test_history(self):history()
    def test_patch(self):
        s=patch(A1+"\n"+A2,"static void SHQualityProbe(")
        self.assertEqual(s.count("SHQualityWitness++;"),1);self.assertEqual(s.count("if(passes==1)SHQualityProbe"),1)
    def test_duplicate(self):
        with self.assertRaises(ValueError):patch(A1*2+A2,"static void SHQualityProbe(")
    def test_quality(self):self.assertEqual(meta("0 2 4 3 1 1 1 0 0 2 1")[:2],[0,2])
    def test_wrong_quality(self):
        with self.assertRaises(ValueError):meta("2 2 4 3 1 1 1 0 0 2 1")
    def test_partition(self):
        with self.assertRaises(ValueError):meta("2 0 4 3 1 1 1 0 0 1 1")
    def test_change(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);k=self.make(r);q=frame(r,k,(1,1))[0];self.assertEqual(q["rgb_changed"],2);self.assertEqual(q["bit_exact_restore_vectors"],N)
    def test_no_change(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);k=self.make(r,False);self.assertEqual(frame(r,k,(1,1))[0]["rgba_changed"],0)
    def reject(self,tag):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);k=self.make(r);p=r/(k+"-"+tag+".bin");p.write_bytes(struct.pack("<f",99.)+p.read_bytes()[4:])
            with self.assertRaises(ValueError):frame(r,k,(1,1))
    def test_restore(self):self.reject("restore")
    def test_repeat(self):self.reject("changed-repeat")
    def test_nonfinite(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);k=self.make(r);p=r/(k+"-first.bin");p.write_bytes(struct.pack("<f",float("nan"))+p.read_bytes()[4:])
            with self.assertRaises(ValueError):frame(r,k,(1,1))
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","patch","audit"))
    for k in ("source","destination","inc","raw","base","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_ORIGINAL_QUALITY_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        history()
        if a.mode=="patch":
            b=a.source.read_bytes();need(blob(b)=="4dc2e855f8ba5688a48a49083935a9d2d411350d","source_pin")
            a.destination.write_text(patch(b.decode("utf8"),a.inc.read_text()),encoding="utf8");return
        need(a.base.is_file() and 0<a.base.stat().st_size<=64*1024*1024,"base_extent")
        q=audit(a.raw,json.loads(a.base.read_bytes()))
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_SH_ORIGINAL_QUALITY "+json.dumps(q,sort_keys=True))
    except (ValueError,OSError,KeyError,TypeError) as e:
        z=str(e);print("GT_SH_ORIGINAL_QUALITY_INCONCLUSIVE="+(z if z.isidentifier() else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
