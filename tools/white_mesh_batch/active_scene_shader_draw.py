"""Original C scene Renderer draw A=Dummy, B=source candidate, A2=Dummy.
Fresh Android bundle gate for same staged candidate precedes software Vulkan
Editor diagnostic. Original mesh/material/scene/textures/meta untouched; no
gameplay, no device, no full scene closure, no payload published.
"""
import argparse,contextlib,json,math,shutil
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import active_scene_distinct_shader as distinct
from tools.white_mesh_batch import active_scene_export as scene
from tools.white_mesh_batch import renderer_census as census
from tools.white_mesh_batch import large_provider_reexport as large
from tools.white_mesh_batch import android_texture_import as imp
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_distinct_rank_scene_draw import audit as draw
from tools.gt_distinct_rank_extra_texture_refs import audit as extra
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe
from tools.gt_distinct_rank_android_bundle import audit as bundle
from scripts import verify_exported_material_texture_links as reg
from scripts.restore_builtin_shaders import exported_shader_identity

HISTORY=Path("clients/WHITE_MESH/actual-47211273074.json")
STAGED="PREPARED_WM01_ORIGINAL_SCENE_SHADER_DRAW"
PASS="OBSERVED_WM01_ORIGINAL_SCENE_SHADER_ONLY_DRAW_ABA"
SAFE=set(distinct.SAFE)|{"distinct_android_receipt","draw_stage_receipt","draw_source_identity","draw_mesh_identity",
    "draw_material_values","draw_texture_source","draw_texture_extent","draw_texture_srgb","draw_texture_pointer",
    "draw_stage_inventory","draw_editor_receipt","draw_candidate_commitment","draw_phase_population",
    "draw_identity_flags","draw_frame_repeat","draw_frame_rollback","draw_frame_clear","draw_no_contribution",
    "draw_rollback_files","draw_fresh_android_admission","draw_material_slot_population"}
def need(ok,reason):
    if not ok:raise ValueError(reason)
def history():
    distinct.history()
    h=old.load(HISTORY);s=h["stage"];v=h["verify"]
    need(h["run"]==47211273074 and h["job"]==144629008703 and h["head"]=="fac681300da4daf9d3180e49f6f5a0df8ccb228a"
        and h["conclusion"]=="success" and h["cleanup_success"]
        and s["distinct_GT_source_key_confirmed"] is True and s["candidate_equals_prior_GT_bytes"] is False
        and s["source_translation_counts"]=={"attempted":58,"vulkan11_valid":58,"hlsl_recovered":58,"roundtrip_vulkan11_valid":58}
        and s["source_parameter_records"]["original_variant_stages_with_parameter_records"]==74
        and s["offline_source_entrypoints_compiled"]==66 and s["source_property_count"]==16
        and v["status"]==distinct.PASS and v["editor_child_exit"]==v["errors"]==0
        and v["fresh_distinct_source_android_bundle_verified"] is True
        and v["exact_compiled_serialized_route_sets_verified"] is True
        and v["vertex_routes_by_pass"]==v["fragment_routes_by_pass"]==[8,13,8,4]
        and v["used_keyword_flag_mismatches"]==0 and v["original_renderer_draw_verified"] is False,"distinct_android_receipt")
def bind_fresh(a,out):
    r=old.load(a.bundle_receipt)
    c=old.load(a.bundle_private/"wm01-stage.json")
    need(r["status"]==distinct.PASS and r["fresh_distinct_source_android_bundle_verified"] is True
        and r["editor_child_exit"]==r["errors"]==0 and r["editor_byte_commitments_verified"] is True
        and r["exact_compiled_serialized_route_sets_verified"] is True and r["vertex_routes_by_pass"]==r["fragment_routes_by_pass"]==[8,13,8,4]
        and r["used_keyword_flag_mismatches"]==0 and c["run_id"]==a.run_id
        and c["shader_sha"]==imp.digest(a.bundle_private/"candidate.shader"),"draw_fresh_android_admission")
    out["same_run_distinct_android_bundle_admission_verified"]=True
    return c
