"""Exact authorized export-derived slice; independently verify editor lifecycle.
Only anonymous safe aggregate receipts are written to runner temp. No Player.
"""
import argparse, hashlib, json, os, re
from pathlib import Path
from tools.gt_rank2_production_stage import audit as stage

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
HISTORY=ROOT/"clients/GT/sessions/20261129-top-material-engine-context/actual-46621548306.json"
CANDIDATE=stage.bundle.DIAGNOSTIC_SHA
FLAGS=("adapterMethodEntered","androidVulkanOnly","originalGuidExact","canaryPreloadExact",
       "scopePreloadExact","compilerCoverageVerified","scopePreloadRestored","scopeCollectionRemoved",
       "originalPreloadRestored","canaryRemoved","privateBundleCompiled")
PHASES=("guard","original_shader_import","canary_preload","scope_begin","private_bundle_compile",
        "scope_require_complete","scope_dispose","verified")
SCRIPTS={"Rank2ProductionScope.cs":ROOT/"tools/gt_rank2_production_stage/Rank2ProductionScope.cs",
         "Rank2BundleCompilerFilter.cs":ROOT/"tools/gt_distinct_rank_android_bundle/Rank2BundleCompilerFilter.cs",
         "Rank2AdapterEditorValidation.cs":HERE/"Rank2AdapterEditorValidation.cs"}
def need(ok,reason):
    if not ok: raise ValueError(reason)
def read(path,limit=64*1024**2):
    need(path.is_file() and not path.is_symlink() and all(not x.is_symlink() for x in path.parents),"unsafe_input")
    need(0<path.stat().st_size<=limit,"input_size")
    raw=path.read_bytes()
    need(len(raw)==path.stat().st_size,"input_changed")
    return raw
def digest(raw):return hashlib.sha256(raw).hexdigest()
def load(path):return stage.strict_json(read(path,16*1024**2))
def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:f.write(raw)
def stage_gate(row):
    need(row["status"]==stage.STATUS and row["phase"]=="complete","stage_status")
    need(all(row[k] is True for k in ("admitted_candidate_byte_identity_exact","same_export_instance_verified",
        "source_export_membership_exact","shader_guid_preserved","original_png_guids_retained",
        "private_production_contract_staged","all_other_original_assets_exact")),"stage_identity")
    need(tuple(row[k] for k in ("source_materials","exact_source_texenv_slots","exact_texture_targets",
         "exact_typed_texture_links","preserved_additional_consumer_edges","same_export_exact_active_slots",
         "affected_renderer_slots","engine_route_pairs","generated_files"))==(14,56,42,57,15,92,254,33,4),"stage_population")
    need(all(row[k] is False for k in ("production_filter_editor_verified","integration_install_performed",
        "native_texture_install_performed","production","android_device","XAPK","white_mesh_repair_verified")),"stage_scope")
def history():
    h=load(HISTORY)
    need(h["run"]==46621548306 and h["job"]==142552289676 and h["head"]=="6c58defff3edb4e91bcd43041d032ec05f71a429"
        and h["conclusion"]=="success" and h["controls_passed"]==9
        and h["corrected_adapter_head"]=="83c78b54bf59f8c20bf4d0cc1aea6e7698e18872"
        and h["corrected_adapter_guards"]["conclusion"]=="success","history")
    stage_gate(h["actual_report"])
def shader_input(source,guid):
    # file_index returns (physical target Path, normalized meta TEXT),
    # not (target Path, meta Path). Keep the original adjacent bytes intact.
    idx=stage.p.resources.file_index(source,{guid})
    need(set(idx)=={guid},"shader_identity")
    shader,indexed_meta=idx[guid]
    need(isinstance(shader,Path) and shader.suffix==".shader" and isinstance(indexed_meta,str)
        and shader.is_relative_to(source/"Assets"),"shader_storage")
    meta=shader.with_name(shader.name+".meta")
    raw,metaraw=read(shader),read(meta,4*1024**2)
    normalized=metaraw.decode("utf-8-sig").replace("\r\n","\n")
    need(normalized==indexed_meta,"shader_meta_index_drift")
    actual_guid,folder=stage.p.fanout.registry.meta_identity(normalized)
    need(actual_guid==guid and not folder,"shader_commitment")
    return raw,metaraw
