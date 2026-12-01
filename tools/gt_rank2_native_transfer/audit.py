"""Transfer actual Unity-saved rank2 native clones and admitted shader to ONE
fresh private original export, observe selected typed references, then rollback.
No full project Editor import, production wiring, GPU replay, Player or XAPK.
"""
import argparse,contextlib,json,os,re
from collections import Counter
from pathlib import Path
from tools.gt_distinct_rank_native_clones import audit as clones
from tools.gt_rank2_adapter_editor import audit as adapter
from tools.gt_rank2_postvendor_admission import audit as post
from scripts.restore_builtin_shaders import exported_shader_identity

HERE=Path(__file__).parent
ROOT=HERE.parents[1]
SESSION=ROOT/"clients/GT/sessions/20261129-top-material-engine-context"
registry=clones.fanout.registry
need=clones.need
read=adapter.read
digest=adapter.digest
PRE="PREPARED_RANK2_NATIVE_EXPORT_TRANSFER"
STATUS="OBSERVED_RANK2_PRIVATE_EXPORT_NATIVE_TRANSFER_ABA"
PHASES=("entry","stage","save_native","import_selected_materials","complete")
NATIVE_ROOT="Assets/GTNative"

def history():
    h=adapter.load(SESSION/"actual-46633059287.json");r=h["actual_report"]
    need(h["run"]==46633059287 and h["job"]==142592335805
         and h["head"]=="343db9fa339236508158edc29d3e21f78918d3bb"
         and h["conclusion"]==h["runner_guard_conclusion"]==h["plan_guard_conclusion"]==h["checkpoint_plan_conclusion"]=="success"
         and h["controls_passed"]==10 and r["status"]=="OBSERVED_RANK2_WHITE_BASELINE_SHADER_ABA"
         and r["editor_child_exit"]==0 and r["actual_captures"]==30
         and r["white_baseline_reproduced_views"]==r["shader_only_white_to_color_views"]==2
         and [x["a_white"] for x in r["views"]]==[22,28]
         and [x["white_to_chromatic_same_pixels"] for x in r["views"]]==[19,17]
         and all(r[k] is True for k in ("exact_disk_rollback","exact_pixel_rollback","source_png_material_unchanged",
             "admitted_shader_sha_exact","identical_diagnostic_camera_light_lod")
             ) and r["white_mesh_repair_verified"] is False,"white_history")
    h=adapter.load(SESSION/"actual-46604997464.json");r=h["actual_report"]
    need(h["run"]==46604997464 and h["conclusion"]==h["runner_guard_conclusion"]==h["documentation_plan_guard_conclusion"]=="success"
         and h["controls_passed"]==13 and r["status"]==clones.STATUS
         and r["native_saved_clones_exact"]==42 and r["native_gpu_levels"]==466
         and r["native_gpu_samples"]==22642 and r["native_gpu_mismatch_channels"]==0
         and r["b_materials_accepted"]==14 and r["b_runtime_pointer_exact"]==42
         and r["additional_original_consumer_edges_preserved"]==15 and r["rollback_files_exact"] is True
         and r["original_export_bytes_unchanged"] is True and r["integration_install_performed"] is False,"clone_history")
    return post.history()

def unique_index(project,guids):
    idx=clones.resources.file_index(project,set(guids))
    need(set(idx)==set(guids),"transfer_guid_index")
    return {g:p for g,(p,_) in idx.items()}

def inventory(project):
    files,_=registry.physical_entries(project/"Assets")
    return {p.relative_to(project).as_posix() for p in files}

def safe_path(root,relative):
    need(type(relative) is str and relative.startswith("Assets/") and "\\" not in relative
         and all(x not in ("",".","..") for x in relative.split("/")),"transfer_path")
    p=root/relative
    need(not p.is_symlink() and not any(x.is_symlink() for x in p.parents),"transfer_path")
    return p

def snapshot(project,expected,changes=None,additions=None):
    changes=changes or {};additions=additions or {}
    need(set(changes)<=set(expected) and not set(additions)&set(expected),"snapshot_scope")
    hashes=dict(expected);hashes.update(changes);hashes.update(additions)
    need(inventory(project)==set(hashes),"transfer_file_population")
    need(clones.protected.protect(project,[safe_path(project,p) for p in hashes])==hashes,"transfer_file_bytes")

