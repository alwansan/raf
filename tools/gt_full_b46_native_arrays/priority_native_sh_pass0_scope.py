"""Same-run full versus exact first-pass-only native SH causal comparisons.
The full wrapper remains the unchanged control. Do not infer direct register
consumption, original runtime inputs, or game/device equivalence.
"""
import argparse
import contextlib
import json
import re
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_sh_band_intervention as band
from tools.gt_full_b46_native_arrays import priority_native_sh_intervention as old
from tools.gt_full_b46_native_arrays import priority_native_renderer_context_gate as base
from tools.gt_full_b46_native_arrays import priority_native_translated_marker_camera as marker

need=band.need
read=band.read
BASE=band.BASE
ARMS=band.ARMS
PRIOR=BASE/"priority-native-renderer-sh-band-intervention-actual-47559095437.json"
NAMES=("sh-pass0-native.shader","sh-pass0-marker.shader")
PLAN="sh-pass0-scope-plan.json"
FLAGS=("attempted","isolatedShadersExact","isolatedShadersUnchanged")
COMPARE_KEYS={"band","mask","rgbDiff","rgbaDiff","effectDeltaLeft","effectDeltaRight","effectDeltaOutside","completed"}

def priors():
    band.priors()
    r=read(PRIOR)
    need(r["run"]==47559095437 and r["conclusion"]=="success" and
         r["accepted_arms"]==r["response_arms"]==12 and r["valid_frames"]==36 and
         r["new_band_controls"]==12 and r["l0_held_constant_in_admitted_arms"] is True and
         r["source_packet_unchanged"] is True and r["material_packet_unchanged"] is True and
         r["settings_restored"] is True and r["all_context_controls_exact"] is True and
         r["direct_original_sh_consumption_verified"] is False,"context_sh_pass0_prior")
    need(len(r["sh_band_rows"])==3,"context_sh_pass0_prior_population")
    for i,w in enumerate(r["sh_band_rows"]):
        need(w["witness"]==i and w["trusted"] is True and
             w["prior_cohort_counts_reproduced"] is True and len(w["arms"])==4,"context_sh_pass0_prior_witness")
        for (b,m),a in zip(ARMS,w["arms"],strict=True):
            o=a["observed"];f=o["frames"][0]
            need(a["accepted"] is True and a["state"]=="rgb_response_observed" and
                 a["band"]==b and a["mask"]==m and o["rgbChangedLeft"]>0 and o["rgbChangedRight"]>0 and
                 band.classify_arm(dict(o,band=b),b,m,(f["inputLeft"],f["inputRight"]),(f["nativeLeft"],f["nativeRight"]),True)["accepted"],
                 "context_sh_pass0_prior_arm")
    return r

def isolate(text,name):
    hits=list(base.PASS.finditer(text));need(len(hits)==4,"context_sh_pass0_four_passes")
    first=text[hits[0].start():hits[1].start()]
    need(first.endswith("ENDHLSL\n}\n") and len(list(marker.BLOCK.finditer(first)))==1,"context_sh_pass0_boundary")
    mode,wrappers=base.single_passes(text)
    # Only the original-state arm. No normalization of LightMode or shader math.
    out=marker.renamed(wrappers[0],name)
    result=list(base.PASS.finditer(out));need(len(result)==1,"context_sh_pass0_single")
    need(out[result[0].start():]==first+"}\nFallback Off\n}\n","context_sh_pass0_state_math")
    return mode,out

def expected(dp):
    plans=[read(dp/"engine-camera-plan.json"),read(dp/"translated-marker-camera-plan.json")]
    files=("engine-automatic.shader","marker-automatic.shader")
    need(plans[0]["routes"]==plans[1]["routes"],"context_sh_pass0_routes")
    result=[]
    for i,(p,f) in enumerate(zip(plans,files,strict=True)):
        a=p["arms"][1]
        need(p["schema"]==1 and a["file"]==f and a["engineRouted"] is True and
             marker.digest(dp/f)==a["sha256"],"context_sh_pass0_parent")
        result.append(isolate((dp/f).read_text(encoding="utf8"),("NativeSHScopePass0","MarkedSHScopePass0")[i]))
    need(result[0][0]==result[1][0],"context_sh_pass0_tag")
    return [x[1] for x in result]

def stage_scope(dp):
    priors();bodies=expected(dp)
    need(not any((dp/n).exists() for n in (*NAMES,PLAN)),"context_sh_pass0_destination")
    for n,t in zip(NAMES,bodies,strict=True):(dp/n).write_text(t,encoding="utf8")
    p=dict(schema=1,nativeSha=marker.digest(dp/NAMES[0]),markerSha=marker.digest(dp/NAMES[1]))
    (dp/PLAN).write_text(json.dumps(p,sort_keys=True,separators=(",",":"))+"\n")

