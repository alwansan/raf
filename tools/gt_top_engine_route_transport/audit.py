"""Isolate route witness color transport without modifying the normal pass.
Retain original-state tags as observations, add separately calibrated
blend/write-mask/alpha-to-coverage neutral tags, and classify every readback.
A transport witness is not the uninstrumented game shader or device proof.
"""
import argparse
from collections import Counter
import json
import re
from pathlib import Path
import numpy as np
from tools.gt_top_engine_route_witness import audit as old
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_resource_closure import selected_original_draw as draw

STATUS="OBSERVED_ISOLATED_SOURCE_ROUTE_TRANSPORT_WITNESS"
SCENARIOS=old.SCENARIOS
VIEWS=old.VIEWS
def need(ok,reason):
    if not ok:raise ValueError(reason)

# Only the color transport state changes. All other pass directives,
# properties, keyword pragmas, original-derived bodies and stage IDs persist.
STATE={"Blend":"Blend Off","BlendOp":"BlendOp Add, Add",
       "ColorMask":"ColorMask RGBA","AlphaToMask":"AlphaToMask Off"}
def transport_shader(text,source_name,target_name):
    body=old.shader_body(text)
    start=text.index(body)
    prefix=text[:start];suffix=text[start:]
    prefix=old.once(prefix,'Shader "'+source_name+'"','Shader "'+target_name+'"')
    need(prefix.count("\nPass {\n")==1,"single_pass_state")
    lead,pass_state=prefix.split("\nPass {\n",1)
    changes={}
    for key,value in STATE.items():
        pattern=r"(?m)^"+key+r" [^\n]+$"
        matches=list(re.finditer(pattern,pass_state))
        need(len(matches)==1,"single_target_transport_state")
        m=matches[0];changes[key]=m[0]!=value
        pass_state=pass_state[:m.start()]+value+pass_state[m.end():]
    result=lead+"\nPass {\n"+pass_state+suffix
    need(old.shader_body(result)==body,"transport_body_drift")
    return result,changes

def patch(cs):
    cs=old.once(cs," [Serializable] public class EngineRouteReceipt {",''' [Serializable] public class RouteTransportItem {public int mask;public string blob,sha;}
 [Serializable] public class RouteTransportConfig {public string run_id,routed_sha;public RouteTransportItem[] items;}
 [Serializable] public class EngineRouteReceipt {''')
    cs=old.once(cs,'   string root=Directory.GetParent(Application.dataPath).FullName;', '''   var tc=JsonUtility.FromJson<RouteTransportConfig>(File.ReadAllText(Path.Combine(priv,"engine-transport-config.json")));
   Need(tc.run_id==x.run_id&&tc.items.Length==8&&tc.items.Select(i=>i.mask).SequenceEqual(x.paired));
   string root=Directory.GetParent(Application.dataPath).FullName;''')
    cs=old.once(cs,"var witnesses=new Dictionary<int,Material>();Material routed=null,marker=null,routedWitness=null;",
        "var witnesses=new Dictionary<int,Material>();var transports=new Dictionary<int,Material>();Material routed=null,marker=null,routedWitness=null,routedTransport=null;")
    cs=old.once(cs,"     var all=mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness}).ToArray();",'''     var ts=ImportContextShader(root,priv,"engine-transport.shader.bytes",tc.routed_sha,"Assets/GTDraw/Engine/RoutedTransport.shader");
     routedTransport=TypedTapClone(source,ts,tex,cfg.selected_property,cfg.tap_expected_properties,out count,true);
     Need(count==cfg.tap_expected_properties);er.typed_clones++;
     foreach(var item in tc.items){
       var s=ImportContextShader(root,priv,item.blob,item.sha,"Assets/GTDraw/Engine/Transport"+item.mask+".shader");
       var m=TypedTapClone(source,s,tex,cfg.selected_property,cfg.tap_expected_properties,out count,true);
       Need(count==cfg.tap_expected_properties);transports.Add(item.mask,m);er.typed_clones++;
     }
     var all=mats.Values.Concat(witnesses.Values).Concat(transports.Values).Concat(new[]{routed,marker,routedWitness,routedTransport}).ToArray();''')
    cs=old.once(cs,'         TapMode(routedWitness,1);Capture(cam,rend,routedWitness,rt,prefix+"witness-tag.f32");er.captures+=5;',
        '''         TapMode(routedWitness,1);Capture(cam,rend,routedWitness,rt,prefix+"witness-tag.f32");er.captures+=5;
         TapMode(routedTransport,1);Capture(cam,rend,routedTransport,rt,prefix+"transport-tag.f32");er.captures++;''')
    cs=old.once(cs,'           TapMode(w,1);Capture(cam,rend,w,rt,prefix+"oracle-tag-"+item.mask+".f32");\n           er.captures+=3;',
        '''           TapMode(w,1);Capture(cam,rend,w,rt,prefix+"oracle-tag-"+item.mask+".f32");
           var t=transports[item.mask];TapMode(t,1);Capture(cam,rend,t,rt,prefix+"oracle-transport-"+item.mask+".f32");
           er.captures+=4;''')
    cs=old.once(cs,"     foreach(var m in mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness}))",
        "     foreach(var m in mats.Values.Concat(witnesses.Values).Concat(transports.Values).Concat(new[]{routed,marker,routedWitness,routedTransport}))")
    return cs