def material_mapping(cfg,m):
    orig={i["label"]:i for i in cfg["items"]}
    native={i["label"]:i for i in cfg["native_items"]}
    need(set(orig)==set(native) and len(orig)==42,"transfer_native_labels")
    result={orig[s["label"]]["guid"]:native[s["label"]]["guid"] for s in m["slots"] if not s["is_null"]}
    need(len(result)==3,"transfer_material_slots")
    return result

def stage(a,out):
    history()
    q={};clones.stage(a,q)
    need(q["status"]==clones.PRE and q["source_materials"]==14 and q["source_texture_targets"]==42
         and q["additional_preserved_consumer_edges"]==15,"clone_stage")
    cfg=adapter.load(a.private/"input.json")
    need(cfg["run_id"]==a.run_id and len(cfg["items"])==len(cfg["native_items"])==42
         and len(cfg["materials"])==len(cfg["fixed_files"])==14,"transfer_input")
    shader=cfg["shader"];raw=read(a.private/shader["blob"])
    need(digest(raw)==shader["sha256"]==adapter.CANDIDATE,"candidate_identity")
    ids=[shader["guid"]]+[m["material"]["guid"] for m in cfg["materials"]]+[x["guid"] for x in cfg["items"]]
    need(len(ids)==len(set(ids))==57,"transfer_guid_population")
    idx=unique_index(a.project,ids)
    expected=cfg["protected"]
    need(len(expected)==q["original_export_files_protected"],"transfer_snapshot")
    snapshot(a.project,expected)
    w={"run_id":a.run_id,"input_sha":digest(read(a.private/"input.json")),
       "shader_path":idx[shader["guid"]].relative_to(a.project).as_posix(),"material_paths":[],"png_paths":[]}
    old=read(idx[shader["guid"]])
    need(b"//DummyShaderTextExporter" in old and b"//DummyShaderTextExporter" not in raw
         and exported_shader_identity(old.decode("utf-8-sig"))==exported_shader_identity(raw.decode()) is not None
         and digest(read(idx[shader["guid"]].with_name(idx[shader["guid"]].name+".meta")))==shader["meta_sha256"],"dummy_identity")
    for m,f in zip(cfg["materials"],cfg["fixed_files"],strict=True):
        p=idx[m["material"]["guid"]];b=m["material"]
        need(p.suffix==".mat" and digest(read(p))==b["sha256"] and digest(read(p.with_name(p.name+".meta")))==b["meta_sha256"],"transfer_material_identity")
        fixed=clones.patch_clones(read(p),material_mapping(cfg,m))
        need(fixed==read(a.private/f) and digest(fixed)==m["fixed_sha256"],"transfer_material_patch")
        w["material_paths"].append(p.relative_to(a.project).as_posix())
    for i in cfg["items"]:
        p=idx[i["guid"]]
        need(p.suffix.lower()==".png" and digest(read(p))==i["png_sha256"] and digest(read(p.with_name(p.name+".meta")))==i["meta_sha256"],"transfer_png_identity")
        w["png_paths"].append(p.relative_to(a.project).as_posix())
    need(not (a.project/NATIVE_ROOT).exists() and not (a.project/(NATIVE_ROOT+".meta")).exists(),"transfer_native_root_exists")
    adapter.write(a.private/"transfer.json",(json.dumps(w,sort_keys=True)+"\n").encode())
    ed=a.unity_project/"Assets/Editor";p=ed/"Rank2NativeClones.cs"
    code=p.read_text();anchor="var row=CloneRead(x,saved,compute);"
    need(code.count(anchor)==1 and code.count("public static void Run(){")==1,"transfer_observer_anchor")
    code=code.replace(anchor,"var row=new CloneRow{label=x.label,raw_sha256=Sha(saved.GetRawTextureData<byte>().ToArray())};")
    code=code.replace("public static void Run(){","public static void UnusedPriorCloneRun(){")
    p.write_text(code)
    (ed/"Rank2NativeTransfer.cs").write_bytes((HERE/"Rank2NativeTransfer.cs").read_bytes())
    out.update(q,status=PRE,phase="complete",exact_admitted_candidate=True,exact_original_material_paths=14,
        original_png_paths=42,planned_new_native_assets=42,planned_selected_pptrs=42,
        standalone_gpu_mip_test_replayed=False,full_export_editor_import_planned=False)

