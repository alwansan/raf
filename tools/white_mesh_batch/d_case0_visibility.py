"""Retry only the proven invisible D case using an authenticated natural LOD
contract, not forced LOD, material replacement, activation or mesh changes.
The prior successful two cases are never restaged or drawn by this lane.
"""
import argparse,contextlib,json,math
from pathlib import Path
from tools.white_mesh_batch import d_single_draw as prior
from tools.white_mesh_batch import d_multi_dependency as multi
from tools.gt_distinct_rank_natural_lod import audit as lod
from tools.gt_original_light_hierarchy.audit import Graph,local,flag,vec
d=prior.d;old=d.old;bundle=d.bundle;graph=d.graph;need=d.need
HISTORY=Path("clients/WHITE_MESH/actual-47245455498.json")
PRE="PREPARED_WM01_D_CASE0_NATURAL_VISIBILITY"
PASS="OBSERVED_WM01_D_CASE0_NATURAL_VISIBILITY"
SAFE=set(prior.SAFE)|{"visibility_prior","visibility_membership","visibility_lod_contract","visibility_lod_trace","visibility_source_flags","visibility_stage","visibility_quality","visibility_camera_scope","visibility_row_flags","visibility_no_contribution","visibility_no_color","visibility_camera_rollback"}

def history():
    multi.history();h=old.load(HISTORY);r=h["draw_verify"];s=h["draw_stage"]
    need(h["run"]==47245455498 and h["job"]==144747458823 and h["head"]=="af4249a4340530e24cad1269f27e3642bb70cb10" and h["conclusion"]=="failure"
        and r["editor_exit"]==0 and r["failure_reason"]=="D_draw_partial" and r["new_original_renderer_diagnostic_draws"]==r["new_chromatic_increases"]==2
        and r["actual_capture_count"]==36 and s["staged_cases"]==3 and h["D_verify"]["same_run_distinct_android_bundle_admission_verified"],"visibility_prior")
    x=r["cases"];need([z["case"] for z in x]==[0,1,2] and x[0]["reason"]=="D_draw_no_visible_contribution" and
         all(v[k]["contribution"]==0 for v in x[0]["views"] for k in ("A","B","A2")) and
         all(z["original_asset_bytes_exact_after"] for z in x) and [z["changed_pixels"] for z in x[1:]]==[2307,4023],"visibility_prior")

def contract(a,q,src,t,priv):
    spec=old.load(priv/"scene.json");scene=q["scene"];rid=q["renderer"]
    g=Graph(list(src.file(scene).objects.values()));hits=[]
    for i,o in g.table.items():
        if o.type.name!="LODGroup":continue
        body=g.body(i);levels=body.get("m_LODs")
        need(type(levels) is list,"visibility_lod_contract")
        if any(v["renderer"].get("m_FileID")==0 and v["renderer"].get("m_PathID")==rid for x in levels for v in x["renderers"]):hits.append((i,body))
    need(len(hits)<=1,"visibility_membership")
    result={"source_lod_memberships":len(hits),"source_lod_target_level":-1}
    spec["has_lod"]=bool(hits)
    if hits:
        i,body=hits[0];go=local(body["m_GameObject"],g.table,{("GameObject",1)})
        need(i in g.ids(go),"visibility_lod_contract")
        lv=body["m_LODs"];need(1<=len(lv)<=8,"visibility_lod_contract")
        rows=[];target=[];last=2.;members=set()
        for j,x in enumerate(lv):
            h=x["screenRelativeHeight"];w=x["fadeTransitionWidth"];rb=x["renderers"]
            need(type(h) in (int,float) and math.isfinite(h) and 0<=h<=1 and h<last and type(w) in (int,float) and math.isfinite(w) and 0<=w<=1 and type(rb) is list and 0<len(rb)<=512,"visibility_lod_contract")
            last=h;ids=[local(v["renderer"],g.table,{("MeshRenderer",23)}) for v in rb]
            need(len(ids)==len(set(ids)),"visibility_membership")
            if rid in ids:target.append(j)
            members.update(ids);rows.append(dict(height_bits=lod.bits(h),fade_bits=lod.bits(w),ids=ids))
        need(len(target)==1,"visibility_membership")
        rt=d.selected_trace(t,{(23,scene,k) for k in members},w1=False,out={},label="private_lod_trace")
        for row in rows:
            keys=[rt[(23,scene,k)] for k in row.pop("ids")]
            need(all(k[0]==spec["scene"]["guid"] for k in keys),"visibility_lod_trace")
            row["member_ids"]=sorted(str(k[1]) for k in keys)
        need(str(spec["renderer_id"]) in rows[target[0]]["member_ids"],"visibility_lod_trace")
        size=body["m_Size"];ref=vec(body["m_LocalReferencePoint"],("x","y","z"));fade=body["m_FadeMode"]
        enabled=flag(body.get("m_Enabled"))[0];animate=flag(body.get("m_AnimateCrossFading"))[0]
        need(type(size) in (int,float) and math.isfinite(size) and 0<size<=1e5 and type(fade) is int and fade in (0,1,2) and type(enabled) is bool and type(animate) is bool,"visibility_source_flags")
        spec["lod_contract"]=dict(target_level=target[0],levels=rows,size_bits=lod.bits(size),reference_bits=[lod.bits(v) for v in ref],world=prior.draw.world(g.chain(g.transform_for(go),go)),fade_mode=fade,animate_cross_fading=animate,enabled=enabled)
        result.update(source_lod_target_level=target[0],source_lod_levels=len(rows),source_lod_enabled=enabled,source_lod_renderer_members=len(members))
    (priv/"scene.json").write_bytes(bundle.packed(spec))
    return result

