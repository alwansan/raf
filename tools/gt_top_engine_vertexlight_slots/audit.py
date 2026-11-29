"""Classify actual ForwardBase light slots, independently of ForcePixel label.

Preserve the prior failed gate. The two authored probes have the same source
pass envelope and imported mesh/material context, but are not original shader
uniform or stage-sharing proof. No production install.
"""
import argparse
import json
from pathlib import Path
from collections import Counter
import numpy as np
from tools.gt_top_engine_vertexlight import audit as base
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from tools.gt_top_engine_route_instance import audit as instance
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_resource_closure import selected_original_draw as draw

STATUS="OBSERVED_ISOLATED_VERTEXLIGHT_SLOT_CLASSIFICATION"
SCENARIOS=("off","vertex_a","vertex_b","pixel_a","pixel_b","restored")
VIEWS=3
CAPTURES=base.CAPTURES+("slots","lighting")
need=base.need

def probe_shader(envelope,kind):
    need(kind in ("slots","lighting"),"probe_kind")
    raw=witness.once(envelope,'Shader "Hidden/GTEngineEnvelope"','Shader "Hidden/GTVertexLight'+kind+'"')
    raw=witness.once(raw,
        "struct Input { float4 vertex:POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };",
        "struct Input { float4 vertex:POSITION; float3 normal:NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };")
    raw=witness.once(raw,
        "struct Output { float4 pos:SV_POSITION; nointerpolation float mask:TEXCOORD0; };",
        "struct Output { float4 pos:SV_POSITION; "+("nointerpolation " if kind=="slots" else "")+"float3 value:TEXCOORD0; };")
    old="    Output o; o.pos=UnityObjectToClipPos(v.vertex); o.mask=GTSourceMask(); return o;"
    if kind=="slots":
        body="""    Output o; o.pos=UnityObjectToClipPos(v.vertex); o.value=float3(0,0,0);
#if defined(VERTEXLIGHT_ON)
    o.value.z=1.0;
    [unroll] for(int j=0;j<4;j++){
        float energy=dot(abs(unity_LightColor[j].rgb),float3(1,1,1));
        o.value.x+=(energy>1e-6)?1.0:0.0;
        o.value.y+=energy;
    }
#endif
    return o;"""
    else:
        body="""    Output o; o.pos=UnityObjectToClipPos(v.vertex); o.value=float3(0,0,0);
#if defined(VERTEXLIGHT_ON)
    float3 world=mul(unity_ObjectToWorld,v.vertex).xyz;
    float3 normal=UnityObjectToWorldNormal(v.normal);
    o.value=Shade4PointLights(unity_4LightPosX0,unity_4LightPosY0,unity_4LightPosZ0,
        unity_LightColor[0].rgb,unity_LightColor[1].rgb,unity_LightColor[2].rgb,unity_LightColor[3].rgb,
        unity_4LightAtten0,world,normal);
#endif
    return o;"""
    raw=witness.once(raw,old,body)
    raw=witness.once(raw,
        "float4 frag(Output i):SV_Target { return float4(i.mask,GTSourceMask(),GTControlMask(),1.0); }",
        "float4 frag(Output i):SV_Target { return float4(i.value,1.0); }")
    return raw

def stage(a,out):
    receipt=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46227447344.json").read_text())
    need(receipt["run"]==46227447344 and receipt["head"]=="82de70b6bec4fa099bfb47455ea11c31ada73fc0" and
         receipt["status"]=="INCONCLUSIVE_PROJECTED_VERTEXLIGHT_CANDIDATE" and
         receipt["counts"]["matched_source_stage_tags"]==15 and receipt["counts"]["expected_keyword_context"]==12 and
         receipt["original_stage_sharing_verified"] is False,"prior_failure_receipt")
    base.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="author_independent_slot_probes")
    p=a.draw_private;vc=json.loads((p/"vertexlight-config.json").read_text())
    source=next(i for i in vc["shaders"] if i["name"]=="envelope")
    raw=(p/source["blob"]).read_bytes();need(draw.sha(raw)==source["sha"],"envelope_hash")
    items=[]
    for kind in ("slots","lighting"):
        text=probe_shader(raw.decode(),kind).encode()
        blob="vertexlight-"+kind+".shader.bytes";prior.put(p/blob,text)
        items.append(dict(name=kind,blob=blob,sha=draw.sha(text)))
    prior.put(p/"vertexlight-slots-config.json",json.dumps(dict(run_id=a.run_id,probes=items),sort_keys=True).encode())
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="complete",planned_captures=180,planned_typed_clones=6,
               authored_slot_probes=2,previous_failed_gate_preserved=True)

def foreground(a,clear):
    if a is None or clear is None or a.shape!=clear.shape or a.ndim!=3 or a.shape[-1]!=4 or not np.isfinite(a).all() or not np.isfinite(clear).all():
        return None
    changed=np.max(np.abs(a-clear),axis=-1)>1e-4
    if changed.sum()<16 or not np.all(np.abs(a[changed,3]-1)<1e-4):
        return None
    return changed

