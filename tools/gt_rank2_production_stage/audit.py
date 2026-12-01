"""Install the accepted original rank2 shader and private production route contract.
The exact source/export consumer gate is the same as postvendor A/B/A.
No original payload or path identity is published; no player or Editor is run.
"""
import argparse,contextlib,hashlib,json,tempfile
from pathlib import Path
from tools.gt_rank2_postvendor_admission import audit as p
from tools.gt_distinct_rank_android_bundle import audit as bundle
from scripts.gt_next23b_unity_receipt import read_snapshot,strict_json,MAX_RECEIPT_BYTES
from scripts.gt_install_recovered_model_shader import install
from scripts.b45_install_original_blur import check_safe_ancestors

ROOT=Path(__file__).resolve().parents[2]
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46617538901.json")
need=p.need
STATUS="STAGED_RANK2_PRODUCTION_SOURCE_CONTRACT"
def history():
    admitted=p.history()
    h=strict_json(read_snapshot(HISTORY,MAX_RECEIPT_BYTES));r=h["actual_report"]
    need(h["run"]==46617538901 and h["head"]=="64e16351d49f1b0c1600d7a5249ea68fdda37650"
         and h["conclusion"]==h["runner_guard_conclusion"]==h["documentation_plan_guard_conclusion"]=="success"
         and h["controls_passed"]==7 and r["status"]==p.STATUS
         and all(r[k] is True for k in ("admitted_candidate_byte_identity_exact","admitted_shader_temporary_install",
             "all_other_assets_exact","rollback_all_assets_and_fanout_exact","shader_guid_preserved",
             "same_export_instance_verified","source_export_membership_exact","unrelated_dummy_groups_exact"))
         and (r["source_materials"],r["exact_texture_targets"],r["exact_source_texenv_slots"],
             r["exact_typed_texture_links"],r["preserved_additional_consumer_edges"],r["same_export_exact_active_slots"],
             r["affected_renderer_slots"])==(14,42,56,57,15,92,254)
         and r["integration_install_performed"] is False,"postvendor_history")
    return admitted

def split_native(w,mesh,components):
    """Keep original combined production W1 intact; derive typed views only."""
    for t in (w,mesh,components):
        need(t.get("schema_version")==1 and type(t.get("export_instance")) is str
             and len(t["export_instance"])==32 and t["export_instance"]==w["export_instance"],"native_trace_instance")
    need(type(w.get("objects")) is list and type(mesh.get("meshes")) is list and
         type(components.get("components")) is list,"native_trace_schema")
    head={"schema_version":1,"export_instance":w["export_instance"]}
    wt=[x for x in w["objects"] if x.get("class_id") in (21,48)]
    bt=[x for x in w["objects"] if x.get("class_id")==28]
    rt=[x for x in components["components"] if x.get("class_id") in (23,33) and x.get("exportable") is True]
    rt.extend(dict(x,class_id=43) for x in mesh["meshes"] if x.get("exportable") is True)
    views=tuple(dict(head,objects=x) for x in (wt,bt,rt))
    p.exp.trace_contract.check(*views)
    return views

def trace_views(a):
    w=strict_json(read_snapshot(a.w1,128*1024**2))
    if a.native_mesh_trace is not None or a.native_components is not None:
        need(a.native_mesh_trace is not None and a.native_components is not None
             and a.b02 is None and a.renderer_trace is None,"native_trace_schema")
        return split_native(w,strict_json(read_snapshot(a.native_mesh_trace,128*1024**2)),
                            strict_json(read_snapshot(a.native_components,128*1024**2)))
    need(a.b02 is not None and a.renderer_trace is not None,"native_trace_schema")
    b,rt=[strict_json(read_snapshot(x,128*1024**2)) for x in (a.b02,a.renderer_trace)]
    p.exp.trace_contract.check(w,b,rt)
    return w,b,rt

