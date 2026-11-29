"""Source-authenticated isolated camera depth context; no device/runtime admission."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import numpy as np
from tools.gt_particle108_native_route.draw import read_pixels

STATUS="OBSERVED_ISOLATED_PARTICLE108_CAMERA_DEPTH_CONTEXT"
CASES=("clear_near","clear_far","marker","witness_near","witness_far","witness_none","off_near","off_far","on_near","on_far","ref_off_near","ref_off_far","ref_on_near","ref_on_far","on_repeat","witness_repeat")
class Reject(ValueError):pass
def need(ok,code):
    if not ok:raise Reject(code)
def stage_source(private,project,rows,switches,sources):
    si=switches.index("SOFTPARTICLES_ON");ii=switches.index("INSTANCING_ON")
    result=[]
    for row,code in zip(rows,sources,strict=True):
        idx=row["index"]
        stage=json.loads((private/str(idx)/"original-private-parameter-records.json").read_text())["stage_records"]
        fs=[x for x in stage if x["stage"]==0];need(len(fs)==1,"fragment_stage")
        bindings=fs[0]["source_texture_sampler_bindings"]
        names=sum(x["kind"]=="t" and x["source_texture_name"]=="_CameraDepthTexture" for x in bindings)
        declarations=len(re.findall(r"(?m)^Texture2D(?:<[^>]+>)?\s+_CameraDepthTexture\s*;",code))
        samples=len(re.findall(r"\b_CameraDepthTexture\s*\.\s*(?:Sample\w*|Load|Gather\w*)\s*\(",code))
        result.append(dict(index=idx,soft=row["bits"][si],instanced=row["bits"][ii],
                           source_depth_texture_bindings=names,translated_named_depth_declarations=declarations,translated_named_depth_sample_sites=samples))
    need(len(result)==4 and {(x["soft"],x["instanced"]) for x in result}=={(0,0),(0,1),(1,0),(1,1)},"source_routes")
    # Keep metadata of all four original route bodies; no unproved binding repair.
    dst=project/"GTDepthSource.json"
    dst.write_text(json.dumps(result,sort_keys=True)+"\n")
    print("GT_PARTICLE108_DEPTH_SOURCE "+json.dumps(result,sort_keys=True))
    if __import__("os").environ.get("GT_PARTICLE_DEPTH_TAP")=="1":
        from tools.gt_particle108_native_route import depth_sample_tap as tap
        tap.stage(private,project,rows,switches,sources)

def changed(a,b,tol=1/255):
    return np.max(np.abs(a-b),axis=-1)>tol
def classify(p,soft,near,far):
    need(set(p)==set(CASES) and all(x.shape==(64,64,4) and np.isfinite(x).all() for x in p.values()),"pixel_population")
    need(0<near<1 and 0<far<1 and abs(near-far)>.01,"depth_reference")
    marker=np.array([(soft+1)/8,.375,.625,1])
    mask=np.max(np.abs(p["marker"]-marker),axis=-1)<=1e-5
    need(int(mask.sum())>=4,"marker_coverage")
    clear_same=not changed(p["clear_near"],p["clear_far"]).any()
    clear_marker_outside=not changed(p["marker"][~mask],p["clear_near"][~mask]).any() if (~mask).any() else True
    def witness(key,z):
        x=p[key]
        return (np.abs(x[...,0]-z)<=.01)&(np.max(np.abs(x[...,1:]-np.array([.375,.625,1])),axis=-1)<=1e-5)&mask
    positive=witness("witness_near",near)&witness("witness_far",far)
    repeat=not changed(p["witness_near"],p["witness_repeat"],1e-5).any() and not changed(p["on_near"],p["on_repeat"]).any()
    off_visible=changed(p["off_near"][...,:3],p["clear_near"][...,:3])&mask
    off_changed=changed(p["off_near"],p["off_far"])
    on_changed=changed(p["on_near"],p["on_far"])
    ref_equal=all(not changed(p[key],p["ref_"+key]).any() for key in ("off_near","off_far","on_near","on_far"))
    alpha_ok=all(not changed(p[key][...,3:],p["clear_"+key.split("_")[-1]][...,3:]).any() for key in ("off_near","off_far","on_near","on_far"))
    complete=bool(clear_same and clear_marker_outside and repeat and ref_equal and alpha_ok and
                  positive.sum()==mask.sum() and off_visible.any() and not off_changed.any() and not (on_changed&~positive).any())
    return dict(marker_pixels=int(mask.sum()),positive_depth_pixels=int(positive.sum()),
                no_depth_witness_matching_near_pixels=int(witness("witness_none",near).sum()),
                nonsoft_visible_pixels=int(off_visible.sum()),nonsoft_changed_pixels=int(off_changed.sum()),
                soft_changed_pixels=int(on_changed.sum()),soft_changed_outside_positive_pixels=int((on_changed&~positive).sum()),
                clear_same=bool(clear_same),marker_outside_clear=bool(clear_marker_outside),repeated_near_exact_within_tolerance=bool(repeat),
                explicit_reference_parity=bool(ref_equal),source_rgb_only_color_mask_preserved=bool(alpha_ok),fully_calibrated=complete)

TAP_NAMES=("tap_normal_near","tap_normal_far","tap_restore","tap_sample_near","tap_sample_far",
           "tap_inject_witness_low","tap_inject_witness_high","tap_natural_low","tap_natural_high",
           "tap_raw_near","tap_raw_far","tap_raw_low","tap_raw_high","tap_raw_restore")
DRAW_PHASES={"start","fixture","bake","camera","materials","tap_materials","tap_postconditions","postconditions","complete",
             "not_attempted","load","ready","rejected","load_exception"}|{"draw_"+k for k in CASES+TAP_NAMES}|{"set_"+k for k in TAP_NAMES}
PROJECTION_NAMES=tuple("projection_"+prefix+"_"+v for prefix in ("witness","raw","force","value") for v in ("near","mid","far"))+("projection_zparams",)
DRAW_PHASES|={"projection"}|{"draw_"+k for k in PROJECTION_NAMES}|{"set_"+k for k in PROJECTION_NAMES}
FAILURES={"","InvalidOperationException","ArgumentException","IOException","NullReferenceException","UnityException","IndexOutOfRangeException"}
TAP_FLAGS=("loaded","supported","control_declared","typed_properties_match","mode0_readback")
TAP_COUNTS=("passes","errors","syntax_errors","undeclared_errors","conversion_errors","unsupported_errors","other_errors")

def safe_tap_material(m):
    if type(m) is not dict:return None
    result={k:m[k] if type(m.get(k)) is bool else None for k in TAP_FLAGS}
    result.update({k:m[k] if type(m.get(k)) is int and -1<=m[k]<=4096 else None for k in TAP_COUNTS})
    return result

def safe_partial(r,private):
    if type(r) is not dict:return None
    out=dict(phase=r.get("phase") if r.get("phase") in ("start","quality","fixtures","final_contract") else "unclassified",
             quality_restored=r.get("quality_restored") is True,globals_restored=r.get("globals_restored") is True,rows=[])
    rows=r.get("rows")
    if not isinstance(rows,list) or len(rows)>3:return out
    for x in rows:
        if type(x) is not dict or type(x.get("index")) is not int or not 0<=x["index"]<3:continue
        row={k:x[k] if type(x.get(k)) is int and 0<=x[k]<=100000 else None for k in ("index","submissions","vertices","indices","particles")}
        for k in ("phase","tap_native_phase","tap_raw_phase"):
            row[k]=x[k] if type(x.get(k)) is str and x[k] in DRAW_PHASES else "unclassified"
        row["failure_category"]=x["failure_category"] if type(x.get("failure_category")) is str and x["failure_category"] in FAILURES else "unclassified"
        row.update({k:x.get(k) is True for k in ("complete","baseline_completed","tap_properties_unchanged","exact_material","streams_preserved","fixture_unchanged","source_words_unchanged","source_properties_unchanged")})
        row["tap_native"]=safe_tap_material(x.get("tap_native"));row["tap_raw"]=safe_tap_material(x.get("tap_raw"))
        row["base_pixel_files"]=sum((private/f"depth-{row['index']}-{k}.f32").is_file() for k in CASES)
        row["tap_pixel_files"]=sum((private/f"depth-{row['index']}-{k}.f32").is_file() for k in TAP_NAMES)
        row["projection_pixel_files"]=sum((private/f"depth-{row['index']}-{k}.f32").is_file() for k in PROJECTION_NAMES)
        row["projection_completed"]=x.get("projection_completed") is True
        out["rows"].append(row)
    return out

def verify(a):
    out=dict(status="INCONCLUSIVE",original_runtime_depth_bound=False,runtime_keyword_selection_verified=False,
             black_fire_restored=False,android_device=False,production=False,XAPK=False,private_payload_published=False)
    try:
        need((a.private/"editor-output-private").read_text().strip()==a.run_id and (a.private/"editor.log").is_file(),"private_log_guard")
        cfg=json.loads((a.private/"expected.json").read_text());need(cfg==json.loads((a.project/"GTInput.json").read_text()) and cfg["run_id"]==a.run_id,"input_identity")
        source=json.loads((a.project/"GTDepthSource.json").read_text());need(len(source)==4,"source_population");out["source_route_depth_metadata"]=source
        editor=json.loads((a.private/"geometry-receipt.json").read_text());out["editor_phase"]=editor["phase"];out["editor_failure_category"]=editor.get("failure_category","")
        out["editor_exit_code"]=a.exit_code
        rp=a.private/"depth-context-receipt.json"
        partial=json.loads(rp.read_text()) if rp.is_file() else None
        if partial is not None:
            need(partial.get("run_id")==a.run_id,"partial_receipt_identity")
            out["partial_depth_observation"]=safe_partial(partial,a.private)
        if (a.project/"GTDepthTapSource.json").is_file():
            tm=json.loads((a.project/"GTDepthTapSource.json").read_text())
            need(tm.get("index") in (0,1,2,3) and tm.get("sample_sites")==1 and tm.get("compiled_entries")==4 and tm.get("typed_sample_width") in (1,2,3,4) and tm.get("reversible_body_edits") is True and tm.get("first_lane_intervention") is True,"tap_source_metadata")
            out["tap_source_metadata"]={k:tm[k] for k in ("index","sample_sites","compiled_entries","typed_sample_width","reversible_body_edits","first_lane_intervention")}
        if partial is not None and isinstance(partial.get("rows"),list) and len(partial["rows"])<=3:
            base_rows=[]
            for x in partial["rows"]:
                if type(x) is dict and type(x.get("index")) is int and 0<=x["index"]<3 and x.get("baseline_completed") is True and x.get("exact_material") is True:
                    try:
                        q=classify({k:read_pixels(a.private/f"depth-{x['index']}-{k}.f32",64) for k in CASES},partial["soft"],x["near_raw"],x["far_raw"])
                        base_rows.append(dict(index=x["index"],**q))
                    except Exception:pass
            out["partial_baseline_rows"]=base_rows
        need(editor["run_id"]==a.run_id and editor["status"]=="OBSERVED" and a.exit_code==0 and editor["backend"]=="Vulkan" and editor["source_assets_unchanged"] and editor["control_verified"],"editor_completion")
        need(editor["asset_identities"]==4 and editor["slots_matched"]==editor["uv_matched"]==2 and editor["numeric_matched"]==11 and editor["scenes_imported"]==12,"source_contract")
        r=partial;need(type(r) is dict,"missing_depth_receipt")
        need(r["run_id"]==a.run_id and r["quality_restored"] and r["globals_restored"],"context_restore")
        soft=next(x for x in source if x["soft"]==1 and x["instanced"]==0)
        off=next(x for x in source if x["soft"]==0 and x["instanced"]==0)
        need(r["soft"]==soft["index"] and r["nonsoft"]==off["index"],"route_identity")
        need([x["index"] for x in r["rows"]]==[0,1,2],"fixture_population")
        tap_enabled=(a.project/"GTDepthTapSource.json").is_file()
        if tap_enabled:
            from tools.gt_particle108_native_route import depth_sample_tap as tap
            tm=json.loads((a.project/"GTDepthTapSource.json").read_text())
            need(tm["index"]==soft["index"] and tm["sample_sites"]==1 and tm["compiled_entries"]==4 and tm["reversible_body_edits"] is True,"tap_source_identity")
            out["tap_source_metadata"]=tm
        projection_enabled=bool(tap_enabled and tm.get("projection") is True)
        projection_rows=[]
        if projection_enabled:
            from tools.gt_particle108_native_route import depth_projection as proj
            sp=json.loads((a.project/"GTDepthCamera.json").read_text())
            need(sp["status"]=="OBSERVED_SOURCE_PARTICLE108_CAMERA_PROJECTION" and sp["source_camera"]["eligible_emitters"]==12,"source_projection_identity")
            out["source_camera_projection"]=sp["source_camera"]
        data=[];tap_rows=[]
        for x in r["rows"]:
            need(x["complete"] and x["submissions"]==((42+int(tm["source_zparams_float4_join"])) if projection_enabled else 30 if tap_enabled else 16) and x["vertices"]==4 and x["indices"]==6 and x["particles"]==1 and
                 all(x[k] for k in ("exact_material","streams_preserved","fixture_unchanged","source_words_unchanged","source_properties_unchanged")),"fixture_contract")
            pixels={k:read_pixels(a.private/f"depth-{x['index']}-{k}.f32",64) for k in CASES}
            data.append(classify(pixels,soft["index"],x["near_raw"],x["far_raw"]))
            if tap_enabled:
                need(x["tap_properties_unchanged"] is True,"tap_material_properties")
                tp={k:read_pixels(a.private/f"depth-{x['index']}-{k}.f32",64) for k in tap.CASES}
                tap_rows.append(tap.classify(pixels,tp,soft["index"],x["near_raw"],x["far_raw"]))
                if projection_enabled:
                    need(x["projection_completed"] is True and type(tm["source_zparams_float4_join"]) is bool,"projection_completion")
                    pp={k:read_pixels(a.private/f"depth-{x['index']}-{k}.f32",64) for k in (proj.CASES if tm["source_zparams_float4_join"] else proj.CASES[:-1])}
                    projection_rows.append(proj.classify(pixels,tp,pp,soft["index"],x,tm["source_zparams_float4_join"]))
        out["rows"]=data;out["calibrated_views"]=sum(x["fully_calibrated"] for x in data)
        out["positive_depth_pixels"]=sum(x["positive_depth_pixels"] for x in data)
        out["soft_changed_pixels"]=sum(x["soft_changed_pixels"] for x in data)
        source_bound=soft["source_depth_texture_bindings"]==1 and soft["translated_named_depth_declarations"]==1 and soft["translated_named_depth_sample_sites"]>0
        out["soft_source_depth_name_and_site_join"]=source_bound
        if out["calibrated_views"]!=3:out["classification"]="INCOMPLETE_DEPTH_CAUSAL_CALIBRATION"
        elif not source_bound:out["classification"]="SOURCE_DEPTH_BINDING_OR_NAME_UNPROVEN"
        elif out["soft_changed_pixels"]>0:out["classification"]="ISOLATED_SOFT_ROUTE_DEPTH_SENSITIVE"
        else:out["classification"]="NO_SOFT_ROUTE_DEPTH_EFFECT_IN_CALIBRATED_CONTEXT"
        if tap_enabled:
            out["tap_rows"]=tap_rows
            out["tap_calibrated_views"]=sum(x["fully_calibrated"] for x in tap_rows)
            for k in ("marker_pixels","sample_hit_pixels","sample_matches_camera_depth_pixels","injected_positive_pixels","natural_injected_changed_pixels","raw_injected_changed_pixels","raw_injected_alpha_changed_pixels","raw_injected_rgb_changed_pixels","raw_camera_depth_changed_pixels"):
                out["tap_"+k]=sum(x[k] for x in tap_rows)
            if out["calibrated_views"]!=3 or out["tap_calibrated_views"]!=3:out["tap_classification"]="INCOMPLETE_SAMPLE_TAP_CALIBRATION"
            elif out["tap_sample_matches_camera_depth_pixels"]!=out["tap_marker_pixels"]:out["tap_classification"]="SOURCE_SAMPLE_NOT_FULLY_MATCHED_TO_CAMERA_WITNESS"
            elif out["tap_natural_injected_changed_pixels"]:out["tap_classification"]="SAMPLED_DEPTH_FIRST_LANE_AFFECTS_NATURAL_OUTPUT"
            elif out["tap_raw_injected_changed_pixels"]:out["tap_classification"]="SAMPLED_DEPTH_FIRST_LANE_AFFECTS_UNBLENDED_OUTPUT_ONLY"
            else:out["tap_classification"]="NO_DEPTH_FIRST_LANE_EFFECT_IN_CALIBRATED_CONTEXT"
            if out["calibrated_views"]==out["tap_calibrated_views"]==3:out["status"]="OBSERVED_ISOLATED_PARTICLE108_DEPTH_SAMPLE_CAUSALITY"
            if projection_enabled:
                out["projection_rows"]=projection_rows
                out["projection_calibrated_views"]=sum(x["fully_calibrated"] for x in projection_rows)
                out["projection_range_pixels"]=sum(x["range_calibrated_pixels"] for x in projection_rows)
                out["projection_raw_changed_pixels"]=sum(x["perspective_raw_changed_pixels"] for x in projection_rows)
                out["projection_forced_range_changed_pixels"]=sum(x["injected_range_changed_pixels"] for x in projection_rows)
                out["projection_actual_forced_parity_pixels"]=[sum(x["actual_forced_parity_pixels"][i] for x in projection_rows) for i in range(3)]
                out["projection_zparams_source_join"]=tm["source_zparams_float4_join"]
                out["projection_zparams_expected_match_pixels"]=sum(x["zbuffer_expected_match_pixels"] for x in projection_rows) if tm["source_zparams_float4_join"] else None
                if out["calibrated_views"]==out["tap_calibrated_views"]==out["projection_calibrated_views"]==3:
                    out["status"]="OBSERVED_ISOLATED_PARTICLE108_PERSPECTIVE_DEPTH_RANGE"
                else:out["status"]="INCONCLUSIVE"
        elif out["calibrated_views"]==3:out["status"]=STATUS
    except Reject as e:out["failure_category"]=str(e)
    except Exception as e:out["failure_type"]=type(e).__name__
    a.safe.write_text(json.dumps(out,sort_keys=True,allow_nan=False,indent=2)+"\n")
    print("GT_PARTICLE108_DEPTH_CONTEXT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (STATUS,"OBSERVED_ISOLATED_PARTICLE108_DEPTH_SAMPLE_CAUSALITY","OBSERVED_ISOLATED_PARTICLE108_PERSPECTIVE_DEPTH_RANGE") else 2
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("project","private","safe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,required=True)
    raise SystemExit(verify(p.parse_args()))