def stage(a,out):
    old.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="transport_stage")
    p=a.draw_private;wc=json.loads((p/"engine-witness-config.json").read_text())
    items=[];state=None
    for i in wc["items"]:
        raw=(p/i["blob"]).read_bytes();need(draw.sha(raw)==i["sha"],"witness_hash")
        text,changes=transport_shader(raw.decode(),"Hidden/GTEngineWitness"+str(i["mask"]),"Hidden/GTEngineTransport"+str(i["mask"]))
        need(state is None or state==changes,"source_pass_state_drift")
        state=changes;blob="transport-"+str(i["mask"])+".shader.bytes"
        prior.put(p/blob,text.encode());items.append(dict(mask=i["mask"],blob=blob,sha=draw.sha(text.encode())))
    raw=(p/"engine-witness.shader.bytes").read_bytes();need(draw.sha(raw)==wc["routed_sha"],"routed_witness_hash")
    text,changes=transport_shader(raw.decode(),"Hidden/GTEngineRoutedWitness","Hidden/GTEngineRoutedTransport")
    need(changes==state,"routed_pass_state_drift")
    prior.put(p/"engine-transport.shader.bytes",text.encode())
    tc=dict(run_id=a.run_id,items=items,routed_sha=draw.sha(text.encode()),source_color_state_changes=state)
    prior.put(p/"engine-transport-config.json",json.dumps(tc,sort_keys=True).encode())
    harness=a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs"
    harness.write_text(patch(harness.read_text()))
    out.update(status="PREPARED_ONLY",phase="transport_complete",source_color_state_changes=state,
               identical_witness_HLSL_bodies=9,normal_state_unchanged=True,planned_captures=150)

def tag_result(pixels,clear,expected):
    """All changed pixels must be finite and carry exact IDs. No rounding
    acceptance, no selecting only a few matching foreground pixels."""
    out=dict(status="invalid_extent",changed_pixels=0,matched_pixels=0,nonfinite_lanes=0,
             vertex_mismatch_pixels=0,fragment_mismatch_pixels=0,route_mismatch_pixels=0,alpha_mismatch_pixels=0)
    if pixels is None or clear is None or pixels.shape!=clear.shape or pixels.ndim!=3 or pixels.shape[-1]!=4:return out
    out["nonfinite_lanes"]=int((~np.isfinite(pixels)).sum()+(~np.isfinite(clear)).sum())
    if out["nonfinite_lanes"]:out["status"]="nonfinite";return out
    changed=np.max(np.abs(pixels-clear),axis=-1)>1e-4
    out["changed_pixels"]=n=int(changed.sum())
    if not n:out["status"]="invisible";return out
    values=pixels[changed]
    goal=np.asarray([*expected,1],dtype=np.float32)
    bad=np.abs(values-goal)>=1e-3
    out["matched_pixels"]=int((~bad.any(axis=1)).sum())
    for j,k in enumerate(("vertex","fragment","route","alpha")):out[k+"_mismatch_pixels"]=int(bad[:,j].sum())
    out["status"]="match" if n>=16 and out["matched_pixels"]==n else "too_few_pixels" if n<16 else "identity_mismatch"
    return out

def color_result(a,b):
    if a is None or b is None or a.shape!=b.shape:return "invalid_extent"
    if not np.isfinite(a).all() or not np.isfinite(b).all():return "nonfinite"
    return "exact" if np.array_equal(a,b) else "within_tolerance" if prior.delta(a,b)==0 else "color_drift"

