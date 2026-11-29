"""Decode all original-derived route identities and observe preprocessor masks
inside the routed HLSL itself. Separate marker, wrong branch, missing mode,
mixed stages, unmatched fallback, and readback failures. Diagnostic only.
"""
import argparse
from collections import Counter
import json
import re
from pathlib import Path
import numpy as np
from tools.gt_top_engine_route_witness import audit as old
from tools.gt_top_engine_route_transport import audit as transport
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_resource_closure import selected_original_draw as draw

STATUS="OBSERVED_ISOLATED_SOURCE_ROUTE_SELFMASK"
SCENARIOS=old.SCENARIOS
VIEWS=old.VIEWS
MACRO="gt_route_selfmask"
FALLBACK=(-101.,-102.,-103.,1.)
MODE=old.MODE
FIELD=old.FIELD
def need(ok,reason):
    if not ok:raise ValueError(reason)

def macro_function(names):
    need(len(names)==len(set(names))==5 and all(re.fullmatch(r"[A-Za-z_]\w*",n) for n in names),"source_macro_names")
    lines=["float "+MACRO+"() { float m=0.0;"]
    for i,n in enumerate(names):
        lines.extend(["#if defined("+n+")","m += "+str(1<<i)+".0;","#endif"])
    return "\n".join(lines+["return m; }"])+"\n"

def extend(body,row):
    marked=old.instrument(body,row["vertex"],row["fragment"],row["mask"])
    need(MACRO not in marked,"selfmask_collision")
    key="nointerpolation float "+FIELD+" :"
    need(marked.count(key)==2,"selfmask_varying")
    marked=marked.replace(key,"nointerpolation float2 "+FIELD+" :")
    marked=old.once(marked,FIELD+"="+str(row["vertex"])+".0;",
                    FIELD+"=float2("+str(row["vertex"])+".0,"+MACRO+"());")
    pat=r"(?m)^if \("+re.escape(MODE)+r"==1\.0\) ([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)?)=float4\(([A-Za-z_]\w*)\."+FIELD+r",(\d+)\.0,(\d+)\.0,1\.0\);$"
    hits=list(re.finditer(pat,marked))
    need(len(hits)==1,"selfmask_fragment_anchor")
    m=hits[0];lhs,arg,fs,mask=m.groups()
    need(int(fs)==row["fragment"] and int(mask)==row["mask"],"selfmask_source_id")
    changed=(f"if ({MODE}==1.0) {lhs}=float4({arg}.{FIELD}.x,{fs}.0,{mask}.0,1.0);\n"
             f"if ({MODE}==2.0) {lhs}=float4({arg}.{FIELD}.y,{MACRO}(),{mask}.0,1.0);")
    return marked[:m.start()]+changed+marked[m.end():]

def meter_shader(p,rc,wc):
    bodies={}
    for row,oracle in zip(wc["items"],rc["oracles"],strict=True):
        need(row["mask"]==oracle["mask"],"selfmask_oracle_order")
        raw=(p/oracle["blob"]).read_bytes()
        need(draw.sha(raw)==oracle["sha"],"original_oracle_hash")
        body=prior.body_only(old.shader_body(raw.decode()))
        bodies[row["mask"]]=extend(body,row)
    wrapper=prior.routed(rc["names"],bodies)
    wrapper=old.once(wrapper,prior.PRAGMAS,prior.PRAGMAS+macro_function(rc["names"]))
    # The unmatched branch remains a diagnostic sentinel in normal and tag
    # modes. Only mode2 reports the actual preprocessor mask and -1 branch.
    original=("float4 gt_vs_main(float4 p:POSITION):SV_POSITION {return UnityObjectToClipPos(p);}\n"
              "float4 gt_fs_main():SV_Target {return float4(-101,-102,-103,1);}")
    fallback=("float "+MODE+";\nstruct GTSelfFallback {float4 pos:SV_POSITION; nointerpolation float mask:TEXCOORD0;};\n"
              "GTSelfFallback gt_vs_main(float4 p:POSITION) {GTSelfFallback o; o.pos=UnityObjectToClipPos(p); "
              "o.mask="+MACRO+"(); return o;}\nfloat4 gt_fs_main(GTSelfFallback i):SV_Target {"
              "if ("+MODE+"==2.0) return float4(i.mask,"+MACRO+"(),-1.0,1.0); "
              "return float4(-101,-102,-103,1);}")
    wrapper=old.once(wrapper,original,fallback)
    raw=(p/"engine.shader.bytes").read_bytes()
    need(draw.sha(raw)==rc["routed_sha"],"original_routed_hash")
    return old.shader_clone(raw.decode(),"Hidden/GTEngineRouted","Hidden/GTEngineSelfMask",wrapper)

