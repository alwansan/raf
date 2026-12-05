"""Bounded actual source-native material color diagnosis.
The exact source Pass0 paired route sweep and per-slot A/B/C/A are diagnostic only.
"""
import argparse,contextlib,json,re,unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_native_explicit_draw_gate as explicit

need=explicit.need
def prior():
    r=explicit.read("priority-native-explicit-draw-actual-47518552359.json");q=r["observed"]
    need(r["actual_run"]==47518552359 and r["full_gate_pass"] is True and q["all_three_isolated_explicit_math_draw_witnesses_exact"] is True and len(q["draw_rows"])==3 and r["aggregate"]==dict(frames=72,covered=6682,geometry=7728,rgb=6682,chromatic=0),"color_prior")
    need(all(x["admitted"] and len(x["views"])==6 and all(v["chromaticPixels"]==0 for v in x["views"]) for x in q["draw_rows"]),"color_prior")
    return q
def best_view(row):
    need(len(row["views"])==6 and [v["view"] for v in row["views"]]==list(range(6)),"color_view_scope")
    return max(row["views"],key=lambda v:v["sourceCoveredPixels"])["view"]
def stage(a,out):
    old=prior();explicit.stage(a,out)
    need(out["status"]=="STAGED_PRIORITY_NATIVE_EXPLICIT_DRAW" and out["draw_geometry_exact"]==3 and out["joint_nonnull_count"]==8,"color_stage")
    dp=a.private/"priority-native-draw-private";pp=dp/"draw-geometry-plan.json";plan=json.loads(pp.read_text())
    native=json.loads((a.private/"expanded-native-join"/"texture-join-plan.json").read_text())
    slots=0;counts=Counter();views=[]
    for i,m in enumerate(plan["meshes"]):
        need(m["index"]==i,"color_mesh_scope")
        mat=native["materials"][m["materialIndex"]]
        need((mat["guid"],mat["fileId"])==(m["materialGuid"],m["materialFileId"]),"color_material_identity")
        m["effectView"]=best_view(old["draw_rows"][i]);views.append(m["effectView"])
        m["probeSlots"]=[]
        for j,s in enumerate(mat["slots"]):
            if s["textureIndex"]<0:continue
            t=native["textures"][s["textureIndex"]]
            need(t["index"]==s["textureIndex"] and not t["isArray"] and t["depth"]==1 and t["format"] in (10,12,25) and t["rawBytes"]>0,"color_texture_scope")
            row=dict(ordinal=j,name=s["name"],guid=t["guid"],fileId=t["fileId"],format=t["format"],rawBytes=t["rawBytes"],rawSha=t["rawSha"],sourceUsage=t["sourceUsage"])
            m["probeSlots"].append(row);slots+=1;counts[str(t["format"])]+=1
        need(len(m["probeSlots"])<=5,"color_slot_scope")
    need(slots==8 and views==[4,4,2],"color_slot_scope")
    pp.write_text(json.dumps(plan,allow_nan=False,separators=(",",":")),encoding="utf8")
    out.update(color_effect_prepared=True,color_probe_slots=slots,color_probe_texture_formats=dict(counts),color_probe_views=views,paired_route_sweep_count=24)
def color_stats(q):
    fields=("rgb","black","white","gray","chromatic","magenta","nonfinite")
    need(type(q) is dict and all(type(q[k]) is int and 0<=q[k]<=4096 for k in fields[:-1]) and type(q["nonfinite"]) is int and 0<=q["nonfinite"]<=16384,"color_histogram")
    need(q["rgb"]==q["black"]+q["white"]+q["gray"]+q["chromatic"] and q["magenta"]<=q["chromatic"],"color_histogram_partition")
    return q["magenta"]==q["nonfinite"]==0
def effect_state(q):
    state=q["state"]
    need(state in ("not_visited","original_input_unproved","format_or_budget_unproved","effect_exception","observed"),"color_effect_state")
    for k in ("inputIdentity","alternateExact","gpuControl","slotIsolation","restored"):need(type(q[k]) is bool,"color_effect_flags")
    need(type(q["frames"]) is int and 0<=q["frames"]<=4,"color_effect_frames")
    fields=("bRgbChanged","cRgbChanged","bcRgbChanged","restoreDifferences","outsideGeometryRgbChanged")
    need(all(type(q[k]) is int and 0<=q[k]<=4096 for k in fields),"color_effect_counts")
    if state!="observed":return state
    finite=all(color_stats(q[k]) for k in ("a","b","c"))
    if not(finite and q["frames"]==4 and q["inputIdentity"] and q["alternateExact"] and q["gpuControl"] and q["slotIsolation"] and q["restored"] and q["restoreDifferences"]==0):return "effect_control_unproved"
    if q["bcRgbChanged"]>0:return "different_authored_rgb_inputs_change_output"
    if q["bRgbChanged"]>0 or q["cRgbChanged"]>0:return "replacement_effect_without_rgb_separation"
    return "no_rgb_effect_observed"
