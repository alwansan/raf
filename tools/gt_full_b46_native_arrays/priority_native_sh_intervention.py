"""Private native receiver SH causal intervention admission.
Keep all previous same-instance source and camera gates, but classify the new
input/route/RGB A/B/A evidence separately. No runtime-original lighting claim.
"""
import argparse, contextlib, copy, json, unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_renderer_context_gate as base

ROOT=Path("tools/gt_full_b46_native_arrays")
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
need=base.need
MASKS=(3,19)
FLAGS=("inputCoverageExact","markerNativeCoverageExact","baselineNativeCoverageExact","stableNativeCoverage","packedExact","configurationExact","finite","forward")
PIXELS=("inputLeft","inputRight","nativeLeft","nativeRight","markerLeft","markerRight")
BAD=("inputInvalid","markerInvalid","nativeInvalid","inputOutside","markerOutside","nativeOutside","inputRepeat","markerRepeat","nativeRepeat")
FRAME_KEYS=set(FLAGS+PIXELS+BAD+("step","expectedMask","inputMask","vertexMask","fragmentMask"))
ARM_KEYS={"mask","frames","rgbChangedLeft","rgbChangedRight","rgbChangedOutside","inputRestore","markerRestore","nativeRestore","completed"}
RESULT_FLAGS=("attempted","canarySupported","shaderErrorsAbsent","originalPropertyBlocksEmpty","settingsRestored")

def read(p):return json.loads(p.read_text(encoding="utf8"))
def priors():
    r=read(BASE/"priority-native-translated-marker-camera-actual-47546392096.json")
    q=r["observed"]
    need(r["actual_run"]==47546392096 and r["job_conclusion"]=="success" and q["all_context_controls_exact"] is True and q["instrumented_translated_automatic_route_all_witnesses"] is True,"context_sh_prior_camera")
    need(len(q["context_rows"])==3 and all(x["translated_route_marker"]["automatic_masks"]==[3,19,3] for x in q["context_rows"]),"context_sh_prior_masks")
    a=read(BASE/"forwardbase-sh-input-canary-actual-47549393692.json");v=a["actual"]
    need(a["run"]==47549393692 and a["conclusion"]=="success" and a["host_controls_passed"]==6 and v["trusted"] is True and v["exact_gpu_groups"]==4,"context_sh_prior_input")
    need({(g["method"],g["mask"]) for g in v["usable_paired_cases"]}=={(m,k) for m in ("vectors","arrays") for k in MASKS},"context_sh_prior_cases")
    j=read(BASE/"priority-native-translated-marker-ambient-route-join.json")
    need(j["camera_run"]==47546392096 and j["ambient_run"]==47540586691 and j["original_runtime_ambient_values_verified"] is False,"context_sh_prior_join")
    rows={(x["mask"],x["stage"]):x for x in j["matched_paired_source_stage_reports"]}
    need(set(rows)=={(k,s) for k in MASKS for s in ("vertex","fragment")} and all(x["partition"]=="paired" for x in rows.values()),"context_sh_paired")
    need(all(("sh_coefficients" in x["static_register_reference"])==(k[0]==3) for k,x in rows.items()),"context_sh_static_reference")
    return q

def patch_editor(source,destination):
    src=source.read_text(encoding="utf8")
    edits=(
        ("public static class PriorityNativeRendererContext {","public static partial class PriorityNativeRendererContext {"),
        ("public DualReceipt dualInstancing=new DualReceipt();","public DualReceipt dualInstancing=new DualReceipt();public SHResult shIntervention=new SHResult();"),
        ("            TranslatedRoutes(cam,a,b,mat,arms,translatedPlan,read,q,clear,mf[0]);","            TranslatedRoutes(cam,a,b,mat,arms,translatedPlan,read,q,clear,mf[0]);\n            SHIntervene(cam,a,b,mat,arms,read,row,clear,mf[0],nf);"),
    )
    for a,b in edits:
        need(src.count(a)==1,"context_sh_editor_anchor")
        src=src.replace(a,b,1)
    need(not destination.exists(),"context_sh_editor_destination")
    destination.write_text(src,encoding="utf8")

