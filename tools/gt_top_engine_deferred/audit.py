"""Read actual camera Deferred GBuffer0..3 before lighting plus final color.
Each source route has a reversible fragment-entry discard gate. An
independent authored MRT marker calibrates engine routing on the same mesh.
Keep the full source-derived candidate and its material bytes unchanged.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import numpy as np
from tools.gt_top_engine_full_candidate import audit as full
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_engine_forwardadd import audit as add
from tools.gt_top_resource_closure import selected_original_draw as draw
from scripts.gt_resource_register_contract import mask_noncode
from scripts.gt_original_921_shaderlab import verify_entrypoints

STATUS="OBSERVED_ISOLATED_DEFERRED_GBUFFER_AND_ROUTE"
SCENARIOS=("baseline","lightmap","restored")
VIEWS=3
MODE="_GTSelectedTapMode"
ROUTES=tuple(range(1,9))
PLANES=("g0","g1","g2","g3","final")
KINDS=("clear","full","meter")+tuple("meter-"+str(i) for i in ROUTES)+("marker",)+tuple("marker-"+str(i) for i in ROUTES)+("meter-repeat","marker-repeat","clear-repeat")

def need(ok,reason):
    if not ok:raise ValueError(reason)

def gate(body,index):
    need(index in ROUTES and MODE not in body,"deferred_gate_identity")
    masked=mask_noncode(body)
    entries=list(re.finditer(r"\b[A-Za-z_]\w*\s+gt_fs_main\s*\([^;{}]*\)\s*(?::\s*[A-Za-z_]\w*)?\s*\{",masked))
    need(len(entries)==1,"deferred_fragment_entry")
    pos=entries[0].end()
    decl="float "+MODE+";\n"
    insert="\nif ("+MODE+" == "+str(index)+".0) clip(-1.0);\n"
    tagged=decl+body[:pos]+insert+body[pos:]
    need(tagged[len(decl):len(decl)+pos]+tagged[len(decl)+pos+len(insert):]==body,"deferred_gate_inverse")
    return tagged

def marker_program(row,keys):
    names=sorted(x["name"] for x in row["keyword_universe"])
    need(len(names)==len(set(names))==3 and all(re.fullmatch(r"[A-Za-z_]\w*",x) for x in names),"deferred_keyword_universe")
    need(len(keys)==8 and len(set(keys))==8,"deferred_route_population")
    code=[]
    for i,key in enumerate(keys):
        need(set(key)<=set(names),"deferred_route_key")
        mask=sum(1<<j for j,n in enumerate(names) if n in key)
        code.extend([("#if " if i==0 else "#elif ")+prior.condition(names,mask),
                     "#define GT_DEFERRED_SELECTED "+str(i+1)])
    code.extend(["#else","#define GT_DEFERRED_SELECTED -1","#endif"])
    return ("HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
            +full.PRAGMAS[2]+"\n#pragma multi_compile_fog\n#pragma multi_compile_instancing\n"
            +"\n".join(code)+'\n#include "UnityCG.cginc"\nfloat '+MODE+';\n'
            "struct GTDeferredOutput {float4 pos:SV_POSITION;};\n"
            "GTDeferredOutput gt_vs_main(appdata_base v) {UNITY_SETUP_INSTANCE_ID(v); GTDeferredOutput o; "
            "o.pos=UnityObjectToClipPos(v.vertex); return o;}\n"
            "struct GTDeferredMRT {float4 g0:SV_Target0;float4 g1:SV_Target1;float4 g2:SV_Target2;float4 g3:SV_Target3;};\n"
            "GTDeferredMRT gt_fs_main(GTDeferredOutput i) {if ("+MODE+" == (float)GT_DEFERRED_SELECTED) clip(-1.0); "
            "GTDeferredMRT o; o.g0=float4(.31,.57,.73,1);o.g1=float4(.23,.35,.49,.61);"
            "o.g2=float4(.5,1,.5,1);o.g3=float4(.12,.24,.36,1);return o;}\nENDHLSL")

def stage(a,out):
    selected={}
    def observe(i,row,bodies,parsed,passes):
        if i==2:selected.update(row=row,bodies=dict(bodies),parsed=parsed,passes=passes)
    full.stage(a,out,route_observer=observe)
    out.update(status="INCONCLUSIVE",phase="deferred_source_identity")
    p=a.draw_private;fc=json.loads((p/"full-candidate-config.json").read_text())
    raw=(p/fc["shader_blob"]).read_bytes();need(draw.sha(raw)==fc["sha"],"full_candidate_hash")
    shader=raw.decode();wrappers=add.blocks(shader)
    row=selected["row"];bodies=selected["bodies"];parsed=selected["parsed"]
    names=sorted(x["name"] for x in row["keyword_universe"])
    keys=sorted(tuple(sorted(x["enabled"])) for x in row["routes"])
    need(len(names)==3 and len(keys)==len(set(keys))==len(bodies)==8 and set(keys)==set(bodies),"deferred_route_population")
    by_key={tuple(sorted(x["enabled"])):x for x in row["routes"]}
    items=[];tagged={};target_counts=Counter()
    for i,key in enumerate(keys,1):
        r=by_key[key];need(r["vs"][0]==1 and r["fs"][0]==0,"source_stage_role")
        targets=set(int(x or '0') for x in re.findall(r':\s*SV_Target(\d*)\b',mask_noncode(bodies[key]),re.I))
        need(targets=={0,1,2,3},"source_four_MRT_targets")
        target_counts[len(targets)]+=1
        tagged[key]=gate(bodies[key],i)
        items.append(dict(index=i,keywords=list(key),source_vs_sha=r["vs"][1],source_fs_sha=r["fs"][1]))
    meter=full.route_body(row,tagged,2)
    verify_entrypoints(meter,p,routes=[fc["all_source_keyword_routes"][2]])
    marker=marker_program(row,keys)
    def clone(wrapper,label):
        s=witness.once(shader,wrappers[2],wrapper)
        s=witness.once(s,"Shader "+draw.quoted(parsed["m_Name"]),"Shader "+draw.quoted("Hidden/GTDeferred"+label))
        return witness.once(s,"Properties {","Properties {\n"+MODE+' ("GT diagnostic mode", Float) = 0')
    entries=[]
    for label,wrapper in (("meter",meter),("marker",marker)):
        data=clone(wrapper,label).encode();blob="deferred-"+label+".shader.bytes"
        prior.put(p/blob,data);entries.append(dict(name=label,blob=blob,sha=draw.sha(data)))
    config=dict(run_id=a.run_id,source_sha=fc["sha"],names=names,items=items,shaders=entries,source_route_count=8)
    prior.put(p/"deferred-config.json",json.dumps(config,sort_keys=True).encode())
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="deferred_complete",source_deferred_pairs=8,source_four_MRT_routes=target_counts[4],
               deferred_gate_entries_compiled=16,original_pass_envelope_unchanged=True,
               exact_full_candidate_unchanged=True,planned_renders=207,planned_projection_calibration_renders=2,planned_captures=1035,planned_typed_clones=2)

def compare(a,b,planes=PLANES):
    results={k:transport.color_result(a.get(k),b.get(k)) for k in planes}
    return all(v=="exact" for v in results.values()),results

def coverage(image,clear):
    planes={};union=None
    for k in PLANES[:4]:
        a=image.get(k);b=clear.get(k)
        if a is None or b is None or a.shape!=b.shape or a.ndim!=3 or a.shape[-1]!=4 or not np.isfinite(a).all() or not np.isfinite(b).all():
            return dict(status="invalid_or_nonfinite",changed_pixels_by_plane=planes)
        hit=np.max(np.abs(a-b),axis=-1)>1/255
        planes[k]=int(hit.sum())
        union=hit if union is None else union|hit
    n=int(union.sum())
    return dict(status="observed" if n>=16 and sum(x>=16 for x in planes.values())>=3 else "inconclusive_coverage",
                changed_pixels_by_plane=planes,union_pixels=n)

def gate_result(row,label):
    base=row[label];clear=row["clear"];obs=coverage(base,clear)
    removed=[];unchanged=[];other=[]
    for i in ROUTES:
        image=row[label+"-"+str(i)]
        gone,_=compare(image,clear);same,_=compare(image,base)
        if gone and obs["status"]=="observed":removed.append(i)
        elif same:unchanged.append(i)
        else:other.append(i)
    known=obs["status"]=="observed" and len(removed)==1 and len(unchanged)==7 and not other
    return dict(coverage=obs,selected=removed[0] if known else None,removed_count=len(removed),
                unchanged_count=len(unchanged),other_count=len(other),
                repeat_exact=compare(row[label+"-repeat"],base)[0])

def summarize(rows,cfg):
    need(len(cfg["items"])==8 and [x["index"] for x in cfg["items"]]==list(ROUTES),"route_table")
    need([(r["scenario"],r["view"]) for r in rows]==[(s,v) for s in SCENARIOS for v in range(VIEWS)],"capture_population")
    counts=Counter();observations=[];contexts={};baseline_rows={}
    for r in rows:
        source=coverage(r["full"],r["clear"])
        marker=gate_result(r,"marker");meter=gate_result(r,"meter")
        exact,details=compare(r["full"],r["meter"])
        clear_stable,clear_details=compare(r["clear"],r["clear-repeat"])
        final_visible=transport.color_result(r["full"]["final"],r["clear"]["final"])=="color_drift"
        control_ok=clear_stable and marker["selected"] is not None and marker["repeat_exact"]
        source_ok=clear_stable and meter["selected"] is not None and meter["repeat_exact"] and source["status"]=="observed" and exact and final_visible
        match=control_ok and source_ok and marker["selected"]==meter["selected"]
        counts["stable_clear_views"]+=int(clear_stable)
        counts["positive_marker_views"]+=int(control_ok)
        counts["source_GBuffer_views"]+=int(source["status"]=="observed")
        counts["source_final_visible_views"]+=int(final_visible)
        counts["source_gate_identity_views"]+=int(source_ok)
        counts["matched_deferred_route_views"]+=int(match)
        counts["source_meter_normal_exact_views"]+=int(exact)
        counts["repeat_exact_views"]+=int(marker["repeat_exact"] and meter["repeat_exact"])
        contexts.setdefault(r["scenario"],[]).append(meter["selected"] if match else None)
        if r["scenario"]=="baseline":baseline_rows[r["view"]]=r
        restored=None
        if r["scenario"]=="restored":
            restored=all(compare(r[k],baseline_rows[r["view"]][k])[0] for k in KINDS)
            counts["restored_context_views"]+=int(restored)
        def safe(v):return {k:x for k,x in v.items() if k!="selected"}
        observations.append(dict(scenario=r["scenario"],view=r["view"],source_coverage=source,
              source_meter_normal=details,clear_repeat=clear_details,final_visible=final_visible,
              marker=safe(marker),meter=safe(meter),matched_source_route=match,restored_context=restored))
    stable=all(None not in x and len(set(x))==1 for x in contexts.values())
    changed=stable and contexts["baseline"][0]!=contexts["lightmap"][0]
    reverted=stable and contexts["baseline"]==contexts["restored"]
    identity=counts["matched_deferred_route_views"]==9 and stable and changed and reverted
    ok=identity and all(counts[k]==9 for k in ("stable_clear_views","positive_marker_views","source_GBuffer_views",
        "source_final_visible_views","source_gate_identity_views","source_meter_normal_exact_views","repeat_exact_views")) and counts["restored_context_views"]==3
    return dict(status=STATUS if ok else "INCONCLUSIVE_DEFERRED_GBUFFER_AND_ROUTE",
                counts=dict(counts),observations=observations,source_context_routes_stable=bool(stable),
                source_lightmap_route_changed=bool(changed),source_route_restored=bool(reverted),
                actual_deferred_GBuffer_verified=counts["source_GBuffer_views"]==9 and counts["stable_clear_views"]==9,
                actual_deferred_route_selection_verified=bool(identity),actual_deferred_final_color_visible=counts["source_final_visible_views"]==9,
                original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)

def calibrated_paths(er):
    return (er.get("orthographic_control_path")=="Forward" and
            er.get("perspective_control_path")=="DeferredShading" and
            er.get("calibration_renders")==2 and er.get("non_deferred_renders")==0 and
            er.get("actual_deferred_path_all_renders") is True and
            er.get("last_actual_path")=="DeferredShading")

def safe_editor_progress(r):
    # Publish only fixed schema fields, not paths, source identifiers, raw
    # exception messages, logs, or material values.
    result={}
    phases=("config","clone_import","camera_setup","projection_calibration","gbuffer_setup","capture_matrix","final_controls","complete")
    if r.get("phase") in phases:result["phase"]=r["phase"]
    for k in ("orthographic_control_path","perspective_control_path","last_actual_path"):
        if r.get(k) in ("Forward","DeferredShading","DeferredLighting","VertexLit","UsePlayerSettings"):result[k]=r[k]
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","NullReferenceException","IOException","InvalidDataException","UnityException","NotSupportedException"):
        result["failure_category"]=r["failure_category"]
    for k in ("renders","captures","typed_clones","shader_errors","GBuffer_copies_per_render","supported_render_target_count","calibration_renders","non_deferred_renders"):
        if type(r.get(k)) is int and -1<=r[k]<=2000:result[k]=r[k]
    for k in ("actual_deferred_path_all_renders","source_instancing","source_guid_identity","source_material_unchanged","unchanged_material_keywords"):
        if type(r.get(k)) is bool:result[k]=r[k]
    return result

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());fc=json.loads((p/"full-candidate-config.json").read_text())
    sc=json.loads((p/"deferred-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==fc["run_id"]==sc["run_id"]==a.run_id,"run_identity")
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor.log").is_file(),"private_guard")
    r=json.loads((p/"draw-receipt.json").read_text());out["editor_phase"]=r.get("phase")
    out["editor_exit_code"]=a.exit_code
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","NullReferenceException","IOException","InvalidDataException","UnityException","NotSupportedException"):
        out["editor_failure_category"]=r["failure_category"]
    er=None
    if (p/"deferred-editor.json").is_file():
        er=json.loads((p/"deferred-editor.json").read_text())
        need(er.get("run_id")==a.run_id,"editor_receipt_run_identity")
        out["editor_progress"]=safe_editor_progress(er)
        out["projection_control_verified"]=calibrated_paths(er)
    need(a.exit_code==0 and r["status"]=="OBSERVED" and r["run_id"]==a.run_id and r["private_log_guard"] and
         r["unity_version"]=="2021.3.45f2" and r["backend"]=="Vulkan" and r["color_space"]=="Linear","editor")
    flags=("shader_identity","shader_supported","mesh_identity","mesh_vertex_bytes_match","mesh_index_bytes_match",
           "mesh_descriptor_match","array_identity","array_raw_bytes_match","array_sampler_match","material_shader_identity",
           "reference_controls_expected","all_four_nonnull_type2","all_six_serialized_UV_type2","all_material_YAML_unchanged")
    out["same_export_import_flags"]={k:r.get(k) is True for k in flags}
    need(all(out["same_export_import_flags"].values()) and r["shader_passes"]==4 and r["shader_errors"]==0 and
         r["source_asset_identities"]==r["source_asset_bytes_unchanged"]==r["source_asset_meta_bytes_unchanged"]==5 and
         r["saved_float_runtime_matches"]==r["saved_float_runtime_declared"] and
         r["saved_color_runtime_matches"]==r["saved_color_runtime_declared"],"actual_full_import")
    need(er is not None and er.get("phase")=="complete" and calibrated_paths(er),"projection_calibration")
    out["editor_controls"]=safe_editor_progress(er)
    need(er["run_id"]==a.run_id and er["captures"]==1035 and er["renders"]==207 and er["typed_clones"]==2 and er["shader_errors"]==0 and er["source_instancing"] and
         er["unchanged_material_keywords"] and er["source_guid_identity"] and er["source_material_unchanged"] and
         er["actual_deferred_path_all_renders"] and er["GBuffer_copies_per_render"]==4 and er["supported_render_target_count"]>=4,"editor_controls")
    need(draw.sha((p/fc["shader_blob"]).read_bytes())==fc["sha"]==sc["source_sha"],"full_candidate_hash")
    for row in sc["shaders"]:need(draw.sha((p/row["blob"]).read_bytes())==row["sha"],"diagnostic_shader_hash")
    need(len(sc["names"])==len(set(sc["names"]))==3 and len(sc["items"])==8 and
         {tuple(sorted(x)) for x in fc["all_source_keyword_routes"][2]}=={tuple(x["keywords"]) for x in sc["items"]} and
         all(re.fullmatch(r"[0-9a-f]{64}",x["source_"+r+"_sha"]) for x in sc["items"] for r in ("vs","fs")),"source_route_identity")
    rows=[];invalid=Counter()
    for s in SCENARIOS:
        for v in range(VIEWS):
            def read(n):
                try:return draw.read_provider_pixels(p/(s+"-"+str(v)+"-"+n+".f32"),prior.SIZE)
                except (ValueError,OSError):invalid[n]+=1;return None
            rows.append(dict(scenario=s,view=v,**{k:{plane:read(k+"-"+plane) for plane in PLANES} for k in KINDS}))
    out["invalid_capture_extents"]=dict(invalid)
    out.update(summarize(rows,sc));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",actual_deferred_route_selection_verified=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+n,type=Path,required=n in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",original_game_runtime_verified=False,
                              white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("deferred_gate_identity","deferred_fragment_entry","deferred_gate_inverse","deferred_keyword_universe",
                      "deferred_route_population","deferred_route_key","source_four_MRT_targets","full_candidate_hash","source_stage_role","route_table",
                      "capture_population","run_identity","private_guard","editor","editor_receipt_run_identity","projection_calibration","actual_full_import","editor_controls",
                      "diagnostic_shader_hash","source_route_identity","exact_edit_anchor","original_921_shaderlab_entrypoint_compile_failed"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_DEFERRED "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
