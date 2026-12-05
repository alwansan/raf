"""Authenticate isolated L1-x and L2-m8 causal RGB arms, with fixed L0.
Use the existing native scene and route gates without changing their thresholds.
A successful arm does not prove original runtime lighting or direct SH reads.
"""
import argparse
import contextlib
import json
import unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_sh_intervention as old
from tools.gt_full_b46_native_arrays import priority_native_renderer_context_gate as base

BASE = old.BASE
need = old.need
read = old.read
ARMS = ((1,3),(1,19),(2,3),(2,19))

def priors():
    camera = old.priors()
    r = read(BASE/"priority-native-renderer-sh-intervention-actual-47553209435.json")
    need(r["run"] == 47553209435 and r["accepted_arms"] == r["response_arms"] == 6
         and r["valid_frames"] == 18 and r["masks"] == [3,19]
         and r["source_packet_unchanged"] is True and r["settings_restored"] is True
         and r["original_sh_inputs_verified"] is False and r["original_scene_lighting_verified"] is False
         and r["original_runtime_keyword_route_verified"] is False, "context_sh_band_prior")
    need(len(r["sh_intervention_rows"]) == 3, "context_sh_band_prior_rows")
    for i,w in enumerate(r["sh_intervention_rows"]):
        need(w["witness"] == i and w["trusted"] is True and
             w["prior_cohort_counts_reproduced"] is True and len(w["arms"]) == 2,
             "context_sh_band_prior_witness")
        for j,a in enumerate(w["arms"]):
            o=a["observed"]
            need(a["mask"] == o["mask"] == old.MASKS[j] and a["accepted"] is True
                 and a["state"] == "rgb_response_observed" and a["valid_frames"] == 3
                 and o["rgbChangedLeft"] > 0 and o["rgbChangedRight"] > 0,
                 "context_sh_band_prior_arm")
            f=o["frames"][0]
            need(old.classify_arm(o,old.MASKS[j],(f["inputLeft"],f["inputRight"]),
                (f["nativeLeft"],f["nativeRight"]),True)["accepted"], "context_sh_band_prior_gate")
    return camera,r

def classify_arm(a,band,mask,geometry,native,trusted):
    need(isinstance(a,dict) and set(a)==old.ARM_KEYS|{"band"} and
         type(a["band"]) is int and a["band"]==band, "context_sh_band_arm_schema")
    q={k:v for k,v in a.items() if k!="band"}
    return dict(band=band,**old.classify_arm(q,mask,geometry,native,trusted))

def observe(q,dual,trust):
    need(isinstance(q,dict) and set(q)==set(old.RESULT_FLAGS)|{"arms"}, "context_sh_band_schema")
    need(all(type(q[k]) is bool for k in old.RESULT_FLAGS)
         and isinstance(q["arms"],list) and len(q["arms"])<=len(ARMS),
         "context_sh_band_population")
    ms=dual["markerFrames"]; ns=dual["nativeFrames"]
    trusted=bool(trust and all(q[k] for k in old.RESULT_FLAGS) and len(ms)==len(ns)==3)
    result=[]
    for i,a in enumerate(q["arms"]):
        band,mask=ARMS[i];j=i%2
        geom=(ms[j]["left"],ms[j]["right"]) if j<len(ms) else (0,0)
        native=(ns[j]["left"],ns[j]["right"]) if j<len(ns) else (0,0)
        result.append(classify_arm(a,band,mask,geom,native,trusted))
    return dict(trusted=trusted,arms=result)