def valid_frame(f,step,mask,geometry,native):
    need(isinstance(f,dict) and set(f)==FRAME_KEYS,"context_sh_frame_schema")
    need(type(f["step"]) is int and f["step"]==step and type(f["expectedMask"]) is int and f["expectedMask"]==mask,"context_sh_frame_order")
    need(all(type(f[k]) is bool for k in FLAGS),"context_sh_frame_flags")
    need(all(type(f[k]) is int and -1<=f[k]<=31 for k in ("inputMask","vertexMask","fragmentMask")),"context_sh_frame_masks")
    need(all(type(f[k]) is int and 0<=f[k]<=4096 for k in PIXELS+BAD),"context_sh_frame_counts")
    for x in ("input","native","marker"):
        need(f[x+"Left"]+f[x+"Right"]<=4096,"context_sh_pixel_bound")
    return (all(f[k] for k in FLAGS) and f["inputMask"]==f["vertexMask"]==f["fragmentMask"]==mask
            and all(f[k]==0 for k in BAD)
            and (f["inputLeft"],f["inputRight"])==geometry
            and (f["nativeLeft"],f["nativeRight"])==(f["markerLeft"],f["markerRight"])==native
            and min(*geometry,*native)>0)

def classify_arm(a,mask,geometry,native,trusted):
    need(isinstance(a,dict) and set(a)==ARM_KEYS and type(a["mask"]) is int and a["mask"]==mask,"context_sh_arm_schema")
    need(type(a["completed"]) is bool and isinstance(a["frames"],list) and len(a["frames"])<=3,"context_sh_arm_population")
    need(all(type(a[k]) is int and 0<=a[k]<=4096 for k in ("rgbChangedLeft","rgbChangedRight","rgbChangedOutside")),"context_sh_rgb_counts")
    need(sum(a[k] for k in ("rgbChangedLeft","rgbChangedRight","rgbChangedOutside"))<=4096,"context_sh_rgb_bound")
    need(all(type(a[k]) is int and -1<=a[k]<=4096 for k in ("inputRestore","markerRestore","nativeRestore")),"context_sh_restore_counts")
    matches=[valid_frame(f,i,mask,geometry,native) for i,f in enumerate(a["frames"])]
    complete=bool(trusted and a["completed"] and len(matches)==3 and all(matches)
        and a["inputRestore"]==a["markerRestore"]==a["nativeRestore"]==a["rgbChangedOutside"]==0
        and a["rgbChangedLeft"]<=native[0] and a["rgbChangedRight"]<=native[1])
    state="unproved"
    if complete:state="rgb_response_observed" if a["rgbChangedLeft"]+a["rgbChangedRight"] else "no_rgb_response_observed"
    return dict(mask=mask,state=state,accepted=complete,valid_frames=sum(matches),observed=a)

def observe(q,dual,trust):
    need(isinstance(q,dict) and set(q)==set(RESULT_FLAGS)|{"arms"},"context_sh_result_schema")
    need(all(type(q[k]) is bool for k in RESULT_FLAGS) and isinstance(q["arms"],list) and len(q["arms"])<=2,"context_sh_result_flags")
    ms=dual["markerFrames"];ns=dual["nativeFrames"]
    trusted=bool(trust and all(q[k] for k in RESULT_FLAGS) and len(ms)==len(ns)==3)
    result=[]
    for i,a in enumerate(q["arms"]):
        geom=(ms[i]["left"],ms[i]["right"]) if i<len(ms) else (0,0)
        native=(ns[i]["left"],ns[i]["right"]) if i<len(ns) else (0,0)
        result.append(classify_arm(a,MASKS[i],geom,native,trusted))
    return dict(trusted=trusted,arms=result)