def patch(cs):
    cs=old.once(cs," [Serializable] public class EngineRouteReceipt {",''' [Serializable] public class SelfMaskConfig {public string run_id,sha;}
 [Serializable] public class EngineRouteReceipt {''')
    cs=old.once(cs,'   string root=Directory.GetParent(Application.dataPath).FullName;', '''   var mc=JsonUtility.FromJson<SelfMaskConfig>(File.ReadAllText(Path.Combine(priv,"engine-selfmask-config.json")));
   Need(mc.run_id==x.run_id);
   string root=Directory.GetParent(Application.dataPath).FullName;''')
    cs=old.once(cs,"Material routed=null,marker=null,routedWitness=null;",
                "Material routed=null,marker=null,routedWitness=null,meter=null;")
    cs=old.once(cs,"     var all=mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness}).ToArray();",'''     var ms=ImportContextShader(root,priv,"engine-selfmask.shader.bytes",mc.sha,"Assets/GTDraw/Engine/SelfMask.shader");
     meter=TypedTapClone(source,ms,tex,cfg.selected_property,cfg.tap_expected_properties,out count,true);
     Need(count==cfg.tap_expected_properties);er.typed_clones++;
     var all=mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness,meter}).ToArray();''')
    cs=old.once(cs,'         TapMode(routedWitness,1);Capture(cam,rend,routedWitness,rt,prefix+"witness-tag.f32");er.captures+=5;',
        '''         TapMode(routedWitness,1);Capture(cam,rend,routedWitness,rt,prefix+"witness-tag.f32");er.captures+=5;
         TapMode(meter,0);Capture(cam,rend,meter,rt,prefix+"meter-normal.f32");
         TapMode(meter,1);Capture(cam,rend,meter,rt,prefix+"meter-tag.f32");
         TapMode(meter,2);Capture(cam,rend,meter,rt,prefix+"meter-mask.f32");er.captures+=3;''')
    cs=old.once(cs,"     foreach(var m in mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness}))",
        "     foreach(var m in mats.Values.Concat(witnesses.Values).Concat(new[]{routed,marker,routedWitness,meter}))")
    return cs

def stage(a,out):
    from scripts.gt_original_921_shaderlab import verify_entrypoints
    old.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="selfmask_stage")
    p=a.draw_private
    rc=json.loads((p/"engine-route-config.json").read_text())
    wc=json.loads((p/"engine-witness-config.json").read_text())
    raw=meter_shader(p,rc,wc)
    verify_entrypoints(raw,p,routes=[[[n for i,n in enumerate(rc["names"]) if m&(1<<i)] for m in rc["paired"]]])
    prior.put(p/"engine-selfmask.shader.bytes",raw.encode())
    prior.put(p/"engine-selfmask-config.json",json.dumps(dict(run_id=a.run_id,sha=draw.sha(raw.encode())),sort_keys=True).encode())
    harness=a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs"
    harness.write_text(patch(harness.read_text()))
    out.update(status="PREPARED_ONLY",phase="selfmask_complete",selfmask_entries_compiled=16,
               diagnostic_mode2_source_mask=True,old_witness_unchanged=True,planned_captures=144)