def prepare(a,out):
    history();stage_gate(load(a.stage_receipt))
    source=stage.check_safe_ancestors(a.source)
    need(source.name=="ExportedProject" and source.is_dir() and not a.project.exists() and not a.private.exists(),"fresh_slice")
    config=read(source/"GTPrivateRank2/config.json")
    engine=read(source/"GTPrivateRank2/engine.json")
    cfg=stage.strict_json(config)
    need(cfg["schema"]==1 and cfg["admission_run"]==46615723314 and cfg["candidate_sha256"]==CANDIDATE
        and cfg["engine_manifest_sha256"]==digest(engine) and re.fullmatch("[0-9a-f]{32}",cfg["shader_guid"]),"contract")
    raw,metaraw=shader_input(source,cfg["shader_guid"])
    need(digest(raw)==CANDIDATE,"shader_commitment")
    os.umask(0o077)
    a.project.mkdir();a.private.mkdir()
    write(a.private/"original.shader",raw);write(a.private/"original.shader.meta",metaraw)
    write(a.project/"GTPrivateRank2/config.json",config);write(a.project/"GTPrivateRank2/engine.json",engine)
    for name,origin in SCRIPTS.items():
        code=read(origin)
        if name!="Rank2AdapterEditorValidation.cs":
            need(code==read(source/"Assets/Editor/RaftAndroid"/name),"adapter_staged_source_changed")
        write(a.project/"Assets/Editor"/name,code)
    write(a.project/"Packages/manifest.json",b'{"dependencies":{}}\n')
    write(a.project/"ProjectSettings/ProjectVersion.txt",b"m_EditorVersion: 2021.3.45f2\n")
    bound={"run_id":a.run_id,"shader_sha256":digest(raw),"meta_sha256":digest(metaraw),
           "config_sha256":digest(config),"engine_sha256":digest(engine),
           "scripts":{n:digest(read(p)) for n,p in SCRIPTS.items()}}
    write(a.private/"input.json",json.dumps(bound,sort_keys=True).encode())
    out.update(status="PREPARED_RANK2_ADAPTER_EDITOR_SLICE",candidate_byte_identity_exact=True,
       original_shader_meta_guid_exact=True,exact_staged_adapter_sources=2,original_shader_outside_assets=True,
       exact_route_contract=True,full_original_project_imported=False)
def editor_gate(e,run_id,child):
    need(child==0 and e.get("runId")==run_id and e.get("unityVersion")=="2021.3.45f2","editor_run")
    need(e.get("checkpoint")=="verified" and e.get("failureType")=="" and all(e.get(k) is True for k in FLAGS),"editor_lifecycle")
    need(type(e.get("registeredRoutes")) is int and e["registeredRoutes"]==33 and type(e.get("shaderErrors")) is int
        and e["shaderErrors"]==0,"compiler_population")
    need(type(e.get("bundleBytes")) is int and 0<e["bundleBytes"]<=512*1024**2
        and isinstance(e.get("bundleSha256"),str) and re.fullmatch("[0-9a-f]{64}",e["bundleSha256"]),"bundle_commitment")