def audit(a,out):
    prior=priors()
    base.audit(a,out)
    raw=read(a.private/"priority-native-draw-result.json")
    need(len(raw["rows"])==len(out["context_rows"])<=3,"context_sh_rows")
    counts=Counter()
    rows=[]
    for i,(r,context) in enumerate(zip(raw["rows"],out["context_rows"],strict=True)):
        old=prior["context_rows"][i]
        dual=r["dualInstancing"]
        old_dual=old["dual_instancing"]["observed"]
        # These same-instance baseline geometry counts must match the prior
        # exact cohort. Exact pixel equality inside this run is checked in Unity.
        same_cohort=all([(x["left"],x["right"]) for x in dual[k]]==[(x["left"],x["right"]) for x in old_dual[k]] for k in ("markerFrames","nativeFrames"))
        trusted=bool(out["all_context_controls_exact"] and out["settings_restored"] and out["public_keywords_unchanged"]
            and same_cohort and context["translated_route_marker"]["actual_instrumented_route_observed"]
            and context["translated_route_marker"]["automatic_masks"]==[3,19,3]
            and context["dual_instancing"]["native_automatic_dual_coverage_verified"]
            and r["assetUnchanged"] is True and r["meshIdentity"] is True and r["materialIdentity"] is True)
        report=observe(r["shIntervention"],dual,trusted)
        rows.append(dict(witness=i,prior_cohort_counts_reproduced=same_cohort,**report))
        for arm in report["arms"]:counts[arm["state"]]+=1
        counts["not_visited"]+=2-len(report["arms"])
    counts["not_visited"]+=2*(3-len(rows))
    need(sum(counts.values())==6,"context_sh_arm_partition")
    accepted=counts["rgb_response_observed"]+counts["no_rgb_response_observed"]
    out.update(status="OBSERVED_PRIORITY_NATIVE_SH_INTERVENTION",phase="complete",sh_intervention_rows=rows,sh_intervention_counts=dict(counts),
        sh_accepted_arms=accepted,sh_all_six_arms_admitted=accepted==6,
        original_sh_inputs_verified=False,original_runtime_keyword_route_verified=False,original_scene_lighting_verified=False,
        production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def frame(self,step,mask):
        f=dict.fromkeys(FLAGS,True);f.update(dict.fromkeys(BAD,0))
        f.update(step=step,expectedMask=mask,inputMask=mask,vertexMask=mask,fragmentMask=mask,
            inputLeft=12,inputRight=13,nativeLeft=8,nativeRight=9,markerLeft=8,markerRight=9)
        return f
    def arm(self,mask=3):
        return dict(mask=mask,frames=[self.frame(i,mask) for i in range(3)],rgbChangedLeft=2,rgbChangedRight=3,rgbChangedOutside=0,inputRestore=0,markerRestore=0,nativeRestore=0,completed=True)
    def check(self,a,trust=True):return classify_arm(a,3,(12,13),(8,9),trust)
    def test_priors(self):self.assertEqual(len(priors()["context_rows"]),3)
    def test_effect(self):self.assertEqual(self.check(self.arm())["state"],"rgb_response_observed")
    def test_no_effect(self):
        a=self.arm();a["rgbChangedLeft"]=a["rgbChangedRight"]=0
        self.assertEqual(self.check(a)["state"],"no_rgb_response_observed")
    def test_reject_route(self):
        a=self.arm();a["frames"][1]["fragmentMask"]=19
        self.assertFalse(self.check(a)["accepted"])
    def test_reject_input(self):
        a=self.arm();a["frames"][1]["inputInvalid"]=1
        self.assertFalse(self.check(a)["accepted"])
    def test_reject_restore(self):
        a=self.arm();a["nativeRestore"]=1
        self.assertFalse(self.check(a)["accepted"])
    def test_reject_untrusted(self):self.assertFalse(self.check(self.arm(),False)["accepted"])
    def test_reject_coverage(self):
        a=self.arm();a["frames"][0]["baselineNativeCoverageExact"]=False
        self.assertFalse(self.check(a)["accepted"])
    def test_reject_outside(self):
        a=self.arm();a["rgbChangedOutside"]=1
        self.assertFalse(self.check(a)["accepted"])
    def test_reject_count(self):
        a=self.arm();a["rgbChangedLeft"]=9
        self.assertFalse(self.check(a)["accepted"])
    def test_reject_private_field(self):
        a=self.arm();a["frames"][0]["private"]="payload"
        with self.assertRaises(ValueError):self.check(a)
    def test_patch(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"p.cs"
            patch_editor(ROOT/"PriorityNativeRendererContext.cs",p)
            s=p.read_text()
            self.assertEqual(s.count("SHIntervene(cam,a,b,mat,arms,read,row,clear,mf[0],nf);"),1)
            self.assertEqual(s.count("public static partial class PriorityNativeRendererContext"),1)
            with self.assertRaises(ValueError):patch_editor(ROOT/"PriorityNativeRendererContext.cs",p)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("patch-editor","audit"))
    for k in ("source","destination","private","receipt","out","project","decoder"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run-id");a=ap.parse_args()
    if a.mode=="patch-editor":
        priors();patch_editor(a.source,a.destination);return 0
    out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_SH_INTERVENTION",phase="start",original_identifiers_exported=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"priority-native-sh-intervention-audit-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            audit(a,out)
    except Exception as ex:
        out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_SH_INTERVENTION",phase="blocked",rejection="private_contract_unproved",production=False,device=False,XAPK=False)
        if type(ex) is ValueError and len(ex.args)==1 and isinstance(ex.args[0],str) and base.re.fullmatch(r"(?:context|color|draw)_[a-z_]{1,80}",ex.args[0]):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    # Same aggregate already written to artifact; stdout contains no pixels/identifiers.
    print("GT_PRIORITY_NATIVE_SH_INTERVENTION "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())
