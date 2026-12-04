"""Actual D native transfer adapter, private same-job only.
The saved Native assets are captured before the editor deletes them, after
actual original-material B binding and all GPU checks. A separate verifier
must re-admit the entire binding receipt and same-run Android shader gate.
No persistent installation, no asset publication, no game runtime claim.
"""
import argparse,contextlib,json
from pathlib import Path
from tools.white_mesh_batch import d_native_binding as binding
from tools.white_mesh_batch import d_native_transfer_contract as tx
d=binding.d;old=d.old;bundle=d.bundle;probe=d.probe;need=d.need
PRE="PREPARED_WM01_D_NATIVE_TRANSFER"
PASS="OBSERVED_WM01_D_NATIVE_TRANSFER_ABA"
SAFE=set(binding.SAFE)|{"native_transfer_binding_history","native_transfer_scope","native_transfer_run","native_transfer_preimage","native_transfer_editor_capture","native_transfer_stage_inventory","native_transfer_fanout","native_transfer_disk","native_transfer_admission","transfer_original_snapshot","transfer_meta_namespace","transfer_population","transfer_guid_shape","transfer_guid_collision","transfer_folder_commitment","transfer_png_target","transfer_native_commitment","transfer_native_meta","transfer_native_type","transfer_addition_scope","transfer_shader_identity","transfer_change_scope","transfer_change_commitment","transfer_material_delta","transfer_material_pointer","transfer_material_document","transfer_slot_population","transfer_selected_missing","transfer_missing_guid_collision","transfer_preexisting_guid_token","transfer_inventory_drift","transfer_missing_multiset","transfer_exact_rollback"}

def history():
    h=old.load(Path("clients/WHITE_MESH/actual-47253455401.json"));r=h["binding_verify"];s=h["binding_stage"];v=h["D_verify"]
    need(h["run"]==47253455401 and h["job"]==144774745506 and h["head"]=="4c2fa048447b5d5d8be3d0860e2cf13d94034a6a" and h["conclusion"]=="success"
         and s["status"]==binding.PRE and s["planned_slot_counts"]=={"changed":29,"nonnull":29,"null":16} and s["completed_materials"]==5 and s["source_raw_bytes"]==17476520 and s["source_mip_levels"]==134
         and r["status"]==binding.PASS and r["native_material_rebinding_verified"] and r["same_run_D_Android_shader_gate"] and r["native_source_targets"]==12 and r["source_mip_levels"]==134
         and r["native_gpu_points"]==6524 and r["calibration_points"]==170 and r["native_gpu_mismatch_channels"]==r["calibration_mismatch_channels"]==0
         and set(r["phase_observations"])=={"a","b","restored"} and all(x=={"accepted":5,"observed":5,"runtime_pointer_exact":29,"saved_pointer_exact":45,"saved_uv_exact":45} for x in r["phase_observations"].values())
         and r["rollback_files_exact"] and r["native_clones_removed"] and r["original_pngs_preserved"] and v["same_run_distinct_android_bundle_admission_verified"]
         and v["D_exact_shader_marker_delta"]=={"material_documents":5,"other_slots":0,"prefab_slots":0,"renderer_objects":1187,"renderer_slots":1187,"scene_slots":1187}
         and r["original_game_runtime_verified"] is False,"native_transfer_binding_history")