def pixels(a,b):
    if a is None or b is None or a.shape!=b.shape or a.ndim!=3 or a.shape[-1]!=4:return "invalid_extent",None
    if not np.isfinite(a).all() or not np.isfinite(b).all():return "nonfinite",None
    hit=np.max(np.abs(a-b),axis=-1)>1e-4
    if not hit.any():return "invisible",None
    if int(hit.sum())<16:return "too_few_pixels",None
    return "observed",hit

def decode_tag(a,clear,normal,ids,expected=None):
    status,hit=pixels(a,clear)
    if status!="observed":return status,None,0
    values=a[hit];n=len(values)
    # Decode against all source pairs, not just the expected marker.
    matches=[m for m,v in ids.items() if np.all(np.abs(values-np.asarray([*v,1],dtype=np.float32))<1e-3)]
    if len(matches)==1:return ("expected_pair" if matches[0]==expected else "other_pair" if expected is not None else "known_pair"),matches[0],n
    if np.all(np.abs(values-np.asarray(FALLBACK,dtype=np.float32))<1e-3):return "unmapped_sentinel",None,n
    if transport.color_result(a,normal)=="exact":return "unchanged_normal_pixels",None,n
    iv=np.rint(values)
    if np.all(np.abs(values-iv)<1e-3) and np.all(iv==iv[0]) and iv[0,3]==1:
        v,f,m=map(int,iv[0,:3])
        if v in {x[0] for x in ids.values()} and f in {x[1] for x in ids.values()} and m in ids:
            return "mixed_stage_or_route",None,n
        return "other_uniform_integer",None,n
    return "other_or_nonuniform",None,n

def decode_mask(a,clear,ids,expected=None):
    status,hit=pixels(a,clear)
    if status!="observed":return status,None,None,None
    values=a[hit];iv=np.rint(values)
    if not np.all(np.abs(values-iv)<1e-3) or not np.all(iv==iv[0]) or iv[0,3]!=1:
        return "nonuniform_or_noninteger",None,None,None
    v,f,b=map(int,iv[0,:3])
    if not (0<=v<32 and 0<=f<32 and (b==-1 or b in ids)):
        return "invalid_mask_or_branch",None,None,None
    if v!=f:return "stage_macro_disagreement",v,f,b
    if b==-1:return ("unmapped_branch" if v not in ids else "paired_mask_fell_through"),v,f,b
    if b!=v:return "branch_macro_disagreement",v,f,b
    return ("expected_branch" if b==expected else "other_branch" if expected is not None else "known_branch"),v,f,b

