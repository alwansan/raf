"""Read authenticated original-derived vertex light-color uniforms at its own
stage return, separately from the authored Unity probe. Diagnostic only.
No claim of original PC runtime stage sharing or production admission.
"""
import argparse
import json
from pathlib import Path
import re
import tempfile
from collections import Counter
from tools.gt_top_engine_vertexlight_slots import audit as slots
from tools.gt_top_engine_vertexlight import audit as base
from tools.gt_top_engine_orphan_routes import audit as orphan
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_engine_route_instance import audit as instance
from tools.gt_top_resource_closure import selected_original_draw as draw
from tools.gt_top_resource_closure import selected_stage_provider as provider
from scripts.gt_original_921_shaderlab import verify_entrypoints
from scripts.gt_resource_register_contract import mask_noncode

STATUS="OBSERVED_ISOLATED_SOURCE_VERTEXLIGHT_UNIFORMS"
SCENARIOS=slots.SCENARIOS
VIEWS=slots.VIEWS
CAPTURES=slots.CAPTURES+("source-normal","source-tag","source-slots")
need=base.need
FIELD="gt_source_vertexlight_slots"

def split_bodies(text,names,masks):
    wrapper=witness.shader_body(text)
    anchors=[("#if " if i==0 else "#elif ")+prior.condition(names,m)+"\n" for i,m in enumerate(sorted(masks))]
    positions=[]
    for a in anchors:
        need(wrapper.count(a)==1,"private_route_anchor")
        positions.append(wrapper.index(a))
    tail="\n#else\n#include \"UnityCG.cginc\""
    need(wrapper.count(tail)==1 and positions==sorted(positions),"private_route_order")
    end=wrapper.index(tail)
    need(end>positions[-1],"private_route_end")
    bodies={}
    for i,m in enumerate(sorted(masks)):
        start=positions[i]+len(anchors[i])
        stop=positions[i+1]-1 if i+1<len(positions) else end
        bodies[m]=wrapper[start:stop]
    need(base.wrapper(names,bodies)==wrapper,"route_roundtrip")
    return bodies

