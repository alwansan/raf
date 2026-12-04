"""Count-only batch draw classifier. No image, material name or source identity."""
import argparse,json,math,os,re,unittest
from pathlib import Path
from collections import Counter
PIX=96*96
DRAW_STEPS={"not_started","frame_command_create","geometry_control_submit","original_submit","depth_control_submit","camera_attach","camera_render","pixel_readback","camera_setup","target_setup","camera_bounds","view_setup","pixel_classification","views_complete","shader_check","complete"}
FAILURE_KINDS={"none","missing_reference","null_reference","argument","invalid_operation","unity_exception","out_of_memory","other"}
def lifetime_diagnostics(rows):
    steps=Counter();errors=Counter();alive_before=0;alive_after=0;prefix=0;first_incomplete=None
    for row in rows:
        q=row["result"];step=q["drawStep"];kind=q["failureKind"]
        need(step in DRAW_STEPS and kind in FAILURE_KINDS and type(q["sharedAliveBefore"]) is bool and type(q["sharedAliveAfter"]) is bool)
        alive_before+=int(q["sharedAliveBefore"]);alive_after+=int(q["sharedAliveAfter"])
        if q["phase"]=="complete":
            need(kind=="none" and step=="complete" and q["sharedAliveBefore"] and q["sharedAliveAfter"])
            if first_incomplete is None:prefix+=1
        else:
            need(kind!="none")
            steps[step]+=1;errors[kind]+=1
            if first_incomplete is None:first_incomplete=row["ordinal"]
    return dict(shared_alive_before_cases=alive_before,shared_alive_after_cases=alive_after,completed_prefix_cases=prefix,first_incomplete_diagnostic_ordinal=first_incomplete,incomplete_draw_step_counts=dict(steps),incomplete_exception_category_counts=dict(errors),periodic_unused_asset_unload_removed=True)
def need(b):
    if not b:raise ValueError("flagged_draw_receipt")
def classify(s,r,run,wrapper,child):
    o=dict(status="INCONCLUSIVE_FLAGGED_ORIGINAL_MATERIAL_DRAW",actual_observed=False,original_scene_lighting_verified=False,original_engine_keyword_route_verified=False,original_game_pixel_parity_verified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        need(s["status"]=="STAGED_FLAGGED_REMAINING_VULKAN_DRAW" and s["prior_draw_representatives_excluded"]==16 and s["source_unchanged"] is True and s["shared_exact_source_pair"] is True)
        t=s["verified_payload_counts"];need(t["textures"]==49 and t["texture_bytes"]==128102208 and t["texture_mip_extents"]==566 and t["materials"]==16 and t["meshes"]==114 and t["mesh_vertex_bytes"]==3971932 and t["mesh_index_bytes"]==778488 and sum(s["skipped_saved_categories"].values())==388 and sum(s["typed_texture_conflict_states"].values())==1)
        flags=("guardVerified","vulkan","shaderImported","markerExact","compileSuccess","cleanup","planUnchanged")
        need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and all(type(r[k]) is bool for k in flags))
        env=wrapper and child and r["phase"]=="complete" and all(r[k] for k in flags) and r["projectColorSpace"]==r["activeColorSpace"]==1 and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles"))
        shared=r["textureCount"]==r["samplerExact"]==49 and r["textureBytes"]==128102208 and r["mipExtents"]==566
        rows=r["cases"];need(type(rows) is list and len(rows)<=114 and [x["ordinal"] for x in rows]==list(range(len(rows))))
        diag=lifetime_diagnostics(rows)
        counts=Counter();phases=Counter();totals=Counter()
        for row in rows:
            q=row["result"];need(q["phase"] in ("shared_resources","mesh","material","draw","complete") and type(q["meshExact"]) is bool and type(q["materialExact"]) is bool)
            phases[q["phase"]]+=1
            views=q["views"];need(type(views) is list and len(views)<=6)
            complete=q["phase"]=="complete" and q["meshExact"] and q["materialExact"] and len(views)==6 and q["sourceDrawCalls"]==18
            for i,v in enumerate(views):
                need(v["view"]==i and type(v["complete"]) is bool and type(v["frames"]) is int and 0<=v["frames"]<=6)
                for k in ("geometryPixels","sourcePixels","rgbChangedPixels","chromaticChangedPixels","repeatDifferences","depthControlPixels","depthWitnessPixels"):
                    need(type(v[k]) is int and 0<=v[k]<=PIX)
                need(v["chromaticChangedPixels"]<=v["rgbChangedPixels"]<=v["sourcePixels"] and type(v["nonfiniteChannels"]) is int and 0<=v["nonfiniteChannels"]<=PIX*24 and type(v["repeatMaxError"]) in (float,int) and math.isfinite(v["repeatMaxError"]) and v["repeatMaxError"]>=0)
                complete=complete and v["complete"] and v["frames"]==6 and v["nonfiniteChannels"]==0
                for k in ("rgbChangedPixels","chromaticChangedPixels","nonfiniteChannels"):totals[k]+=v[k]
            repeat=complete and all(v["repeatDifferences"]==0 and v["repeatMaxError"]<=1e-5 for v in views)
            geo=complete and any(v["geometryPixels"]>=8 for v in views)
            counts["mesh_exact"]+=int(q["meshExact"]);counts["material_exact"]+=int(q["materialExact"])
            counts["draw_complete"]+=int(complete);counts["repeat_exact"]+=int(repeat);counts["geometry_control"]+=int(geo)
            counts["rgb_contribution"]+=int(repeat and geo and any(v["geometryPixels"]>=8 and v["rgbChangedPixels"]>=8 for v in views))
            counts["chromatic_contribution"]+=int(repeat and geo and any(v["geometryPixels"]>=8 and v["chromaticChangedPixels"]>=8 for v in views))
            for k in ("slotMatches","floatMatches","colorMatches","skippedSavedRows","sourceDrawCalls"):
                need(type(q[k]) is int and 0<=q[k]<=10000);totals[k]+=q[k]
        ok=env and shared and len(rows)==114
        all_bound=ok and counts["mesh_exact"]==counts["material_exact"]==114 and all(totals[k]==s["remaining_draw_binding_counts"][v] for k,v in (("slotMatches","saved_texture_rows"),("floatMatches","saved_float_rows"),("colorMatches","saved_color_vector_rows"),("skippedSavedRows","skipped_saved_rows")))
        o.update(status="OBSERVED_FLAGGED_ORIGINAL_MATERIAL_DRAW" if ok else o["status"],actual_observed=bool(ok),environment_verified=bool(env),shared_texture_readback_exact=shared,texture_count=r["textureCount"],texture_bytes=r["textureBytes"],mip_extents=r["mipExtents"],case_count=len(rows),case_phase_counts=dict(phases),case_counts=dict(counts),totals=dict(totals),all_supported_material_bindings_exact=bool(all_bound),all_draws_complete=bool(all_bound and counts["draw_complete"]==114 and totals["sourceDrawCalls"]==2052),skipped_saved_categories=s["skipped_saved_categories"],complete_original_material_restored=False)
        o.update(prior_draw_representatives=16,cumulative_geometry_draw_complete=16+counts["draw_complete"] if ok else None,cumulative_chromatic_contribution=16+counts["chromatic_contribution"] if ok else None,full_cohort_draws_complete=bool(o["all_draws_complete"]),full_cohort_chromatic_contribution=bool(o["all_draws_complete"] and counts["chromatic_contribution"]==114),typed_texture_conflict_states=s["typed_texture_conflict_states"])
        o.update(diag)
        o["all_shared_resources_retained"]=bool(ok and diag["shared_alive_before_cases"]==diag["shared_alive_after_cases"]==114)
        return o,bool(o["all_draws_complete"] and o["all_shared_resources_retained"])
    except (KeyError,TypeError,ValueError,AttributeError):return o,False