def metadata(raw,guid,folder=False):
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    g,f=registry.meta_identity(text)
    need(g==guid and f==folder and g not in registry.RESERVED_META_GUIDS,"transfer_meta_identity")
    if not folder:
        need(re.search(r"(?m)^NativeFormatImporter:[ \t]*$",text) is not None,"transfer_native_importer")
    return text

def typed_native(raw,fid):
    need(type(fid) is int and fid==2800000,"transfer_native_file_id")
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    headers=list(registry.SERIALIZED_MARKER.finditer(text))
    need(len(headers)==1 and registry.SERIALIZED_HEADER.fullmatch(headers[0].group()) is not None
         and registry.SERIALIZED_HEADER.fullmatch(headers[0].group())[1]=="28"
         and registry.serialized_texture_document(text,fid),"transfer_native_type")

def occupied(project,expected):
    result=set(registry.RESERVED_META_GUIDS)
    for name in expected:
        if not name.endswith(".meta"):continue
        p=safe_path(project,name);g,_=registry.meta_identity(read(p,4*1024**2).decode("utf-8-sig").replace("\r\n","\n"))
        need(g not in result,"transfer_existing_guid_collision")
        result.add(g)
    return result

def editor_assets(a,cfg,w,out):
    guard=a.private/"editor-output-private";child=a.private/"editor-exit-code"
    need(read(guard,256).decode().strip()==a.run_id and read(child,32).decode().strip()=="0" and a.exit_code==0,"transfer_editor_exit")
    r=adapter.load(a.private/"receipt.json")
    need(r["run_id"]==a.run_id and r["input_sha"]==w["input_sha"] and r["backend"]=="Vulkan"
         and r["unity_version"]=="2021.3.45f2" and r["status"]=="OBSERVED" and r["phase"]=="complete"
         and r["private_guard"] is True and r["shader_errors"]==0 and r["serialization_restored"] is True,"transfer_editor_receipt")
    for p in PHASES:
        need(read(a.private/("checkpoint-transfer-"+p),256).decode()==a.run_id+"\ntransfer-"+p+"\n","transfer_checkpoint")
    need(len(r["native"])==42 and len(r["materials"])==14 and all(clones.good_row(row) for row in r["materials"]),"transfer_editor_population")
    additions={};generic=Counter();used=occupied(a.project,cfg["protected"])
    folder_meta=read(a.unity_project/(NATIVE_ROOT+".meta"),4*1024**2)
    g,f=registry.meta_identity(folder_meta.decode("utf-8-sig").replace("\r\n","\n"))
    need(f and g not in used and digest(folder_meta)==r["folder_meta_sha"],"transfer_folder_meta")
    used.add(g);additions[NATIVE_ROOT+".meta"]=folder_meta
    expected_names=set()
    for i,(original,native,row) in enumerate(zip(cfg["items"],cfg["native_items"],r["native"],strict=True)):
        name=f"{NATIVE_ROOT}/{i}.asset";p=a.unity_project/name
        need(native["asset_path"]==name.replace(".asset",".png") and native["guid"] not in used
             and row["label"]==native["label"]==original["label"] and row["raw_sha256"]==native["raw_sha256"]==original["raw_sha256"]
             and all(row[k] is True for k in ("native_identity_exact","sampler_exact","raw_exact","png_preserved")),"transfer_native_identity")
        used.add(native["guid"])
        raw=read(p);meta=read(p.with_name(p.name+".meta"),4*1024**2)
        need(digest(raw)==row["asset_sha256"] and digest(meta)==row["meta_sha256"],"transfer_native_file_commitment")
        text=metadata(meta,native["guid"]);typed_native(raw,native["file_id"])
        try:
            accepted=registry.is_texture(p,text,native["file_id"])
            generic["accepted" if accepted else "unresolved_type"]+=1
        except registry.GuardError as e:
            reason=str(e)
            generic[reason if reason in ("oversized_asset","invalid_utf8","missing_serialized_texture_headers") else "other_guard_failure"]+=1
        additions[name]=raw;additions[name+".meta"]=meta;expected_names.update((p.name,p.name+".meta"))
    need({p.name for p in (a.unity_project/NATIVE_ROOT).iterdir()}==expected_names,"transfer_native_sidecars")
    out.update(actual_saved_native_assets=42,actual_imported_selected_materials=14,actual_runtime_native_pptrs=42,
        editor_child_exit=0,editor_shader_errors=0,actual_native_raw_sampler_guid_exact=42,
        standalone_gpu_mip_test_replayed=False,existing_b46_selected_target_results=dict(generic),
        existing_b46_selected_targets_all_accepted=generic["accepted"]==42,
        largest_native_asset_bytes=max(len(v) for k,v in additions.items() if k.endswith(".asset")))
    return additions

