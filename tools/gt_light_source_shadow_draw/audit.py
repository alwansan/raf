"""Use the one original active soft-shadow Light imported from level30.
Private authored geometry and a separate authored positive control, not a game
scene render. Temporary counterfactuals are reversed; no scene save or asset edits."""
import argparse
import json
from pathlib import Path
import numpy as np
from tools.gt_light_shadow_settings import audit as prior
from tools.gt_light_level30_editor import audit as level
from tools.gt_light_same_export import audit as same
require=same.require
write=level.write
sha=level.sha
HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261128-original-light-hierarchy/actual-46404199871.json")
STAGE="PASS_LEVEL30_SOURCE_LIGHT_DRAW_STAGED"
OBSERVED="OBSERVED_SOURCE_LIGHT_SHADOW_RECEIVER_EFFECT"
NO_EFFECT="OBSERVED_SOURCE_LIGHT_FIXTURE_NO_SHADOW_EFFECT"
SIZE=128
VIEWS=2
LABELS=("clear","dark","source_lit","source_shadow","source_no_shadow","source_restored","dark_repeat","control_lit","control_shadow","control_repeat")
CAPTURES=VIEWS*len(LABELS)
THRESHOLD=0.002

def history():
    r=json.loads(HISTORY.read_text())
    require(r["run"]==46404199871 and r["head"]=="4314368f347273d1c09bba59109a0da4e307ce38"
         and r["status"]==prior.STATUS and r["actual_extended_field_observations"]==1712 and r["actual_editor_drift"]==0
         and r["optional_editor_unknown"]==0 and r["source_export"]["active_source_shadow_type_population"]=={"0":105,"2":1}
         and r["editor_cookie_pointer_observations"]=={"source_export_editor_null_equal":107}
         and all(v=={"export_equal":107,"source_equal":107} for v in r["editor_fields"].values()),"previous_extended_actual")

def choose(packet):
    cases=packet["cases"]
    require(len(cases)==107 and len({c["id"] for c in cases})==107,"source_light_population")
    stats=prior.aggregate(cases)
    require(stats["required_source_export_equal"]==1070 and stats["optional_source_export_equal"]==642
         and stats["all_source_export_drift"]==0 and stats["active_source_shadow_type_population"]=={"0":105,"2":1}
         and stats["cookie_pointer_observations"]=={"equal_null":107},"source_extended_shape")
    chosen=[c for c in cases if c["effective_active"] is True and c["fields"][0]["source_value"]==2]
    require(len(chosen)==1,"source_shadow_target")
    return chosen[0]

def stage(x):
    out=dict(status="INCONCLUSIVE",phase="extended_stage",Unity_import_verified=False,production=False,XAPK=False)
    try:
        history();report=x.report;x.report=report.with_name("extended-stage.json")
        rc=prior.stage(x);x.report=report
        require(rc==0,"extended_stage_failed")
        st=json.loads(report.with_name("extended-stage.json").read_text())
        p=x.private
        packet=json.loads((p/"expected-extended-light.json").read_text())
        chosen=choose(packet)
        nodes=json.loads((p/"expected-private.json").read_text())["nodes"]
        target=[n for n in nodes if n["id"]==chosen["id"] and n["hasLight"]]
        require(len(target)==1 and target[0]["enabled"] is True and target[0]["effectiveActive"] is True,"source_shadow_identity")
        world=json.loads((p/"expected-world.json").read_text())
        require(sum(n["id"]==chosen["id"] and n["effective_active"] is True for n in world["lights"])==1,"source_world_identity")
        write(p/"source-shadow-draw.json",dict(run_id=x.run_id,id=chosen["id"],size=SIZE,views=VIEWS,
                    light_type=target[0]["lightType"],fields=chosen["fields"]))
        commit=p/"commitment.json";d=json.loads(commit.read_text())
        d["draw"]=sha(p/"source-shadow-draw.json")
        commit.write_text(json.dumps(d,sort_keys=True,allow_nan=False))
        st["current_same_instance_commitment_sha256"]=sha(commit)
        editor=x.dest/"Assets/Editor/Level30LightImport.cs";text=editor.read_text()
        def replace(a,b):
            nonlocal text
            require(text.count(a)==1,"editor_source_anchor");text=text.replace(a,b)
        replace("world,same_export,raw_stage,extended;}","world,same_export,raw_stage,extended,draw;}")
        replace('FreshSha(Path.Combine(FreshPrivate,"expected-extended-light.json"))==FreshExpected.extended);',
                'FreshSha(Path.Combine(FreshPrivate,"expected-extended-light.json"))==FreshExpected.extended&&FreshSha(Path.Combine(FreshPrivate,"source-shadow-draw.json"))==FreshExpected.draw);')
        replace("            ObserveExtendedLights(guid,found);","            ObserveExtendedLights(guid,found);\n            ObserveSourceShadowDraw(guid,found);")
        editor.write_text(text)
        (editor.parent/"SourceShadowDraw.cs").write_text((HERE/"SourceShadowDraw.cs").read_text())
        out=st
        # The existing hierarchy verifier expects its stage status. Keep it
        # unchanged, while the separate new stage status is explicit.
        out.update(draw_stage_status=STAGE,phase="complete",selected_original_shadow_lights=1,
                   planned_captures=CAPTURES,planned_views=VIEWS,authored_receiver_only=True,
                   same_imported_light_component_required=True,original_scene_dependencies_complete=False,
                   original_game_runtime_verified=False,production=False)
    except same.Rejected as e:out["reason"]=str(e)
    except Exception as e:out["reason"]=type(e).__name__
    write(x.report,out);print("GT_LIGHT_SOURCE_SHADOW_STAGE "+json.dumps(out,sort_keys=True))
    return 0 if out.get("draw_stage_status")==STAGE else 2

