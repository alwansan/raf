"""Instrument the selected original-derived branch, not the engine keyword marker.
Distinct source VS/FS fingerprints are transported through the actual rasterized
branch. Normal color mode must retain the prior uninstrumented draw. This does
not retroactively satisfy the previous color-only uniqueness gate.
"""
import argparse
import json
import re
from pathlib import Path
import numpy as np
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_resource_closure import selected_original_draw as draw
from tools.gt_top_resource_closure import selected_stage_provider as provider
from tools.gt_top_resource_closure import selected_array_causal as causal
from scripts.gt_resource_register_contract import mask_noncode

STATUS="OBSERVED_ISOLATED_SOURCE_ROUTE_STAGE_WITNESS"
MODE=causal.MODE
FIELD="gt_route_witness_vertex"
SCENARIOS=prior.SCENARIOS
VIEWS=prior.VIEWS

def need(ok,reason):
    if not ok:raise ValueError(reason)

def once(s,old,new):
    need(s.count(old)==1,"exact_edit_anchor")
    return s.replace(old,new,1)

def instrument(body,vertex_id,fragment_id,mask):
    need(all(type(i) is int for i in (vertex_id,fragment_id,mask)) and
         1<=vertex_id<=8 and 1<=fragment_id<=8 and 0<=mask<32,"witness_id")
    need(MODE not in body and FIELD not in body,"witness_name_collision")
    vtype,_,vret,vpos=provider.entry(body,"vs")
    ftype,fargs,fret,fpos=provider.entry(body,"fs")
    fm=re.fullmatch(r"([A-Za-z_]\w*)\s+([A-Za-z_]\w*)",fargs)
    need(fm is not None and vtype!=fm[1],"witness_input_shape")
    vi=provider.struct_anchor(body,vtype);fi=provider.struct_anchor(body,fm[1])
    used={int(x) for x in re.findall(r"(?i)\bTEXCOORD(\d+)\b",vi[2]+fi[2])}
    free=next((i for i in range(15,-1,-1) if i not in used),None)
    need(free is not None,"witness_varying_slot")
    lhs=fret
    if ftype!="float4":
        fo=provider.struct_anchor(body,ftype)
        fields=re.findall(r"\bfloat4\s+([A-Za-z_]\w*)\s*:\s*SV_Target0?\s*;",fo[2],re.I)
        need(len(fields)==1 and len(re.findall(r":\s*SV_Target\d*",fo[2],re.I))==1,"witness_single_target")
        lhs+="."+fields[0]
    decl=f"\nnointerpolation float {FIELD} : TEXCOORD{free};\n"
    edits=[(0,"float "+MODE+";\n"),(vi[1],decl),(fi[1],decl),
           (vpos,f"\n{vret}.{FIELD}={vertex_id}.0;\n"),
           (fpos,f"\nif ({MODE}==1.0) {lhs}=float4({fm[2]}.{FIELD},{fragment_id}.0,{mask}.0,1.0);\n")]
    need(len({pos for pos,_ in edits})==len(edits),"witness_edit_overlap")
    result=body
    for pos,addition in sorted(edits,reverse=True):result=result[:pos]+addition+result[pos:]
    restored=result
    for pos,addition in sorted(edits):
        need(restored[pos:pos+len(addition)]==addition,"witness_inverse_anchor")
        restored=restored[:pos]+restored[pos+len(addition):]
    need(restored==body,"witness_body_not_reversible")
    return result

def shader_body(raw):
    blocks=re.findall(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",raw)
    need(len(blocks)==1,"single_HLSL_block")
    return blocks[0]

def shader_clone(original,old_name,new_name,wrapper):
    need(MODE not in original and old_name!=new_name,"witness_shader_anchor")
    raw=once(original,'Shader "'+old_name+'"','Shader "'+new_name+'"')
    raw=once(raw,"Properties {","Properties {\n"+MODE+' ("GT route witness mode", Float) = 0')
    raw=once(raw,shader_body(original),wrapper)
    return raw

def source_id_table(a,rc):
    from scripts.gt_original_921_all_variants import authenticated_shader_reader,enumerate_all
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
    plan=json.loads(a.plan.read_text())
    tree=authenticated_shader_reader(a.original)(tuple(plan["shader"]))
    table=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(table)==1,"source_platform")
    pairs,_,_,_=enumerate_all(tree["m_ParsedForm"],table[0],variants=stage_variants,
                             permutation=variant_key,linker=linked_program)
    names=tree["m_ParsedForm"]["m_KeywordNames"]
    mapped={}
    for pair in pairs:
        if pair["subshader"]!=0 or pair["pass"]!=0:continue
        active={names[i] for i in pair["vs"]["original_variant_metadata"]["m_KeywordIndices"]}
        need(active=={names[i] for i in pair["fs"]["original_variant_metadata"]["m_KeywordIndices"]} and
             active<=set(rc["names"]),"source_stage_pair")
        mask=sum(1<<i for i,n in enumerate(rc["names"]) if n in active)
        need(mask not in mapped,"source_route_collision")
        mapped[mask]=[pair[role]["program_ref"] for role in ("vs","fs")]
    need(sorted(mapped)==rc["paired"] and rc["unique_source_programs"]==16,"source_route_population")
    vs=sorted({x[0][1] for x in mapped.values()});fs=sorted({x[1][1] for x in mapped.values()})
    need(len(vs)==len(fs)==8 and all(x[0][0]==1 and x[1][0]==0 for x in mapped.values()),"distinct_source_stages")
    return [dict(mask=m,vertex=vs.index(v[0][1])+1,fragment=fs.index(v[1][1])+1,
                 source_vs_sha=v[0][1],source_fs_sha=v[1][1]) for m,v in sorted(mapped.items())]