def stage(a,out):
    history();binding.stage(a,out)
    need(out["status"]==binding.PRE,"native_transfer_admission")
    out["phase"]="native_transfer_snapshot"
    cfg=old.load(a.private/"input.json");p=old.load(a.plan_private/"d-plan.json")
    need(cfg["run_id"]==p["run_id"]==a.run_id and cfg["D_report_sha"]==old.load(a.bundle_private/"wm01-D-stage.json")["report_sha"],"native_transfer_run")
    snap=tx.inventory(a.project);files,dirs=snap
    idx=tx.meta_index(a.project,files,dirs)
    def find(g,suffix):
        need(g in idx and not idx[g][1] and idx[g][0].endswith(suffix),"native_transfer_preimage")
        return idx[g][0]
    sh=cfg["shader"];sp=find(sh["guid"],".shader");spmeta=sp+".meta"
    need(files[spmeta][1]==sh["meta_sha256"] and b"DummyShaderTextExporter" in tx.path(a.project,sp).read_bytes(),"native_transfer_preimage")
    for m in cfg["materials"]:
        b=m["material"];rel=find(b["guid"],".mat")
        need(files[rel][1]==b["sha256"] and files[rel+".meta"][1]==b["meta_sha256"],"native_transfer_preimage")
    for i in cfg["items"]:
        rel=find(i["guid"],".png")
        need(files[rel][1]==i["png_sha256"] and files[rel+".meta"][1]==i["meta_sha256"],"native_transfer_preimage")
    trace=old.load(a.renderer_trace);keys={(23,q["scene"],q["renderer"]) for q in p["selected"]}
    rt=d.selected_trace(trace,keys,w1=False,out={},label="private_transfer_trace")
    oversized=d.fanout_preflight(a,out);d.admitted_scene_reader(a,out,rt,oversized)
    scene=oversized[0][0].relative_to(a.project).as_posix()
    # Full snapshot is private, not included in workflow outputs.
    data=dict(run_id=a.run_id,input_sha=d.imp.digest(a.private/"input.json"),D_report_sha=cfg["D_report_sha"],files=files,dirs=sorted(dirs),large_scene=scene,large_scene_sha=files[scene][1],shader_path=sp,material_paths=[find(m["material"]["guid"],".mat") for m in cfg["materials"]])
    (a.private/"transfer.json").write_bytes(bundle.packed(data))
    ed=a.unity_project/"Assets/Editor/Wm01DNativeBinding.cs"
    need(ed.is_file() and not ed.is_symlink(),"native_transfer_scope")
    ed.write_bytes(Path(__file__).with_name("Wm01DNativeTransfer.cs").read_bytes())
    need(tx.inventory(a.project)==snap,"native_transfer_stage_inventory")
    out.update(status=PRE,phase="complete",private_original_export_preserved=True,protected_original_files=len(files),planned_transfer_assets=12,planned_transfer_materials=5)

def read(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"native_transfer_editor_capture")
    b=p.read_bytes();need(0<len(b)<=limit,"native_transfer_editor_capture");return b

def payloads(a,cfg,r):
    root=a.private/"transfer-native"
    need(root.is_dir() and not root.is_symlink() and r["transfer_serialization_restored"] is True and len(r["native"])==len(cfg["native_items"])==12,"native_transfer_editor_capture")
    names={"folder.meta"}|{f"{i}.asset{suffix}" for i in range(12) for suffix in ("",".meta")}
    need({p.name for p in root.iterdir()}==names,"native_transfer_editor_capture")
    fb=read(root/"folder.meta",tx.reg.TEXT_LIMIT);need(tx.digest(fb)==r["transfer_folder_meta_sha"],"native_transfer_editor_capture")
    natives=[]
    for i,(orig,native,row) in enumerate(zip(cfg["items"],cfg["native_items"],r["native"],strict=True)):
        need(orig["label"]==native["label"]==row["label"] and orig["raw_sha256"]==native["raw_sha256"]==row["raw_sha256"] and all(row[k] is True for k in ("raw_exact","native_identity_exact","sampler_exact","png_preserved")),"native_transfer_editor_capture")
        b=read(root/f"{i}.asset",tx.reg.NATIVE_TEXTURE2D_LIMIT);m=read(root/f"{i}.asset.meta",tx.reg.TEXT_LIMIT)
        need(tx.digest(b)==row["asset_sha256"] and tx.digest(m)==row["meta_sha256"],"native_transfer_editor_capture")
        natives.append(tx.Native(orig["guid"],native["guid"],b,m,row["asset_sha256"],row["meta_sha256"]))
    return natives,fb,r["transfer_folder_meta_sha"]