def transaction(project,expected,replacements,additions,observe):
    """Fail closed on all unexpected files and restore all original bytes.
    This private gate intentionally never leaves a modified export behind.
    """
    need(replacements and additions and set(replacements)<=set(expected) and not set(additions)&set(expected),"transfer_mutation_scope")
    snapshot(project,expected)
    root=project/NATIVE_ROOT
    need(not root.exists() and not root.is_symlink(),"transfer_native_root_exists")
    old={}
    for name,(before,after) in replacements.items():
        need(before!=after and digest(before)==expected[name] and read(safe_path(project,name))==before,"transfer_preimage")
        old[name]=before
    for name in additions:
        need(name==NATIVE_ROOT+".meta" or name.startswith(NATIVE_ROOT+"/"),"transfer_addition_scope")
        p=safe_path(project,name);need(not p.exists(),"transfer_addition_exists")
    made=[];changed=[];made_root=False
    try:
        root.mkdir();made_root=True
        for name,data in additions.items():
            p=safe_path(project,name)
            with p.open("xb") as f:made.append(p);f.write(data)
        for name,(before,after) in replacements.items():
            p=safe_path(project,name);changed.append(name)
            clones.candidate.replace_bytes(p,after)
        snapshot(project,expected,{k:digest(v[1]) for k,v in replacements.items()},
            {k:digest(v) for k,v in additions.items()})
        result=observe()
    finally:
        for name in reversed(changed):
            p=safe_path(project,name)
            if read(p)!=old[name]:clones.candidate.replace_bytes(p,old[name])
        for p in reversed(made):p.unlink()
        if made_root:root.rmdir()
        snapshot(project,expected)
        need(not root.exists() and not (project/(NATIVE_ROOT+".meta")).exists(),"transfer_rollback_root")
    return result