def stage(a,out):
    from scripts.gt_original_921_shaderlab import verify_entrypoints
    prior.prepare(a,out)
    out.update(status="INCONCLUSIVE",phase="witness_stage")
    private=a.draw_private
    rc=json.loads((private/"engine-route-config.json").read_text())
    table=source_id_table(a,rc);bodies={}
    for row,oracle in zip(table,rc["oracles"],strict=True):
        m=row["mask"]
        need(m==oracle["mask"],"witness_oracle_order")
        original=(private/oracle["blob"]).read_bytes()
        need(draw.sha(original)==oracle["sha"],"original_oracle_hash")
        s=original.decode();body=prior.body_only(shader_body(s))
        marked=instrument(body,row["vertex"],row["fragment"],m)
        bodies[m]=marked
        wrapper="HLSLPROGRAM\n#pragma target 5.0\n#pragma vertex gt_vs_main\n#pragma fragment gt_fs_main\n"+marked+"\nENDHLSL"
        raw=shader_clone(s,"Hidden/GTEngineOracle"+str(m),"Hidden/GTEngineWitness"+str(m),wrapper)
        verify_entrypoints(raw,private,routes=[[[]]])
        row["blob"]="witness-"+str(m)+".shader.bytes";row["sha"]=draw.sha(raw.encode())
        prior.put(private/row["blob"],raw.encode())
    raw0=(private/"engine.shader.bytes").read_bytes()
    need(draw.sha(raw0)==rc["routed_sha"],"original_routed_hash")
    raw=shader_clone(raw0.decode(),"Hidden/GTEngineRouted","Hidden/GTEngineRoutedWitness",prior.routed(rc["names"],bodies))
    # Verify all eight exact macro sets through the same generated routed body.
    verify_entrypoints(raw,private,routes=[[[n for i,n in enumerate(rc["names"]) if m&(1<<i)] for m in rc["paired"]]])
    prior.put(private/"engine-witness.shader.bytes",raw.encode())
    wc=dict(run_id=a.run_id,routed_sha=draw.sha(raw.encode()),items=table)
    prior.put(private/"engine-witness-config.json",json.dumps(wc,sort_keys=True).encode())
    harness=a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs"
    harness.write_text(patch_harness(harness.read_text()))
    out.update(status="PREPARED_ONLY",phase="witness_complete",source_stage_hash_identities=16,
               explicit_witness_entries_compiled=16,routed_witness_entries_compiled=16,
               original_color_gate_unchanged=True,source_game_runtime_verified=False)