def audit(a,out):
    prior,prior_sh=priors()
    base.audit(a,out)
    raw=read(a.private/"priority-native-draw-result.json")
    need(len(raw["rows"])==len(out["context_rows"])<=3,"context_sh_band_rows")
    counts=Counter();by_band=Counter();result=[]
    for i,(r,context) in enumerate(zip(raw["rows"],out["context_rows"],strict=True)):
        dual=r["dualInstancing"]
        prev=prior["context_rows"][i]["dual_instancing"]["observed"]
        same=all([(x["left"],x["right"]) for x in dual[k]]==
                 [(x["left"],x["right"]) for x in prev[k]] for k in ("markerFrames","nativeFrames"))
        for j,arm in enumerate(prior_sh["sh_intervention_rows"][i]["arms"]):
            f=arm["observed"]["frames"][0]
            same &= ((dual["markerFrames"][j]["left"],dual["markerFrames"][j]["right"])==
                     (f["inputLeft"],f["inputRight"]) and
                     (dual["nativeFrames"][j]["left"],dual["nativeFrames"][j]["right"])==
                     (f["nativeLeft"],f["nativeRight"]))
        trusted=bool(out["all_context_controls_exact"] and out["settings_restored"] and
            out["public_keywords_unchanged"] and same and
            context["translated_route_marker"]["actual_instrumented_route_observed"] and
            context["translated_route_marker"]["automatic_masks"]==[3,19,3] and
            context["dual_instancing"]["native_automatic_dual_coverage_verified"] and
            r["assetUnchanged"] is True and r["meshIdentity"] is True and r["materialIdentity"] is True)
        report=observe(r["shIntervention"],dual,trusted)
        result.append(dict(witness=i,prior_cohort_counts_reproduced=bool(same),**report))
        for arm in report["arms"]:
            counts[arm["state"]]+=1
            by_band[(arm["band"],arm["mask"],arm["state"])]+=1
        for band,mask in ARMS[len(report["arms"]):]:
            counts["not_visited"]+=1;by_band[(band,mask,"not_visited")]+=1
    for _ in range(3-len(result)):
        for band,mask in ARMS:
            counts["not_visited"]+=1;by_band[(band,mask,"not_visited")]+=1
    need(sum(counts.values())==12,"context_sh_band_partition")
    need(all(sum(n for (b,m,s),n in by_band.items() if (b,m)==key)==3
             for key in ARMS),"context_sh_band_cell_partition")
    accepted=counts["rgb_response_observed"]+counts["no_rgb_response_observed"]
    out.update(status="OBSERVED_PRIORITY_NATIVE_SH_BAND_INTERVENTION",phase="complete",
        sh_band_rows=result,sh_band_counts=dict(counts),sh_band_accepted_arms=accepted,
        sh_band_all_12_arms_admitted=accepted==12,
        sh_band_cells=[dict(band=b,mask=m,state=s,count=n) for (b,m,s),n in sorted(by_band.items())],
        l0_held_constant_in_admitted_arms=accepted>0,
        coefficient_scope="one L1 x lane and one L2 m8 lane per RGB channel",
        direct_original_sh_consumption_verified=False,original_sh_inputs_verified=False,
        original_runtime_keyword_route_verified=False,original_scene_lighting_verified=False,
        production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def arm(self,band=1,mask=3):
        return dict(band=band,**old.Controls().arm(mask))
    def test_priors(self): self.assertEqual(len(priors()[1]["sh_intervention_rows"]),3)
    def test_positive(self): self.assertTrue(classify_arm(self.arm(),1,3,(12,13),(8,9),True)["accepted"])
    def test_no_response(self):
        a=self.arm();a["rgbChangedLeft"]=a["rgbChangedRight"]=0
        self.assertEqual(classify_arm(a,1,3,(12,13),(8,9),True)["state"],"no_rgb_response_observed")
    def test_wrong_band(self):
        with self.assertRaises(ValueError): classify_arm(self.arm(),2,3,(12,13),(8,9),True)
    def test_wrong_mask(self):
        with self.assertRaises(ValueError): classify_arm(self.arm(),1,19,(12,13),(8,9),True)
    def test_constant_l0_drift(self):
        a=self.arm();a["frames"][1]["inputRepeat"]=1
        self.assertFalse(classify_arm(a,1,3,(12,13),(8,9),True)["accepted"])
    def test_gpu_lane_mismatch(self):
        a=self.arm();a["frames"][1]["inputInvalid"]=1
        self.assertFalse(classify_arm(a,1,3,(12,13),(8,9),True)["accepted"])
    def test_packed_array_mismatch(self):
        a=self.arm();a["frames"][1]["packedExact"]=False
        self.assertFalse(classify_arm(a,1,3,(12,13),(8,9),True)["accepted"])
    def test_route_drift(self):
        a=self.arm();a["frames"][1]["fragmentMask"]=19
        self.assertFalse(classify_arm(a,1,3,(12,13),(8,9),True)["accepted"])
    def test_restore(self):
        a=self.arm();a["nativeRestore"]=1
        self.assertFalse(classify_arm(a,1,3,(12,13),(8,9),True)["accepted"])
    def test_private_field(self):
        a=self.arm();a["raw_pixels"]=[]
        with self.assertRaises(ValueError): classify_arm(a,1,3,(12,13),(8,9),True)
    def test_four_arms(self):
        q=dict.fromkeys(old.RESULT_FLAGS,True)
        q["arms"]=[self.arm(b,m) for b,m in ARMS]
        d=dict(markerFrames=[dict(left=12,right=13)]*3,nativeFrames=[dict(left=8,right=9)]*3)
        self.assertEqual(sum(x["accepted"] for x in observe(q,d,True)["arms"]),4)
        q["arms"][2],q["arms"][3]=q["arms"][3],q["arms"][2]
        with self.assertRaises(ValueError): observe(q,d,True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("patch-editor","audit"))
    for k in ("source","destination","private","receipt","out","project","decoder"):
        ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run-id");a=ap.parse_args()
    if a.mode=="patch-editor":
        priors();old.patch_editor(a.source,a.destination);return 0
    out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_SH_BAND_INTERVENTION",phase="start",
             original_identifiers_exported=False,original_payload_exported=False,
             production=False,device=False,XAPK=False)
    try:
        with (a.private/"priority-native-sh-band-audit-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            audit(a,out)
    except Exception:
        out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_SH_BAND_INTERVENTION",phase="blocked",
                 rejection="private_contract_unproved",production=False,device=False,XAPK=False)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_PRIORITY_NATIVE_SH_BAND_INTERVENTION "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__": raise SystemExit(main())
