"""Observe engine-selected source routes on the actual isolated emitter renderer.
Compare a single pragma alternative; never infer gameplay or platform admission.
"""
import argparse
import json
import re
from pathlib import Path
import numpy as np
from scripts.gt_resource_register_contract import mask_noncode
from scripts.gt_original_921_shaderlab import verify_entrypoints
from tools.gt_top_resource_closure import selected_stage_provider as provider
from tools.gt_particle108_native_route.draw import read_pixels
from tools.gt_particle108_native_route import emitter_keyword_candidate as kc

STATUS="OBSERVED_ISOLATED_PARTICLE108_RENDERER_AUTO_ROUTE"
CONTEXTS=("q0d0","q0d1","q1d0","q1d1")
DISTANCES=("near","far")
DRAWS=("clear","witness","native","alternate","tag_native","tag_alternate","ref_off","ref_on")
class Reject(ValueError):pass
def need(ok,code):
    if not ok:raise Reject(code)
def once(s,a,b):
    need(s.count(a)==1,"auto_unique_anchor")
    return s.replace(a,b,1)
def rename(s,name):
    m=re.match(r'^Shader "[^"\n]+"',s);need(m is not None,"auto_shader_name")
    return once(s,m[0],'Shader "Hidden/GTParticleAuto'+name+'"')
def pragma_alternative(s):
    return once(s,"#pragma multi_compile __ SOFTPARTICLES_ON","#pragma multi_compile_particles")
def tag_source(source,index):
    prefix,body,suffix=kc.split(source)
    typ,_,ret,pos=provider.entry(body,"fs")
    lhs=ret
    if typ!="float4":
        block=provider.struct_anchor(body,typ)[2]
        fields=re.findall(r"\bfloat4\s+([A-Za-z_]\w*)\s*:\s*SV_Target0?\s*;",block,re.I)
        need(len(fields)==1 and len(re.findall(r":\s*SV_Target\d*",block,re.I))==1,"auto_tag_target")
        lhs+="."+fields[0]
    edit=f"\n{lhs}=float4({(index+1)/8:.3f},0.375,0.625,1.0);\n"
    changed=body[:pos]+edit+body[pos:]
    need(changed[:pos]+changed[pos+len(edit):]==body,"auto_tag_inverse")
    for pat,replacement in ((r"(?m)^Blend [^\n]+$","Blend Off"),(r"(?m)^BlendOp [^\n]+$","BlendOp Add"),(r"(?m)^ColorMask RGB$","ColorMask RGBA")):
        prefix,n=re.subn(pat,replacement,prefix);need(n==1,"auto_tag_state")
    return prefix+"HLSLPROGRAM\n"+"\n".join(kc.PRAGMAS)+"\n"+changed+"\nENDHLSL"+suffix
def stage(private,project,rows,switches,routes,sources,candidate):
    folder=project/"Assets/GTKeywordDiagnostic"
    alt=rename(pragma_alternative(candidate),"Pragma")
    tagged=[tag_source(s,x["index"]) for s,x in zip(sources,rows,strict=True)]
    tag,_=kc.compose(tagged,switches,routes)
    native=rename(tag,"TagNative");alternative=rename(pragma_alternative(tag),"TagPragma")
    # Both auto tag candidates preserve every original vertex body and pass
    # envelope except the explicitly reversible fragment-return observation.
    variants=[[x["enabled"] for x in rows]]
    for filename,s in (("auto-pragma",alt),("auto-tag-native",native),("auto-tag-pragma",alternative)):
        verify_entrypoints(s,private,routes=variants)
        (folder/(filename+".shader")).write_text(s)
    result=dict(original_routes=4,tagged_original_routes=4,compiled_entry_variants=24,
                alternate_pragma_only=True,tagged_fragment_return_only=True,
                tag_render_state_diagnostic_only=True)
    (project/"GTAutoRouteSource.json").write_text(json.dumps(result,sort_keys=True)+"\n")
    print("GT_PARTICLE108_AUTO_SOURCE "+json.dumps(result,sort_keys=True))

