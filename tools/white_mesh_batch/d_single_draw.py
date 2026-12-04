"""D original single-material draw expansion; private assets only.

The previous C source material is excluded. The one multi-material graph is
explicitly deferred until all unrelated dependencies can be authenticated.
The actual renderer and its saved material/mesh are never reassigned.
"""
import argparse,contextlib,json,math,shutil
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import active_scene_five_materials as d
from tools.white_mesh_batch import active_scene_native_mip as native
from tools.white_mesh_batch import active_scene_shader_draw as cdraw
from tools.white_mesh_batch import d_draw_slot_contract as contract

old,probe,graph,bundle,imp=d.old,d.probe,d.graph,d.bundle,d.imp
draw,extra=cdraw.draw,cdraw.extra
need=d.need
PRE="PREPARED_WM01_D_SINGLE_MATERIAL_DRAW"
PASS="OBSERVED_WM01_D_SINGLE_MATERIAL_DRAW_ABA"
SAFE=set(d.SAFE)|set(cdraw.SAFE)|{"D_draw_plan","D_draw_target_population","D_draw_source_texture","D_draw_source_texture_srgb","D_draw_stage_scope","D_draw_source_commitment","D_draw_no_admitted_cases","D_draw_editor_guard","D_draw_receipt","D_draw_disk","D_draw_population","D_draw_phase_flags","D_draw_partial","D_draw_fresh_android","D_draw_no_visible_contribution","draw_ordered_edges","draw_null_or_untyped_edge","draw_target_slot_not_unique","draw_slot_submesh_count","draw_mesh_descriptor","draw_index_extent","draw_submesh_descriptor_drift","draw_submesh_extent","draw_overlapping_index_ranges","source_mesh_drift","mesh_descriptor","blob_extent","source_world_degenerate","source_scene_graph","source_hierarchy_inactive"}
FLAGS=("scene_identity","renderer_identity","filter_identity","owner_identity","natural_active","world_exact","layer_exact","mesh_identity","mesh_bytes_exact","material_identity","shader_identity","shader_supported","keywords_exact","texture_shapes_exact","saved_slots_exact","saved_uv_exact","links_unassigned","component_restored","isolation_restored","disk_exact","forward_path")
FAIL_TYPES={"InvalidOperationException","IOException","ArgumentException","UnityException","NullReferenceException","MissingReferenceException","FileNotFoundException","IndexOutOfRangeException"}
def reason(exc):
    return str(exc) if str(exc) in SAFE else "private_failure"

def select(p,c):
    previous=tuple(c["candidate"]["material"])
    rows=p["selected"]
    need(len(rows)==5 and len({tuple(q["material"]) for q in rows})==5 and
         sum(len(q["material_refs"])!=1 for q in rows)==1 and
         sum(tuple(q["material"])==previous and len(q["material_refs"])==1 for q in rows)==1,"D_draw_target_population")
    chosen=[q for q in rows if tuple(q["material"])!=previous and len(q["material_refs"])==1]
    need(len(chosen)==3,"D_draw_target_population")
    return sorted(chosen,key=lambda q:tuple(q["material"]))

