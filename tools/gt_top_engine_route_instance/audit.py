"""Compare actual source-derived stage masks with the SAME marker material
instancing setting, and with a marker embedded in the exact source pass
envelope. Vary only enableInstancing and restore it after each view.
Do not infer game runtime selection from a deliberately mismatched control.
"""
import argparse
from collections import Counter
import json
import re
from pathlib import Path
from tools.gt_top_engine_route_selfmask import audit as selfmask
from tools.gt_top_engine_route_witness import audit as witness
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_engine_macro_origin import audit as macro
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_resource_closure import selected_original_draw as draw

STATUS="OBSERVED_ISOLATED_SOURCE_INSTANCING_CONTEXT"
SCENARIOS=prior.SCENARIOS
VIEWS=prior.VIEWS

def need(ok,reason):
    if not ok:raise ValueError(reason)

def envelope_shader(p,rc):
    original=(p/"engine.shader.bytes").read_bytes()
    marker=(p/"marker.shader.bytes").read_bytes()
    need(draw.sha(original)==rc["routed_sha"] and draw.sha(marker)==rc["marker_sha"],"source_envelope_hash")
    raw=original.decode()
    bodies=re.findall(r"(?ms)^CGPROGRAM\n(.*?)^ENDCG$",marker.decode())
    need(len(bodies)==1,"marker_body_anchor")
    program="HLSLPROGRAM\n"+witness.once(bodies[0],"#pragma target 4.5\n","#pragma target 5.0\n")+"ENDHLSL"
    s=witness.once(raw,'Shader "Hidden/GTEngineRouted"','Shader "Hidden/GTEngineEnvelope"')
    s=witness.once(s,witness.shader_body(raw),program)
    need(witness.once(witness.once(s,program,witness.shader_body(raw)),
         'Shader "Hidden/GTEngineEnvelope"','Shader "Hidden/GTEngineRouted"')==raw,"source_envelope_inverse")
    return s

def patch(cs):
    cs=witness.once(cs," [Serializable] public class EngineRouteReceipt {",''' [Serializable] public class InstanceConfig {public string run_id,sha;}
 [Serializable] public class InstanceReceipt {
   public string run_id;public bool source_instancing,clones_initial_match,settings_restored;
   public int captures,source_keyword_changes;
 }
 [Serializable] public class EngineRouteReceipt {''')
    cs=witness.once(cs,'   string root=Directory.GetParent(Application.dataPath).FullName;', '''   var ic=JsonUtility.FromJson<InstanceConfig>(File.ReadAllText(Path.Combine(priv,"engine-instance-config.json")));
   Need(ic.run_id==x.run_id);
   string root=Directory.GetParent(Application.dataPath).FullName;''')
    cs=witness.once(cs,"Material routed=null,marker=null,routedWitness=null,meter=null;",
                "Material routed=null,marker=null,routedWitness=null,meter=null,envelope=null;")
    cs=witness.once(cs,"     var all=mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness,meter}).ToArray();",'''     var es=ImportContextShader(root,priv,"engine-envelope.shader.bytes",ic.sha,"Assets/GTDraw/Engine/Envelope.shader");
     envelope=TypedTapClone(source,es,tex,cfg.selected_property,cfg.tap_expected_properties,out count,false);
     Need(count==cfg.tap_expected_properties);er.typed_clones++;
     var ir=new InstanceReceipt{run_id=cfg.run_id,source_instancing=source.enableInstancing,
        clones_initial_match=routed.enableInstancing==source.enableInstancing&&meter.enableInstancing==source.enableInstancing&&envelope.enableInstancing==source.enableInstancing&&!marker.enableInstancing,
        settings_restored=true};
     Need(ir.clones_initial_match);
     var all=mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness,meter,envelope}).ToArray();''')
    anchor='         TapMode(meter,2);Capture(cam,rend,meter,rt,prefix+"meter-mask.f32");er.captures+=3;'
    extra='''         // Same renderer, camera, imported mesh, exact typed material values.
         // Explicitly switch only the public instancing setting, never keywords.
         foreach(bool enabled in new[]{false,true}){
           string name=enabled?"on":"off";
           marker.enableInstancing=enabled;envelope.enableInstancing=enabled;meter.enableInstancing=enabled;
           Need(marker.enableInstancing==enabled&&envelope.enableInstancing==enabled&&meter.enableInstancing==enabled);
           Capture(cam,rend,marker,rt,prefix+"instance-marker-"+name+".f32");
           Capture(cam,rend,envelope,rt,prefix+"instance-envelope-"+name+".f32");
           TapMode(meter,1);Capture(cam,rend,meter,rt,prefix+"instance-tag-"+name+".f32");
           TapMode(meter,2);Capture(cam,rend,meter,rt,prefix+"instance-mask-"+name+".f32");
           TapMode(meter,0);Capture(cam,rend,meter,rt,prefix+"instance-normal-"+name+".f32");
           er.captures+=5;ir.captures+=5;
           ir.source_keyword_changes+=new[]{marker,envelope,meter}.Count(m=>KeywordSnapshot(m)!=snapshots[m]);
         }
         marker.enableInstancing=false;envelope.enableInstancing=ir.source_instancing;meter.enableInstancing=ir.source_instancing;
         TapMode(meter,2);Capture(cam,rend,meter,rt,prefix+"instance-restored.f32");er.captures++;ir.captures++;
         ir.settings_restored &= !marker.enableInstancing&&envelope.enableInstancing==ir.source_instancing&&meter.enableInstancing==ir.source_instancing&&source.enableInstancing==ir.source_instancing;'''
    cs=witness.once(cs,anchor,anchor+"\n"+extra)
    cs=witness.once(cs,'     File.WriteAllText(Path.Combine(priv,"engine-route-editor.json"),JsonUtility.ToJson(er));',
        '''     Need(ir.captures==99&&ir.settings_restored&&ir.source_keyword_changes==0);
     File.WriteAllText(Path.Combine(priv,"engine-instance-editor.json"),JsonUtility.ToJson(ir));
     File.WriteAllText(Path.Combine(priv,"engine-route-editor.json"),JsonUtility.ToJson(er));''')
    cs=witness.once(cs,"     foreach(var m in mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness,meter}))",
        "     foreach(var m in mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness,meter,envelope}))")
    return cs

