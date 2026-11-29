"""Actual camera ForwardAdd routing and contribution with matched source
instancing. Compare a full source-derived candidate to the same candidate
whose add pass discards, and independently identify the selected pair.
Diagnostic variants are private, not production fallbacks.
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
from tools.gt_top_resource_closure import selected_original_draw as draw
from tools.gt_top_resource_closure import selected_stage_provider as provider
from scripts.gt_original_921_shaderlab import verify_entrypoints

STATUS="OBSERVED_ISOLATED_FORWARDADD_ROUTE_AND_CONTRIBUTION"
SCENARIOS=("baseline","point","spot","restored")
VIEWS=3
KINDS=("clear","full","noadd","marker","tag")
FIELD="gt_add_vertex_identity"

def need(ok,reason):
    if not ok:raise ValueError(reason)

def blocks(shader):
    out=re.findall(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",shader)
    need(len(out)==4,"four_pass_blocks")
    return out

def discard(wrapper,index):
    # Replace only the original pass program, not the pass envelope.
    start="HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
    need(wrapper.startswith(start),"discard_wrapper_shape")
    return start+full.PRAGMAS[index]+"\n#pragma multi_compile_instancing\n"+full.FALLTHROUGH.split("#else\n",1)[1].rsplit("\n#endif",1)[0]+"\nENDHLSL"

def marker_program(names,sentinel=False):
    need(len(names)==len(set(names))==9 and all(re.fullmatch(r"[A-Za-z_]\w*",n) for n in names),"add_keyword_universe")
    def mask(fn,keys):
        lines=["float "+fn+"() {float x=0.0;"]
        for i,k in enumerate(keys):lines.extend(["#if defined("+k+")","x += "+str(1<<i)+".0;","#endif"])
        return "\n".join(lines+["return x; }"])
    body=('#include "UnityCG.cginc"\n'+mask("GTAddSourceMask",names)+"\n"
          +mask("GTAddLightKind",["POINT","SPOT","DIRECTIONAL","POINT_COOKIE","DIRECTIONAL_COOKIE"])+"\n"
          "struct Input {float4 vertex:POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID};\n"
          "struct Output {float4 pos:SV_POSITION; nointerpolation float mask:TEXCOORD0;};\n"
          "Output gt_vs_main(Input v) {UNITY_SETUP_INSTANCE_ID(v); Output o; o.pos=UnityObjectToClipPos(v.vertex); o.mask=GTAddSourceMask();return o;}\n"
          "float4 gt_fs_main(Output i):SV_Target {return "+("float4(-101,-102,-103,1)" if sentinel else "float4(i.mask,GTAddSourceMask(),GTAddLightKind(),1)")+";}\n")
    return body

def instrument(body,v,f,mask):
    need(all(type(x) is int for x in (v,f,mask)) and 1<=v<=13 and 1<=f<=13 and 0<=mask<512 and FIELD not in body,"tag_ids")
    vt,_,vr,vpos=provider.entry(body,"vs")
    ft,args,fr,fpos=provider.entry(body,"fs")
    arg=re.fullmatch(r"([A-Za-z_]\w*)\s+([A-Za-z_]\w*)",args)
    need(arg is not None and arg[1]!=vt,"add_fragment_input")
    vi=provider.struct_anchor(body,vt);fi=provider.struct_anchor(body,arg[1])
    used={int(x) for x in re.findall(r"(?i)\bTEXCOORD(\d+)\b",vi[2]+fi[2])}
    free=next((x for x in range(15,-1,-1) if x not in used),None)
    need(free is not None,"add_varying_slot")
    lhs=fr
    if ft!="float4":
        fo=provider.struct_anchor(body,ft)
        fields=re.findall(r"\bfloat4\s+([A-Za-z_]\w*)\s*:\s*SV_Target0?\s*;",fo[2],re.I)
        need(len(fields)==1 and len(re.findall(r":\s*SV_Target\d*",fo[2],re.I))==1,"add_single_target")
        lhs+="."+fields[0]
    decl=f"\nnointerpolation float {FIELD}:TEXCOORD{free};\n"
    edits=[(vi[1],decl),(fi[1],decl),(vpos,f"\n{vr}.{FIELD}={v}.0;\n"),
           (fpos,f"\n{lhs}=float4({arg[2]}.{FIELD},{f}.0,{mask}.0,1.0);\n")]
    need(len({i for i,_ in edits})==len(edits),"tag_edit_overlap")
    out=body
    for i,s in sorted(edits,reverse=True):out=out[:i]+s+out[i:]
    inverse=out
    for i,s in sorted(edits):
        need(inverse[i:i+len(s)]==s,"tag_inverse")
        inverse=inverse[:i]+inverse[i+len(s):]
    need(inverse==body,"tag_body_reversible")
    return out

def neutral(state):
    lines=state.splitlines();counts=Counter();out=[]
    for l in lines:
        key=l.split(" ",1)[0]
        if key in ("Blend","BlendOp","ColorMask","AlphaToMask","ZWrite","ZTest"):
            counts[key]+=1
            if key=="Blend":out.append("Blend Off")
            elif key=="ColorMask":out.append("ColorMask RGBA")
            elif key=="AlphaToMask":out.append("AlphaToMask Off")
            elif key=="ZWrite":out.append("ZWrite Off")
            elif key=="ZTest":out.append("ZTest Always")
        else:out.append(l)
    need(all(counts[k]==1 for k in ("Blend","BlendOp","ColorMask","AlphaToMask","ZWrite","ZTest")),"neutral_state_shape")
    return "\n".join(out)

def clone_name(raw,parsed,label):
    return witness.once(raw,"Shader "+draw.quoted(parsed["m_Name"]),"Shader "+draw.quoted("Hidden/GTAdd"+label))

def stage(a,out):
    captured={}
    def observe(i,row,bodies,parsed,passes):
        if i==1:captured.update(row=row,bodies=dict(bodies),parsed=parsed,passes=passes)
    full.stage(a,out,route_observer=observe)
    out.update(status="INCONCLUSIVE",phase="forwardadd_source_identity")
    p=a.draw_private;fc=json.loads((p/"full-candidate-config.json").read_text())
    raw=(p/fc["shader_blob"]).read_bytes();need(draw.sha(raw)==fc["sha"],"full_candidate_hash")
    shader=raw.decode();wrappers=blocks(shader)
    row=captured["row"];bodies=captured["bodies"];parsed=captured["parsed"];passes=captured["passes"]
    names=sorted(x["name"] for x in row["keyword_universe"])
    need(len(names)==9 and len(bodies)==13 and len(row["routes"])==13,"add_route_population")
    # Source bytecode identities come from the same authenticated packet.
    vs=sorted({r["vs"][1] for r in row["routes"]});fs=sorted({r["fs"][1] for r in row["routes"]})
    items=[];tag_bodies={}
    for r in row["routes"]:
        key=tuple(sorted(r["enabled"]));m=sum(1<<i for i,n in enumerate(names) if n in key)
        need(r["vs"][0]==1 and r["fs"][0]==0,"source_stage_role")
        vi=vs.index(r["vs"][1])+1;fi=fs.index(r["fs"][1])+1
        tag_bodies[key]=instrument(bodies[key],vi,fi,m)
        items.append(dict(mask=m,vertex=vi,fragment=fi,source_vs_sha=r["vs"][1],source_fs_sha=r["fs"][1]))
    need(len({x["mask"] for x in items})==13,"add_route_collision")
    add=full.route_body(row,tag_bodies,1)
    # Keep a distinct visible unmatched sentinel only in the diagnostic tag.
    add=witness.once(add,full.FALLTHROUGH,"#else\n"+marker_program(names,True)+"#endif")
    prefix="HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
    mark=prefix+full.PRAGMAS[1]+"\n#pragma multi_compile_fog\n#pragma multi_compile_instancing\n"+marker_program(names)+"ENDHLSL"
    noadd=clone_name(witness.once(shader,wrappers[1],discard(wrappers[1],1)),parsed,"NoAdd")
    state=full.exact_state(passes[1],1);neutral_state=neutral(state)
    def diagnostic(wrapper,label):
        x=witness.once(shader,wrappers[0],discard(wrappers[0],0))
        x=witness.once(x,"Pass {\n"+state+"\n"+wrappers[1],"Pass {\n"+neutral_state+"\n"+wrapper)
        return clone_name(x,parsed,label)
    marker=diagnostic(mark,"Marker");tag=diagnostic(add,"Tag")
    verify_entrypoints(add,p,routes=[fc["all_source_keyword_routes"][1]])
    items.sort(key=lambda x:x["mask"])
    shaders=[]
    for label,value in (("noadd",noadd),("marker",marker),("tag",tag)):
        blob="forwardadd-"+label+".shader.bytes";data=value.encode();prior.put(p/blob,data)
        shaders.append(dict(name=label,blob=blob,sha=draw.sha(data)))
    config=dict(run_id=a.run_id,source_sha=fc["sha"],names=names,items=items,shaders=shaders,
                source_route_count=13,distinct_vs=len(vs),distinct_fs=len(fs))
    prior.put(p/"forwardadd-config.json",json.dumps(config,sort_keys=True).encode())
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="forwardadd_complete",source_add_pairs=13,
               add_tag_entrypoints_compiled=26,source_add_unique_vs=len(vs),source_add_unique_fs=len(fs),
               exact_full_candidate_unchanged=True,planned_captures=60,planned_typed_clones=3)

def sample(image,clear):
    if image is None or clear is None or image.shape!=clear.shape:return "invalid_extent",None
    if not np.isfinite(image).all() or not np.isfinite(clear).all():return "nonfinite",None
    hit=np.max(np.abs(image-clear),axis=-1)>1e-4
    if int(hit.sum())<16:return "invisible",None
    v=image[hit];iv=np.rint(v)
    if not np.all(np.abs(v-iv)<1e-3) or not np.all(iv==iv[0]) or iv[0,3]!=1:return "invalid_tag",None
    return "observed",tuple(map(int,iv[0,:3]))

def summarize(rows,cfg):
    need(len(cfg["names"])==len(set(cfg["names"]))==9 and len(cfg["items"])==13,"route_table")
    ids={r["mask"]:(r["vertex"],r["fragment"],r["mask"]) for r in cfg["items"]}
    need(len(ids)==13 and all(0<=x<512 for x in ids),"route_table")
    need([(r["scenario"],r["view"]) for r in rows]==[(s,v) for s in SCENARIOS for v in range(VIEWS)],"capture_population")
    counts=Counter();obs=[];prior_rows={}
    for r in rows:
        s=r["scenario"];v=r["view"]
        m,mk=sample(r["marker"],r["clear"]);t,tg=sample(r["tag"],r["clear"])
        colors=transport.color_result(r["full"],r["noadd"])
        vis=transport.color_result(r["full"],r["clear"])=="color_drift"
        normal_control=transport.color_result(r["noadd"],r["clear"])=="color_drift"
        known=m=="observed" and mk[0]==mk[1] and mk[0] in ids
        light_kind=(s=="point" and mk is not None and mk[2]==1) or (s=="spot" and mk is not None and mk[2]==2)
        match=known and t=="observed" and tg==ids[mk[0]]
        absent=m=="invisible" and t=="invisible"
        if s in ("point","spot"):
            counts["positive_marker_views"]+=int(known and light_kind)
            counts["source_pair_identity_views"]+=int(match and light_kind)
            counts["source_add_color_contribution_views"]+=int(colors=="color_drift" and vis and normal_control)
        else:
            counts["no_add_control_views"]+=int(absent and colors=="exact" and vis and normal_control)
        if s=="baseline":prior_rows[v]=r
        restored=s!="restored" or all(transport.color_result(r[k],prior_rows[v][k])=="exact" for k in KINDS)
        if s=="restored":counts["restored_views"]+=int(restored)
        counts["visible_full_views"]+=int(vis)
        obs.append(dict(scenario=s,view=v,marker_status=m,tag_status=t,paired_marker=bool(known),light_kind_expected=bool(light_kind),
                        stage_identity_match=bool(match),full_vs_noadd=colors,visible_full=vis,visible_noadd=normal_control,
                        absent_add_control=absent,restored=restored))
    ok=counts["positive_marker_views"]==6 and counts["source_pair_identity_views"]==6 and counts["source_add_color_contribution_views"]==6 and counts["no_add_control_views"]==6 and counts["restored_views"]==3 and counts["visible_full_views"]==12
    return dict(status=STATUS if ok else "INCONCLUSIVE_FORWARDADD_ROUTE_AND_CONTRIBUTION",
                counts=dict(counts),observations=obs,actual_forwardadd_pair_selection_verified=counts["source_pair_identity_views"]==6,
                actual_forwardadd_color_contribution_verified=counts["source_add_color_contribution_views"]==6 and counts["no_add_control_views"]==6,
                source_point_spot_context_verified=ok,other_passes_runtime_verified=False,
                original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());fc=json.loads((p/"full-candidate-config.json").read_text())
    ac=json.loads((p/"forwardadd-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==fc["run_id"]==ac["run_id"]==a.run_id,"run_identity")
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
         r["saved_float_runtime_matches"]==r["saved_float_runtime_declared"] and r["saved_color_runtime_matches"]==r["saved_color_runtime_declared"],"actual_full_import")
    er=json.loads((p/"forwardadd-editor.json").read_text());out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["captures"]==60 and er["typed_clones"]==3 and er["shader_errors"]==0 and er["source_instancing"] and
         er["unchanged_material_keywords"] and er["source_guid_identity"] and er["source_material_unchanged"],"editor_controls")
    need(draw.sha((p/fc["shader_blob"]).read_bytes())==fc["sha"]==ac["source_sha"],"full_candidate_hash")
    for row in ac["shaders"]:need(draw.sha((p/row["blob"]).read_bytes())==row["sha"],"diagnostic_shader_hash")
    for role in ("vs","fs"):
        key="vertex" if role=="vs" else "fragment";field="source_"+role+"_sha"
        ids=sorted({x[field] for x in ac["items"]})
        need(len(ids)==ac["distinct_"+role] and all(re.fullmatch(r"[0-9a-f]{64}",x) for x in ids) and all(x[key]==ids.index(x[field])+1 for x in ac["items"]),"source_stage_id_binding")
    expected={sum(1<<i for i,n in enumerate(ac["names"]) if n in k) for k in fc["all_source_keyword_routes"][1]}
    need(len(expected)==13 and expected=={x["mask"] for x in ac["items"]},"source_route_identity")
    rows=[];invalid=Counter()
    for s in SCENARIOS:
        for v in range(VIEWS):
            def read(n):
                try:return draw.read_provider_pixels(p/(s+"-"+str(v)+"-"+n+".f32"),prior.SIZE)
                except (ValueError,OSError):invalid[n]+=1;return None
            rows.append(dict(scenario=s,view=v,**{k:read(k) for k in KINDS}))
    out["invalid_capture_extents"]=dict(invalid)
    out.update(summarize(rows,ac));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",source_point_spot_context_verified=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+n,type=Path,required=n in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("four_pass_blocks","discard_wrapper_shape","add_keyword_universe","tag_ids","add_fragment_input","add_varying_slot","add_single_target",
                      "tag_edit_overlap","tag_inverse","tag_body_reversible","neutral_state_shape","full_candidate_hash","add_route_population","source_stage_role",
                      "add_route_collision","route_table","capture_population","run_identity","private_guard","editor","actual_full_import","editor_controls",
                      "diagnostic_shader_hash","source_stage_id_binding","source_route_identity","exact_edit_anchor","original_921_shaderlab_entrypoint_compile_failed"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_FORWARDADD "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