def stage_one(a,q,src,w,ptr,guid,mats,rt,mt,scene_read,priv,raw,shader):
    refs=d.source_graph(src,q)
    skeys=((23,q["scene"],q["renderer"]),(33,q["scene"],q["filter"]),(21,*q["material"]),(43,*q["mesh"]))
    rk,fk,xk=[rt[k] for k in (skeys[0],skeys[1],skeys[3])]
    mk=mt[skeys[2]];sk=mt[(48,*shader)]
    wanted=defaultdict(set)
    for g,f in (rk,fk,mk,xk):wanted[g].add(f)
    docs=graph.actual_docs(a.project,wanted,scene_snapshot=scene_read)
    need(all(k in docs and docs[k][0]==cl for k,cl in ((rk,23),(fk,33),(mk,21),(xk,43))),"D_graph_identity")
    rd,fd,md=[docs[k][1] for k in (rk,fk,mk)]
    graph.check_links(rd,fd,md,rk[0],fk[0],mk,sk,xk)
    owner=graph.actual_key(rd["m_GameObject"],rk[0])
    need(rk[0]==fk[0]==owner[0] and owner==graph.actual_key(fd["m_GameObject"],fk[0]),"D_graph_identity")
    ix=probe.file_index(a.project,{k[0] for k in (rk,fk,mk,xk,sk)})
    paths={k:ix[k[0]][0] for k in (rk,mk,xk,sk)}
    need(paths[rk].suffix==".unity" and paths[xk].suffix==".asset" and paths[mk].suffix==".mat" and paths[sk].suffix==".shader","D_graph_identity")
    need("DummyShaderTextExporter" in paths[sk].read_text() and cdraw.exported_shader_identity(raw.decode())==cdraw.exported_shader_identity(paths[sk].read_text()),"draw_candidate_commitment")
    original=src.obj(tuple(q["material"]),"Material").read_typetree()
    need(src.resolve(q["material"][0],original["m_Shader"])==shader,"D_graph_identity")
    values=d.candidate.value_observations(original,d.candidate.typed_material(probe.document(paths[mk],mk[1],21)))
    saved=sorted(graph.keywords(original))
    need(all(v["status"]=="MATCH" for v in values.values()) and saved==sorted(graph.keywords(md)),"draw_material_values")
    ds=[x for x in old.material_slots(a.project,paths[mk].relative_to(a.project)) if x[:2]==(mk[1],mk[0])]
    need(len(ds)==1,"draw_material_slot_population");doc=ds[0]
    orig=d.normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"])
    need(0<len(doc[2])<=64 and len(doc[2])==len(orig)==len({name for name,_ in doc[2]}) and {name for name,_ in doc[2]}==set(orig),"draw_material_slot_population")
    nonnull=[p for _,(p,uv) in doc[2] if p[0]]
    need(bool(nonnull),"draw_material_slot_population")
    ti=probe.file_index(a.project,{pp[1] for pp in nonnull})
    need(len(ti)==len({pp[1] for pp in nonnull}),"draw_texture_pointer")
    spec=draw.mesh_spec(SimpleNamespace(private=priv,original=a.original,manifest=a.manifest),src.file,skeys,xk,paths[xk])
    # Same exact C geometry admission, plus ordered-slot guard.
    geo=d.geo.source_geometry(src.obj(tuple(q["mesh"]),"Mesh").read_typetree(),a.original/"Raft_Data",d.zip2.manifest(a.manifest.parent),set())
    exp=d.geo.export_geometry(paths[xk],xk[1])
    contract.plan(refs,[tuple(q["material"])],q["material_slot"],geo["submesh_ranges"],exp["submesh_ranges"],geo["index_format"],spec["index_bytes"],spec["vertex_count"])
    spec["mesh"]["asset_path"]="Assets/WM01/"+xk[0]+".asset"
    spec.update(run_id=a.run_id,renderer_id=str(rk[1]),filter_id=str(fk[1]),owner_id=str(owner[1]),saved_keywords=saved,property_count=16,candidate_sha=bundle.digest(raw),nonnull_slots=len(nonnull),**draw.source_context(src.file,skeys))
    def blob(path,key,label,ext,limit=128*1024**2):
        return draw.private_blob(priv,path,"Assets/WM01/"+key[0]+ext,key[0],key[1],label,limit)
    # The sole large scene was already admitted by exact trace + SHA reader.
    scene_bytes=scene_read(paths[rk],d.fanout.MAX_FILE)
    spec["scene"]=blob(paths[rk],rk,"OriginalScene",".unity",max(d.fanout.MAX_FILE,len(scene_bytes)))
    need(bundle.digest(scene_bytes)==spec["scene"]["sha256"],"D_scene_extent_drift")
    del scene_bytes
    spec["material"]=blob(paths[mk],mk,"OriginalMaterial",".mat")
    spec["shader"]=blob(paths[sk],sk,"OriginalShader",".shader")
    (priv/"candidate.shader").write_bytes(raw)
    textures={};slots=[];observations=Counter();total=0
    for i,(name,(pp,uv)) in enumerate(doc[2]):
        (_,pid),source_uv=orig[name]
        need(uv is not None and source_uv is not None and len(uv)==len(source_uv)==4 and
             all(math.isfinite(x) for x in (*uv,*source_uv)) and all(abs(x-y)<=1e-6 for x,y in zip(uv,source_uv)) and
             bool(pid)==bool(pp[0]),"draw_texture_pointer")
        slot=dict(name=name,uv=list(uv),is_null=not pp[0],texture_index=-1)
        if pp[0]:
            _,tr=old.category(pp,ptr,guid)
            need(tr is not None and tr["class_id"]==28 and tr["exportable"] and old.prove_slot(src,mats,doc,i,tr,pp),"draw_texture_pointer")
            key=old.row_source(tr);path,meta=ti[pp[1]]
            need(pp[0]==2800000 and pp[2]==3 and path.suffix.lower()==".png" and d.reg.is_texture(path,meta,pp[0]),"draw_texture_pointer")
            if pp not in textures:
                total+=path.stat().st_size+path.with_name(path.name+".meta").stat().st_size
                need(total<=256*1024**2,"draw_texture_extent")
                st=src.obj(key,"Texture2D").read_typetree(check_read=False);shape=imp.desc(st,28)
                obs=probe.texture_check(src,key,path,meta,pp[0],pp[2],semantic_observation=True)["source_declared_export_semantics"]["status"]
                need(obs in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH"),"D_draw_source_texture")
                observations[obs]+=1
                _,srgb=extra.srgb(meta)
                need(srgb in (0,1) and st.get("m_ColorSpace")==srgb,"D_draw_source_texture_srgb")
                textures[pp]=dict(index=len(textures),**blob(path,(pp[1],pp[0]),"Texture%d"%len(textures),".png"),**shape,srgb=bool(srgb))
            slot["texture_index"]=textures[pp]["index"]
        slots.append(slot)
    spec.update(textures=list(textures.values()),slots=slots)
    (priv/"scene.json").write_bytes(bundle.packed(spec))
    return {"saved_slots":len(slots),"nonnull_slots":len(nonnull),"distinct_textures":len(textures),"source_top_semantics":dict(observations)}

def stage(a,out,*,case_filter=None,case_hook=None,editor_name="Wm01DSingleMaterialDraw.cs"):
    native.history()
    r=old.load(a.D_receipt);p=old.load(a.plan_private/"d-plan.json");c=old.load(a.plan_private/"c-plan.json")
    st=old.load(a.bundle_private/"wm01-D-stage.json");sh=old.load(a.bundle_private/"wm01-stage.json")
    raw=(a.bundle_private/"candidate.shader").read_bytes()
    need(r["status"]==d.CHECKED and r["D_all_texture_top_semantics_exact"] and r["D_full_asset_and_fanout_rollback_exact"] and
         r["D_same_shader_material_texture_slot_census"]=={"extra_export_slots":0,"null_exact":16,"source_pointer_uv_typed":29}
         and p["run_id"]==c["run_id"]==st["run_id"]==sh["run_id"]==a.run_id
         and st["report_sha"]==bundle.digest(bundle.packed(r)) and st["shader_sha"]==p["candidate_sha"]==sh["shader_sha"]==bundle.digest(raw),"D_draw_source_commitment")
    src=d.candidate.Frozen(a);inv=d.large.stage_inventory(a,src)
    need(inv==dict(p["before"],**p["additions"]),"D_source_inventory")
    before=d.batch.inventory.inventory(a.project)
    w,ptr,guid,mats=d.large.indexes(a);t=old.load(a.renderer_trace);shader=tuple(p["shader"])
    need(t["export_instance"]==w["export_instance"]!=p["c_instance"],"D_export_instance")
    rkeys=set();mkeys={(48,*shader)}
    for q in p["selected"]:
        rkeys.update(((23,q["scene"],q["renderer"]),(33,q["scene"],q["filter"]),(43,*q["mesh"])))
        mkeys.update((21,*k) for k in q["material_refs"] if k is not None)
    rt=d.selected_trace(t,rkeys,w1=False,out=out,label="D_draw_renderer_trace")
    mt=d.selected_trace(w,mkeys,w1=True,out=out,label="D_draw_material_trace")
    read=d.admitted_scene_reader(a,out,rt,d.fanout_preflight(a,out))
    targets=select(p,c);need(not a.private.exists() and not a.unity_project.exists(),"D_draw_stage_scope")
    a.private.mkdir(mode=0o700);ed=a.unity_project/"Assets/Editor";ed.mkdir(parents=True)
    folders=[];rows=[];out["stage_cases"]=rows
    for i,q in enumerate(targets):
        if case_filter is not None and i not in case_filter:continue
        name=f"case{i}";priv=a.private/name;priv.mkdir(mode=0o700)
        try:
            x=stage_one(a,q,src,w,ptr,guid,mats,rt,mt,read,priv,raw,shader)
            if case_hook is not None:x.update(case_hook(a,q,src,t,priv))
            rows.append(dict(case=i,status="ADMITTED",**x));folders.append(name)
        except Exception as exc:
            rows.append(dict(case=i,status="BLOCKED",reason=reason(exc),failure_type=type(exc).__name__))
            shutil.rmtree(priv)
    out.update(previous_material_excluded=1,multi_material_graph_deferred=1,new_single_material_targets=3,staged_cases=len(folders))
    need(d.batch.inventory.inventory(a.project)==before and d.large.stage_inventory(a,src)==inv,"D_source_inventory")
    out["original_source_and_export_unchanged"]=True
    need(bool(folders),"D_draw_no_admitted_cases")
    (a.private/"cases.json").write_bytes(bundle.packed(dict(run_id=a.run_id,folders=folders,D_report_sha=st["report_sha"])))
    (ed/"MipImportValidation.cs").write_bytes(Path(__file__).with_name(editor_name).read_bytes())
    for rel,data in {"Packages/manifest.json":b'{"dependencies":{}}\n',"ProjectSettings/ProjectVersion.txt":b"m_EditorVersion: 2021.3.45f2\n","ProjectSettings/ProjectSettings.asset":b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: WM01\n  productName: DDraw\n  m_ActiveColorSpace: 1\n"}.items():
        dest=a.unity_project/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    out.update(status=PRE,phase="complete")

def verify(a,out):
    native.history();r=old.load(a.D_verify);st=old.load(a.bundle_private/"wm01-D-stage.json")
    cfg=old.load(a.private/"cases.json");c=old.load(a.bundle_private/"wm01-stage.json")
    need(r["status"]==d.PASS and r["same_run_distinct_android_bundle_admission_verified"] is True and
         cfg["run_id"]==st["run_id"]==c["run_id"]==a.run_id and cfg["D_report_sha"]==st["report_sha"],"D_draw_fresh_android")
    need((a.private/"editor-output-private").read_text().strip()==a.run_id,"D_draw_editor_guard")
    child=(a.private/"editor-exit-code").read_text().strip()
    out["editor_exit"]=int(child) if child.isdecimal() and len(child)<=3 else None
    folders=cfg["folders"];need(1<=len(folders)<=3 and len(set(folders))==len(folders) and set(folders)<={"case0","case1","case2"},"D_draw_population")
    out["cases"]=[];passed=0;colors=0
    for name in folders:
        q=a.private/name;spec=old.load(q/"scene.json");row={"case":int(name[-1]),"status":"INCONCLUSIVE"};out["cases"].append(row)
        try:
            need(spec["run_id"]==a.run_id and spec["candidate_sha"]==c["shader_sha"]==imp.digest(q/"candidate.shader"),"D_draw_source_commitment")
            blobs=[spec[k] for k in ("scene","mesh","material","shader")]+spec["textures"]
            disk=all(imp.digest(a.unity_project/x["asset_path"])==x["sha256"] and imp.digest(Path(str(a.unity_project/x["asset_path"])+".meta"))==x["meta_sha256"] and imp.digest(q/x["blob"])==x["sha256"] and imp.digest(q/x["meta_blob"])==x["meta_sha256"] for x in blobs)
            row["original_asset_bytes_exact_after"]=disk;need(disk,"D_draw_disk")
            e=old.load(q/"receipt.json");row["editor_failure"]=e.get("failure_category") if e.get("failure_category") in FAIL_TYPES else None
            need(e["run_id"]==a.run_id and e["private_guard"] is True and e["backend"]=="Vulkan" and e["unity_version"]=="2021.3.45f2" and e["status"]=="OBSERVED" and e["rollback_files_exact"] is True,"D_draw_receipt")
            x=e["rows"];need([v["state"] for v in x]==["A","B","A2"],"D_draw_population")
            need(all(all(v[k] is True for k in FLAGS) and v["captures"]==6 and v["shader_errors"]==0 for v in x) and x[1]["api_nonnull_slots_exact"]==spec["nonnull_slots"],"D_draw_phase_flags")
            m=[cdraw.metrics(q,v) for v in range(2)]
            row["views"]=m
            need(any(v["A"]["contribution"]>0 and v["B"]["contribution"]>0 for v in m),"D_draw_no_visible_contribution")
            chromatic=any(v["B"]["chromatic"]>v["A"]["chromatic"] for v in m)
            row.update(status="OBSERVED",chromatic_increase=chromatic,frames=18,changed_pixels=sum(v["shader_changed_pixels"] for v in m),magenta_like_pixels=sum(v["B"]["error_magenta_like"] for v in m))
            passed+=1;colors+=chromatic
        except Exception as exc:
            row.update(reason=reason(exc),failure_type=type(exc).__name__)
    out.update(new_original_renderer_diagnostic_draws=passed,new_chromatic_increases=colors,actual_capture_count=18*passed,full_game_visual_parity_verified=False)
    need(child=="0" and passed==len(folders)==3,"D_draw_partial")
    out.update(status=PASS,phase="complete")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan-private","bundle-private","D-receipt","D-verify","private","unity-project","out"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_game_runtime_verified=False,android_device=False,production=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False,diagnostic_lighting_camera_only=True,full_scene_dependency_closure_verified=False)
    try:
        with (a.out.parent/("wm01-D-draw-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:
        out.update(status="INCONCLUSIVE",failure_reason=reason(exc),failure_type=type(exc).__name__)
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_D_DRAW_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
