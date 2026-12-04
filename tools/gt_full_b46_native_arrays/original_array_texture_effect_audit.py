"""Safe original-pass texture causal A/B/C/A observation. No pixels or names."""
import argparse,json,os,unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays import original_array_single_pass_audit as base
from tools.gt_full_b46_native_arrays import original_array_single_pass_diagnostic as diagnostic
from tools.gt_full_b46_native_arrays.original_array_texture_effect_stage import PASS_KINDS
LIMIT=96*96
KEYS=("sourcePixels","sourceRgbPixels","chromaticPixels","whitePixels","blackPixels","otherPixels","bChanged","cChanged","bcChanged","bRgbChanged","cRgbChanged","bcRgbChanged","restoreDifferences","nonfiniteChannels")
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
def need(x):
    if not x:raise ValueError("texture_effect_receipt")
def classify(s,r,run,prior):
    old=base.classify(s,r,run)
    need(s["selected_pass_kind"] in PASS_KINDS|{"untagged","other"} and (s["selected_pass_color_mask"]=="unproved" or type(s["selected_pass_color_mask"]) is int and 0<=s["selected_pass_color_mask"]<=15))
    for k in ("pass_kind_counts","paired_route_counts_by_kind","directional_paired_route_counts_by_kind","minimum_enabled_keyword_count_by_kind"):
        need(type(s[k]) is dict and all(n in PASS_KINDS|{"untagged","other"} and type(v) is int and 0<=v<=1024 for n,v in s[k].items()))
    need(type(r["effectsComplete"]) is bool and type(r["counterfactualTextures"]) is int and 0<=r["counterfactualTextures"]<=8 and type(r["textureEffectDrawCalls"]) is int and 0<=r["textureEffectDrawCalls"]<=96 and len(r["effects"])<=24)
    rows=[]
    for i,q in enumerate(r["effects"]):
        need(q["view"]==i//4 and q["textureIndex"]==i%4 and type(q["complete"]) is bool and type(q["slotIsolation"]) is bool and type(q["frames"]) is int and 0<=q["frames"]<=4)
        need(all(type(q[k]) is int and 0<=q[k]<=LIMIT*(4 if k=="nonfiniteChannels" else 1) for k in KEYS))
        need(q["sourcePixels"]==sum(q[k] for k in ("chromaticPixels","whitePixels","blackPixels","otherPixels")) and q["sourceRgbPixels"]<=q["sourcePixels"] and all(q[k+"RgbChanged"]<=q[k+"Changed"] for k in ("b","c","bc")))
        rows.append({k:q[k] for k in ("view","textureIndex","frames","complete","slotIsolation",*KEYS)})
    complete=old["draw_observation_complete"] and r["effectsComplete"] and r["counterfactualTextures"]==8 and r["textureEffectDrawCalls"]==96 and len(rows)==24 and all(q["complete"] and q["slotIsolation"] and q["frames"]==4 and q["nonfiniteChannels"]==0 for q in rows)
    repeat=complete and all(q["restoreDifferences"]==0 and q["sourcePixels"]==old["rows"][q["view"]]["sourcePixels"]==prior["rows"][q["view"]]["sourcePixels"] for q in rows)
    # Baseline category populations must agree across all four target arms.
    cats=("sourcePixels","sourceRgbPixels","chromaticPixels","whitePixels","blackPixels","otherPixels")
    baseline=repeat and all(all(rows[v*4][k]==rows[v*4+i][k] for k in cats) for v in range(6) for i in range(4))
    groups=[]
    for i in range(4):
        selected=[q for q in rows if q["textureIndex"]==i]
        groups.append(dict(index=i,rgba_changed_views=sum(q["bChanged"]>0 or q["cChanged"]>0 for q in selected),rgb_changed_views=sum(q["bRgbChanged"]>0 or q["cRgbChanged"]>0 for q in selected),bc_rgb_changed_views=sum(q["bcRgbChanged"]>0 for q in selected),max_rgb_changed_pixels=max((max(q["bRgbChanged"],q["cRgbChanged"]) for q in selected),default=0)))
    return dict(status="OBSERVED_ORIGINAL_ARRAY_TEXTURE_EFFECT",environment_verified=old["environment_verified"],original_draw=old,pass_census={k:s[k] for k in ("selected_pass_kind","selected_pass_color_mask","pass_kind_counts","paired_route_counts_by_kind","directional_paired_route_counts_by_kind","minimum_enabled_keyword_count_by_kind")},effect_observation_complete=complete,baseline_and_restoration_verified=baseline,texture_groups=groups,texture_groups_with_rgb_response=sum(g["rgb_changed_views"]>0 for g in groups) if baseline else 0,source_pixel_categories={k:sum(q[k] for q in rows if q["textureIndex"]==0) for k in cats},rows=rows,original_engine_keyword_route_verified=False,original_game_pixel_parity_verified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(LIMIT,9216);self.assertIn("bcRgbChanged",KEYS)
def main():
    p=argparse.ArgumentParser()
    for k in ("private","staging","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run=os.environ["GT_MIP_RUN_ID"];d=diagnostic.diagnostic(a.private,run,"gpu-result.json")
    try:
        prior=json.loads((BASE/"original-array-single-pass-actual-47417898160.json").read_text());need(prior["actual_run"]==47417898160 and prior["conclusion"]=="success")
        o=classify(json.loads(a.staging.read_text()),json.loads((a.private/"gpu-result.json").read_text()),run,prior["observed"]);o["private_editor_diagnostics"]=d
    except (ValueError,KeyError,TypeError,OSError):
        o=dict(status="INCONCLUSIVE_ORIGINAL_ARRAY_TEXTURE_EFFECT",environment_verified=False,effect_observation_complete=False,private_editor_diagnostics=d,original_payload_exported=False,production=False,device=False,XAPK=False)
    a.out.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n");print("GT_ORIGINAL_ARRAY_TEXTURE_EFFECT "+json.dumps(o,sort_keys=True))
    return 0 if o.get("baseline_and_restoration_verified") else 2
if __name__=="__main__":raise SystemExit(main())
