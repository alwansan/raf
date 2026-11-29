"""Observe source-derived ShadowCaster contributions on a real receiver.
A reversible fragment-entry gate disables exactly one authentic route.
An independent Unity shadow caster with the same pass envelope and
source-keyword predicates calibrates route selection via its own shadow.
No production fallback or original game scene claim.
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

STATUS="OBSERVED_ISOLATED_SHADOWCASTER_ROUTE_AND_RECEIVER"
SCENARIOS=("directional","point")
VIEWS=3
MODE="_GTSelectedTapMode"
ROUTES=(1,2,3,4)
KINDS=("clear","full","meter","meter-1","meter-2","meter-3","meter-4",
       "marker","marker-1","marker-2","marker-3","marker-4","meter-repeat","marker-repeat")

def need(ok,reason):
    if not ok:raise ValueError(reason)

def gate(body,index):
    need(index in ROUTES and MODE not in body,"shadow_gate_identity")
    masked=mask_noncode(body)
    entries=list(re.finditer(r"\b[A-Za-z_]\w*\s+gt_fs_main\s*\([^;{}]*\)\s*(?::\s*[A-Za-z_]\w*)?\s*\{",masked))
    need(len(entries)==1,"shadow_fragment_entry")
    pos=entries[0].end()
    decl="float "+MODE+";\n"
    insert="\nif ("+MODE+" == "+str(index)+".0) clip(-1.0);\n"
    tagged=decl+body[:pos]+insert+body[pos:]
    need(tagged[len(decl):len(decl)+pos]+tagged[len(decl)+pos+len(insert):]==body,"shadow_gate_inverse")
    return tagged

def marker_program(row,keys):
    names=sorted(x["name"] for x in row["keyword_universe"])
    need(len(names)==len(set(names))==4 and all(re.fullmatch(r"[A-Za-z_]\w*",x) for x in names),"shadow_keyword_universe")
    need(len(keys)==4 and len(set(keys))==4,"shadow_route_population")
    code=[]
    for i,key in enumerate(keys):
        need(set(key)<=set(names),"shadow_route_key")
        mask=sum(1<<j for j,n in enumerate(names) if n in key)
        code.extend([("#if " if i==0 else "#elif ")+prior.condition(names,mask),
                     "#define GT_SHADOW_SELECTED "+str(i+1)])
    code.extend(["#else","#define GT_SHADOW_SELECTED -1","#endif"])
    return ("HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
            +full.PRAGMAS[3]+"\n#pragma multi_compile_fog\n#pragma multi_compile_instancing\n"
            +"\n".join(code)+'\n#include "UnityCG.cginc"\nfloat '+MODE+';\n'
            "struct GTShadowOutput {V2F_SHADOW_CASTER; UNITY_VERTEX_OUTPUT_STEREO};\n"
            "GTShadowOutput gt_vs_main(appdata_base v) {GTShadowOutput o; UNITY_SETUP_INSTANCE_ID(v); "
            "UNITY_INITIALIZE_OUTPUT(GTShadowOutput,o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o); "
            "TRANSFER_SHADOW_CASTER_NORMALOFFSET(o) return o;}\n"
            "float4 gt_fs_main(GTShadowOutput i):SV_Target {if ("+MODE+" == (float)GT_SHADOW_SELECTED) clip(-1.0); "
            "SHADOW_CASTER_FRAGMENT(i) }\nENDHLSL")

def stage(a,out):
    selected={}
    def observe(i,row,bodies,parsed,passes):
        if i==3:selected.update(row=row,bodies=dict(bodies),parsed=parsed,passes=passes)
    full.stage(a,out,route_observer=observe)
    out.update(status="INCONCLUSIVE",phase="shadowcaster_source_identity")
    p=a.draw_private;fc=json.loads((p/"full-candidate-config.json").read_text())
    raw=(p/fc["shader_blob"]).read_bytes();need(draw.sha(raw)==fc["sha"],"full_candidate_hash")
    shader=raw.decode();wrappers=add.blocks(shader)
    row=selected["row"];bodies=selected["bodies"];parsed=selected["parsed"]
    names=sorted(x["name"] for x in row["keyword_universe"])
    keys=sorted(tuple(sorted(x["enabled"])) for x in row["routes"])
    need(len(names)==4 and len(keys)==len(set(keys))==len(bodies)==4 and set(keys)==set(bodies),"shadow_route_population")
    by_key={tuple(sorted(x["enabled"])):x for x in row["routes"]}
    items=[];tagged={}
    for i,key in enumerate(keys,1):
        r=by_key[key];need(r["vs"][0]==1 and r["fs"][0]==0,"source_stage_role")
        tagged[key]=gate(bodies[key],i)
        items.append(dict(index=i,keywords=list(key),source_vs_sha=r["vs"][1],source_fs_sha=r["fs"][1]))
    meter=full.route_body(row,tagged,3)
    verify_entrypoints(meter,p,routes=[fc["all_source_keyword_routes"][3]])
    marker=marker_program(row,keys)
    def clone(wrapper,label):
        s=witness.once(shader,wrappers[3],wrapper)
        s=witness.once(s,"Shader "+draw.quoted(parsed["m_Name"]),"Shader "+draw.quoted("Hidden/GTShadow"+label))
        return witness.once(s,"Properties {","Properties {\n"+MODE+' ("GT diagnostic mode", Float) = 0')
    entries=[]
    for label,wrapper in (("meter",meter),("marker",marker)):
        data=clone(wrapper,label).encode();blob="shadow-"+label+".shader.bytes"
        prior.put(p/blob,data);entries.append(dict(name=label,blob=blob,sha=draw.sha(data)))
    config=dict(run_id=a.run_id,source_sha=fc["sha"],names=names,items=items,shaders=entries,source_route_count=4)
    prior.put(p/"shadow-config.json",json.dumps(config,sort_keys=True).encode())
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="shadowcaster_complete",source_shadow_pairs=4,
               shadow_gate_entries_compiled=8,original_pass_envelope_unchanged=True,
               exact_full_candidate_unchanged=True,planned_captures=84,planned_typed_clones=2)

def shadow_pixels(image,clear):
    if image is None or clear is None or image.shape!=clear.shape or image.ndim!=3 or image.shape[-1]!=4:
        return dict(status="invalid_extent",darkened=0,brightened=0)
    if not np.isfinite(image).all() or not np.isfinite(clear).all():
        return dict(status="nonfinite",darkened=0,brightened=0)
    diff=clear[...,:3]-image[...,:3]
    darker=int((diff.max(axis=-1)>1/255).sum())
    brighter=int((diff.min(axis=-1)<-1/255).sum())
    return dict(status="observed" if darker>=16 and brighter==0 else "inconclusive_shadow",darkened=darker,brightened=brighter)

def gate_result(row,label):
    base=row[label];clear=row["clear"]
    shadow=shadow_pixels(base,clear)
    removed=[];unchanged=[];other=[]
    for i in ROUTES:
        image=row[label+"-"+str(i)]
        gone=transport.color_result(image,clear)
        same=transport.color_result(image,base)
        if gone=="exact" and shadow["status"]=="observed":removed.append(i)
        elif same=="exact":unchanged.append(i)
        else:other.append(i)
    known=shadow["status"]=="observed" and len(removed)==1 and len(unchanged)==3 and not other
    return dict(shadow=shadow,selected=removed[0] if known else None,
                removed_count=len(removed),unchanged_count=len(unchanged),other_count=len(other),
                repeat_exact=transport.color_result(row[label+"-repeat"],base)=="exact")

def summarize(rows,cfg):
    need(len(cfg["items"])==4 and [x["index"] for x in cfg["items"]]==list(ROUTES),"route_table")
    need([(r["scenario"],r["view"]) for r in rows]==[(s,v) for s in SCENARIOS for v in range(VIEWS)],"capture_population")
    counts=Counter();observations=[];per_context={}
    for r in rows:
        source=shadow_pixels(r["full"],r["clear"])
        marker=gate_result(r,"marker");meter=gate_result(r,"meter")
        baseline=transport.color_result(r["full"],r["meter"])
        control_ok=marker["selected"] is not None and marker["repeat_exact"]
        source_ok=meter["selected"] is not None and meter["repeat_exact"] and source["status"]=="observed" and baseline=="exact"
        match=control_ok and source_ok and marker["selected"]==meter["selected"]
        counts["positive_marker_views"]+=int(control_ok)
        counts["source_shadow_views"]+=int(source["status"]=="observed")
        counts["source_gate_identity_views"]+=int(source_ok)
        counts["matched_shadow_route_views"]+=int(match)
        counts["source_meter_normal_exact_views"]+=int(baseline=="exact")
        counts["restored_views"]+=int(marker["repeat_exact"] and meter["repeat_exact"])
        per_context.setdefault(r["scenario"],[]).append(meter["selected"] if match else None)
        # No raw pixels, keyword sets or private route indices are published.
        def safe(v):return {k:x for k,x in v.items() if k!="selected"}
        observations.append(dict(scenario=r["scenario"],view=r["view"],source_shadow=source,
               source_meter_normal=baseline,marker=safe(marker),meter=safe(meter),matched_source_route=match))
    stable=all(None not in x and len(set(x))==1 for x in per_context.values())
    changed=stable and per_context["directional"][0]!=per_context["point"][0]
    ok=all(counts[k]==6 for k in ("positive_marker_views","source_shadow_views","source_gate_identity_views",
               "matched_shadow_route_views","source_meter_normal_exact_views","restored_views")) and stable and changed
    return dict(status=STATUS if ok else "INCONCLUSIVE_SHADOWCASTER_ROUTE_AND_RECEIVER",
                counts=dict(counts),observations=observations,source_context_routes_stable=bool(stable),
                source_directional_vs_point_route_changed=bool(changed),
                actual_shadow_receiver_contribution_verified=counts["source_shadow_views"]==6,
                actual_shadow_route_selection_verified=counts["matched_shadow_route_views"]==6 and stable and changed,
                original_game_runtime_verified=False,white_mesh_repair_verified=False,
                production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());fc=json.loads((p/"full-candidate-config.json").read_text())
    sc=json.loads((p/"shadow-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==fc["run_id"]==sc["run_id"]==a.run_id,"run_identity")
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor.log").is_file(),"private_guard")
    r=json.loads((p/"draw-receipt.json").read_text());out["editor_phase"]=r.get("phase")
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
    er=json.loads((p/"shadow-editor.json").read_text());out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["captures"]==84 and er["typed_clones"]==2 and er["shader_errors"]==0 and er["source_instancing"] and
         er["unchanged_material_keywords"] and er["source_guid_identity"] and er["source_material_unchanged"] and
         er["shadow_only_caster"] and er["receiver_enabled"] and er["supports_shadows"],"editor_controls")
    need(draw.sha((p/fc["shader_blob"]).read_bytes())==fc["sha"]==sc["source_sha"],"full_candidate_hash")
    for row in sc["shaders"]:need(draw.sha((p/row["blob"]).read_bytes())==row["sha"],"diagnostic_shader_hash")
    need(len(sc["names"])==len(set(sc["names"]))==4 and len(sc["items"])==4 and
         {tuple(sorted(x)) for x in fc["all_source_keyword_routes"][3]}=={tuple(x["keywords"]) for x in sc["items"]} and
         all(re.fullmatch(r"[0-9a-f]{64}",x["source_"+r+"_sha"]) for x in sc["items"] for r in ("vs","fs")),"source_route_identity")
    rows=[];invalid=Counter()
    for s in SCENARIOS:
        for v in range(VIEWS):
            def read(n):
                try:return draw.read_provider_pixels(p/(s+"-"+str(v)+"-"+n+".f32"),prior.SIZE)
                except (ValueError,OSError):invalid[n]+=1;return None
            rows.append(dict(scenario=s,view=v,**{k:read(k) for k in KINDS}))
    out["invalid_capture_extents"]=dict(invalid)
    out.update(summarize(rows,sc));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",actual_shadow_route_selection_verified=False)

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
        if str(e) in ("shadow_gate_identity","shadow_fragment_entry","shadow_gate_inverse","shadow_keyword_universe",
                      "shadow_route_population","shadow_route_key","full_candidate_hash","source_stage_role","route_table",
                      "capture_population","run_identity","private_guard","editor","actual_full_import","editor_controls",
                      "diagnostic_shader_hash","source_route_identity","exact_edit_anchor","original_921_shaderlab_entrypoint_compile_failed"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_SHADOWCASTER "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