def source_member(body,rows,raw_vertex="",diagnostic=None):
    """Return the authenticated RGB prefix length, not an assumed array size.
    An unsupported/unused route is an explicit unavailable result, never
    silently promoted. Public diagnostics contain only schema counts.
    """
    from scripts.gt_original_921_cb_layout import BLOCK,constant_buffer_lanes
    d={} if diagnostic is None else diagnostic
    need(len(rows)==2 and [r["stage"] for r in rows]==[1,0],"source_roles")
    members=[(b,m) for b in rows[0]["source_constant_buffer_layouts"] for m in b["members"] if m["name"]=="unity_LightColor"]
    d["original_vertex_member_count"]=len(members)
    if not members:
        d["classification"]="member_absent";return 0
    need(len(members)==1,"source_light_member_ambiguous")
    buffer,member=members[0]
    size=member["array_size"];cols=member["columns"];offset=member["index"]
    d.update(array_elements=size,columns=cols,numeric_type=member["type"],matrix=member["matrix"],
             offset_aligned=type(offset) is int and offset>=0 and offset%16==0)
    # Only a float RGB-capable bounded array is supported; preserve its
    # exact original declaration, including arrays shorter/longer than 4.
    if not (member["type"]==0 and member["matrix"] is False and type(size) is int and 1<=size<=16 and
            cols in (3,4) and d["offset_aligned"]):
        d["classification"]="unsupported_member_shape";return 0
    name=buffer["name"];need(name!="$Globals","source_light_buffer_identity")
    blocks=re.findall(r"(?ms)^cbuffer "+re.escape(name)+r"\s*\{([^{}]*)\};",body)
    need(len(blocks)==1,"source_light_buffer_identity")
    declaration=r"(?m)^\s*float"+str(cols)+r" unity_LightColor\["+str(size)+r"\] : packoffset\(c"+str(offset//16)+r"(?:\.x)?\);"
    need(len(re.findall(declaration,blocks[0]))==1,"source_light_offset_identity")
    # Source bound-stage register span can be shorter than the declared
    # array. Read only a prefix covered by BOTH the authenticated metadata
    # and the original translated register span. Never invent missing lanes.
    span=buffer["translated_register_span_bytes"];layout=buffer["variant_size_bytes"]
    need(type(span) is int and span%16==0 and 0<span<=layout,"source_light_span")
    prefix=max(0,min(4,size,(span-offset)//16))
    d["covered_rgb_prefix"]=prefix
    if not prefix:
        d["classification"]="no_readable_prefix";return 0
    lanes=constant_buffer_lanes(buffer)
    for i in range(prefix):
        for j in range(3):
            k=offset//4+4*i+j
            need(k<len(lanes) and lanes[k]==dict(path=["unity_LightColor",i],row=j,column=0,type=0,matrix=False),"source_light_lane_identity")
    # Verify actual original vertex-stage raw register loads independently
    # of the generated named-buffer helper (which lists unused members).
    raw=mask_noncode(raw_vertex)
    matches=[b for b in BLOCK.finditer(raw) if int(b[2])==buffer["source_slot"]]
    need(len(matches)==1,"source_light_raw_buffer")
    block=matches[0]
    need(int(block[1])==buffer["translated_binding"] and int(block[3])*16==span,"source_light_raw_buffer")
    arr=re.search(r"\b(cb\d+_0(?:_\d+)?_m0)\[",block[0])
    need(arr is not None,"source_light_raw_buffer")
    tail=raw[block.end():]
    reads=list(re.finditer(r"\b"+re.escape(arr[1])+r"\s*\[([^\[\]]+)\](?:\.([xyzw]{1,4}))?",tail))
    first=offset//16;accessed=set();dynamic=0
    for read in reads:
        idx=re.fullmatch(r"\s*(\d+)[uU]?\s*",read[1])
        if idx is None:
            dynamic+=1;continue
        r=int(idx[1])
        if first<=r<first+prefix and (read[2] is None or any(c in "xyz" for c in read[2])):
            accessed.add(r-first)
    d.update(static_rgb_slots_referenced=len(accessed),dynamic_register_reads=dynamic)
    if not accessed:
        d["classification"]="no_static_rgb_read_proof";return 0
    d["classification"]="authenticated_prefix"
    return prefix

def instrument(body,ids,active,available):
    # Use the independently authenticated stage ID meter, then add an extra
    # reversible varying and a mode-2 return. Normal mode and mode-1 tag
    # remain unchanged, and are verified against the uninstrumented candidate.
    tagged=base.tagged(body,*ids)
    need(FIELD not in tagged,"uniform_meter_collision")
    vtype,_,vret,vpos=provider.entry(tagged,"vs")
    ftype,fargs,fret,fpos=provider.entry(tagged,"fs")
    fm=re.fullmatch(r"([A-Za-z_]\w*)\s+([A-Za-z_]\w*)",fargs)
    need(fm is not None and vtype!=fm[1],"uniform_meter_input")
    vi=provider.struct_anchor(tagged,vtype);fi=provider.struct_anchor(tagged,fm[1])
    used={int(x) for x in re.findall(r"(?i)\bTEXCOORD(\d+)\b",vi[2]+fi[2])}
    free=next((i for i in range(15,-1,-1) if i not in used),None)
    need(free is not None,"uniform_meter_varying")
    lhs=fret
    if ftype!="float4":
        fo=provider.struct_anchor(tagged,ftype)
        fs=re.findall(r"\bfloat4\s+([A-Za-z_]\w*)\s*:\s*SV_Target0?\s*;",fo[2],re.I)
        need(len(fs)==1 and len(re.findall(r":\s*SV_Target\d*",fo[2],re.I))==1,"uniform_meter_target")
        lhs+="."+fs[0]
    target=vret+"."+FIELD
    if active and available:
        vcode=f"\n{target}=float4(0,0,1,1);\n"
        need(type(available) is int and 1<=available<=4,"source_light_prefix")
        for i in range(available):
            vcode+=f"float gt_vl_energy{i}=dot(abs(unity_LightColor[{i}].rgb),float3(1,1,1));\n"
            vcode+=f"{target}.x+=(gt_vl_energy{i}>1e-6)?1.0:0.0; {target}.y+=gt_vl_energy{i};\n"
    elif active:
        vcode=f"\n{target}=float4(-1,-1,1,1);\n"
    else:
        # Explicit no-read control. Do not claim original disabled-route
        # constants are zero; only the diagnostic mode emits zero here.
        vcode=f"\n{target}=float4(0,0,0,1);\n"
    fcode=f"\nif ({witness.MODE}==2.0) {lhs}={fm[2]}.{FIELD};\n"
    decl=f"\nnointerpolation float4 {FIELD}:TEXCOORD{free};\n"
    edits=[(vi[1],decl),(fi[1],decl),(vpos,vcode),(fpos,fcode)]
    need(len({k for k,_ in edits})==4,"uniform_meter_overlap")
    text=tagged
    for pos,s in sorted(edits,reverse=True):text=text[:pos]+s+text[pos:]
    undo=text
    for pos,s in sorted(edits):
        need(undo[pos:pos+len(s)]==s,"uniform_meter_inverse")
        undo=undo[:pos]+undo[pos+len(s):]
    need(undo==tagged,"uniform_meter_inverse")
    return text

def stage(a,out):
    receipt=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46228869912.json").read_text())
    need(receipt["run"]==46228869912 and receipt["head"]=="c86aed322a100444c700ec3a31a102b9afe38162" and
         receipt["status"]==slots.STATUS and receipt["pixel_context_class"]=="keyword_on_lit_slots" and
         receipt["counts"]["source_tags_match"]==18 and receipt["original_stage_sharing_verified"] is False,"prior_slot_receipt")
    slots.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="authenticate_source_uniform")
    p=a.draw_private;rc=json.loads((p/"engine-route-config.json").read_text());vc=json.loads((p/"vertexlight-config.json").read_text())
    identity={int(m):v for m,v in vc["identity"].items()};projection={int(m):b for m,b in vc["projection"].items()}
    item=next(x for x in vc["shaders"] if x["name"]=="candidate")
    raw=(p/item["blob"]).read_bytes();need(draw.sha(raw)==item["sha"],"candidate_hash")
    raw=raw.decode();bodies=split_bodies(raw,rc["names"],identity)
    from scripts.gt_original_921_all_variants import authenticated_shader_reader,enumerate_all
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
    plan=json.loads(a.plan.read_text());tree=authenticated_shader_reader(a.original)(tuple(plan["shader"]))
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"source_platform")
    table=tables[0];parsed=tree["m_ParsedForm"]
    pairs,orphans,passes,unique=enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,linker=linked_program)
    nt=parsed["m_KeywordNames"];names=rc["names"];available={};observations=[]
    for o in orphans:
        q=orphan.projection(o,pairs,nt);pair=q["candidate"]
        need(q["kind"]=="unique_one_bit_subset" and q["removed"]=={"VERTEXLIGHT_ON"} and pair is not None,"projection_rule")
        active=orphan.keywords(o["variant"],nt);m=sum(1<<i for i,n in enumerate(names) if n in active)
        need(m in projection and m not in available,"projection_population")
        ids=identity[m]
        need(o["variant"]["program_ref"]== (1,vc["source_vs_sha"][ids[0]-1]) and
             pair["fs"]["program_ref"]==(0,vc["source_fs_sha"][ids[1]-1]),"source_stage_sha")
        with tempfile.TemporaryDirectory(prefix="gt-vertexlight-source-member-",dir=a.out.parent) as td:
            folder=Path(td)
            orphan.compile_candidate(folder,o,pair,passes,table,unique)
            proof=prior.body_only((folder/"combined-explicit-wrapper.txt").read_text())
            need(proof==bodies[m],"recovered_body_identity")
            rows=json.loads((folder/"original-private-parameter-records.json").read_text())["stage_records"]
            d={}
            observations.append(d)
            out["source_member_schema_observations"]=observations
            available[m]=source_member(proof,rows,(folder/"bound-stage-000"/"resource-bound.hlsl").read_text(),d)
        out["source_projected_route_metadata_checked"]=len(available)
        out["source_projected_routes_with_light_member"]=sum(v>0 for v in available.values())
        out["source_projected_routes_with_four_slot_prefix"]=sum(v==4 for v in available.values())
    need(set(available)==set(projection) and any(available.values()),"source_light_member_population")
    meter=witness.shader_clone(raw,"Hidden/GTVertexLightCandidate","Hidden/GTVertexLightSourceUniform",
        base.wrapper(names,{m:instrument(body,identity[m],m in projection,available.get(m,False)) for m,body in bodies.items()}))
    keys=[[n for i,n in enumerate(names) if m&(1<<i)] for m in sorted(bodies)]
    verify_entrypoints(meter,p,routes=[keys])
    blob="vertexlight-source-uniform.shader.bytes";data=meter.encode();prior.put(p/blob,data)
    config=dict(run_id=a.run_id,source_uniform=dict(name="sourceUniform",blob=blob,sha=draw.sha(data)),available=available)
    prior.put(p/"vertexlight-source-uniform-config.json",json.dumps(config,sort_keys=True).encode())
    (a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs").write_bytes((Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="complete",planned_captures=234,planned_typed_clones=7,
               additional_meter_entrypoints_compiled=32,source_projected_route_metadata_checked=8,
               source_projected_routes_with_light_member=sum(v>0 for v in available.values()),
               source_projected_routes_with_four_slot_prefix=sum(v==4 for v in available.values()))

