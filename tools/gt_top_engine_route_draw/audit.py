"""Actual isolated original-derived ForwardBase route bodies versus explicit oracles.
No production installation, device acceptance, or fallback on an unmatched route.
Use the existing exact same-export Mesh/Material/texture admission.
"""
import argparse
import json
import tempfile
from pathlib import Path
import numpy as np
from tools.gt_top_engine_context import audit as marker
from tools.gt_top_resource_closure import selected_source_abi as abi
from tools.gt_top_resource_closure import selected_original_draw as draw
from tools.gt_top_resource_closure import selected_forward_context as forward

STATUS="OBSERVED_ISOLATED_ORIGINAL_DERIVED_ENGINE_ROUTE_DRAW"
SCENARIOS=("baseline","lightmap","restored")
VIEWS=3
SIZE=128
PRAGMAS="#pragma multi_compile_fwdbase\n#pragma multi_compile_fog\n#pragma multi_compile_instancing\n"

def need(ok,code):
    if not ok:raise ValueError(code)

def put(path,data):
    with path.open("xb") as f:f.write(data)

def condition(names,mask):
    need(type(mask) is int and 0<=mask<1<<len(names),"mask_range")
    return " && ".join(("" if mask&(1<<i) else "!")+"defined("+n+")" for i,n in enumerate(names))

def routed(names,bodies):
    need(len(names)==len(set(names))==5 and len(bodies)==8 and all(
        type(k) is int and 0<=k<32 and type(v) is str and v.strip() for k,v in bodies.items()),"route_population")
    lines=[]
    for i,(mask,body) in enumerate(sorted(bodies.items())):
        lines.extend([("#if " if i==0 else "#elif ")+condition(names,mask),body])
    # Deliberately diagnostic-only: never substitute another original program.
    lines.extend(["#else", '#include "UnityCG.cginc"',
        "float4 gt_vs_main(float4 p:POSITION):SV_POSITION {return UnityObjectToClipPos(p);}",
        "float4 gt_fs_main():SV_Target {return float4(-101,-102,-103,1);}",
        "#endif"])
    return "HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"+PRAGMAS+"\n".join(lines)+"\nENDHLSL"

def body_only(wrapper):
    start="HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"
    need(wrapper.startswith(start) and wrapper.endswith("\nENDHLSL"),"explicit_wrapper_shape")
    return wrapper[len(start):-len("\nENDHLSL")]