def stage(a,out):
    history();prior.stage(a,out,case_filter={0},case_hook=contract,editor_name="Wm01DCase0Visibility.cs")
    need(out["staged_cases"]==1 and out["stage_cases"][0]["case"]==0,"visibility_stage")
    out.update(status=PRE,new_single_material_targets=1,previous_two_successful_cases_not_drawn=True,planned_views=8,planned_capture_count=72)

def verify(a,out):
    history();r=old.load(a.D_verify);st=old.load(a.bundle_private/"wm01-D-stage.json");c=old.load(a.bundle_private/"wm01-stage.json")
    cfg=old.load(a.private/"cases.json");q=a.private/"case0";spec=old.load(q/"scene.json")
    need(r["status"]==d.PASS and r["same_run_distinct_android_bundle_admission_verified"] and cfg["folders"]==["case0"] and cfg["run_id"]==st["run_id"]==c["run_id"]==spec["run_id"]==a.run_id and cfg["D_report_sha"]==st["report_sha"] and spec["candidate_sha"]==c["shader_sha"]==d.imp.digest(q/"candidate.shader"),"D_draw_fresh_android")
    need((a.private/"editor-output-private").read_text().strip()==a.run_id,"D_draw_editor_guard")
    child=(a.private/"editor-exit-code").read_text().strip();out["editor_exit"]=int(child) if child.isdecimal() and len(child)<=3 else None
    blobs=[spec[k] for k in ("scene","mesh","material","shader")]+spec["textures"]
    disk=all(d.imp.digest(a.unity_project/x["asset_path"])==x["sha256"] and d.imp.digest(Path(str(a.unity_project/x["asset_path"])+".meta"))==x["meta_sha256"] and d.imp.digest(q/x["blob"])==x["sha256"] and d.imp.digest(q/x["meta_blob"])==x["meta_sha256"] for x in blobs)
    out["original_asset_bytes_exact_after"]=disk;need(disk,"D_draw_disk")
    e=old.load(q/"receipt.json");out["editor_failure"]=e.get("failure_category") if e.get("failure_category") in prior.FAIL_TYPES else None
    need(e["run_id"]==a.run_id and e["private_guard"] and e["backend"]=="Vulkan" and e["unity_version"]=="2021.3.45f2","D_draw_receipt")
    rows=e["rows"];out["editor_rows"]=len(rows);out["source_lod_membership"]=spec["has_lod"]
    if spec["has_lod"]:out["source_lod_target_level"]=spec["lod_contract"]["target_level"]
    out["visibility_phase_observations"]=[]
    for row in rows:
        v=row.get("visibility",[]);safe=[]
        for x in v:
            safe.append({k:x[k] for k in ("view","estimated_level","frustum_intersects","quality_allows_target","force_off","shadow_only","property_block","occlusion_culling_disabled")})
        out["visibility_phase_observations"].append({"state":row["state"],"views":safe,"lod_source_exact":row.get("lod_source_exact",False),"lod_unchanged":row.get("lod_unchanged",False),"quality_unchanged":row.get("quality_unchanged",False)})
    need(child=="0" and e["status"]=="OBSERVED" and e["rollback_files_exact"] and [v["state"] for v in rows]==["A","B","A2"],"D_draw_receipt")
    need(all(all(v[k] is True for k in prior.FLAGS+("lod_source_exact","lod_unchanged","quality_unchanged")) and v["captures"]==24 and v["shader_errors"]==0 and len(v["visibility"])==8 for v in rows) and rows[1]["api_nonnull_slots_exact"]==spec["nonnull_slots"],"visibility_row_flags")
    need(all(rows[0]["visibility"]==v["visibility"] for v in rows[1:]),"visibility_camera_scope")
    m=[prior.cdraw.metrics(q,v) for v in range(8)];out["views"]=m;out["actual_capture_count"]=72
    visible=[v for v in m if v["A"]["contribution"]>0 and v["B"]["contribution"]>0]
    colored=[v for v in visible if v["B"]["chromatic"]>v["A"]["chromatic"] and v["B"]["error_magenta_like"]==0 and v["shader_changed_pixels"]>0]
    out.update(visible_views=len(visible),color_recovery_views=len(colored),native_lod_forced=False,source_group_and_quality_unchanged=True,previous_two_successful_cases_not_drawn=True)
    need(bool(visible),"visibility_no_contribution")
    need(bool(colored),"visibility_no_color")
    out.update(status=PASS,phase="complete",new_original_renderer_diagnostic_draws=1,new_chromatic_increases=1)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan-private","bundle-private","D-receipt","D-verify","private","unity-project","out"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_game_runtime_verified=False,android_device=False,production=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False,diagnostic_lighting_camera_only=True,full_scene_dependency_closure_verified=False)
    try:
        with (a.out.parent/("wm01-D-case0-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in SAFE else "private_failure",failure_type=type(e).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_D_CASE0_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