def verify_scope(dp,project):
    bodies=expected(dp);p=read(dp/PLAN)
    need(set(p)=={"schema","nativeSha","markerSha"} and p["schema"]==1,"context_sh_pass0_plan")
    for n,t,k in zip(NAMES,bodies,("nativeSha","markerSha"),strict=True):
        need((dp/n).read_text(encoding="utf8")==t and marker.digest(dp/n)==p[k] and
             (project/"Assets"/n).is_file() and marker.digest(project/"Assets"/n)==p[k],"context_sh_pass0_import_hash")

def patch(source,dest):
    old.patch_editor(source,dest)
    s=dest.read_text(encoding="utf8")
    anchor="public SHResult shIntervention=new SHResult();"
    need(s.count(anchor)==1,"context_sh_pass0_editor_anchor")
    dest.write_text(s.replace(anchor,anchor+"public SHResult shPass0=new SHResult();public SHScopeComparison shScopeComparison=new SHScopeComparison();",1),encoding="utf8")

def compare(c,full,isolated,prior,geometry,native,trust):
    need(isinstance(c,dict) and set(c)==COMPARE_KEYS,"context_sh_pass0_compare_schema")
    need(type(c["band"]) is int and type(c["mask"]) is int and
         (c["band"],c["mask"])==(full["band"],full["mask"])==(isolated["band"],isolated["mask"]),"context_sh_pass0_compare_order")
    need(type(c["completed"]) is bool,"context_sh_pass0_complete")
    for k in ("rgbDiff","rgbaDiff"):
        need(isinstance(c[k],list) and len(c[k])==3 and all(type(n) is int and 0<=n<=4096 for n in c[k]),"context_sh_pass0_diff")
    need(all(x<=y for x,y in zip(c["rgbDiff"],c["rgbaDiff"],strict=True)),"context_sh_pass0_diff_partition")
    for k in ("effectDeltaLeft","effectDeltaRight","effectDeltaOutside"):
        need(type(c[k]) is int and 0<=c[k]<=4096,"context_sh_pass0_delta")
    same=full["accepted"] and all(full["observed"][k]==prior["observed"][k] for k in
         ("rgbChangedLeft","rgbChangedRight","rgbChangedOutside","inputRestore","markerRestore","nativeRestore"))
    admitted=bool(trust and same and isolated["accepted"] and c["completed"] and
                  c["effectDeltaOutside"]==0 and c["effectDeltaLeft"]<=native[0] and
                  c["effectDeltaRight"]<=native[1] and all(n<=sum(native) for n in c["rgbaDiff"]))
    state="unproved"
    if admitted:
        if not any(c["rgbaDiff"]) and c["effectDeltaLeft"]==c["effectDeltaRight"]==0:state="pass0_full_rgba_and_effect_equal"
        elif not c["effectDeltaLeft"] and not c["effectDeltaRight"]:state="pass0_effect_equal_frame_difference"
        elif isolated["state"]=="no_rgb_response_observed":state="full_response_pass0_no_response"
        else:state="pass0_response_differs_from_full"
    return dict(band=c["band"],mask=c["mask"],state=state,accepted=admitted,
                prior_full_effect_counts_reproduced=bool(same),isolated_state=isolated["state"],observed=c)