def contract(src,raw,spec,guid):
    keys=bundle.route_rows(src["routes"])
    actual=[dict(passType=x["mode"],variants=x["variants"]) for x in spec]
    engine=bundle.bind(src,raw,actual)
    bundle.serialized_admission.exact_serialized_keys(src,bundle.route_sets(keys),engine["filter_passes"])
    need(bundle.digest(raw)==bundle.DIAGNOSTIC_SHA,"admitted_candidate_identity")
    eng=bundle.packed(engine)
    need(type(guid) is str and len(guid)==32 and all(c in "0123456789abcdef" for c in guid) and guid!="0"*32,"shader_identity")
    config=dict(schema=1,shader_guid=guid,candidate_sha256=bundle.digest(raw),engine_manifest_sha256=bundle.digest(eng),
        source_manifest_sha256=engine["source_manifest_sha256"],admission_run=46615723314)
    return bundle.packed(config),eng

def stage_files(project,config,engine):
    root=project/"GTPrivateRank2"
    editor=project/"Assets/Editor/RaftAndroid"
    names={root/"config.json":config,root/"engine.json":engine,
           editor/"Rank2ProductionScope.cs":(ROOT/"android-port/Editor/Rank2ProductionScope.cs").read_bytes(),
           editor/"Rank2BundleCompilerFilter.cs":(ROOT/"tools/gt_distinct_rank_android_bundle/Rank2BundleCompilerFilter.cs").read_bytes()}
    need(not root.exists() and not root.is_symlink(),"private_contract_exists")
    for path in names:
        need(not path.exists() and not path.is_symlink() and not any(x.is_symlink() for x in path.parents),"private_contract_exists")
    created=[]
    try:
        for path,data in names.items():
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as f:
                created.append(path);f.write(data)
            need(path.read_bytes()==data,"production_contract_write")
    except BaseException:
        for path in reversed(created):path.unlink(missing_ok=True)
        raise
    return names