def patch_harness(cs):
    cs=once(cs," [Serializable] public class EngineRouteReceipt {",''' [Serializable] public class RouteWitnessItem {public int mask,vertex,fragment;public string blob,sha;}
 [Serializable] public class RouteWitnessConfig {public string run_id,routed_sha;public RouteWitnessItem[] items;}
 [Serializable] public class EngineRouteReceipt {''')
    cs=once(cs,'   string root=Directory.GetParent(Application.dataPath).FullName;', '''   var wc=JsonUtility.FromJson<RouteWitnessConfig>(File.ReadAllText(Path.Combine(priv,"engine-witness-config.json")));
   Need(wc.run_id==x.run_id&&wc.items.Length==8&&wc.items.Select(i=>i.mask).SequenceEqual(x.paired));
   string root=Directory.GetParent(Application.dataPath).FullName;''')
    cs=once(cs,"   var mats=new Dictionary<int,Material>();Material routed=null,marker=null;",
        "   var mats=new Dictionary<int,Material>();var witnesses=new Dictionary<int,Material>();Material routed=null,marker=null,routedWitness=null;")
    cs=once(cs,"     var all=mats.Values.Concat(new[]{routed,marker}).ToArray();",'''     var ws=ImportContextShader(root,priv,"engine-witness.shader.bytes",wc.routed_sha,"Assets/GTDraw/Engine/RoutedWitness.shader");
     routedWitness=TypedTapClone(source,ws,tex,cfg.selected_property,cfg.tap_expected_properties,out count,true);
     Need(count==cfg.tap_expected_properties);er.typed_clones++;
     foreach(var item in wc.items){
       var s=ImportContextShader(root,priv,item.blob,item.sha,"Assets/GTDraw/Engine/Witness"+item.mask+".shader");
       var m=TypedTapClone(source,s,tex,cfg.selected_property,cfg.tap_expected_properties,out count,true);
       Need(count==cfg.tap_expected_properties);witnesses.Add(item.mask,m);er.typed_clones++;
     }
     var all=mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness}).ToArray();''')
    cs=once(cs,'''         foreach(var item in x.oracles)Capture(cam,rend,mats[item.mask],rt,prefix+"oracle-"+item.mask+".f32");
         Capture(cam,rend,routed,rt,prefix+"repeat.f32");er.captures+=12;''','''         TapMode(routedWitness,0);Capture(cam,rend,routedWitness,rt,prefix+"witness-normal.f32");
         TapMode(routedWitness,1);Capture(cam,rend,routedWitness,rt,prefix+"witness-tag.f32");er.captures+=5;
         if(s==0)foreach(var item in wc.items){
           Capture(cam,rend,mats[item.mask],rt,prefix+"oracle-"+item.mask+".f32");
           var w=witnesses[item.mask];
           TapMode(w,0);Capture(cam,rend,w,rt,prefix+"oracle-normal-"+item.mask+".f32");
           TapMode(w,1);Capture(cam,rend,w,rt,prefix+"oracle-tag-"+item.mask+".f32");
           er.captures+=3;
         }''')
    cs=once(cs,"     foreach(var m in mats.Values.Concat(new[]{routed,marker}))",
        "     foreach(var m in mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness}))")
    return cs

def tag(pixels,clear,expected):
    need(pixels.shape==clear.shape and np.isfinite(pixels).all() and np.isfinite(clear).all(),"tag_pixels")
    hit=np.max(np.abs(pixels-clear),axis=-1)>1e-4
    count=int(hit.sum())
    if not count:return 0
    goal=np.asarray([*expected,1],dtype=np.float32)
    need(count>=16 and np.max(np.abs(pixels[hit]-goal))<1e-3,"wrong_stage_identity")
    return count

def same(a,b):
    need(a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all(),"normal_pixels")
    return prior.delta(a,b)==0

