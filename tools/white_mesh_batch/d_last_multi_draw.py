"""Last WM01 D renderer, with all three ordered original materials intact.
Fresh exact engine database identity AND actual runtime shader name/property
layout for both unrelated material dependencies precede whole-renderer draw.
No submesh-only attribution, material replacement, ForceLOD or game claim.
"""
import argparse,contextlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import d_single_draw as prior
from tools.white_mesh_batch import d_case0_visibility as vis
from tools.white_mesh_batch import d_multi_shader_identity as engine
from tools.white_mesh_batch import d_multi_dependency as multi
from tools.white_mesh_batch import d_draw_slot_contract as contract
d=prior.d;old=d.old;bundle=d.bundle;graph=d.graph;probe=d.probe;need=d.need
PRE="PREPARED_WM01_D_LAST_MULTI_DRAW"
PASS="OBSERVED_WM01_D_LAST_MULTI_DRAW"
HISTORY=Path("clients/WHITE_MESH/actual-47249686160.json")
SAFE=set(prior.SAFE)|set(vis.SAFE)|set(engine.SAFE)|{"last_engine_database_history","last_visibility_history","last_draw_engine_key","last_draw_stage_scope","last_draw_mesh","last_draw_material","last_draw_texture","last_draw_runtime_dependencies","last_draw_visible_delta","last_draw_rollback","last_draw_phase"}

def history():
    vis.history();engine.engine_history()
    e=old.load(Path("clients/WHITE_MESH/actual-47253455354.json"));s=e["shader"]
    need(e["run"]==47253455354 and e["job"]==144774745396 and e["head"]=="4c2fa048447b5d5d8be3d0860e2cf13d94034a6a" and e["conclusion"]=="success"
         and s["status"]=="OBSERVED_WM01_D_MULTI_ENGINE_DATABASE_IDENTITY" and s["engine_database_exact_records"]==196 and s["engine_database_pins_verified"] and s["exact_engine_database_key_and_pointer_count"]==s["exact_source_material_shader_trace_count"]==2
         and s["original_source_export_inventory_exact"] and s["unrelated_shader_executable_verified"] is False and all(x["trace_observation"]=="exact_engine_redirect_trace" and x["engine_database_identity"]=="exact_engine_database_key_and_pointer" and x["source_object_authenticated"] for x in s["unrelated_shader_observations"]),"last_engine_database_history")
    h=old.load(HISTORY);r=h["verify"];s=h["stage"]
    need(h["run"]==47249686160 and h["job"]==144761926034 and h["head"]=="292c4acc1cab9c2a6c91641db6e92850e8af0842" and h["conclusion"]=="success" and r["status"]==vis.PASS and r["actual_capture_count"]==72
         and r["new_chromatic_increases"]==1 and r["source_lod_target_level"]==1 and not r["native_lod_forced"] and r["source_group_and_quality_unchanged"] and r["original_asset_bytes_exact_after"] and r["visible_views"]==r["color_recovery_views"]==4
         and sum(v["shader_changed_pixels"] for v in r["views"])==430 and all(v["exact_repeat"] and v["exact_pixel_rollback"] and v["clear_exact"] and v["B"]["error_magenta_like"]==0 for v in r["views"])
         and s["staged_cases"]==1 and s["stage_cases"][0]["source_lod_target_level"]==1 and h["D_verify"]["same_run_distinct_android_bundle_admission_verified"],"last_visibility_history")

def engine_spec(table,src,k,mk,original,link,w):
    sk=src.resolve(k[0],original["m_Shader"]);need(sk is not None,"last_draw_engine_key")
    pp=engine.actual_pointer(link["m_Shader"]);trace,_=engine.trace_edge(w,k,mk,sk,pp)
    need(trace=="exact_engine_redirect_trace","last_draw_engine_key")
    key=engine.parsed_key(src.obj(sk,"Shader"))
    need(engine.table_match(key,pp,table)=="exact_engine_database_key_and_pointer","last_draw_engine_key")
    return dict(engine_name=key[0],engine_properties=list(key[1]))