def run(a,out):
    out["phase"]="prior_admission";receipt=history()
    a.project=check_safe_ancestors(a.project);a.backup=check_safe_ancestors(a.backup)
    need(a.project.is_dir() and a.project.name=="ExportedProject" and not a.backup.exists()
         and not a.backup.is_relative_to(a.project),"private_export_required")
    out["phase"]="source_population"
    src,sh,mat,tree,rows,source_docs,targets,known,plans,recomputed=p.shared.population(a,acquire=False)
    if a.plan is not None:
        pre=json.loads(a.pre_receipt.read_text());plan=json.loads(a.plan.read_text())
        need(pre["status"]==p.shared.PRE and pre["source_targets"]==42 and plan==recomputed,"source_stage_identity")
    out["phase"]="fresh_same_export_consumer_join"
    w,b,rt=trace_views(a)
    mt=p.graph.trace_map(w,{21,48});tx=p.graph.trace_map(b,{28})
    sf,sg,kind=mt[(48,*sh)];need(sf==4800000 and kind=="3","shader_identity")
    # Use the reviewed exact native graph check, with only the typed views
    # derived from this export. No count-only join.
    from types import SimpleNamespace
    with tempfile.TemporaryDirectory(prefix="gt-rank2-typed-views-",dir=a.out.parent) as tmp:
        paths=[]
        for i,v in enumerate((w,b,rt)):
            path=Path(tmp)/str(i);path.write_bytes(bundle.packed(v));paths.append(path)
        mapped,mk,sg2,_,_=p.exp.check_trace(SimpleNamespace(w1=paths[0],b02=paths[1],renderer_trace=paths[2],project=a.project),sh,mat,rows,tree,out)
    need(sg==sg2 and len(mapped)==92,"renderer_trace_identity")
    files,_=p.fanout.registry.physical_entries(a.project/"Assets")
    docs=p.scope.shader_materials(a.project,files,sg)
    need(len(docs)==14 and mk in docs,"material_census")
    linked,approved,mats,exact,errors=p.shared.identities(docs,src,sh,mt,tx,known,source_docs,targets)
    need(exact and errors==0,"same_export_identity_join")
    idx=p.resources.file_index(a.project,{v[0] for v in linked.values()}|{sg})
    need(len(idx)==43 and idx[sg][0].suffix==".shader" and all(idx[v[0]][0].suffix.lower()==".png" for v in linked.values()),"export_storage")
    colors=0
    for k,(g,fid) in linked.items():
        t=src.obj(k,"Texture2D").read_typetree(check_read=False)
        _,value=p.extra.srgb(idx[g][1]);colors+=int(value is not None and value==t.get("m_ColorSpace") and value in (0,1))
    need(colors==42,"source_color_space")
    refs,snapshot=p.extra.audit_refs(files,{v[0]:idx[v[0]][0] for v in linked.values()},approved,docs,src,mt,tx,linked)
    p.consumer_scope(refs)
    out.update(source_materials=14,exact_source_texenv_slots=56,exact_texture_targets=42,exact_srgb_importers=42,
        exact_typed_texture_links=57,preserved_additional_consumer_edges=15,original_png_guids_retained=True,
        original_export_files_protected=len(snapshot),original_export_bytes_protected=refs["physical_bytes_scanned"],
        source_export_membership_exact=True)
    out["phase"]="admitted_candidate_regeneration"
    with tempfile.TemporaryDirectory(prefix="gt-rank2-production-",dir=a.out.parent) as tmp:
        raw,spec=p.adm.recover(a,sh,src.file,Path(tmp),out)
    parsed=src.obj(sh,"Shader").read_typetree()["m_ParsedForm"]
    source=dict(zip2=bundle.ZIP2_SHA,owner=sh[0],path_id=sh[1],owner_sha256=bundle.SHADER_OWNERS[sh[0]][1],
        routes=p.scope.source_routes(src,sh),keyword_names=list(parsed["m_KeywordNames"]),keyword_flags=list(parsed["m_KeywordFlags"]))
    config,engine=contract(source,raw,spec,sg)
    out["phase"]="exact_source_install"
    target=idx[sg][0];old=target.read_bytes();need(p.digest(old)==snapshot[target],"admitted_candidate_identity")
    p.check_snapshot(a.project,snapshot)
    before,groups=p.fanout.scan(a.project)
    created={}
    try:
        result=install(a.project,w,sh,raw,receipt,a.backup)
        need(result=={"original_export_guid_preserved":True,"vulkan_routes_installed":33}
             and (a.backup/"original.shader").read_bytes()==old,"shader_install_receipt")
        p.check_snapshot(a.project,snapshot,(target,p.digest(raw)))
        after,newgroups=p.fanout.scan(a.project)
        group=p.fanout_delta(before,groups,after,newgroups,sg)
        created=stage_files(a.project,config,engine)
        out.update(status=STATUS,phase="complete",admitted_candidate_byte_identity_exact=True,
            original_shader_installed_in_private_export=True,shader_guid_preserved=True,all_other_original_assets_exact=True,
            affected_material_documents=group["material_documents"],affected_renderer_slots=group["renderer_slots"],
            affected_scene_slots=group["scene_slots"],affected_prefab_slots=group["prefab_slots"],
            private_production_contract_staged=True,production_filter_source_staged=True,
            generated_files=len(created),engine_route_pairs=33,source_shader_install_staged=True)
    except BaseException:
        for path in reversed(list(created)):path.unlink(missing_ok=True)
        if target.read_bytes()!=old:p.candidate.replace_bytes(target,old)
        p.check_snapshot(a.project,snapshot)
        raise

SAFE=p.SAFE|{"postvendor_history","native_trace_instance","native_trace_schema","private_contract_exists","production_contract_write"}
def main():
    p0=argparse.ArgumentParser()
    for k in ("original","manifest","project","w1","backup","out"):
        p0.add_argument("--"+k,type=Path,required=True)
    for k in ("b02","renderer-trace","native-mesh-trace","native-components","plan","pre-receipt"):
        p0.add_argument("--"+k,type=Path)
    a=p0.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",production=False,android_device=False,XAPK=False,
        integration_install_performed=False,original_game_runtime_verified=False,white_mesh_repair_verified=False,
        native_texture_install_performed=False,production_filter_editor_verified=False,original_payload_exported=False,
        original_identifiers_exported=False,binary_or_runtime_reference_closure_verified=False)
    try:
        with (a.out.parent/"gt-rank2-production-stage-private.log").open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,out)
    except Exception as e:
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("GT_RANK2_PRODUCTION_STAGE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