def stage(a,out):
    selfmask.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="instance_stage")
    p=a.draw_private;rc=json.loads((p/"engine-route-config.json").read_text())
    raw=envelope_shader(p,rc).encode();prior.put(p/"engine-envelope.shader.bytes",raw)
    prior.put(p/"engine-instance-config.json",json.dumps(dict(run_id=a.run_id,sha=draw.sha(raw)),sort_keys=True).encode())
    harness=a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs"
    harness.write_text(patch(harness.read_text()))
    out.update(status="PREPARED_ONLY",phase="instance_complete",source_envelope_exact=True,
               extra_instancing_captures=99,planned_captures=243,planned_typed_clones=20)

def marker_mask(a,clear):
    state,hit=selfmask.pixels(a,clear)
    if state!="observed":return state,None
    v=a[hit];import numpy as np
    iv=np.rint(v)
    if not np.all(np.abs(v-iv)<1e-3) or not np.all(iv==iv[0]) or iv[0,3]!=1:return "invalid_marker",None
    vs,fs,ctrl=map(int,iv[0,:3])
    if not (0<=vs==fs<32 and 0<=ctrl<8):return "stage_or_control_invalid",None
    return "observed",vs

def read_case(row,ids):
    clear=row["clear"]
    m,marker=marker_mask(row["marker"],clear);e,envelope=marker_mask(row["envelope"],clear)
    status,vs,fs,b=selfmask.decode_mask(row["mask"],clear,ids)
    t,tag,_=selfmask.decode_tag(row["tag"],clear,row["normal"],ids)
    paired=status=="known_branch" and vs==fs==b and tag==b and t=="known_pair"
    return dict(marker_status=m,marker=marker,envelope_status=e,envelope=envelope,
                derived_status=status,derived=vs if vs==fs else None,branch=b,tag_status=t,tag=tag,
                paired_identity=paired,normal_visible=transport.color_result(row["normal"],clear)=="color_drift")