def summarize(captures,table):
    ids={r["mask"]:(r["vertex"],r["fragment"],r["mask"]) for r in table}
    need(len(ids)==8 and len({v[0] for v in ids.values()})==len({v[1] for v in ids.values()})==8,"source_identity_table")
    need(set(captures)==set(SCENARIOS),"scenario_population")
    tag_old=Counter();tag_meter=Counter();mask_counts=Counter();normal=Counter();markers=Counter()
    calibrated=Counter();oracle_status=Counter();rows_out=[];expected_contexts={};actual_contexts={}
    for s in SCENARIOS:
        rows=captures[s];need(len(rows)==VIEWS,"view_population")
        expected=[];actual=[];controls=[];views=[]
        for row in rows:
            clear=row["clear"];mask=None
            try:
                mask,ctrl,_=prior.read_marker(row["marker"],clear,ids)
                expected.append(mask);controls.append(ctrl);markers["match"]+=1
            except (ValueError,AttributeError,TypeError):markers["invalid"]+=1
            a,am,_=decode_tag(row["tag"],clear,row["routed"],ids,mask)
            b,bm,_=decode_tag(row["meter_tag"],clear,row["meter_normal"],ids,mask)
            c,vs,fs,branch=decode_mask(row["meter_mask"],clear,ids,mask)
            tag_old[a]+=1;tag_meter[b]+=1;mask_counts[c]+=1
            if c in ("expected_branch","other_branch") and branch is not None:actual.append(branch)
            for k,n in (("witness",row["normal"]),("meter",row["meter_normal"])):
                normal[k+"_"+transport.color_result(n,row["routed"])]+=1
            # Cross-source comparisons are reported only as relations/counts.
            # No original keyword names, masks, source bytes or raw pixels.
            views.append(dict(old_tag=a,meter_tag=b,selfmask=c,
                original_and_meter_tag_same_pair=am is not None and am==bm,
                tag_agrees_with_internal_branch=bm is not None and bm==branch and vs==fs==branch,
                marker_expected_pair=mask is not None and bm==mask,
                old_and_meter_tag_exact=transport.color_result(row["tag"],row["meter_tag"])=="exact",
                selfmask_source_bit_difference_count=(mask^vs).bit_count() if mask is not None and vs is not None else None,
                visible_normal=transport.color_result(row["routed"],clear)=="color_drift"))
            if s=="baseline":
                need(set(row["oracles"])==set(ids),"oracle_population")
                for m,(base,witness,tag) in row["oracles"].items():
                    v,decoded,_=decode_tag(tag,clear,base,ids,m)
                    oracle_status[v]+=1
                    calibrated[m]+=int(v=="expected_pair" and decoded==m)
                    normal["oracle_"+transport.color_result(witness,base)]+=1
        if len(expected)==VIEWS and len(set(expected))==len(set(controls))==1:expected_contexts[s]=(expected[0],controls[0])
        if len(actual)==VIEWS and len(set(actual))==1:actual_contexts[s]=actual[0]
        rows_out.append(dict(scenario=s,views=views,independent_marker_consistent=s in expected_contexts,
                             selfmask_branch_consistent=s in actual_contexts))
    restored=changed=lightmap=actual_restored=actual_changed=False
    if len(expected_contexts)==3:
        base,lm,rest=[expected_contexts[s] for s in SCENARIOS]
        restored=base==rest;changed=base[0]!=lm[0];lightmap=not(base[1]&1) and bool(lm[1]&1)
    if len(actual_contexts)==3:
        base,lm,rest=[actual_contexts[s] for s in SCENARIOS]
        actual_restored=base==rest;actual_changed=base!=lm
    calibration=sum(n>0 for n in calibrated.values())
    views=[v for s in rows_out for v in s["views"]]
    colors_ok=(normal["witness_exact"]+normal["witness_within_tolerance"]==9 and
               normal["meter_exact"]+normal["meter_within_tolerance"]==9 and
               normal["oracle_exact"]+normal["oracle_within_tolerance"]==24)
    all_agree=all(v["original_and_meter_tag_same_pair"] and v["tag_agrees_with_internal_branch"] and v["visible_normal"] for v in views)
    strict=restored and changed and lightmap and actual_restored and actual_changed and colors_ok and all_agree and calibration==8 and all(v["marker_expected_pair"] for v in views) and oracle_status["expected_pair"]+oracle_status["invisible"]==24
    return dict(status=STATUS if strict else "INCONCLUSIVE_SOURCE_ROUTE_SELFMASK",
                old_tag_outcomes=dict(tag_old),meter_tag_outcomes=dict(tag_meter),selfmask_outcomes=dict(mask_counts),
                explicit_oracle_outcomes=dict(oracle_status),explicit_calibrated_pairs=calibration,normal_color_outcomes=dict(normal),
                independent_marker_outcomes=dict(markers),scenarios=rows_out,marker_context_restored=restored,
                marker_route_changed=changed,lightmap_control_changed=bool(lightmap),selfmask_context_restored=actual_restored,
                selfmask_route_changed=actual_changed,tag_and_internal_branch_agree_all_views=all_agree,
                isolated_source_route_selection_verified=strict,previous_color_uniqueness_verified=False,
                original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False)