class Controls(unittest.TestCase):
    def test_lifetime_diagnostics(self):
        rows=[dict(ordinal=0,result=dict(phase="complete",drawStep="complete",failureKind="none",sharedAliveBefore=True,sharedAliveAfter=True)),dict(ordinal=1,result=dict(phase="draw",drawStep="geometry_control_submit",failureKind="missing_reference",sharedAliveBefore=True,sharedAliveAfter=False)),dict(ordinal=2,result=dict(phase="shared_resources",drawStep="not_started",failureKind="invalid_operation",sharedAliveBefore=False,sharedAliveAfter=False))]
        d=lifetime_diagnostics(rows)
        self.assertEqual((d["shared_alive_before_cases"],d["shared_alive_after_cases"],d["completed_prefix_cases"],d["first_incomplete_diagnostic_ordinal"]),(2,1,1,1))
        self.assertEqual(d["incomplete_draw_step_counts"],{"geometry_control_submit":1,"not_started":1})
        self.assertEqual(d["incomplete_exception_category_counts"],{"missing_reference":1,"invalid_operation":1})
    def test_lifetime_diagnostics_rejects_unbounded_error(self):
        with self.assertRaises(ValueError):lifetime_diagnostics([dict(ordinal=0,result=dict(phase="draw",drawStep="camera_render",failureKind="untrusted text",sharedAliveBefore=True,sharedAliveAfter=True))])
    def test_reject_empty(self):
        self.assertFalse(classify({},{},"x",True,True)[1])
def main():
    p=argparse.ArgumentParser()
    for k in ("private","staging","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--child",required=True);a=p.parse_args();run=os.environ["GT_MIP_RUN_ID"]
    try:r=json.loads((a.private/"flagged-draw-result.json").read_text())
    except (OSError,ValueError):r={}
    try:s=json.loads(a.staging.read_text())
    except (OSError,ValueError):s={}
    try:wrapper=(a.private/"editor-output-private").read_text().strip()==run
    except OSError:wrapper=False
    o,ok=classify(s,r,run,wrapper,a.child=="success");codes=Counter()
    for name in ("editor.log","editor-stdout.log"):
        f=a.private/name
        if f.is_file() and f.stat().st_size<=64*1024*1024:codes.update(re.findall(r"\berror (CS[0-9]{4})\b",f.read_text(errors="replace")))
    if codes:o.update(status="INCONCLUSIVE_FLAGGED_ORIGINAL_MATERIAL_DRAW",actual_observed=False,all_draws_complete=False,all_supported_material_bindings_exact=False,full_cohort_draws_complete=False,full_cohort_chromatic_contribution=False,cumulative_geometry_draw_complete=None,cumulative_chromatic_contribution=None);ok=False
    o.update(compiler_error_counts=dict(codes),wrapper_entered=wrapper,child_success=a.child=="success",result_present=bool(r))
    a.out.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n");print("GT_FLAGGED_REMAINING_MATERIAL_DRAW "+json.dumps(o,sort_keys=True));return 0 if ok else 2
if __name__=="__main__":raise SystemExit(main())