def stage(a,out):
    history()
    st=old.load(a.stage_receipt);p=old.load(a.private/"c-plan.json")
    need(st["status"]==distinct.STAGED and st["distinct_shader_fresh_candidate_staged"] is True
        and st["source_property_count"]==16 and st["original_C_source_bytes_reverified"] is True
        and st["candidate_equals_prior_GT_bytes"] is False and p["run_id"]==a.run_id,"draw_stage_receipt")
    src=candidate.Frozen(a);c=p["candidate"];scene.source_graph(src,c)
    w,ptr,guid,mats=large.indexes(a);t=old.load(a.renderer_trace)
    need(t["export_instance"]==w["export_instance"]!=p["b_export_instance"],"draw_source_identity")
    rt=graph.trace_map(t,{23,33,43})
    skeys=((23,c["scene"],c["renderer"]),(33,c["scene"],c["filter"]),(21,*c["material"]),(43,*c["mesh"]))
    rk,fk,xk=[census.export_key(rt[k]) for k in (skeys[0],skeys[1],skeys[3])]
    ws=graph.trace_map(w,{21,48})
    mk=census.export_key(ws[skeys[2]]);sk=census.export_key(ws[(48,*p["shader"])])
    wanted={}
    for g,f in (rk,fk,mk,xk):wanted.setdefault(g,set()).add(f)
    docs=graph.actual_docs(a.project,wanted)
    rd,fd,md=[docs[k][1] for k in (rk,fk,mk)]
    graph.check_links(rd,fd,md,rk[0],fk[0],mk,sk,xk)
    owner=graph.actual_key(rd["m_GameObject"],rk[0])
    need(rk[0]==fk[0]==owner[0] and owner==graph.actual_key(fd["m_GameObject"],fk[0]),"draw_source_identity")
    ix=probe.file_index(a.project,{k[0] for k in (rk,fk,mk,xk,sk)})
    paths={k:ix[k[0]][0] for k in (rk,mk,xk,sk)}
    need(paths[rk].suffix==".unity" and paths[xk].suffix==".asset" and paths[mk].suffix==".mat" and paths[sk].suffix==".shader","draw_source_identity")
    source=old.load(a.bundle_private/"source.json");commit=old.load(a.bundle_private/"wm01-stage.json")
    raw=(a.bundle_private/"candidate.shader").read_bytes()
    need((source["owner"],source["path_id"])==tuple(p["shader"]) and commit["run_id"]==a.run_id
        and bundle.digest(raw)==commit["shader_sha"] and "DummyShaderTextExporter" in paths[sk].read_text()
        and exported_shader_identity(raw.decode())==exported_shader_identity(paths[sk].read_text()),"draw_candidate_commitment")
    original=src.obj(tuple(c["material"]),"Material").read_typetree()
    exported=candidate.typed_material(probe.document(paths[mk],mk[1],21))
    values=candidate.value_observations(original,exported)
    out["saved_nontexture_material_value_census"]=values
    need(all(v["status"]=="MATCH" for v in values.values()),"draw_material_values")
    saved=sorted(graph.keywords(original))
    need(saved==sorted(graph.keywords(md)),"draw_material_values")
    ds=[d for d in old.material_slots(a.project,paths[mk].relative_to(a.project)) if d[:2]==(mk[1],mk[0])]
    need(len(ds)==1 and len(ds[0][2])==9,"draw_material_slot_population");doc=ds[0]
    nonnull=[p for _,(p,uv) in doc[2] if p[0]]
    ti=probe.file_index(a.project,{pp[1] for pp in nonnull})
    need(len(ti)==len({pp[1] for pp in nonnull}),"draw_texture_pointer")
    need(not a.draw_private.exists() and not a.draw_project.exists(),"draw_stage_inventory")
    a.draw_private.mkdir(mode=0o700);ed=a.draw_project/"Assets/Editor";ed.mkdir(parents=True)
    spec=draw.mesh_spec(SimpleNamespace(private=a.draw_private,original=a.original,manifest=a.manifest),src.file,skeys,xk,paths[xk])
    spec.update(run_id=a.run_id,renderer_id=str(rk[1]),filter_id=str(fk[1]),owner_id=str(owner[1]),
        saved_keywords=saved,property_count=st["source_property_count"],candidate_sha=bundle.digest(raw),
        **draw.source_context(src.file,skeys))
    def blob(path,key,label,ext):
        return draw.private_blob(a.draw_private,path,"Assets/WM01/"+label+ext,key[0],key[1],label,128*1024**2)
    spec["scene"]=blob(paths[rk],rk,"OriginalScene",".unity")
    spec["material"]=blob(paths[mk],mk,"OriginalMaterial",".mat")
    spec["shader"]=blob(paths[sk],sk,"OriginalShader",".shader")
    (a.draw_private/"candidate.shader").write_bytes(raw)
    textures={};slots=[];observations=Counter();total=0
    out["source_texture_top_pixel_observations"]={}
    for i,(name,(pp,uv)) in enumerate(doc[2]):
        need(uv is not None and len(uv)==4 and all(math.isfinite(x) for x in uv),"draw_texture_pointer")
        slot=dict(name=name,uv=list(uv),is_null=not pp[0],texture_index=-1)
        if pp[0]:
            label,tr=old.category(pp,ptr,guid)
            need(tr is not None and tr["class_id"]==28 and tr["exportable"] and old.prove_slot(src,mats,doc,i,tr,pp),"draw_texture_pointer")
            key=old.row_source(tr);path,meta=ti[pp[1]]
            need(pp[0]==2800000 and pp[2]==3 and path.suffix.lower()==".png" and reg.is_texture(path,meta,pp[0]),"draw_texture_pointer")
            if pp not in textures:
                total+=path.stat().st_size+path.with_name(path.name+".meta").stat().st_size
                need(total<=256*1024**2,"draw_texture_extent")
                source_tex=src.obj(key,"Texture2D").read_typetree(check_read=False)
                shape=imp.desc(source_tex,28)
                obs=probe.texture_check(src,key,path,meta,pp[0],pp[2],semantic_observation=True)
                status=obs["source_declared_export_semantics"]["status"]
                observations[status]+=1;out["source_texture_top_pixel_observations"]=dict(observations)
                need(status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH"),"draw_texture_source")
                _,srgb=extra.srgb(meta)
                need(srgb in (0,1) and source_tex.get("m_ColorSpace")==srgb,"draw_texture_srgb")
                j=len(textures);b=blob(path,(pp[1],pp[0]),"Texture%d"%j,".png")
                textures[pp]=dict(index=j,**b,**shape,srgb=bool(srgb))
            slot["texture_index"]=textures[pp]["index"]
        slots.append(slot)
    need(len(slots)==9 and sum(x["is_null"] for x in slots)==3 and len(textures)>0,"draw_material_slot_population")
    spec.update(textures=list(textures.values()),slots=slots)
    (a.draw_private/"scene.json").write_bytes(bundle.packed(spec))
    (ed/"MipImportValidation.cs").write_bytes(Path(__file__).with_name("Wm01OriginalSceneDraw.cs").read_bytes())
    for rel,data in {"Packages/manifest.json":b'{"dependencies":{}}\n',
        "ProjectSettings/ProjectVersion.txt":b"m_EditorVersion: 2021.3.45f2\n",
        "ProjectSettings/ProjectSettings.asset":b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: WM01Validation\n  productName: WM01Draw\n  m_ActiveColorSpace: 1\n"}.items():
        f=a.draw_project/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
    need(large.stage_inventory(a,src)==dict(p["before_source"],**p["additions"]),"source_addition_identity")
    out.update(status=STAGED,phase="complete",staged_real_scene_graphs=1,exact_source_mesh_geometry=True,
        original_saved_slots=9,nonnull_texture_slots=6,distinct_source_texture_targets=len(textures),
        exact_source_texture_top_semantics=True,source_texture_importer_srgb_exact=True,
        planned_draw_frames=18,original_C_source_bytes_reverified=True)
def metrics(private,view):
    frames={(s,n):draw.read_frame(private/("%s-%d-%s.f32"%(s,view,n))) for s in ("A","B","A2") for n in ("clear","source","repeat")}
    need(all(frames[s,"source"][0]==frames[s,"repeat"][0] for s in ("A","B","A2")),"draw_frame_repeat")
    need(frames["A","clear"][0]==frames["B","clear"][0]==frames["A2","clear"][0],"draw_frame_clear")
    need(frames["A","source"][0]==frames["A2","source"][0],"draw_frame_rollback")
    m={s:draw.color_metrics(frames[s,"clear"][1],frames[s,"source"][1]) for s in ("A","B","A2")}
    m.update(view=view,shader_changed_pixels=sum(draw.delta(frames["A","source"][1],frames["B","source"][1])),
        exact_repeat=True,clear_exact=True,exact_pixel_rollback=True)
    return m
def verify(a,out):
    history();commit=bind_fresh(a,out);q=a.draw_private;cfg=old.load(q/"scene.json")
    need(cfg["run_id"]==a.run_id and cfg["candidate_sha"]==commit["shader_sha"]==imp.digest(q/"candidate.shader"),"draw_candidate_commitment")
    child=(q/"editor-exit-code").read_text().strip() if (q/"editor-exit-code").is_file() else ""
    out["editor_child_exit"]=int(child) if child.isdecimal() and len(child)<=3 else None
    need((q/"editor-output-private").read_text().strip()==a.run_id,"editor_guard")
    r=old.load(q/"receipt.json");out["editor_phase"]=r.get("phase") if r.get("phase") in ("start","stage","draw_A","draw_B","rollback","draw_A2","complete") else "unknown"
    need(r["run_id"]==a.run_id and r["private_guard"] is True and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2","draw_editor_receipt")
    flags=("scene_identity","renderer_identity","filter_identity","owner_identity","natural_active","world_exact","layer_exact",
        "mesh_identity","mesh_bytes_exact","material_identity","shader_identity","shader_supported","keywords_exact","texture_shapes_exact",
        "saved_slots_exact","saved_uv_exact","links_unassigned","component_restored","isolation_restored","disk_exact","forward_path")
    rows=[]
    for x in r["rows"][:3]:
        if x.get("state") not in ("A","B","A2"):break
        row={k:x.get(k) is True for k in flags}
        row.update(state=x["state"],captures=x["captures"] if x["captures"] in range(7) else None,
            shader_errors=x["shader_errors"] if x["shader_errors"] in range(10001) else None,
            api_nonnull_slots_exact=x["api_nonnull_slots_exact"] if x["api_nonnull_slots_exact"] in range(7) else None)
        rows.append(row)
    out.update(scene_observations=rows,rollback_files_exact=r.get("rollback_files_exact") is True,
        editor_failure_category=r.get("failure_category") if r.get("failure_category") in ("InvalidOperationException","IOException","ArgumentException","UnityException","NullReferenceException","MissingReferenceException","FileNotFoundException","IndexOutOfRangeException") else None)
    # Verify byte identity independently after Unity, including the original shader restored.
    blobs=[cfg[k] for k in ("scene","mesh","material","shader")]+cfg["textures"]
    disk=all(imp.digest(a.draw_project/x["asset_path"])==x["sha256"]
        and imp.digest(Path(str(a.draw_project/x["asset_path"])+".meta"))==x["meta_sha256"]
        and imp.digest(q/x["blob"])==x["sha256"] and imp.digest(q/x["meta_blob"])==x["meta_sha256"] for x in blobs)
    out["independent_staged_original_asset_bytes_exact_after"]=disk
    need(child=="0" and r["status"]=="OBSERVED" and r["rollback_files_exact"] is True and disk,"draw_rollback_files")
    need([x["state"] for x in rows]==["A","B","A2"],"draw_phase_population")
    need(all(all(x[k] for k in flags) and x["captures"]==6 and x["shader_errors"]==0 for x in rows)
        and rows[1]["api_nonnull_slots_exact"]==6,"draw_identity_flags")
    m=[metrics(q,v) for v in range(2)];out["views"]=m
    need(any(x["A"]["contribution"]>0 and x["B"]["contribution"]>0 for x in m),"draw_no_contribution")
    changed=sum(x["shader_changed_pixels"] for x in m)
    out.update(status=PASS,phase="complete",actual_original_renderer_diagnostic_draw_verified=True,
        original_scene_shader_only_ABA_verified=True,actual_capture_count=18,
        shader_changed_pixels_two_views=changed,
        diagnostic_chromatic_increase_observed=any(x["B"]["chromatic"]>x["A"]["chromatic"] for x in m),
        diagnostic_B_magenta_like_pixels=sum(x["B"]["error_magenta_like"] for x in m),
        runtime_game_visual_parity_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","private","stage-receipt","bundle-private","bundle-receipt","draw-private","draw-project","out"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",android_device=False,original_game_runtime_verified=False,
        original_payload_exported=False,original_identifiers_exported=False,production=False,XAPK=False,
        actual_original_renderer_diagnostic_draw_verified=False,full_scene_dependency_closure_verified=False,
        diagnostic_lighting_camera_only=True,original_game_lighting_verified=False,original_shader_installed_in_production=False)
    try:
        with (a.out.parent/("wm01-scene-draw-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure";out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_SCENE_DRAW_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(STAGED if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