def verify(a,out):
    history();out["phase"]="native_transfer_binding_admission";binding_result={}
    binding.verify(a,binding_result)
    out["binding_observation"]=binding_result
    need(binding_result["status"]==binding.PASS and binding_result["same_run_D_Android_shader_gate"] and binding_result["native_material_rebinding_verified"] and binding_result["native_source_targets"]==12 and binding_result["source_mip_levels"]==134,"native_transfer_admission")
    cfg=old.load(a.private/"input.json");w=old.load(a.private/"transfer.json");r=old.load(a.private/"receipt.json");v=old.load(a.D_verify)
    need(w["run_id"]==cfg["run_id"]==r["run_id"]==a.run_id and w["input_sha"]==d.imp.digest(a.private/"input.json") and w["D_report_sha"]==cfg["D_report_sha"],"native_transfer_run")
    files={k:tuple(x) for k,x in w["files"].items()};dirs=set(w["dirs"]);snap=(files,dirs)
    need(tx.inventory(a.project)==snap,"native_transfer_stage_inventory")
    out["phase"]="native_transfer_capture_validation"
    natives,folder,folder_sha=payloads(a,cfg,r)
    sh=cfg["shader"];sp=w["shader_path"];raw=read(a.private/sh["blob"],8*1024**2)
    need(tx.digest(raw)==sh["sha256"] and files[sp+".meta"][1]==sh["meta_sha256"],"native_transfer_preimage")
    shader=tx.Change(sp,files[sp][1],raw,sh["sha256"]);materials=[]
    for m,rel,fn in zip(cfg["materials"],w["material_paths"],cfg["fixed_files"],strict=True):
        b=m["material"];fixed=read(a.private/fn,8*1024**2)
        need(b["sha256"]==files[rel][1] and b["meta_sha256"]==files[rel+".meta"][1] and tx.digest(fixed)==m["fixed_sha256"],"native_transfer_preimage")
        materials.append(tx.Change(rel,b["sha256"],fixed,m["fixed_sha256"]))
    scene=tx.path(a.project,w["large_scene"])
    need(d.imp.digest(scene)==w["large_scene_sha"]==files[w["large_scene"]][1],"native_transfer_disk")
    reader=d.exact_large_scene_reader(scene,d.EXPECTED_SCENE_BYTES)
    pre,groups=d.fanout.scan(a.project,scene_snapshot=reader)
    out["phase"]="native_transfer_scoped_install"
    def observe():
        index=tx.meta_index(a.project,*tx.inventory(a.project))
        for i,n in enumerate(natives):
            need(index[n.guid]==(f"{tx.ROOT}/{i}.asset",False) and index[n.original_guid][0].endswith(".png"),"native_transfer_disk")
        post,pg=d.fanout.scan(a.project,scene_snapshot=reader)
        delta=d.batch.aba.validate_delta(pre,groups,post,pg,sh["guid"])
        need(delta==v["D_exact_shader_marker_delta"] and delta["material_documents"]==5 and delta["scene_slots"]==1187,"native_transfer_fanout")
        return dict(exact_shader_marker_delta=delta,unrelated_dummy_shader_groups_unchanged=True)
    out["transfer_observation"]=tx.transaction(a.project,snap,shader,materials,natives,folder,folder_sha,observe)
    end,eg=d.fanout.scan(a.project,scene_snapshot=reader)
    need(end==pre and eg==groups and tx.inventory(a.project)==snap,"transfer_exact_rollback")
    out.update(status=PASS,phase="complete",actual_native_serialized_assets=12,actual_material_pointer_changes=29,actual_private_export_install_observed=True,full_export_fanout_rollback_exact=True,protected_original_files=len(files),original_pngs_preserved=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan-private","bundle-private","D-receipt","D-verify","private","unity-project","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",actual_private_export_install_observed=False,original_game_runtime_verified=False,android_device=False,production=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.out.parent/("wm01-D-transfer-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_D_TRANSFER_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