def diff(a,b,tol=1/255):return np.max(np.abs(a-b),axis=-1)>tol
def classify(p,off,on,expected_depth):
    need(set(p)==set(DRAWS) and all(v.shape==(64,64,4) and np.isfinite(v).all() for v in p.values()),"auto_pixel_population")
    def tag(key):
        v=p[key];masks=[np.max(np.abs(v-np.array([(i+1)/8,.375,.625,1])),axis=-1)<=1e-5 for i in range(4)]
        counts=[int(x.sum()) for x in masks]
        marked=np.logical_or.reduce(masks)
        clean=not diff(v[~marked],p["clear"][~marked]).any()
        hits=[i for i,n in enumerate(counts) if n>=4]
        return (hits[0] if len(hits)==1 and clean and sum(counts)>=4 else None),counts,clean
    wn=p["witness"]
    witness=(np.abs(wn[...,0]-expected_depth)<=.002)&(np.max(np.abs(wn[...,1:]-np.array([.375,.625,1])),axis=-1)<=1e-5)
    result=dict(witness_matching_pixels=int(witness.sum()),explicit_reference_difference_pixels=int(diff(p["ref_off"],p["ref_on"]).sum()))
    for cand,tagname in (("native","tag_native"),("alternate","tag_alternate")):
        route,counts,clean=tag(tagname)
        d0=int(diff(p[cand],p["ref_off"]).sum());d1=int(diff(p[cand],p["ref_on"]).sum())
        exact=(route==off and d0==0) or (route==on and d1==0)
        result[cand]=dict(tag_route=route,tag_counts=counts,tag_background_clean=bool(clean),off_delta_pixels=d0,on_delta_pixels=d1,
                          route_reference_parity=bool(exact),route_pixel_distinguished=bool(exact and d0!=d1),
                          visible_pixels=int(diff(p[cand][...,:3],p["clear"][...,:3]).sum()))
    return result

def summarize(rows,off,on):
    need(len(rows)==3 and [x["index"] for x in rows]==[0,1,2],"auto_fixture_population")
    results=[]
    for candidate in ("native","alternate"):
        counts={};parity=0;requested_parity=0;distinguished=0;depth_match=0
        for context in CONTEXTS:
            vals=[x["cases"][context+"_"+dist][candidate] for x in rows for dist in DISTANCES]
            routes=[v["tag_route"] for v in vals]
            counts[context]=dict(off=routes.count(off),soft=routes.count(on),other=sum(v not in (off,on,None) for v in routes),unknown=routes.count(None))
            parity+=sum(v["route_reference_parity"] for v in vals)
            distinguished+=sum(v["route_pixel_distinguished"] for v in vals)
            if context.endswith("d1"):
                requested_parity+=sum(v["route_reference_parity"] for v in vals)
                depth_match+=sum(x["cases"][context+"_"+dist]["witness_matching_pixels"]>=4000 for x in rows for dist in DISTANCES)
        off_counts=counts["q0d1"];on_counts=counts["q1d1"]
        # Tag + exact natural reference parity with distinguishable positive
        # controls in the depth-requested cases is required for inference.
        depth_positive=all(any(x["cases"][ctx+"_"+dist][candidate]["route_pixel_distinguished"] for dist in DISTANCES)
                           for x in rows for ctx in ("q0d1","q1d1"))
        positive=all(x["manual_tag_off"][candidate]==off and x["manual_tag_on"][candidate]==on for x in rows)
        automatic=bool(off_counts["off"]==6 and on_counts["soft"]==6 and requested_parity==12 and depth_match==12 and depth_positive and positive)
        results.append(dict(candidate=candidate,context_routes=counts,reference_parity_cases=parity,requested_depth_reference_parity_cases=requested_parity,distinguished_cases=distinguished,
                            requested_depth_witness_cases=depth_match,manual_positive_verified=positive,
                            depth_context_distinguished=depth_positive,automatic_quality_route_verified=automatic))
    return results

def marker_route(p,clear):
    need(p.shape==clear.shape==(64,64,4) and np.isfinite(p).all() and np.isfinite(clear).all(),"auto_manual_marker")
    masks=[np.max(np.abs(p-np.array([(i+1)/8,.375,.625,1])),axis=-1)<=1e-5 for i in range(4)]
    hits=[i for i,m in enumerate(masks) if int(m.sum())>=4]
    mask=np.logical_or.reduce(masks)
    return hits[0] if len(hits)==1 and not diff(p[~mask],clear[~mask]).any() else None