def summarize(captures,table):
    bymask={r["mask"]:(r["vertex"],r["fragment"],r["mask"]) for r in table}
    need(len(bymask)==8 and len({v[0] for v in bymask.values()})==len({v[1] for v in bymask.values()})==8,
         "source_stage_identity_table")
    need(set(captures)==set(SCENARIOS),"witness_scenarios")
    calibration={m:0 for m in bymask};normal_controls=0;results=[];context={}
    for scenario in SCENARIOS:
        rows=captures[scenario];need(len(rows)==VIEWS,"witness_views")
        keys=[];controls=[];witness_views=0;normal_views=0;exact_normal=0
        for row in rows:
            mask,ctrl,_=prior.read_marker(row["marker"],row["clear"],bymask)
            keys.append(mask);controls.append(ctrl)
            witness_views+=int(tag(row["tag"],row["clear"],bymask[mask])>0)
            need(prior.delta(row["routed"],row["clear"])>0,"normal_draw_invisible")
            normal_views+=int(same(row["normal"],row["routed"]))
            exact_normal+=int(np.array_equal(row["normal"],row["routed"]))
            if scenario=="baseline":
                need(set(row["oracles"])==set(bymask),"explicit_witness_population")
                for m,(original,normal,witness) in row["oracles"].items():
                    calibration[m]+=int(tag(witness,row["clear"],bymask[m])>0)
                    normal_controls+=int(same(normal,original))
        need(len(set(keys))==len(set(controls))==1,"witness_context_consistency")
        context[scenario]=(keys[0],controls[0])
        results.append(dict(scenario=scenario,stage_witness_matching_views=witness_views,
                            normal_color_preserved_views=normal_views,exact_normal_color_views=exact_normal))
    base,light,rest=[context[s] for s in SCENARIOS]
    restored=base==rest;changed=base[0]!=light[0];lightmap=not(base[1]&1) and bool(light[1]&1)
    calibrated=sum(n>0 for n in calibration.values())
    ok=restored and changed and lightmap and calibrated==8 and normal_controls==24 and all(
        r["stage_witness_matching_views"]==VIEWS and r["normal_color_preserved_views"]==VIEWS for r in results)
    return dict(status=STATUS if ok else "INCONCLUSIVE_SOURCE_ROUTE_STAGE_WITNESS",
                calibrated_distinct_explicit_pairs=calibrated,explicit_normal_color_controls=normal_controls,
                scenarios=results,baseline_restored=restored,route_changed=changed,lightmap_control_changed=bool(lightmap),
                stage_witness_isolated_verified=ok,prior_uninstrumented_color_uniqueness_verified=False,
                instrumented_diagnostic_only=True,original_game_runtime_verified=False,
                white_mesh_repair_verified=False,android_device=False,production=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());rc=json.loads((p/"engine-route-config.json").read_text())
    wc=json.loads((p/"engine-witness-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==rc["run_id"]==wc["run_id"]==a.run_id,"run_identity")
    need((p/"editor-output-private").read_text().strip()==a.run_id and (p/"editor.log").is_file(),"private_guard")
    r=json.loads((p/"draw-receipt.json").read_text());out["editor_phase"]=r.get("phase")
    need(a.exit_code==0 and r["status"]=="OBSERVED" and r["run_id"]==a.run_id and r["private_log_guard"] and
         r["unity_version"]=="2021.3.45f2" and r["backend"]=="Vulkan" and r["color_space"]=="Linear","editor")
    flags=("shader_identity","shader_supported","mesh_identity","mesh_vertex_bytes_match","mesh_index_bytes_match",
           "mesh_descriptor_match","array_identity","array_raw_bytes_match","array_sampler_match","material_shader_identity",
           "reference_controls_expected","all_four_nonnull_type2","all_six_serialized_UV_type2","all_material_YAML_unchanged")
    out["same_export_import_flags"]={k:r.get(k) is True for k in flags}
    need(all(out["same_export_import_flags"].values()) and r["shader_errors"]==0 and
         r["source_asset_identities"]==r["source_asset_bytes_unchanged"]==r["source_asset_meta_bytes_unchanged"]==5 and
         r["saved_float_runtime_matches"]==r["saved_float_runtime_declared"] and
         r["saved_color_runtime_matches"]==r["saved_color_runtime_declared"],"actual_import")
    er=json.loads((p/"engine-route-editor.json").read_text())
    out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["shader_errors"]==0 and er["typed_clones"]==18 and er["captures"]==117 and
         er["source_keyword_projection_empty"] is True and er["unchanged_material_keywords"] is True,"editor_controls")
    need([v["mask"] for v in wc["items"]]==rc["paired"],"witness_route_table")
    for role in ("vs","fs"):
        field="source_"+role+"_sha";ids=sorted({i[field] for i in wc["items"]})
        need(len(ids)==8 and all(re.fullmatch(r"[0-9a-f]{64}",x) for x in ids),"source_stage_hashes")
        key="vertex" if role=="vs" else "fragment"
        need(all(i[key]==ids.index(i[field])+1 for i in wc["items"]),"source_stage_id_binding")
    for i in wc["items"]:need(draw.sha((p/i["blob"]).read_bytes())==i["sha"],"witness_hash")
    for i in rc["oracles"]:need(draw.sha((p/i["blob"]).read_bytes())==i["sha"],"oracle_hash")
    for file,sha in (("engine.shader.bytes",rc["routed_sha"]),("marker.shader.bytes",rc["marker_sha"]),
                     ("engine-witness.shader.bytes",wc["routed_sha"])):
        need(draw.sha((p/file).read_bytes())==sha,"routed_hash")
    out["phase"]="readback"
    captures={}
    for s in SCENARIOS:
        rows=[]
        for v in range(VIEWS):
            prefix=s+"-"+str(v)+"-"
            def read(n):return draw.read_pixels(p/(prefix+n+".f32"),prior.SIZE)
            row={k:read(k) for k in ("clear","marker","routed")}
            row.update(normal=read("witness-normal"),tag=read("witness-tag"))
            if s=="baseline":row["oracles"]={m:tuple(read(n+str(m)) for n in
                ("oracle-","oracle-normal-","oracle-tag-")) for m in rc["paired"]}
            rows.append(row)
        captures[s]=rows
    out.update(summarize(captures,wc["items"]));out["phase"]="complete"

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for name in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+name,type=Path,required=name in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",original_game_runtime_verified=False,
                              white_mesh_repair_verified=False,production=False,XAPK=False,android_device=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_ROUTE_WITNESS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