def verify(a,out):
    receipt=history()
    cfg=adapter.load(a.private/"input.json");w=adapter.load(a.private/"transfer.json")
    need(w["run_id"]==cfg["run_id"]==a.run_id and w["input_sha"]==digest(read(a.private/"input.json")),"transfer_input")
    expected=cfg["protected"];snapshot(a.project,expected)
    out["phase"]="editor_saved_assets"
    additions=editor_assets(a,cfg,w,out)
    shader=cfg["shader"];p=safe_path(a.project,w["shader_path"])
    before=read(p);candidate=read(a.private/shader["blob"])
    need(digest(candidate)==adapter.CANDIDATE==receipt["candidate_sha256"]==shader["sha256"]
         and b"//DummyShaderTextExporter" in before and exported_shader_identity(before.decode("utf-8-sig"))==exported_shader_identity(candidate.decode()) is not None,"candidate_identity")
    replacements={w["shader_path"]:(before,candidate)}
    need(len(w["material_paths"])==14 and len(set(w["material_paths"]))==14,"transfer_material_paths")
    for name,m,f in zip(w["material_paths"],cfg["materials"],cfg["fixed_files"],strict=True):
        old=read(safe_path(a.project,name));new=clones.patch_clones(old,material_mapping(cfg,m))
        need(digest(old)==m["material"]["sha256"] and new==read(a.private/f) and digest(new)==m["fixed_sha256"],"transfer_material_patch")
        replacements[name]=(old,new)
    need(len(replacements)==15 and len(additions)==85,"transfer_mutation_population")
    out["phase"]="same_export_private_transaction"
    before_counts,groups=clones.fanout.scan(a.project)
    def observe():
        allguids=[shader["guid"]]+[m["material"]["guid"] for m in cfg["materials"]]+[i["guid"] for i in cfg["items"]+cfg["native_items"]]
        idx=unique_index(a.project,allguids);need(len(idx)==99,"transfer_installed_guid_population")
        for i,(orig,native,name) in enumerate(zip(cfg["items"],cfg["native_items"],w["png_paths"],strict=True)):
            need(idx[orig["guid"]]==safe_path(a.project,name) and idx[native["guid"]]==a.project/f"{NATIVE_ROOT}/{i}.asset","transfer_installed_paths")
        for m,name in zip(cfg["materials"],w["material_paths"],strict=True):
            path=idx[m["material"]["guid"]];need(path==safe_path(a.project,name),"transfer_installed_paths")
            fid,body=clones.material_body(read(path))
            need(fid==m["material"]["file_id"],"transfer_material_identity")
            old=replacements[name][0];_,body0=clones.material_body(old)
            pre=clones.normalize_texenvs(body0["m_SavedProperties"]["m_TexEnvs"],exported=True)
            cur=clones.normalize_texenvs(body["m_SavedProperties"]["m_TexEnvs"],exported=True)
            mapping=material_mapping(cfg,m)
            need(set(pre)==set(cur) and len(cur)==4 and all(cur[k]==((2800000,mapping[v[0][1]],2) if v[0][0] else v[0],v[1])
                 for k,v in pre.items()),"transfer_installed_pptrs")
        counts,after=clones.fanout.scan(a.project)
        group=post.fanout_delta(before_counts,groups,counts,after,shader["guid"])
        return dict(private_export_install_observed=True,affected_renderer_slots=group["renderer_slots"],
            affected_scene_slots=group["scene_slots"],affected_prefab_slots=group["prefab_slots"],
            changed_original_assets=15,installed_native_asset_files=42,installed_native_meta_files=42,
            additional_folder_meta_files=1,selected_materials_exact=14,selected_typed_pptrs_exact=42,
            original_pngs_preserved=42,original_additional_consumer_edges_preserved=15,
            all_other_original_assets_exact=True,installed_shader_guid_exact=True,
            dummy_material_reduction=14,dummy_renderer_slot_reduction=254)
    out.update(transaction(a.project,expected,replacements,additions,observe))
    out.update(status=STATUS,phase="complete",rollback_all_original_assets_exact=True,
        native_transfer_files_removed=True,original_export_files_protected=len(expected))

SAFE={"white_history","clone_history","clone_stage","transfer_guid_index","transfer_path","snapshot_scope",
      "transfer_file_population","transfer_file_bytes","transfer_native_labels","transfer_material_slots","transfer_input",
      "candidate_identity","transfer_guid_population","transfer_snapshot","dummy_identity","transfer_material_identity",
      "transfer_material_patch","transfer_png_identity","transfer_native_root_exists","transfer_observer_anchor",
      "transfer_meta_identity","transfer_native_importer","transfer_native_file_id","transfer_native_type",
      "transfer_existing_guid_collision","transfer_editor_exit","transfer_editor_receipt","transfer_checkpoint",
      "transfer_editor_population","transfer_folder_meta","transfer_native_identity","transfer_native_file_commitment",
      "transfer_native_sidecars","transfer_mutation_scope","transfer_preimage","transfer_addition_scope","transfer_addition_exists",
      "transfer_rollback_root","transfer_material_paths","transfer_mutation_population","transfer_installed_guid_population",
      "transfer_installed_paths","transfer_installed_pptrs"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","private","unity-project","out"):
        p.add_argument("--"+k,type=Path,required=k in ("private","unity-project","project","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",private_export_install_observed=False,production=False,
        production_native_wiring=False,integration_install_performed=False,full_original_project_imported=False,
        original_game_runtime_verified=False,original_runtime_route_selection_verified=False,android_device=False,XAPK=False,
        white_mesh_repair_verified=False,binary_or_runtime_reference_closure_verified=False,original_payload_exported=False,
        original_identifiers_exported=False)
    try:
        with (a.out.parent/("gt-native-transfer-"+a.mode+"-private.log")).open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"verify":verify}[a.mode](a,out)
    except Exception as e:
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE|clones.SAFE|post.SAFE else "private_failure")
    clones.base.dump(a.out,out);print("GT_RANK2_NATIVE_TRANSFER "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (PRE,STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