def summarize(captures,table):
    ids={r["mask"]:(r["vertex"],r["fragment"],r["mask"]) for r in table}
    need(len(ids)==8 and len({v[0] for v in ids.values()})==len({v[1] for v in ids.values()})==8,"source_identity_table")
    need(set(captures)==set(SCENARIOS),"scenario_population")
    calibration={m:0 for m in ids};normal=Counter();orig_tags=Counter();neutral_tags=Counter()
    transport_stats=Counter();original_stats=Counter();marker_stats=Counter();contexts={};results=[]
    def observe(counter,totals,pixels,clear,expected):
        x=tag_result(pixels,clear,expected);counter[x["status"]]+=1
        totals.update({k:v for k,v in x.items() if k!="status"})
        return x["status"]=="match"
    for s in SCENARIOS:
        rows=captures[s];need(len(rows)==VIEWS,"view_population")
        keys=[];controls=[];fixed=0;orig=0;preserved=0;visible=0
        for row in rows:
            clear=row["clear"]
            mask=None
            try:
                mask,ctrl,_=prior.read_marker(row["marker"],clear,ids)
                keys.append(mask);controls.append(ctrl);marker_stats["match"]+=1
            except (ValueError,AttributeError,TypeError):
                marker_stats["invalid"]+=1
            if mask is not None:
                orig+=int(observe(orig_tags,original_stats,row["tag"],clear,ids[mask]))
                fixed+=int(observe(neutral_tags,transport_stats,row["transport"],clear,ids[mask]))
            # A missing marker does not prevent counting the independent oracle controls.
            v=color_result(row["routed"],clear)
            visible+=int(v=="color_drift")
            n=color_result(row["normal"],row["routed"])
            normal["routed_"+n]+=1;preserved+=int(n in ("exact","within_tolerance"))
            if s=="baseline":
                need(set(row["oracles"])==set(ids),"explicit_oracle_population")
                for m,(base,witness,orig_tag,fixed_tag) in row["oracles"].items():
                    observe(orig_tags,original_stats,orig_tag,clear,ids[m])
                    calibration[m]+=int(observe(neutral_tags,transport_stats,fixed_tag,clear,ids[m]))
                    normal["oracle_"+color_result(witness,base)]+=1
        consistent=len(keys)==VIEWS and len(set(keys))==len(set(controls))==1
        if consistent:contexts[s]=(keys[0],controls[0])
        results.append(dict(scenario=s,marker_context_consistent=consistent,original_state_tag_matches=orig,
                            neutral_transport_tag_matches=fixed,normal_color_preserved_views=preserved,visible_normal_views=visible))
    restored=changed=lightmap=False
    if len(contexts)==3:
        b,l,r=[contexts[s] for s in SCENARIOS]
        restored=b==r;changed=b[0]!=l[0];lightmap=not(b[1]&1) and bool(l[1]&1)
    calibrated=sum(n>0 for n in calibration.values())
    # Explicit calibration cannot silently ignore wrong identities, partial
    # matches or nonfinite values even if another view is successful.
    neutral_invalid=sum(v for k,v in neutral_tags.items() if k not in ("match","invisible"))
    oracle_normal=normal["oracle_exact"]+normal["oracle_within_tolerance"]
    ok=(restored and changed and lightmap and calibrated==8 and neutral_invalid==0 and oracle_normal==24 and
        all(r["neutral_transport_tag_matches"]==VIEWS and r["normal_color_preserved_views"]==VIEWS and
            r["visible_normal_views"]==VIEWS for r in results))
    return dict(status=STATUS if ok else "INCONCLUSIVE_SOURCE_ROUTE_TRANSPORT",
                scenarios=results,explicit_calibrated_pairs=calibrated,marker_outcomes=dict(marker_stats),
                original_state_tag_outcomes=dict(orig_tags),neutral_transport_tag_outcomes=dict(neutral_tags),
                original_state_pixel_counts=dict(original_stats),neutral_transport_pixel_counts=dict(transport_stats),
                normal_color_outcomes=dict(normal),baseline_restored=restored,route_changed=changed,
                lightmap_control_changed=bool(lightmap),isolated_neutral_transport_witness_verified=ok,
                original_state_witness_all_views_verified=orig_tags["match"]==33,
                previous_color_uniqueness_verified=False,normal_pass_state_unchanged=True,
                original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());rc=json.loads((p/"engine-route-config.json").read_text())
    wc=json.loads((p/"engine-witness-config.json").read_text());tc=json.loads((p/"engine-transport-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==rc["run_id"]==wc["run_id"]==tc["run_id"]==a.run_id,"run_identity")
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
    need(er["run_id"]==a.run_id and er["shader_errors"]==0 and er["typed_clones"]==27 and er["captures"]==150 and
         er["source_keyword_projection_empty"] is True and er["unchanged_material_keywords"] is True,"editor_controls")
    out["phase"]="verify_transport_identity"
    need([v["mask"] for v in wc["items"]]==[v["mask"] for v in tc["items"]]==rc["paired"],"witness_route_table")
    for role in ("vs","fs"):
        field="source_"+role+"_sha";ids=sorted({i[field] for i in wc["items"]})
        need(len(ids)==8 and all(re.fullmatch(r"[0-9a-f]{64}",x) for x in ids),"source_stage_hashes")
        key="vertex" if role=="vs" else "fragment"
        need(all(i[key]==ids.index(i[field])+1 for i in wc["items"]),"source_stage_id_binding")
    state=tc["source_color_state_changes"];need(set(state)==set(STATE) and all(type(x) is bool for x in state.values()),"transport_state_receipt")
    for i,j in zip(wc["items"],tc["items"],strict=True):
        raw=(p/i["blob"]).read_bytes();new=(p/j["blob"]).read_bytes()
        need(draw.sha(raw)==i["sha"] and draw.sha(new)==j["sha"],"witness_hash")
        text,changes=transport_shader(raw.decode(),"Hidden/GTEngineWitness"+str(i["mask"]),"Hidden/GTEngineTransport"+str(i["mask"]))
        need(new==text.encode() and changes==state,"explicit_transport_exact_edit")
    raw=(p/"engine-witness.shader.bytes").read_bytes();new=(p/"engine-transport.shader.bytes").read_bytes()
    text,changes=transport_shader(raw.decode(),"Hidden/GTEngineRoutedWitness","Hidden/GTEngineRoutedTransport")
    need(draw.sha(raw)==wc["routed_sha"] and draw.sha(new)==tc["routed_sha"] and new==text.encode() and changes==state,"routed_transport_exact_edit")
    for i in rc["oracles"]:need(draw.sha((p/i["blob"]).read_bytes())==i["sha"],"oracle_hash")
    for file,sha in (("engine.shader.bytes",rc["routed_sha"]),("marker.shader.bytes",rc["marker_sha"])):
        need(draw.sha((p/file).read_bytes())==sha,"original_hash")
    out["source_color_state_changes"]=state
    out["phase"]="readback";captures={};invalid=Counter()
    for s in SCENARIOS:
        rows=[]
        for v in range(VIEWS):
            prefix=s+"-"+str(v)+"-"
            def read(n,category):
                try:return draw.read_provider_pixels(p/(prefix+n+".f32"),prior.SIZE)
                except (ValueError,OSError):
                    invalid[category]+=1;return None
            row={k:read(k,k) for k in ("clear","marker","routed")}
            row.update(normal=read("witness-normal","normal"),tag=read("witness-tag","original_state_tag"),
                       transport=read("transport-tag","neutral_transport_tag"))
            if s=="baseline":row["oracles"]={m:tuple(read(n+str(m),cat) for n,cat in
                (("oracle-","oracle"),("oracle-normal-","oracle_normal"),("oracle-tag-","oracle_original_tag"),
                 ("oracle-transport-","oracle_neutral_tag"))) for m in rc["paired"]}
            rows.append(row)
        captures[s]=rows
    out["invalid_capture_extents"]=dict(invalid)
    out.update(summarize(captures,wc["items"]));out["phase"]="complete"
    if invalid:
        out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",isolated_neutral_transport_witness_verified=False)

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
        # Only fixed, authored codes; never emit arbitrary original data.
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("single_pass_state","single_target_transport_state","transport_body_drift",
                      "source_pass_state_drift","routed_pass_state_drift","editor_controls","actual_import",
                      "explicit_transport_exact_edit","routed_transport_exact_edit","source_identity_table",
                      "scenario_population","view_population","explicit_oracle_population","source_stage_id_binding",
                      "witness_route_table","run_identity","private_guard","editor","exact_edit_anchor"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_ROUTE_TRANSPORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