def audit(a,out):
    old=prior();st=json.loads(a.receipt.read_text());need(st["color_effect_prepared"] is True and st["color_probe_slots"]==8,"color_stage")
    explicit.audit(a,out)
    dp=a.private/"priority-native-draw-private";plan=json.loads((dp/"draw-geometry-plan.json").read_text());raw=json.loads((a.private/"priority-native-draw-result.json").read_text())
    counts=Counter();effect_counts=Counter();rows=[]
    masks=plan["pairedMasks"];need(len(masks)==8 and set(masks)=={1,3,5,7,17,19,21,23} and len(raw["rows"])<=3,"color_route_scope")
    for i,(q,m) in enumerate(zip(raw["rows"],plan["meshes"])):
        need(q["index"]==i==m["index"] and type(q["routeRestoreExact"]) is bool,"color_mesh_scope")
        same=(len(q["views"])==6 and q["views"]==old["draw_rows"][i]["views"]);counts["baseline_aggregate_reproduced"]+=int(same)
        routes=q["routes"];need(len(routes)<=8,"color_route_scope")
        rs=[]
        for j,v in enumerate(routes):
            need(v["ordinal"]==j and v["mask"]==masks[j] and type(v["selectorExact"]) is bool and type(v["frames"]) is int and 0<=v["frames"]<=2 and type(v["repeatDifferences"]) is int and 0<=v["repeatDifferences"]<=4096 and type(v["coveredPixels"]) is int and 0<=v["coveredPixels"]<=4096,"color_route_row")
            valid=(v["colors"] is not None and color_stats(v["colors"]) and v["coveredPixels"]<=v["colors"]["rgb"] and v["selectorExact"] and v["frames"]==2 and v["repeatDifferences"]==0)
            label="valid_covered" if valid and v["coveredPixels"]>0 else "valid_no_coverage" if valid else "route_unproved"
            counts[label]+=1
            if valid:
                counts["chromatic_route_views"]+=int(v["colors"]["chromatic"]>0)
                counts["white_pixels"]+=v["colors"]["white"];counts["black_pixels"]+=v["colors"]["black"];counts["other_gray_pixels"]+=v["colors"]["gray"];counts["chromatic_pixels"]+=v["colors"]["chromatic"]
            rs.append(dict(mask=v["mask"],state=label,repeat_differences=v["repeatDifferences"],covered_pixels=v["coveredPixels"],colors=v["colors"]))
        effects=q["effects"];slots=m["probeSlots"];need(len(effects)<=len(slots),"color_effect_scope")
        es=[]
        for j,v in enumerate(effects):
            need(v["slot"]==slots[j]["ordinal"],"color_effect_slot")
            state=effect_state(v);effect_counts[state]+=1
            es.append(dict(slot_ordinal=v["slot"],format=slots[j]["format"],state=state,observed=v))
        effect_counts["not_visited"]+=len(slots)-len(effects)
        counts["route_restore_exact"]+=int(q["routeRestoreExact"]);counts["route_not_visited"]+=8-len(routes)
        rows.append(dict(witness=i,view=m["effectView"],baseline_aggregate_reproduced=same,route_restore_exact=q["routeRestoreExact"],routes=rs,effects=es))
    counts["route_not_visited"]+=8*(3-len(raw["rows"]))
    effect_counts["not_visited"]+=sum(len(m["probeSlots"]) for m in plan["meshes"][len(raw["rows"]):])
    need(sum(counts[k] for k in ("valid_covered","valid_no_coverage","route_unproved","route_not_visited"))==24 and sum(effect_counts.values())==8,"color_partition")
    valid_effects=sum(effect_counts[k] for k in ("different_authored_rgb_inputs_change_output","replacement_effect_without_rgb_separation","no_rgb_effect_observed"))
    full=out["all_three_isolated_explicit_math_draw_witnesses_exact"] and counts["baseline_aggregate_reproduced"]==counts["route_restore_exact"]==3 and counts["valid_covered"]+counts["valid_no_coverage"]==24 and valid_effects==8
    out.update(status="OBSERVED_PRIORITY_NATIVE_COLOR_EFFECT_DIAGNOSIS",phase="complete",color_probe_rows=rows,color_route_counts=dict(counts),color_slot_effect_states=dict(effect_counts),all_color_diagnostic_controls_exact=full,actual_original_color_equivalence_verified=False,original_runtime_keyword_route_verified=False)
class Controls(unittest.TestCase):
    def test_color_partition(self):
        q=dict(rgb=10,black=3,white=3,gray=3,chromatic=1,magenta=0,nonfinite=0)
        self.assertTrue(color_stats(q));q["gray"]=4
        with self.assertRaises(ValueError):color_stats(q)
    def test_slot_effect(self):
        c=dict(rgb=1,black=0,white=0,gray=1,chromatic=0,magenta=0,nonfinite=0)
        q=dict(state="observed",inputIdentity=True,alternateExact=True,gpuControl=True,slotIsolation=True,restored=True,frames=4,bRgbChanged=1,cRgbChanged=1,bcRgbChanged=1,restoreDifferences=0,outsideGeometryRgbChanged=0,a=c,b=c,c=c)
        self.assertEqual(effect_state(q),"different_authored_rgb_inputs_change_output")
        q["gpuControl"]=False;self.assertEqual(effect_state(q),"effect_control_unproved")
        q["gpuControl"]=True;q["bcRgbChanged"]=0;self.assertEqual(effect_state(q),"replacement_effect_without_rgb_separation")
        q["bRgbChanged"]=q["cRgbChanged"]=0;self.assertEqual(effect_state(q),"no_rgb_effect_observed")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    for k in ("zip2","project","decoder"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run-id");a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_COLOR_EFFECT",phase="start",original_payload_exported=False,original_identifiers_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/("priority-native-color-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["status"]="INCONCLUSIVE_PRIORITY_NATIVE_COLOR_EFFECT";out["phase"]="blocked";out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and re.fullmatch(r"(?:color|draw)_[a-z_]{1,80}",ex.args[0]):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print("GT_PRIORITY_NATIVE_COLOR_EFFECT "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