def summarize(captures,rc,wc,ir):
    names=rc["names"];ids={i["mask"]:(i["vertex"],i["fragment"],i["mask"]) for i in wc["items"]}
    need(len(names)==len(set(names))==5 and len(ids)==8 and sorted(ids)==rc["paired"],"source_route_table")
    need(type(ir["source_instancing"]) is bool and ir["clones_initial_match"] is True and ir["settings_restored"] is True and
         ir["source_keyword_changes"]==0 and ir["captures"]==99,"instance_receipt")
    source="on" if ir["source_instancing"] else "off"
    results=[];old_diffs=Counter();new_diffs=Counter();known=0;restored=0;normal=0
    source_pairs={};reference_pairs={};causal_matches=0;envelope_matches=0;instancing_changes=0
    for s in SCENARIOS:
        rows=captures[s];need(len(rows)==VIEWS,"view_population")
        chosen=[]
        for row in rows:
            off=read_case(row["off"],ids);on=read_case(row["on"],ids);cases=dict(off=off,on=on);actual=cases[source]
            # Confirm the old same-view mismatch and the original unmodified
            # source context independently, not by moving the expected mask.
            ref_status,ref=marker_mask(row["prior_marker"],row["off"]["clear"])
            old_status,ovs,ofs,ob=selfmask.decode_mask(row["prior_mask"],row["off"]["clear"],ids)
            old_t,ot,_=selfmask.decode_tag(row["prior_tag"],row["off"]["clear"],row["prior_normal"],ids)
            old_valid=ref_status=="observed" and old_status=="known_branch" and ovs==ofs==ob==ot and old_t=="known_pair"
            need(ref is None or 0<=ref<32,"reference_range")
            old_diff=macro.deltas(ref,ovs,names) if old_valid else None
            if old_diff:
                old_diffs.update(old_diff["public_builtin_keywords"]);old_diffs["other_source_bit_count"]+=old_diff["other_source_bit_count"]
            current_valid=actual["paired_identity"] and actual["normal_visible"]
            known+=int(current_valid)
            restored_ok=transport.color_result(row["restored"],row["prior_mask"])=="exact"
            restored+=int(restored_ok)
            normal_ok=transport.color_result(row["source_normal"],row["prior_normal"])=="exact"
            normal+=int(normal_ok)
            actual_same=old_valid and current_valid and ovs==actual["derived"] and ref==off["marker"]
            current_diff=macro.deltas(actual["marker"],actual["derived"],names) if actual["marker"] is not None and actual["derived"] is not None else None
            if current_diff:
                new_diffs.update(current_diff["public_builtin_keywords"]);new_diffs["other_source_bit_count"]+=current_diff["other_source_bit_count"]
            eq=lambda a,b:a is not None and a==b
            controls_match=all(eq(v["marker"],v["derived"]) and v["paired_identity"] for v in cases.values())
            instancing_changed=all(off[k] is not None and on[k] is not None and off[k]!=on[k] for k in ("marker","derived"))
            instancing_changes+=int(instancing_changed)
            causal=bool(ir["source_instancing"] and actual_same and old_diff and old_diff["different_bits"]==1 and
                        controls_match and instancing_changed and restored_ok and normal_ok)
            causal_matches+=int(causal)
            envelope_match=actual_same and eq(actual["envelope"],actual["derived"])
            envelope_matches+=int(envelope_match)
            chosen.append(actual["derived"]);reference_pairs.setdefault(s,[]).append(ref)
            # Export only relations and public built-in names, not source masks.
            results.append(dict(scenario=s,source_case_identity_valid=current_valid,old_one_bit_difference=bool(old_diff and old_diff["different_bits"]==1),
                old_delta=old_diff,matched_instancing_delta=current_diff,source_derived_matches_old=actual_same,
                marker_matches_derived_both_instancing_states=controls_match,
                source_envelope_matches_actual=bool(envelope_match),instancing_changes_marker_and_derived=instancing_changed,
                off_marker_to_derived=macro.deltas(off["marker"],off["derived"],names) if off["marker"] is not None and off["derived"] is not None else None,
                on_marker_to_derived=macro.deltas(on["marker"],on["derived"],names) if on["marker"] is not None and on["derived"] is not None else None,
                envelope_vs_marker_off=macro.deltas(off["marker"],off["envelope"],names) if off["marker"] is not None and off["envelope"] is not None else None,
                envelope_vs_marker_on=macro.deltas(on["marker"],on["envelope"],names) if on["marker"] is not None and on["envelope"] is not None else None,
                off_derived_status=off["derived_status"],on_derived_status=on["derived_status"],
                off_tag_status=off["tag_status"],on_tag_status=on["tag_status"],
                restored_mask_exact=restored_ok,source_normal_exact=normal_ok))
        source_pairs[s]=chosen
    contexts_consistent=all(len(set(v))==1 and v[0] is not None for v in source_pairs.values())
    reversible=contexts_consistent and source_pairs["baseline"]==source_pairs["restored"] and source_pairs["baseline"]!=source_pairs["lightmap"]
    ok=known==9 and restored==9 and normal==9 and reversible
    # A valid observed matrix is not equivalent to a solved discrepancy.
    return dict(status=STATUS if ok else "INCONCLUSIVE_SOURCE_INSTANCING_CONTEXT",
                source_instancing=ir["source_instancing"],source_identity_views=known,restored_mask_exact_views=restored,
                source_normal_exact_views=normal,source_context_reversible=bool(reversible),
                prior_mismatch_public_keyword_counts=dict(old_diffs),matched_instancing_public_keyword_counts=dict(new_diffs),
                matched_instancing_explains_views=causal_matches,instancing_changes_both_shader_views=instancing_changes,
                exact_envelope_matches_source_views=envelope_matches,instancing_cause_verified=causal_matches==9,
                source_envelope_context_equivalence_verified=envelope_matches==9,
                observations=results,original_game_runtime_verified=False,white_mesh_repair_verified=False,
                previous_color_uniqueness_verified=False,production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());rc=json.loads((p/"engine-route-config.json").read_text())
    wc=json.loads((p/"engine-witness-config.json").read_text());mc=json.loads((p/"engine-selfmask-config.json").read_text())
    ic=json.loads((p/"engine-instance-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and
         cfg["run_id"]==rc["run_id"]==wc["run_id"]==mc["run_id"]==ic["run_id"]==a.run_id,"run_identity")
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
    er=json.loads((p/"engine-route-editor.json").read_text());ir=json.loads((p/"engine-instance-editor.json").read_text())
    out["editor_controls"]=er;out["instancing_controls"]=ir
    need(er["run_id"]==ir["run_id"]==a.run_id and er["shader_errors"]==0 and er["typed_clones"]==20 and er["captures"]==243 and
         er["source_keyword_projection_empty"] is True and er["unchanged_material_keywords"] is True,"editor_controls")
    for role in ("vs","fs"):
        field="source_"+role+"_sha";ids=sorted({i[field] for i in wc["items"]})
        need(len(ids)==8 and all(re.fullmatch(r"[0-9a-f]{64}",x) for x in ids),"source_stage_hashes")
        key="vertex" if role=="vs" else "fragment"
        need(all(i[key]==ids.index(i[field])+1 for i in wc["items"]),"source_stage_id_binding")
    for i in wc["items"]+rc["oracles"]:need(draw.sha((p/i["blob"]).read_bytes())==i["sha"],"oracle_hash")
    for file,sha in (("engine.shader.bytes",rc["routed_sha"]),("marker.shader.bytes",rc["marker_sha"]),
                     ("engine-witness.shader.bytes",wc["routed_sha"]),("engine-selfmask.shader.bytes",mc["sha"]),
                     ("engine-envelope.shader.bytes",ic["sha"])):
        need(draw.sha((p/file).read_bytes())==sha,"shader_hash")
    need((p/"engine-selfmask.shader.bytes").read_bytes()==selfmask.meter_shader(p,rc,wc).encode() and
         (p/"engine-envelope.shader.bytes").read_bytes()==envelope_shader(p,rc).encode(),"shader_reconstruction")
    out["phase"]="readback";captures={};invalid=Counter()
    for s in SCENARIOS:
        rows=[]
        for v in range(VIEWS):
            prefix=s+"-"+str(v)+"-"
            def read(n):
                try:return draw.read_provider_pixels(p/(prefix+n+".f32"),prior.SIZE)
                except (ValueError,OSError):invalid[n.split("-")[0]]+=1;return None
            clear=read("clear")
            row=dict(prior_marker=read("marker"),prior_mask=read("meter-mask"),prior_tag=read("meter-tag"),
                     prior_normal=read("meter-normal"),restored=read("instance-restored"))
            for k in ("off","on"):
                row[k]=dict(clear=clear,**{f:read("instance-"+f+"-"+k) for f in ("marker","envelope","tag","mask","normal")})
            row["source_normal"]=row["on" if ir["source_instancing"] else "off"]["normal"];rows.append(row)
        captures[s]=rows
    out["invalid_capture_extents"]=dict(invalid)
    out.update(summarize(captures,rc,wc,ir));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",instancing_cause_verified=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for name in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+name,type=Path,required=name in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",original_game_runtime_verified=False,
                              white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("source_envelope_hash","marker_body_anchor","source_envelope_inverse","source_route_table",
                      "instance_receipt","view_population","reference_range","run_identity","private_guard","editor",
                      "actual_import","editor_controls","source_stage_hashes","source_stage_id_binding","oracle_hash",
                      "shader_hash","shader_reconstruction","exact_edit_anchor"):out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_ROUTE_INSTANCE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