def summarize(captures,identity,projection,bit,available):
    previous=slots.summarize(captures,identity,projection,bit)
    count=Counter();observations=[]
    for s in SCENARIOS:
        for row in captures[s]:
            clear=row["clear"];st,mask=instance.marker_mask(row["marker"],clear)
            known=st=="observed" and mask in identity
            active=known and mask in projection
            src=slots.slot_value(row["source-slots"],clear);auth=slots.slot_value(row["slots"],clear)
            valid=known and src is not None and auth is not None and src[0]==auth[0] and src[2]==auth[2] and abs(src[1]-auth[1])<=max(1e-4,abs(auth[1])*1e-5)
            supported=bool(active and available.get(mask,False))
            count["active_source_member_views"]+=int(supported)
            count["active_source_uniform_matches"]+=int(supported and valid and src[0]==2 and src[2]==1)
            count["inactive_no_read_controls"]+=int(known and not active and valid and src[2]==0)
            count["source_normal_exact"]+=int(transport.color_result(row["candidate"],row["source-normal"])=="exact")
            count["source_stage_tag_exact"]+=int(known and transport.tag_result(row["source-tag"],clear,identity[mask])["status"]=="match" and transport.color_result(row["source-tag"],row["meter-tag"])=="exact")
            observations.append(dict(scenario=s,active_original_member_available=supported,
                authenticated_source_prefix=available.get(mask,0) if supported else None,
                source_slot_matches_authored_probe=bool(valid),source_slots_nonzero=src[0] if supported and src is not None else None))
    for v in range(VIEWS):
        for a,b in (("vertex_a","vertex_b"),("pixel_a","pixel_b")):
            x=slots.slot_value(captures[a][v]["source-slots"],captures[a][v]["clear"])
            y=slots.slot_value(captures[b][v]["source-slots"],captures[b][v]["clear"])
            count["source_intensity_response"]+=int(x is not None and y is not None and y[1]>x[1]+1e-5)
    ok=(previous["status"]==slots.STATUS and previous["pixel_context_class"]=="keyword_on_lit_slots" and
        all(previous["counts"][k]==3 for k in ("pixel_candidate_intensity_response","pixel_swap_intensity_invariant","pixel_probe_energy_increased","pixel_probe_lighting_increased")) and
        count["active_source_member_views"]==count["active_source_uniform_matches"]==12 and count["inactive_no_read_controls"]==6 and
        count["source_normal_exact"]==count["source_stage_tag_exact"]==18 and count["source_intensity_response"]==6)
    return dict(status=STATUS if ok else "INCONCLUSIVE_SOURCE_VERTEXLIGHT_UNIFORMS",
        original_derived_vertex_light_color_upload_verified_in_selected_contexts=ok,
        counts=dict(count),observations=observations,slot_controls=previous,
        inactive_routes_are_no_read_controls=True,source_route_member_coverage=sum(v>0 for v in available.values()),
        source_four_slot_prefix_coverage=sum(v==4 for v in available.values()),
        full_four_slot_upload_claimed=False,
        original_stage_sharing_verified=False,original_missing_fragment_program_recovered=False,
        projected_candidate_runtime_selection_verified=False,projected_vertexlight_visual_contribution_verified=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False,production_admission_blocked=True,
        production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private;cfg=json.loads((p/"expected.json").read_text())
    rc=json.loads((p/"engine-route-config.json").read_text());vc=json.loads((p/"vertexlight-config.json").read_text())
    pc=json.loads((p/"vertexlight-slots-config.json").read_text())
    sc=json.loads((p/"vertexlight-source-uniform-config.json").read_text())
    si=sc["source_uniform"];need(sc["run_id"]==a.run_id and si["name"]=="sourceUniform" and draw.sha((p/si["blob"]).read_bytes())==si["sha"],"source_meter_hash")
    available={int(k):v for k,v in sc["available"].items()}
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
    need(er["run_id"]==a.run_id and er["shader_errors"]==0 and er["typed_clones"]==7 and er["captures"]==234 and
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
    need(set(available)==set(projection) and all(type(v) is int and 0<=v<=4 for v in available.values()),"source_uniform_config")
    out.update(summarize(captures,identity,projection,vc["bit"],available));out["phase"]="complete"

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
                      "prior_failure_receipt","envelope_hash","probe_kind","probe_config","probe_hash",
                      "prior_slot_receipt","private_route_anchor","private_route_order","private_route_end","route_roundtrip",
                      "source_roles","source_light_member_ambiguous","source_light_member_shape","source_light_buffer_identity",
                      "source_light_offset_identity","source_light_member_population","source_stage_sha","recovered_body_identity",
                      "source_light_span","source_light_lane_identity","source_light_raw_buffer","source_light_prefix",
                      "uniform_meter_collision","uniform_meter_input","uniform_meter_varying","uniform_meter_target","uniform_meter_inverse",
                      "uniform_meter_overlap","source_meter_hash","source_uniform_config"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_VERTEXLIGHT_SOURCE_UNIFORM "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2

if __name__=="__main__":raise SystemExit(main())