def read_frame(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size==SIZE*SIZE*4*4,"capture_size")
    a=np.fromfile(path,dtype="<f4").reshape(SIZE,SIZE,4)
    require(bool(np.isfinite(a).all()),"capture_nonfinite")
    return a

def pixels(frames):
    require(set(frames)==set(LABELS),"capture_labels")
    require(all(a.shape==(SIZE,SIZE,4) and np.isfinite(a).all() for a in frames.values()),"capture_schema")
    clear=frames["clear"];dark=frames["dark"]
    require(bool((clear==clear[0,0]).all()),"clear_not_uniform")
    visible=np.any(dark!=clear,axis=2)
    count=int(visible.sum())
    require(count>=256,"receiver_invisible")
    # Compare only receiver pixels; background must not acquire contributions.
    background_exact=all(bool((a[~visible]==clear[~visible]).all()) for a in frames.values())
    def exact(a,b):return bool(np.array_equal(frames[a],frames[b]))
    def delta(a,b):
        d=(frames[a][...,:3].astype(np.float64)-frames[b][...,:3].astype(np.float64)).mean(axis=2)
        return {"decreased":int((visible&(d<-THRESHOLD)).sum()),"increased":int((visible&(d>THRESHOLD)).sum()),
                "exact_changed":int((visible&np.any(frames[a]!=frames[b],axis=2)).sum())}
    result=dict(receiver_pixels=count,background_exact=background_exact,
                dark_repeat_exact=exact("dark","dark_repeat"),source_restored_exact=exact("source_shadow","source_restored"),
                source_unoccluded_equals_no_shadow=exact("source_lit","source_no_shadow"),
                control_repeat_exact=exact("control_lit","control_repeat"),
                source_direct=delta("source_lit","dark"),source_shadow=delta("source_shadow","source_no_shadow"),
                control_direct=delta("control_lit","dark"),control_shadow=delta("control_shadow","control_lit"))
    result["calibration_pass"]=bool(background_exact and result["dark_repeat_exact"] and result["source_restored_exact"]
        and result["control_repeat_exact"] and result["source_unoccluded_equals_no_shadow"]
        and result["control_direct"]["increased"]>=16 and result["control_shadow"]["decreased"]>=16)
    result["source_shadow_effect"]=bool(result["calibration_pass"] and result["source_direct"]["increased"]>=16
                                           and result["source_shadow"]["decreased"]>=16)
    result["source_shadow_zero_exact"]=result["source_shadow"]["exact_changed"]==0
    return result