def verify(a,out):
    p=a.draw_private
    cfg=json.loads((p/"expected.json").read_text());rc=json.loads((p/"engine-route-config.json").read_text())
    wc=json.loads((p/"engine-witness-config.json").read_text());mc=json.loads((p/"engine-selfmask-config.json").read_text())
    need(cfg==json.loads((a.unity_project/"GTInput.json").read_text()) and cfg["run_id"]==rc["run_id"]==wc["run_id"]==mc["run_id"]==a.run_id,"run_identity")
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
    er=json.loads((p/"engine-route-editor.json").read_text());out["editor_controls"]=er
    need(er["run_id"]==a.run_id and er["shader_errors"]==0 and er["typed_clones"]==19 and er["captures"]==144 and
         er["source_keyword_projection_empty"] is True and er["unchanged_material_keywords"] is True,"editor_controls")
    out["phase"]="source_identity"
    need([v["mask"] for v in wc["items"]]==rc["paired"],"witness_route_table")
    for role in ("vs","fs"):
        field="source_"+role+"_sha";ids=sorted({i[field] for i in wc["items"]})
        need(len(ids)==8 and all(re.fullmatch(r"[0-9a-f]{64}",x) for x in ids),"source_stage_hashes")
        key="vertex" if role=="vs" else "fragment"
        need(all(i[key]==ids.index(i[field])+1 for i in wc["items"]),"source_stage_id_binding")
    for i in wc["items"]+rc["oracles"]:need(draw.sha((p/i["blob"]).read_bytes())==i["sha"],"oracle_hash")
    for file,sha in (("engine.shader.bytes",rc["routed_sha"]),("marker.shader.bytes",rc["marker_sha"]),
                     ("engine-witness.shader.bytes",wc["routed_sha"]),("engine-selfmask.shader.bytes",mc["sha"])):
        need(draw.sha((p/file).read_bytes())==sha,"routed_hash")
    need((p/"engine-selfmask.shader.bytes").read_bytes()==meter_shader(p,rc,wc).encode(),"selfmask_exact_reconstruction")
    out["phase"]="readback";captures={};invalid=Counter()
    for s in SCENARIOS:
        rows=[]
        for v in range(VIEWS):
            prefix=s+"-"+str(v)+"-"
            def read(n,cat):
                try:return draw.read_provider_pixels(p/(prefix+n+".f32"),prior.SIZE)
                except (ValueError,OSError):invalid[cat]+=1;return None
            row={k:read(k,k) for k in ("clear","marker","routed")}
            for k,n in (("normal","witness-normal"),("tag","witness-tag"),("meter_normal","meter-normal"),
                        ("meter_tag","meter-tag"),("meter_mask","meter-mask")):row[k]=read(n,k)
            if s=="baseline":row["oracles"]={m:tuple(read(n+str(m),cat) for n,cat in
                (("oracle-","oracle"),("oracle-normal-","oracle_normal"),("oracle-tag-","oracle_tag"))) for m in rc["paired"]}
            rows.append(row)
        captures[s]=rows
    out["invalid_capture_extents"]=dict(invalid)
    out.update(summarize(captures,wc["items"]));out["phase"]="complete"
    if invalid:out.update(status="INCONCLUSIVE_CAPTURE_EXTENT",isolated_source_route_selection_verified=False)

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
        if str(e) in ("source_macro_names","selfmask_collision","selfmask_varying","selfmask_fragment_anchor",
                      "selfmask_source_id","selfmask_oracle_order","original_oracle_hash","original_routed_hash",
                      "exact_edit_anchor","editor_controls","actual_import","selfmask_exact_reconstruction",
                      "source_identity_table","scenario_population","view_population","oracle_population","source_stage_id_binding",
                      "witness_route_table","run_identity","private_guard","editor","routed_hash"):out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_ROUTE_SELFMASK "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