def audit(a,out):
    historical=priors()
    band.audit(a,out)
    dp=a.private/"priority-native-draw-private"
    verify_scope(dp,a.project)
    raw=read(a.private/"priority-native-draw-result.json")
    need(len(raw["rows"])==len(out["sh_band_rows"])<=3,"context_sh_pass0_rows")
    result=[];counts=Counter();cells=Counter()
    for i,(r,f) in enumerate(zip(raw["rows"],out["sh_band_rows"],strict=True)):
        d=r["dualInstancing"];q=r["shScopeComparison"]
        need(isinstance(q,dict) and set(q)==set(FLAGS)|{"arms"} and
             all(type(q[k]) is bool for k in FLAGS) and isinstance(q["arms"],list) and
             len(q["arms"])<=4,"context_sh_pass0_result")
        trust=bool(f["trusted"] and all(q[k] for k in FLAGS) and out["sh_band_all_12_arms_admitted"])
        isolated=band.observe(r["shPass0"],d,trust)
        rows=[]
        for j,c in enumerate(q["arms"]):
            need(j<len(f["arms"]) and j<len(isolated["arms"]),"context_sh_pass0_pair")
            m=d["markerFrames"][j%2];n=d["nativeFrames"][j%2]
            item=compare(c,f["arms"][j],isolated["arms"][j],historical["sh_band_rows"][i]["arms"][j],
                         (m["left"],m["right"]),(n["left"],n["right"]),trust)
            rows.append(item);counts[item["state"]]+=1;cells[(item["band"],item["mask"],item["state"])]+=1
        for b,m in ARMS[len(rows):]:counts["not_visited"]+=1;cells[(b,m,"not_visited")]+=1
        result.append(dict(witness=i,isolated=isolated,comparisons=rows))
    for _ in range(3-len(result)):
        for b,m in ARMS:counts["not_visited"]+=1;cells[(b,m,"not_visited")]+=1
    need(sum(counts.values())==12 and all(sum(v for (x,y,z),v in cells.items() if (x,y)==(b,m))==3 for b,m in ARMS),"context_sh_pass0_partition")
    out.update(status="OBSERVED_PRIORITY_NATIVE_SH_PASS0_SCOPE",phase="complete",sh_pass0_rows=result,
        sh_pass0_counts=dict(counts),sh_pass0_cells=[dict(band=b,mask=m,state=s,count=n) for (b,m,s),n in sorted(cells.items())],
        sh_pass0_accepted_arms=sum(n for k,n in counts.items() if k not in ("unproved","not_visited")),
        direct_original_sh_consumption_verified=False,original_sh_inputs_verified=False,
        original_runtime_keyword_route_verified=False,original_scene_lighting_verified=False,
        production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def source(self):
        return 'Shader "Original" {\nProperties { }\nSubShader {\n'+''.join('Pass {\nTags { "LightMode" = "Forwardbase" }\nHLSLPROGRAM\nfloat x%d;\nENDHLSL\n}\n'%i for i in range(4))+'}\nFallback Off\n}\n'
    def test_prior(self):self.assertEqual(priors()["valid_frames"],36)
    def test_exact_isolate(self):
        mode,t=isolate(self.source(),"Fixture")
        self.assertEqual(mode,"forward_base_spelling_variant")
        self.assertIn('float x0;',t);self.assertNotIn('float x1;',t)
        self.assertIn('"Forwardbase"',t);self.assertEqual(t.count("\nPass {\n"),1)
    def test_wrong_count(self):
        with self.assertRaises(ValueError):isolate(self.source().replace("Pass {","Other {",1),"Fixture")
    def test_patch(self):
        with tempfile.TemporaryDirectory() as d:
            dst=Path(d)/"p.cs";patch(old.ROOT/"PriorityNativeRendererContext.cs",dst)
            self.assertEqual(dst.read_text().count("public SHResult shPass0=new SHResult();"),1)
    def sample(self):
        f=band.Controls().arm(1,3);a=band.classify_arm(f,1,3,(12,13),(8,9),True)
        c=dict(band=1,mask=3,rgbDiff=[0,0,0],rgbaDiff=[0,0,0],effectDeltaLeft=0,effectDeltaRight=0,effectDeltaOutside=0,completed=True)
        return c,a
    def check(self,c,f,i=None,p=None,trust=True):
        return compare(c,f,i if i is not None else f,p if p is not None else f,(12,13),(8,9),trust)
    def test_equal(self):
        c,f=self.sample();self.assertEqual(self.check(c,f)["state"],"pass0_full_rgba_and_effect_equal")
    def test_frame_difference(self):
        c,f=self.sample();c["rgbaDiff"]=[1,1,1];self.assertEqual(self.check(c,f)["state"],"pass0_effect_equal_frame_difference")
    def test_effect_diff(self):
        c,f=self.sample();c["effectDeltaLeft"]=1;c["rgbDiff"]=[0,1,0];c["rgbaDiff"]=[0,1,0]
        self.assertEqual(self.check(c,f)["state"],"pass0_response_differs_from_full")
    def test_no_response(self):
        c,f=self.sample();c["effectDeltaLeft"]=1
        i=dict(f,state="no_rgb_response_observed")
        self.assertEqual(self.check(c,f,i)["state"],"full_response_pass0_no_response")
    def test_outside(self):
        c,f=self.sample();c["effectDeltaOutside"]=1;self.assertFalse(self.check(c,f)["accepted"])
    def test_drift(self):
        c,f=self.sample();p=dict(f,observed=dict(f["observed"],rgbChangedLeft=0))
        self.assertFalse(self.check(c,f,p=p)["accepted"])
    def test_unproved(self):
        c,f=self.sample();self.assertFalse(self.check(c,f,trust=False)["accepted"])
    def test_schema(self):
        c,f=self.sample();c["pixels"]=[]
        with self.assertRaises(ValueError):self.check(c,f)
    def test_diff_partition(self):
        c,f=self.sample();c["rgbDiff"]=[1,0,0]
        with self.assertRaises(ValueError):self.check(c,f)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage-scope","patch-editor","audit"))
    for k in ("private","receipt","out","project","decoder","source","destination"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="stage-scope":
        stage_scope(a.private/"priority-native-draw-private");return 0
    if a.mode=="patch-editor":
        priors();patch(a.source,a.destination);return 0
    out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_SH_PASS0_SCOPE",phase="start",
             original_identifiers_exported=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"priority-native-sh-pass0-audit-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):audit(a,out)
    except Exception:
        out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_SH_PASS0_SCOPE",phase="blocked",
                 rejection="private_contract_unproved",production=False,device=False,XAPK=False)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_PRIORITY_NATIVE_SH_PASS0_SCOPE "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())