def verify(a,out):
    history()
    bound=load(a.private/"input.json")
    need(bound["run_id"]==a.run_id,"bound_run")
    log=a.private/"editor.log"
    # Only compiler diagnostic IDs; never paths, messages, or raw editor logs.
    if log.is_file() and not log.is_symlink():
        with log.open(errors="replace") as f:
            codes={m for l in f for m in re.findall(r"\berror (CS[0-9]{4})\b",l)}
        out["csharp_error_codes"]=sorted(codes)[:32]
    need(read(a.private/"editor-output-private",256).decode().strip()==a.run_id,"private_guard")
    raw=read(a.private/"editor-exit-code",32).decode().strip()
    need(re.fullmatch("[0-9]{1,3}",raw),"child_receipt")
    child=int(raw);out["editor_child_exit"]=child
    e=load(a.private/"editor-receipt.json")
    out["editor_checkpoint"]=e.get("checkpoint") if e.get("checkpoint") in PHASES else "unknown"
    out["adapter_method_entered"]=e.get("adapterMethodEntered") is True
    if e.get("runId")==a.run_id:
        for k in FLAGS:out[k]=e.get(k) is True
        for k in ("registeredRoutes","shaderErrors"):
            if type(e.get(k)) is int:out[k]=e[k]
    editor_gate(e,a.run_id,child)
    shader=a.project/"Assets/GTRank2ProductionOriginal.shader"
    for path,key in ((shader,"shader_sha256"),(Path(str(shader)+".meta"),"meta_sha256"),
        (a.private/"original.shader","shader_sha256"),(a.private/"original.shader.meta","meta_sha256"),
        (a.project/"GTPrivateRank2/config.json","config_sha256"),(a.project/"GTPrivateRank2/engine.json","engine_sha256")):
        need(digest(read(path))==bound[key],"input_bytes_changed")
    need(bound["shader_sha256"]==CANDIDATE,"candidate_changed")
    for n,p in SCRIPTS.items():
        need(digest(read(a.project/"Assets/Editor"/n))==bound["scripts"][n]==digest(read(p)),"adapter_code_changed")
    for name in ("GTRank2ProductionVariants.shadervariants","GTAdapterCanary.mat"):
        for suffix in ("",".meta"):
            need(not (a.project/"Assets"/(name+suffix)).exists(),"generated_asset_retained")
    bundle=a.private/"compiled/rank2-adapter"
    need(bundle.is_file() and not bundle.is_symlink() and bundle.stat().st_size==e["bundleBytes"],"bundle_size")
    with bundle.open("rb") as f:h=hashlib.file_digest(f,"sha256").hexdigest()
    need(h==e["bundleSha256"],"bundle_hash")
    out.update(status="OBSERVED_RANK2_ADAPTER_EDITOR_LIFECYCLE",adapter_editor_compiled=True,
        production_filter_editor_verified=True,scope_lifecycle_verified=True,exact_input_commitments=True,
        bundle_bytes=e["bundleBytes"],bundle_sha256=h)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for k in ("source","stage-receipt","project","private","out"):p.add_argument("--"+k,type=Path,required=k in ("project","private","out"))
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase=a.mode,production=False,android_device=False,XAPK=False,
        native_texture_install_performed=False,production_native_wiring=False,adapter_editor_compiled=False,
        production_filter_editor_verified=False,original_game_runtime_verified=False,original_runtime_route_selection_verified=False,
        original_scene_draw_verified=False,white_mesh_repair_verified=False,original_payload_exported=False,
        original_identifiers_exported=False,full_original_project_imported=False)
    try:
        (prepare if a.mode=="prepare" else verify)(a,out)
    except Exception as ex:
        out["failure_type"]=type(ex).__name__
        allowed={"stage_status","stage_identity","stage_population","stage_scope","history","fresh_slice","contract",
          "shader_identity","shader_storage","shader_meta_index_drift","shader_commitment","adapter_staged_source_changed","input_size","input_changed",
          "unsafe_input","bound_run","private_guard","child_receipt","editor_run","editor_lifecycle","compiler_population",
          "bundle_commitment","input_bytes_changed","candidate_changed","adapter_code_changed","generated_asset_retained","bundle_size","bundle_hash"}
        out["failure_reason"]=str(ex) if str(ex) in allowed else "private_failure"
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("GT_RANK2_ADAPTER_EDITOR "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_RANK2_ADAPTER_EDITOR_SLICE","OBSERVED_RANK2_ADAPTER_EDITOR_LIFECYCLE") else 2
if __name__=="__main__":raise SystemExit(main())