def slot_value(a,clear):
    hit=foreground(a,clear)
    if hit is None:return None
    values=a[hit,:3];v=values[0]
    if not np.all(np.abs(values-v)<1e-4):return None
    count,energy,bit=map(float,v);n=int(round(count));b=int(round(bit))
    if not (abs(count-n)<1e-4 and abs(bit-b)<1e-4 and 0<=n<=4 and b in (0,1) and energy>=0):
        return None
    if (n==0)!=(energy<1e-5) or (not b and (n!=0 or energy>=1e-5)):return None
    return n,energy,b

def light_value(a,clear):
    hit=foreground(a,clear)
    if hit is None:return None
    values=a[hit,:3]
    if (values < -1e-5).any():return None
    return float(np.max(np.abs(values)))

def pixel_class(mask,bit,slot,light):
    if mask is None or slot is None or light is None or slot[2]!=int(bool(mask&bit)):return "invalid"
    if not slot[2]:return "keyword_absent" if light<1e-5 else "invalid"
    if slot[0]==0:return "keyword_on_zero_slots" if light<1e-5 else "invalid"
    return "keyword_on_lit_slots" if light>1e-5 else "keyword_on_nonzero_slots_no_lighting"

def summarize(captures,identity,projection,bit):
    need(set(captures)==set(SCENARIOS) and all(len(captures[s])==VIEWS for s in SCENARIOS),"capture_population")
    need(bit>0 and bit&(bit-1)==0 and len(projection)==8 and len(identity)==16 and
         set(projection)|set(projection.values())==set(identity) and
         all(m==b|bit and not b&bit and identity[m][1]==identity[b][1] for m,b in projection.items()),"route_identity_table")
    count=Counter();observations=[];classified={}
    for s in SCENARIOS:
        classified[s]=[]
        for row in captures[s]:
            clear=row["clear"];m,mask=instance.marker_mask(row["marker"],clear);e,env=instance.marker_mask(row["envelope"],clear)
            matched=m==e=="observed" and mask==env and mask in identity
            mask=mask if matched else None
            slots=slot_value(row["slots"],clear);light=light_value(row["lighting"],clear)
            state=pixel_class(mask,bit,slots,light)
            tag=transport.tag_result(row["meter-tag"],clear,identity[mask])["status"] if matched else "unmapped"
            normal=transport.color_result(row["candidate"],row["meter-normal"])
            swap=transport.color_result(row["candidate"],row["swapped"])
            count["marker_agreement"]+=int(matched);count["source_tags_match"]+=int(tag=="match")
            count["normal_meter_exact"]+=int(normal=="exact")
            count["repeat_exact"]+=int(transport.color_result(row["candidate"],row["repeat"])=="exact")
            count["visible"]+=int(transport.color_result(row["candidate"],clear)=="color_drift")
            count["probe_classified"]+=int(state!="invalid")
            classified[s].append((mask,slots,light,state,swap))
            observations.append(dict(scenario=s,marker_agreement=matched,stage_tag_status=tag,
                slot_class=state,nonzero_slot_count=slots[0] if slots is not None and slots[2] else None,swap_result=swap))
    pixel_states=[]
    for v in range(VIEWS):
        off,va,vb,pa,pb,rest=[classified[s][v] for s in SCENARIOS]
        count["negative_control"]+=int(off[3]==rest[3]=="keyword_absent" and off[0]==rest[0] and off[4]==rest[4]=="exact")
        count["positive_control"]+=int(va[3]==vb[3]=="keyword_on_lit_slots" and va[0]==vb[0] and
            va[0] in projection and projection[va[0]]==off[0]==rest[0] and va[4]==vb[4]=="color_drift" and
            vb[1][1]>va[1][1]+1e-5 and vb[2]>va[2]+1e-5)
        def col(a,b,k):return transport.color_result(captures[a][v][k],captures[b][v][k])
        count["vertex_candidate_intensity_response"]+=int(col("vertex_a","vertex_b","candidate")=="color_drift")
        count["vertex_swap_intensity_invariant"]+=int(col("vertex_a","vertex_b","swapped")=="exact")
        count["restored_color_exact"]+=int(col("off","restored","candidate")=="exact")
        same=pa[3]==pb[3] and pa[3]!="invalid" and pa[0]==pb[0]
        pixel_states.append(pa[3] if same else "context_changed")
        count["pixel_context_consistent"]+=int(same)
        count["pixel_candidate_intensity_response"]+=int(col("pixel_a","pixel_b","candidate")=="color_drift")
        count["pixel_swap_intensity_invariant"]+=int(col("pixel_a","pixel_b","swapped")=="exact")
        count["pixel_probe_energy_increased"]+=int(same and pa[1] is not None and pb[1] is not None and pb[1][1]>pa[1][1]+1e-5)
        count["pixel_probe_lighting_increased"]+=int(same and pa[2] is not None and pb[2] is not None and pb[2]>pa[2]+1e-5)
    common=pixel_states[0] if len(set(pixel_states))==1 else "mixed_views"
    controls=all(count[k]==18 for k in ("marker_agreement","source_tags_match","normal_meter_exact","repeat_exact","visible","probe_classified")) and all(count[k]==3 for k in ("negative_control","positive_control","vertex_candidate_intensity_response","vertex_swap_intensity_invariant","restored_color_exact"))
    classified_ok=controls and count["pixel_context_consistent"]==3 and common in (
        "keyword_absent","keyword_on_zero_slots","keyword_on_lit_slots","keyword_on_nonzero_slots_no_lighting")
    return dict(status=STATUS if classified_ok else "INCONCLUSIVE_VERTEXLIGHT_SLOT_CLASSIFICATION",
        counts=dict(count),observations=observations,pixel_context_class=common,
        authored_probe_positive_and_negative_controls_verified=controls,
        actual_forcepixel_slot_context_classified=classified_ok,
        prior_strict_gate_failure_preserved=True,authored_probe_is_not_original_stage_uniform_proof=True,
        original_stage_sharing_verified=False,original_missing_fragment_program_recovered=False,
        projected_candidate_runtime_selection_verified=False,projected_vertexlight_visual_contribution_verified=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False,production_admission_blocked=True,
        production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private;cfg=json.loads((p/"expected.json").read_text())
    rc=json.loads((p/"engine-route-config.json").read_text());vc=json.loads((p/"vertexlight-config.json").read_text())
    pc=json.loads((p/"vertexlight-slots-config.json").read_text())
    need(pc["run_id"]==a.run_id and [i["name"] for i in pc["probes"]]==["slots","lighting"],"probe_config")
    for item in pc["probes"]:need(draw.sha((p/item["blob"]).read_bytes())==item["sha"],"probe_hash")
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==rc["run_id"]==vc["run_id"]==a.run_id,"run_identity")
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor.log").is_file(),"private_guard")
    r=json.loads((p/"draw-receipt.json").read_text());out["editor_phase"]=r.get("phase")
    need(a.exit_code==0 and r["status"]=="OBSERVED" and r["run_id"]==a.run_id and r["private_log_guard"] and
         r["unity_version"]=="2021.3.45f2" and r["backend"]=="Vulkan" and r["color_space"]=="Linear","editor")
    flags=("shader_identity","shader_supported","mesh_identity","mesh_vertex_bytes_match","mesh_index_bytes_match","mesh_descriptor_match",
           "array_identity","array_raw_bytes_match","array_sampler_match","material_shader_identity","reference_controls_expected",
           "all_four_nonnull_type2","all_six_serialized_UV_type2","all_material_YAML_unchanged")
    out["same_export_import_flags"]={k:r.get(k) is True for k in flags}
    need(all(out["same_export_import_flags"].values()) and r["shader_errors"]==0 and
         r["source_asset_identities"]==r["source_asset_bytes_unchanged"]==r["source_asset_meta_bytes_unchanged"]==5 and
         r["saved_float_runtime_matches"]==r["saved_float_runtime_declared"] and
         r["saved_color_runtime_matches"]==r["saved_color_runtime_declared"],"actual_import")
    er=json.loads((p/"vertexlight-editor.json").read_text());out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["shader_errors"]==0 and er["typed_clones"]==6 and er["captures"]==180 and
         er["source_keyword_projection_empty"] and er["unchanged_material_keywords"] and er["actual_forward_views"]==18,"editor_controls")
    need(draw.sha((p/"marker.shader.bytes").read_bytes())==rc["marker_sha"],"marker_hash")
    for item in vc["shaders"]:need(draw.sha((p/item["blob"]).read_bytes())==item["sha"],"candidate_hash")
    identity={int(m):v for m,v in vc["identity"].items()};projection={int(m):b for m,b in vc["projection"].items()}
    need(sorted(projection)==rc["orphan"] and sorted(projection.values())==rc["paired"] and vc["bit"]==1<<rc["names"].index("VERTEXLIGHT_ON"),"projection_config")
    captures={}
    for s in SCENARIOS:
        captures[s]=[]
        for v in range(VIEWS):
            row={}
            for k in CAPTURES:row[k]=draw.read_provider_pixels(p/(s+"-"+str(v)+"-"+k+".f32"),prior.SIZE)
            captures[s].append(row)
    out.update(summarize(captures,identity,projection,vc["bit"]));out["phase"]="complete"

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",original_stage_sharing_verified=False,
        production_admission_blocked=True,original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("historical_census","historical_route_shape","source_population","source_platform","keyword_universe",
                      "paired_route_population","oracle_hash","orphan_scope","projection_rule","one_to_one_projection",
                      "projection_population","source_stage_population","same_fragment_control","source_envelope_hash",
                      "route_population","stage_identity","exact_edit_anchor","run_identity","private_guard","editor",
                      "actual_import","editor_controls","marker_hash","candidate_hash","projection_config",
                      "capture_population","route_identity_table","original_921_shaderlab_entrypoint_compile_failed",
                      "prior_failure_receipt","envelope_hash","probe_kind","probe_config","probe_hash"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_VERTEXLIGHT_SLOTS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2

if __name__=="__main__":raise SystemExit(main())