def verify(x):
    out=dict(status="INCONCLUSIVE",phase="extended_receipt",Unity_import_verified=False,production=False,XAPK=False,
             original_game_runtime_verified=False,device_pixels_proven=False,rendered_original_scene_shadow_verified=False,
             original_identifiers_or_values_exported=False,original_pixels_exported=False)
    try:
        history();report=x.report;x.report=report.with_name("extended-import.json")
        rc=prior.verify(x);x.report=report
        extended=json.loads(report.with_name("extended-import.json").read_text())
        out["extended_status"]=extended["status"]
        require(rc==0 and extended["status"]==prior.STATUS and extended["actual_extended_field_observations"]==1712
             and extended["actual_editor_drift"]==0 and extended["same_scene_meta_unchanged"] is True,"extended_regression_gate")
        out["Unity_import_verified"]=True
        p=x.private;st=json.loads(x.stage_report.read_text());doc=json.loads((p/"commitment.json").read_text())
        require(st["draw_stage_status"]==STAGE and st["planned_captures"]==CAPTURES
            and sha(p/"source-shadow-draw.json")==doc["draw"],"draw_commitment")
        cfg=json.loads((p/"source-shadow-draw.json").read_text())
        target=choose(json.loads((p/"expected-extended-light.json").read_text()))
        require(cfg["run_id"]==x.run_id and cfg["id"]==target["id"] and cfg["fields"]==target["fields"]
             and cfg["size"]==SIZE and cfg["views"]==VIEWS,"source_draw_identity")
        out["phase"]="draw_receipt"
        r=json.loads((p/"source-shadow-receipt.json").read_text())
        require(r["run_id"]==x.run_id and r["commitment_sha256"]==sha(p/"commitment.json") and r["private_guard"] is True,"draw_receipt_identity")
        safe_phases={"environment","identity","geometry","isolate","fixture","capture","restore","complete"}
        safe_errors={"InvalidOperationException","ArgumentException","IOException","NullReferenceException","MissingReferenceException","UnityException","NotSupportedException","other"}
        out["editor_phase"]=r["phase"] if r["phase"] in safe_phases else "unknown"
        if r.get("failure_category") in safe_errors:out["editor_failure_category"]=r["failure_category"]
        for k in ("captures","isolated_lights","isolated_renderers","isolated_other_components"):
            require(type(r[k]) is int and 0<=r[k]<=500000,"draw_receipt_count");out[k]=r[k]
        out.update(backend=r["backend"] if r["backend"] in ("Vulkan","Null","OpenGLCore","Direct3D11") else "other",
                   color_space=r["color_space"] if r["color_space"] in ("Gamma","Linear") else "other",
                   restored_source_component=r["source_restored"] is True,
                   restored_source_transform=r["transform_restored"] is True,
                   restored_isolation=r["isolation_restored"] is True,
                   restored_global_settings=r["global_settings_restored"] is True,
                   source_component_identity=r["identity_exact"] is True,
                   authored_fixture_only=True)
        out["phase"]="draw_pixels"
        observations=[]
        for v in range(VIEWS):
            paths={k:p/("view-%d-%s.f32"%(v,k)) for k in LABELS}
            if not all(q.is_file() for q in paths.values()):continue
            observations.append(dict(view=v,**pixels({k:read_frame(q) for k,q in paths.items()})))
        out.update(views=observations,calibrated_views=sum(v["calibration_pass"] for v in observations),
                   source_direct_views=sum(v["source_direct"]["increased"]>=16 for v in observations),
                   source_shadow_effect_views=sum(v["source_shadow_effect"] for v in observations),
                   source_zero_exact_views=sum(v["source_shadow_zero_exact"] for v in observations))
        require(x.outcome=="success" and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["captures"]==CAPTURES
                and r["backend"]=="Vulkan" and r["supports_shadows"] is True and r["shader_supported"] is True
                and r["shader_errors"]==0 and all(out[k] for k in ("restored_source_component","restored_source_transform",
                "restored_isolation","restored_global_settings","source_component_identity")),"editor_draw_completion")
        require(len(observations)==VIEWS and out["calibrated_views"]==VIEWS,"calibration_gate")
        if out["source_shadow_effect_views"]==VIEWS:
            out.update(status=OBSERVED,phase="complete",actual_source_light_shadow_effect_verified=True)
        elif out["source_zero_exact_views"]==VIEWS:
            out.update(status=NO_EFFECT,phase="complete",actual_source_light_shadow_effect_verified=False)
        else:require(False,"source_shadow_mixed_or_unclassified")
        out.update(source_shadow_type_preserved=True,source_transform_preserved=True,
                   source_light_component_used_not_clone=True,original_scene_meta_unchanged=True,
                   original_game_runtime_verified=False,rendered_original_scene_shadow_verified=False,
                   source_geometry_original=False,source_material_original=False)
    except same.Rejected as e:out["reason"]=str(e)
    except Exception as e:out["reason"]=type(e).__name__
    write(x.report,out);print("GT_LIGHT_SOURCE_SHADOW "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (OBSERVED,NO_EFFECT) else 2

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    s=sub.add_parser("stage")
    for k in ("source","project","trace","w1","b02","dest","private","same-export","raw-stage","report"):s.add_argument("--"+k,type=Path,required=True)
    s.add_argument("--run-id",required=True)
    v=sub.add_parser("verify")
    for k in ("dest","private","same-export","stage-report","raw-stage","raw-import","report"):v.add_argument("--"+k,type=Path,required=True)
    for k in ("run-id","outcome","handoff-outcome"):v.add_argument("--"+k,required=True)
    x=p.parse_args();return {"stage":stage,"verify":verify}[x.action](x)
if __name__=="__main__":raise SystemExit(main())