def prepare(a,out):
    from scripts.gt_original_921_all_variants import authenticated_shader_reader, enumerate_all, stage_parameter_records
    from scripts.gt_original_921_keyword_routes import keyword_routes
    from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
    from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
    from tools.gt_top_original_renderer import probe
    from tools.gt_top_resource_closure import recheck
    plan=json.loads(a.plan.read_text())
    tree=authenticated_shader_reader(a.original)(tuple(plan["shader"]))
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"original_platform")
    pairs,orphans,passes,unique=enumerate_all(tree["m_ParsedForm"],tables[0],
        variants=stage_variants,permutation=variant_key,linker=linked_program)
    packet,_=keyword_routes(tree["m_ParsedForm"],pairs,orphans,passes)
    rows=[r for r in packet if r["subshader"]==0 and r["pass"]==0]
    need(len(rows)==1,"source_pass")
    names,expected,orph=marker.masks(rows[0])
    source=recheck.Source(a)
    mat,_,_,_=recheck.join(a,plan,source)
    need(not (set(names)&probe.keywords(mat)),"saved_source_projection_not_empty")
    name_table=tree["m_ParsedForm"]["m_KeywordNames"]
    selected={}
    for pair in pairs:
        if pair["subshader"]!=0 or pair["pass"]!=0:continue
        active={name_table[i] for i in pair["vs"]["original_variant_metadata"]["m_KeywordIndices"]}
        need(active=={name_table[i] for i in pair["fs"]["original_variant_metadata"]["m_KeywordIndices"]}
             and active<=set(names),"source_stage_route")
        mask=sum(1<<i for i,n in enumerate(names) if n in active)
        need(mask not in selected,"route_collision")
        selected[mask]=pair
    need(sorted(selected)==expected,"source_pair_masks")
    out["phase"]="same_export_exact_import_stage"
    # Stage the existing exact source resources and Material through the
    # unchanged prior verifier. Do not run its previous drawing experiment.
    prior={}
    a.provider_probe=True;a.pass_context=True;a.probe_context=False;a.audit_merged=False
    abi.run(a,prior)
    need(prior["status"]==abi.STATUS and prior["same_export_exact_graph"],"source_import_admission")
    out["same_export_stage_verified"]=True
    out["phase"]="eight_original_pairs"
    bodies={};oracles=[];verified_programs=set()
    cfg=json.loads((a.draw_private/"expected.json").read_text())
    parsed=tree["m_ParsedForm"]
    tag=forward.exact_forward_tag(passes)
    for mask,pair in sorted(selected.items()):
        with tempfile.TemporaryDirectory(prefix="gt-engine-route-",dir=a.out.parent) as td:
            p=Path(td);dirs={}
            for stage,role in ((1,"vs"),(0,"fs")):
                ident=pair[role]["program_ref"];folder=p/role;folder.mkdir(mode=0o700)
                result=translate(unique[ident]["source_code"],stage,folder)
                need(ident[0]==stage and result["dxbc_sha256"]==ident[1] and all(result[k] is True for k in
                    ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"original_program_translation")
                dirs[ident]=role;verified_programs.add(ident)
            stage_parameter_records([pair],[],passes,tables[0],p,dirs)
            rr=json.loads((p/"original-private-parameter-records.json").read_text())["stage_records"]
            abi.combined_candidate(p,rr,pair,dirs)
            wrapper=(p/"combined-explicit-wrapper.txt").read_text()
            bodies[mask]=body_only(wrapper)
            raw,_=draw.source_shader(parsed,passes,wrapper)
            raw=forward.rename_and_normalize(raw,parsed["m_Name"],"Hidden/GTEngineOracle"+str(mask),tag)
            blob="oracle-"+str(mask)+".shader.bytes";put(a.draw_private/blob,raw)
            oracles.append(dict(mask=mask,blob=blob,sha=draw.sha(raw)))
    raw,_=draw.source_shader(parsed,passes,routed(names,bodies))
    raw=forward.rename_and_normalize(raw,parsed["m_Name"],"Hidden/GTEngineRouted",tag)
    put(a.draw_private/"engine.shader.bytes",raw)
    m=marker.marker(names).encode()
    put(a.draw_private/"marker.shader.bytes",m)
    rc=dict(run_id=a.run_id,names=names,paired=expected,orphan=orph,oracles=oracles,
            routed_sha=draw.sha(raw),marker_sha=draw.sha(m),unique_source_programs=len(verified_programs))
    put(a.draw_private/"engine-route-config.json",json.dumps(rc,sort_keys=True).encode())
    # Keep original import, descriptor, GUID/fileID and typed-property checks.
    # Replace only the draw invocation in the staged disposable project.
    path=a.unity_project/"Assets/Editor/SelectedOriginalDraw.cs"
    cs=path.read_text()
    old="     ImportTap(cfg,r,root,priv);"
    need(cs.count(old)==1,"tap_call_anchor")
    cs=cs.replace(old,"     // No historical tap replay in this isolated route experiment.")
    old='r.phase="render";DrawViews(cfg,r,mesh,mats,priv);'
    need(cs.count(old)==1,"draw_call_anchor")
    cs=cs.replace(old,'r.phase="render";CaptureEngineRoutes(cfg,r,mesh,mats[1],priv);')
    path.write_text(cs)
    put(a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs",
        (Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="complete",paired_routes=8,original_stage_entries=16,
               unique_source_programs=len(verified_programs),original_game_scene=False,
               original_shader_installation=False,white_mesh_repair_verified=False)

def delta(a,b):
    return int(np.count_nonzero(np.max(np.abs(a-b),axis=-1)>1/255))

def read_marker(pixels,clear,paired):
    need(pixels.shape==clear.shape and np.isfinite(pixels).all(),"marker_readback")
    hit=(np.abs(pixels[...,3]-1)<1e-4)&(np.max(np.abs(pixels-clear),axis=-1)>1e-4)
    need(int(hit.sum())>=16,"marker_invisible")
    values=pixels[hit][:,:3]
    iv=np.rint(values)
    need(np.max(np.abs(values-iv))<1e-3 and np.all(iv==iv[0]),"marker_nonuniform")
    v,f,c=map(int,iv[0]);need(v==f and v in paired and 0<=c<8,"marker_unpaired_or_stage_disagreement")
    return v,c,int(hit.sum())

def compare_context(captures,paired):
    """Exactly one matching original-derived oracle across all views.
    No acceptance on clear, sentinel, or indistinguishable alternatives."""
    need(set(captures)==set(SCENARIOS),"scenario_population")
    summary=[];selected={}
    for scenario in SCENARIOS:
        rows=captures[scenario];need(len(rows)==VIEWS,"view_population")
        masks=[];controls=[];differences={p:0 for p in paired};visible=0;repeat=0
        for row in rows:
            mask,ctrl,hits=read_marker(row["marker"],row["clear"],paired)
            masks.append(mask);controls.append(ctrl)
            actual=row["routed"];need(np.isfinite(actual).all(),"routed_nonfinite")
            need(np.isfinite(row["repeat"]).all(),"repeat_nonfinite")
            sentinel=np.array([-101,-102,-103,1],dtype=np.float32)
            need(not np.any(np.max(np.abs(actual-sentinel),axis=-1)<1e-3),"unmapped_route_sentinel")
            visible+=int(delta(actual,row["clear"])>0)
            repeat+=int(np.array_equal(actual,row["repeat"]))
            need(set(row["oracles"])==set(paired),"oracle_population")
            for p,oracle in row["oracles"].items():
                need(np.isfinite(oracle).all(),"oracle_nonfinite")
                differences[p]+=delta(actual,oracle)
        need(len(set(masks))==len(set(controls))==1,"camera_context_inconsistent")
        mask=masks[0];ctrl=controls[0];selected[scenario]=(mask,ctrl)
        matches=[p for p,d in differences.items() if d==0]
        summary.append(dict(scenario=scenario,marker_paired=True,marker_vertex_fragment_agree=True,
            lightmap_macro=bool(ctrl&1),visible_views=visible,exact_repeat_views=repeat,
            selected_oracle_within_1_div_255=differences[mask]==0,matching_oracle_count=len(matches),
            distinguished_other_oracles=sum(p!=mask and d>0 for p,d in differences.items()),
            selected_oracle_unique=matches==[mask]))
    base,light,rest=[selected[s] for s in SCENARIOS]
    restored=base==rest;changed=base[0]!=light[0]
    light_control=not(base[1]&1) and bool(light[1]&1)
    ok=restored and changed and light_control and all(
        r["visible_views"]==VIEWS and r["exact_repeat_views"]==VIEWS and r["selected_oracle_unique"] for r in summary)
    return dict(status=STATUS if ok else "INCONCLUSIVE_ORIGINAL_DERIVED_ENGINE_ROUTE_DRAW",
                scenarios=summary,baseline_context_restored=restored,source_route_changed=changed,
                lightmap_control_changed=bool(light_control),source_original_program_selection_isolated_verified=ok,
                original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,XAPK=False,android_device=False)

def verify(a,out):
    cfg=json.loads((a.draw_private/"expected.json").read_text())
    rc=json.loads((a.draw_private/"engine-route-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==rc["run_id"]==a.run_id,"run_identity")
    need((a.draw_private/"editor-output-private").read_text().strip()==a.run_id and (a.draw_private/"editor.log").is_file(),"guard")
    r=json.loads((a.draw_private/"draw-receipt.json").read_text())
    out["editor_phase"]=r.get("phase")
    need(a.exit_code==0 and r["status"]=="OBSERVED" and r["run_id"]==a.run_id and
         r["private_log_guard"] and r["unity_version"]=="2021.3.45f2" and r["backend"]=="Vulkan" and r["color_space"]=="Linear","editor")
    flags=("shader_identity","shader_supported","mesh_identity","mesh_vertex_bytes_match","mesh_index_bytes_match",
           "mesh_descriptor_match","array_identity","array_raw_bytes_match","array_sampler_match","material_shader_identity",
           "reference_controls_expected","all_four_nonnull_type2","all_six_serialized_UV_type2","all_material_YAML_unchanged")
    out["same_export_import_flags"]={k:r.get(k) is True for k in flags}
    need(all(out["same_export_import_flags"].values()) and r["shader_errors"]==0 and
         r["source_asset_identities"]==r["source_asset_bytes_unchanged"]==r["source_asset_meta_bytes_unchanged"]==5,"actual_import")
    need(r["saved_float_runtime_matches"]==r["saved_float_runtime_declared"] and
         r["saved_color_runtime_matches"]==r["saved_color_runtime_declared"],"material_values")
    er=json.loads((a.draw_private/"engine-route-editor.json").read_text())
    out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["shader_errors"]==0 and er["typed_clones"]==9 and
         er["source_keyword_projection_empty"] is True and er["unchanged_material_keywords"] is True and er["captures"]==108,"editor_route_controls")
    need(len(rc["paired"])==len(set(rc["paired"]))==8 and len(rc["orphan"])==8 and not set(rc["paired"])&set(rc["orphan"]),"route_table")
    for item in rc["oracles"]:
        need(draw.sha((a.draw_private/item["blob"]).read_bytes())==item["sha"],"oracle_hash")
    need(draw.sha((a.draw_private/"engine.shader.bytes").read_bytes())==rc["routed_sha"] and
         draw.sha((a.draw_private/"marker.shader.bytes").read_bytes())==rc["marker_sha"],"candidate_hash")
    captures={}
    for scenario in SCENARIOS:
        captures[scenario]=[]
        for view in range(VIEWS):
            prefix=scenario+"-"+str(view)+"-"
            def read(name):return draw.read_pixels(a.draw_private/(prefix+name+".f32"),SIZE)
            row={k:read(k) for k in ("clear","marker","routed","repeat")}
            row["oracles"]={p:read("oracle-"+str(p)) for p in rc["paired"]}
            captures[scenario].append(row)
    out.update(compare_context(captures,rc["paired"]))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("stage","verify"))
    for name in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+name,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="authenticate",original_game_runtime_verified=False,
             white_mesh_repair_verified=False,android_device=False,production=False,XAPK=False)
    try:
        if a.mode=="stage":prepare(a,out)
        else:verify(a,out)
    except Exception as exc:
        out["failure_type"]=type(exc).__name__
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_ROUTE_DRAW "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2

if __name__=="__main__":raise SystemExit(main())