def stage(a,out):
    history();r=old.load(a.D_receipt);p=old.load(a.plan_private/"d-plan.json");st=old.load(a.bundle_private/"wm01-D-stage.json");c=old.load(a.bundle_private/"wm01-stage.json")
    raw=(a.bundle_private/"candidate.shader").read_bytes()
    need(r["status"]==d.CHECKED and r["D_same_shader_material_texture_slot_census"]=={"extra_export_slots":0,"null_exact":16,"source_pointer_uv_typed":29} and r["D_all_texture_top_semantics_exact"] and r["D_full_asset_and_fanout_rollback_exact"] and p["run_id"]==st["run_id"]==c["run_id"]==a.run_id and st["report_sha"]==bundle.digest(bundle.packed(r)) and st["shader_sha"]==p["candidate_sha"]==c["shader_sha"]==bundle.digest(raw),"D_draw_source_commitment")
    table=engine.exact_table(old.load(a.engine_db),old.load(a.engine_reader));need(sum(map(len,table.values()))==196,"last_draw_engine_key")
    src=d.candidate.Frozen(a);inv=d.large.stage_inventory(a,src);before=d.batch.inventory.inventory(a.project)
    need(inv==dict(p["before"],**p["additions"]),"D_source_inventory")
    q,refs,slot=multi.partition(p["selected"],{tuple(x) for x in p["materials"]});need(d.source_graph(src,q)==refs,"D_ordered_material_edges")
    w,ptr,guid,mats=d.large.indexes(a);t=old.load(a.renderer_trace);shader=tuple(p["shader"]);need(t["export_instance"]==w["export_instance"]!=p["c_instance"],"D_export_instance")
    rkeys={(23,x["scene"],x["renderer"]) for x in p["selected"]};rkeys.update(((33,q["scene"],q["filter"]),(43,*q["mesh"])))
    rt=d.selected_trace(t,rkeys,w1=False,out=out,label="multi_draw_renderer_trace")
    mt=d.selected_trace(w,{(21,*k) for k in refs}|{(48,*shader)},w1=True,out=out,label="multi_draw_material_trace")
    read=d.admitted_scene_reader(a,out,rt,d.fanout_preflight(a,out))
    rk=rt[(23,q["scene"],q["renderer"])];fk=rt[(33,q["scene"],q["filter"])];xk=rt[(43,*q["mesh"])];sk=mt[(48,*shader)];mks=[mt[(21,*k)] for k in refs]
    wanted=defaultdict(set)
    for g,f in (rk,fk,xk,*mks):wanted[g].add(f)
    docs=graph.actual_docs(a.project,wanted,scene_snapshot=read);ix=probe.file_index(a.project,set(wanted)|{sk[0]})
    need(all(k in docs and docs[k][0]==cl for k,cl in ((rk,23),(fk,33),(xk,43),*((k,21) for k in mks))),"D_graph_identity")
    rd,fd=docs[rk][1],docs[fk][1];owner=graph.actual_key(rd["m_GameObject"],rk[0]);d.ordered_edges(rd,rk[0],mks)
    need(owner==graph.actual_key(fd["m_GameObject"],fk[0]) and rk[0]==fk[0]==owner[0] and graph.actual_key(fd["m_Mesh"],fk[0])==xk and d.scene_enabled(rd["m_Enabled"]),"D_graph_identity")
    gp=ix[xk[0]][0];geo=d.geo.source_geometry(src.obj(tuple(q["mesh"]),"Mesh").read_typetree(),a.original/"Raft_Data",src.records,set());ex=d.geo.export_geometry(gp,xk[1]);diff,_=d.geo.compare_geometry(geo,ex);need(not diff and len(geo)==10,"last_draw_mesh")
    n=geo["vertex_count"];vb,vs=geo["vertex_buffer"];ib,ins=geo["index_buffer"];streams={z[0] for z in geo["vertex_channels"] if z[3]}
    need(n>0 and vb>0 and vb%n==0 and ib>0 and streams=={0},"last_draw_mesh")
    plan=contract.plan(refs,refs,slot,geo["submesh_ranges"],ex["submesh_ranges"],geo["index_format"],ib,n)
    need(plan["slot_count"]==3 and not a.private.exists() and not a.unity_project.exists(),"last_draw_stage_scope")
    a.private.mkdir(mode=0o700);priv=a.private/"multi";priv.mkdir(mode=0o700);ed=a.unity_project/"Assets/Editor";ed.mkdir(parents=True)
    def blob(path,key,label,ext,limit=128*1024**2):
        return prior.draw.private_blob(priv,path,"Assets/WM01/"+key[0]+ext,key[0],key[1],label,limit)
    sp=ix[sk[0]][0];scene=ix[rk[0]][0]
    need(gp.suffix==".asset" and scene.suffix==".unity" and sp.suffix==".shader" and sk[1]==4800000 and "DummyShaderTextExporter" in sp.read_text() and prior.cdraw.exported_shader_identity(raw.decode())==prior.cdraw.exported_shader_identity(sp.read_text()),"draw_candidate_commitment")
    sb=read(scene,d.fanout.MAX_FILE);sblob=blob(scene,rk,"OriginalScene",".unity",max(d.fanout.MAX_FILE,len(sb)));need(bundle.digest(sb)==sblob["sha256"],"D_scene_extent_drift");del sb
    skeys=((23,q["scene"],q["renderer"]),(33,q["scene"],q["filter"]),(21,*q["material"]),(43,*q["mesh"]))
    fields=("first_byte","index_count","topology","base_vertex","first_vertex","vertex_count")
    spec=dict(run_id=a.run_id,renderer_id=str(rk[1]),filter_id=str(fk[1]),owner_id=str(owner[1]),candidate_sha=bundle.digest(raw),property_count=16,
              vertex_count=n,vertex_bytes=vb,vertex_sha=vs,index_bytes=ib,index_sha=ins,index_format=geo["index_format"],mesh_stride=vb//n,
              mesh=blob(gp,xk,"OriginalMesh",".asset",64*1024**2),scene=sblob,shader=blob(sp,sk,"OriginalShader",".shader"),target_slot=slot,
              submeshes=[dict(zip(fields,x,strict=True)) for x in plan["submesh_ranges"]],**prior.draw.source_context(src.file,skeys))
    textures={};materials=[];counts=Counter();pixels=Counter();total=0
    for i,(k,mk) in enumerate(zip(refs,mks,strict=True)):
        out.update(phase="last_draw_material",material_ordinal=i)
        path=ix[mk[0]][0];link=docs[mk][1];original=src.obj(k,"Material").read_typetree()
        need(path.suffix==".mat","last_draw_material")
        values=d.candidate.value_observations(original,d.candidate.typed_material(probe.document(path,mk[1],21)))
        saved=sorted(graph.keywords(original));need(saved==sorted(graph.keywords(link)) and all(x["status"]=="MATCH" for x in values.values()),"last_draw_material")
        if i==slot:
            need(src.resolve(k[0],original["m_Shader"])==shader and graph.actual_key(link["m_Shader"],mk[0])==sk,"D_graph_identity");extra={}
        else:extra=engine_spec(table,src,k,mk,original,link,w)
        ds=[x for x in old.material_slots(a.project,path.relative_to(a.project)) if x[:2]==(mk[1],mk[0])]
        need(len(ds)==1,"last_draw_material");doc=ds[0]
        orig=d.normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"]);need(len(orig)==len(doc[2])==9 and set(orig)=={z for z,_ in doc[2]},"last_draw_material")
        ti=probe.file_index(a.project,{p[1] for _,(p,_) in doc[2] if p[0]});slots=[]
        for j,(name,(pp,uv)) in enumerate(doc[2]):
            (of,pid),su=orig[name];need(uv is not None and su is not None and len(uv)==len(su)==4 and all(math.isfinite(x) for x in (*uv,*su)) and all(abs(x-y)<=1e-6 for x,y in zip(uv,su)) and bool(pid)==bool(pp[0]),"last_draw_texture")
            s=dict(name=name,uv=list(uv),is_null=not pp[0],texture_index=-1)
            if not pp[0]:need(of==pid==0 and pp==(0,d.reg.ZERO,0),"last_draw_texture");counts["null"]+=1
            else:
                _,tr=old.category(pp,ptr,guid);need(tr is not None and tr["class_id"]==28 and tr["exportable"] and old.prove_slot(src,mats,doc,j,tr,pp),"last_draw_texture")
                tk=old.row_source(tr);tp,meta=ti[pp[1]]
                need(pp[0]==2800000 and pp[2]==3 and tp.suffix.lower()==".png" and d.reg.is_texture(tp,meta,pp[0]),"last_draw_texture")
                if pp not in textures:
                    total+=tp.stat().st_size+tp.with_name(tp.name+".meta").stat().st_size;need(total<=256*1024**2,"draw_texture_extent")
                    stree=src.obj(tk,"Texture2D").read_typetree(check_read=False);shape=d.imp.desc(stree,28)
                    obs=probe.texture_check(src,tk,tp,meta,pp[0],pp[2],semantic_observation=True)["source_declared_export_semantics"]["status"]
                    _,srgb=prior.extra.srgb(meta);need(obs in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH") and srgb in (0,1) and srgb==stree["m_ColorSpace"],"last_draw_texture")
                    pixels[obs]+=1;textures[pp]=dict(index=len(textures),**blob(tp,(pp[1],pp[0]),"Texture%d"%len(textures),".png"),**shape,srgb=bool(srgb))
                s["texture_index"]=textures[pp]["index"];counts["nonnull"]+=1
            slots.append(s)
        nn=sum(not z["is_null"] for z in slots);materials.append(dict(material=blob(path,mk,"Material%d"%i,".mat"),target=i==slot,saved_keywords=saved,slots=slots,nonnull_slots=nn,**extra))
    need(len(materials)==3 and sum(x["nonnull_slots"] for x in materials if not x["target"])==5 and counts["null"]+counts["nonnull"]==27,"last_draw_material")
    out.update(phase="last_draw_lod",saved_slots=27,nonnull_slots=counts["nonnull"],null_slots=counts["null"])
    spec.update(materials=materials,textures=list(textures.values()),nonnull_slots=counts["nonnull"]);(priv/"scene.json").write_bytes(bundle.packed(spec));(priv/"candidate.shader").write_bytes(raw)
    lod=vis.contract(a,q,src,t,priv)
    (a.private/"cases.json").write_bytes(bundle.packed(dict(run_id=a.run_id,folders=["multi"],D_report_sha=st["report_sha"])))
    (ed/"MipImportValidation.cs").write_bytes(Path(__file__).with_name("Wm01DLastMultiDraw.cs").read_bytes())
    for rel,data in {"Packages/manifest.json":b'{"dependencies":{}}\n',"ProjectSettings/ProjectVersion.txt":b"m_EditorVersion: 2021.3.45f2\n","ProjectSettings/ProjectSettings.asset":b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: WM01\n  productName: DMultiDraw\n  m_ActiveColorSpace: 1\n"}.items():
        dest=a.unity_project/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    need(d.batch.inventory.inventory(a.project)==before and d.large.stage_inventory(a,src)==inv,"D_source_inventory")
    out.update(status=PRE,phase="complete",exact_ordered_material_edges=3,source_submeshes=3,engine_database_keys_exact=2,saved_slots=27,nonnull_slots=counts["nonnull"],null_slots=counts["null"],distinct_textures=len(textures),source_top_semantics=dict(pixels),original_source_export_unchanged=True,previous_four_material_draws_not_repeated=True,**lod)

def verify(a,out):
    history();r=old.load(a.D_verify);st=old.load(a.bundle_private/"wm01-D-stage.json");c=old.load(a.bundle_private/"wm01-stage.json")
    cfg=old.load(a.private/"cases.json");q=a.private/"multi";s=old.load(q/"scene.json")
    need(r["status"]==d.PASS and r["same_run_distinct_android_bundle_admission_verified"] and cfg["folders"]==["multi"] and cfg["run_id"]==st["run_id"]==c["run_id"]==s["run_id"]==a.run_id and cfg["D_report_sha"]==st["report_sha"] and s["candidate_sha"]==c["shader_sha"]==d.imp.digest(q/"candidate.shader"),"D_draw_fresh_android")
    need((a.private/"editor-output-private").read_text().strip()==a.run_id,"D_draw_editor_guard")
    child=(a.private/"editor-exit-code").read_text().strip();out["editor_exit"]=int(child) if child.isdecimal() and len(child)<=3 else None
    blobs=[s[k] for k in ("scene","mesh","shader")]+[x["material"] for x in s["materials"]]+s["textures"]
    disk=all(d.imp.digest(a.unity_project/x["asset_path"])==x["sha256"] and d.imp.digest(Path(str(a.unity_project/x["asset_path"])+".meta"))==x["meta_sha256"] and d.imp.digest(q/x["blob"])==x["sha256"] and d.imp.digest(q/x["meta_blob"])==x["meta_sha256"] for x in blobs)
    out["original_asset_bytes_exact_after"]=disk;need(disk,"last_draw_rollback")
    e=old.load(q/"receipt.json");out["editor_failure"]=e.get("failure_category") if e.get("failure_category") in prior.FAIL_TYPES else None
    need(e["run_id"]==a.run_id and e["private_guard"] and e["backend"]=="Vulkan" and e["unity_version"]=="2021.3.45f2","D_draw_receipt")
    rows=e["rows"];out["editor_rows"]=len(rows);out["runtime_dependency_observations"]=[dict(state=x["state"],ordered_materials_exact=x["ordered_materials_exact"],engine_shaders_exact=x["engine_shaders_exact"],captures=x["captures"],shader_errors=x["shader_errors"]) for x in rows]
    need(child=="0" and e["status"]=="OBSERVED" and e["rollback_files_exact"] and [x["state"] for x in rows]==["A","B","A2"],"last_draw_phase")
    need(all(all(x[k] is True for k in prior.FLAGS+("lod_source_exact","lod_unchanged","quality_unchanged")) and x["captures"]==24 and x["shader_errors"]==0 and x["ordered_materials_exact"]==3 and x["engine_shaders_exact"]==2 and len(x["visibility"])==8 for x in rows) and rows[1]["api_nonnull_slots_exact"]==s["nonnull_slots"],"last_draw_runtime_dependencies")
    need(all(rows[0]["visibility"]==x["visibility"] for x in rows[1:]),"visibility_camera_scope")
    m=[prior.cdraw.metrics(q,v) for v in range(8)];out["views"]=m;out["actual_capture_count"]=72
    visible=[v for v in m if v["A"]["contribution"]>0 and v["B"]["contribution"]>0]
    delta=[v for v in visible if v["shader_changed_pixels"]>0 and v["B"]["error_magenta_like"]==0]
    out.update(visible_views=len(visible),changed_views=len(delta),chromatic_increase_views=sum(v["B"]["chromatic"]>v["A"]["chromatic"] for v in delta),
               original_ordered_three_materials_runtime_verified=True,engine_shader_runtime_name_and_property_layout_verified=2,engine_program_equivalence_verified=False,submesh_pixel_attribution_verified=False,previous_four_material_draws_not_repeated=True)
    need(bool(delta),"last_draw_visible_delta")
    out.update(status=PASS,phase="complete",new_original_renderer_diagnostic_draws=1)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan-private","bundle-private","D-receipt","D-verify","private","unity-project","out","engine-db","engine-reader"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_game_runtime_verified=False,android_device=False,production=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False,full_scene_dependency_closure_verified=False,engine_program_equivalence_verified=False,submesh_pixel_attribution_verified=False)
    try:
        with (a.out.parent/("wm01-D-last-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_D_LAST_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