def verify(a):
    out=dict(status="INCONCLUSIVE",original_runtime_depth_bound=False,runtime_keyword_selection_verified=False,
             black_fire_restored=False,android_device=False,production=False,XAPK=False,private_payload_published=False)
    try:
        need((a.private/"editor-output-private").read_text().strip()==a.run_id and (a.private/"editor.log").is_file(),"private_log_guard")
        cfg=json.loads((a.private/"expected.json").read_text())
        need(cfg==json.loads((a.project/"GTInput.json").read_text()) and cfg["run_id"]==a.run_id,"input_identity")
        meta=json.loads((a.project/"GTAutoRouteSource.json").read_text());need(meta["original_routes"]==meta["tagged_original_routes"]==4 and meta["compiled_entry_variants"]==24 and meta["alternate_pragma_only"] is True,"source_route_meta")
        camera=json.loads((a.project/"GTDepthCamera.json").read_text())["source_camera"]
        need(camera["projection"]=="perspective" and camera["eligible_emitters"]==12 and camera["valid_saved_clip_planes"] and camera["valid_saved_fov"],"source_camera")
        out["source_camera_projection"]=camera;out["source_route_meta"]=meta
        e=json.loads((a.private/"geometry-receipt.json").read_text());out["editor_phase"]=e["phase"];out["editor_failure_category"]=e.get("failure_category","")
        receipt=a.private/"auto-depth-receipt.json"
        r=json.loads(receipt.read_text()) if receipt.is_file() else {}
        need(r.get("run_id")==a.run_id,"auto_receipt_run")
        rows=r.get("rows",[]) or []
        out["quality_restored"]=r.get("quality_restored") is True;out["globals_restored"]=r.get("globals_restored") is True
        phases={"start","fixture","camera","materials","manual","contexts","post","complete"}
        exceptions={"","InvalidOperationException","ArgumentException","IOException","NullReferenceException","UnityException","IndexOutOfRangeException"}
        out["partial_rows"]=[dict(index=x["index"],phase=x["phase"] if x.get("phase") in phases else "unclassified",failure_category=x["failure_category"] if x.get("failure_category") in exceptions else "unclassified",submissions=x["submissions"],complete=x["complete"],source_unchanged=x["source_unchanged"],particles_unchanged=x["particles_unchanged"],streams_unchanged=x["streams_unchanged"],camera_settings_match=x["camera_settings_match"]) for x in rows]
        need(e["run_id"]==a.run_id and e["status"]=="OBSERVED" and a.exit_code==0 and e["backend"]=="Vulkan" and e["source_assets_unchanged"] and e["control_verified"] and e["asset_identities"]==4 and e["slots_matched"]==e["uv_matched"]==2 and e["numeric_matched"]==11 and e["scenes_imported"]==12,"editor_contract")
        need(out["quality_restored"] and out["globals_restored"] and len(rows)==3,"auto_restore")
        c=cfg["route_candidate"];si=c["switches"].index("SOFTPARTICLES_ON");ii=c["instancing_index"]
        off=next(x["index"] for x in c["rows"] if x["bits"][si]==0 and x["bits"][ii]==0)
        on=next(x["index"] for x in c["rows"] if x["bits"][si]==1 and x["bits"][ii]==0)
        need(r["off"]==off and r["on"]==on and c["selected"]==off,"source_saved_route")
        data=[]
        for x in rows:
            need(x["complete"] and x["submissions"]==69 and all(x[k] is True for k in ("source_unchanged","particles_unchanged","streams_unchanged","camera_settings_match","blocks_unchanged","fixture_unchanged","original_renderer_instancing_off","auto_local_keywords_unchanged")),"renderer_contract")
            i=x["index"];pre=f"auto-{i}-"
            def read(k):return read_pixels(a.private/(pre+k+".f32"),64)
            case_data={}
            need(len(x["contexts"])==8,"context_population")
            for q,tag in zip(x["contexts"],[c+"_"+d for c in CONTEXTS for d in DISTANCES],strict=True):
                need(q["tag"]==tag and q["quality_requested"]==(tag[1]=="1") and q["depth_requested"]==(tag[3]=="1") and 0<q["expected_raw"]<1,"context_identity")
                case_data[tag]=classify({k:read(tag+"-"+k) for k in DRAWS},off,on,q["expected_raw"])
                case_data[tag]["global_soft_before_count"]=q["global_soft_before_count"]
                case_data[tag]["global_soft_after_count"]=q["global_soft_after_count"]
                case_data[tag]["depth_after_count"]=q["depth_after_count"]
            clear=read("manual-clear")
            data.append(dict(index=i,cases=case_data,manual_tag_off={k:marker_route(read("manual-"+k+"-off"),clear) for k in ("native","alternate")},
                             manual_tag_on={k:marker_route(read("manual-"+k+"-on"),clear) for k in ("native","alternate")}))
        out["rows"]=data;out["candidates"]=summarize(data,off,on)
        if all(x["manual_positive_verified"] and x["requested_depth_witness_cases"]==12 for x in out["candidates"]):
            out["status"]=STATUS
            out["classification"]="ALTERNATE_PRAGMA_ONLY_AUTO_SELECTION" if out["candidates"][1]["automatic_quality_route_verified"] and not out["candidates"][0]["automatic_quality_route_verified"] else "ISOLATED_AUTO_ROUTE_COMPARISON"
    except Reject as e:out["failure_category"]=str(e)
    except Exception as e:out["failure_type"]=type(e).__name__
    a.safe.write_text(json.dumps(out,sort_keys=True,allow_nan=False,indent=2)+"\n")
    print("GT_PARTICLE108_AUTO_CONTEXT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("project","private","safe"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,required=True)
    raise SystemExit(verify(p.parse_args()))
