"""Exact D source Texture2D chain and isolated saved-native Vulkan readback.
No exported asset edits, material rebinding, device or game claim.
"""
import argparse,contextlib,json
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import active_scene_five_materials as d
from tools.white_mesh_batch import active_scene_shader_batch as batch
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_engine_cohort_payload import mip_census as mip
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_top_resource_closure import probe,prestage
from tools.gt_distinct_rank_android_bundle import audit as bundle
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_shader_fanout import audit as fanout

HISTORY=Path("clients/WHITE_MESH/actual-47234024034.json")
FAILED=Path("clients/WHITE_MESH/actual-47238566939.json")
PROGRESS_PHASES={"entry","format_support","input_hash","construct","load_raw","apply_sampler","apply_texture","initial_raw_hash","fresh_asset","save_asset","saved_guid","unload","reimport","reload","gpu_readback","saved_identity","delete_asset","refresh_deleted","verify_deleted","complete"}
GUID_LOOKUPS={"empty","cached_deleted_path","unexpected_path"}
HERE=Path(__file__).parent
PRE="PREPARED_WM01_D_ALL_MIP_NATIVE"
PASS="OBSERVED_WM01_D_NATIVE_ALL_MIP_VULKAN"
need=d.need
SAFE=set(d.SAFE)|{"native_D_history","native_D_previous_failure","native_D_progress_schema","native_D_commitment","native_D_fresh_private","native_D_source_extent","native_D_source_descriptor","native_D_route_unadmitted","native_D_texture_population","native_D_export_unchanged","native_D_editor_guard","native_D_editor_receipt","native_D_gpu_oracle","native_D_calibration","native_D_readback_population","native_D_asset_identity","native_D_rollback","native_D_editor_source","source_chain_extent","decode_extent","unsupported_source_mip_descriptor","range_capture_budget","provider_digest_mismatch","provider_size_mismatch","range_outside_provider","readback_population","nonfinite_or_out_of_range_read"}

def history():
    d.history()
    h=old.load(HISTORY);e=h["D_export"];v=h["D_verify"];a=h["android_bundle"]
    need(h["run"]==47234024034 and h["job"]==144708256843 and h["head"]=="798d6597b958575c907c9151abe72189d550720b"
         and h["conclusion"]=="success" and h["cleanup_success"] and v["status"]==d.PASS
         and e["D_selected_mesh_geometry_results"]=={"mesh_geometry_exact":5}
         and e["D_same_shader_material_texture_slot_census"]=={"extra_export_slots":0,"null_exact":16,"source_pointer_uv_typed":29}
         and e["D_source_top_pixel_observations"]=={"RAW_MATCH":6,"SOURCE_DECLARED_UNPACK_MATCH":6}
         and e["D_exact_shader_marker_delta"]["renderer_slots"]==1187 and e["D_full_asset_and_fanout_rollback_exact"] is True
         and a["fresh_distinct_source_android_bundle_verified"] and v["new_batch_renderer_draw_verified"] is False,"native_D_history")
    f=old.load(FAILED);s=f["native_stage"];v=f["native_verify"]
    need(f["run"]==47238566939 and f["job"]==144723842823 and f["head"]=="9f772c16a07eeee9094a3e8e847ff7ab6bc4f141"
         and f["conclusion"]=="failure" and f["D_verify"]["same_run_distinct_android_bundle_admission_verified"] is True
         and s["source_texture_targets"]==12 and s["source_mip_levels"]==134 and s["source_raw_bytes"]==17476520
         and s["source_route_counts"]=={"bc1_color":5,"bc3_color":1,"bc3_normal":6}
         and s["source_chain_extent_exact"] and s["original_export_bytes_unchanged"] and s["source_sampler_descriptors_exact"]
         and v["editor_phase"]=="native" and v["editor_failure_category"]=="InvalidOperationException" and v["native_observed"]==0
         and v["calibration_observed"]==2,"native_D_previous_failure")

def descriptor(t):
    w,h,n,fmt=(t[k] for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat"))
    route=base.route(fmt,t.get("m_LightmapFormat"),t.get("m_ColorSpace"))
    need(route is not None and max(w,h)<=4096 and 1<=n<=13,"native_D_route_unadmitted")
    levels=mip.layout(w,h,n,fmt)
    sd=t["m_StreamData"];off,size=sd["offset"],sd["size"]
    name=prestage.stream_name(sd["path"],off,size)
    need(name and size==t["m_CompleteImageSize"]==sum(q[3] for q in levels)
         and 0<size<=32*1024**2,"native_D_source_extent")
    return name,off,size,dict(width=w,height=h,mips=n,format=fmt,srgb=t["m_ColorSpace"]==1,source_sampler=base.source_sampler(t),source_route=route)

def stage(a,out):
    history()
    r=old.load(a.D_receipt);p=old.load(a.plan_private/"d-plan.json");c=old.load(a.bundle_private/"wm01-D-stage.json")
    need(r["status"]==d.CHECKED and r["D_all_texture_top_semantics_exact"] is True and r["D_full_asset_and_fanout_rollback_exact"] is True
         and r["D_same_shader_material_texture_slot_census"]=={"extra_export_slots":0,"null_exact":16,"source_pointer_uv_typed":29}
         and p["run_id"]==c["run_id"]==a.run_id and c["report_sha"]==bundle.digest(bundle.packed(r)),"native_D_commitment")
    need(not a.private.exists() and not a.unity_project.exists(),"native_D_fresh_private")
    src=candidate.Frozen(a);inv=d.large.stage_inventory(a,src)
    need(inv==dict(p["before"],**p["additions"]),"native_D_source_extent")
    before=batch.inventory.inventory(a.project);targets=sorted({tuple(k) for k in p["textures"]})
    need(len(targets)==12,"native_D_texture_population")
    requests=defaultdict(list);items={};routes=Counter();formats=Counter()
    out["phase"]="source_descriptor"
    for i,k in enumerate(targets):
        t=src.obj(k,"Texture2D").read_typetree(check_read=False)
        formats[str(t.get("m_TextureFormat"))]+=1;out["source_format_counts"]=dict(formats)
        name,off,size,item=descriptor(t);requests[name].append((i,off,size));items[i]=item;routes[item["source_route"]]+=1
    need(sum(size for q in requests.values() for _,_,size in q)<=128*1024**2,"native_D_source_extent")
    out["source_route_counts"]=dict(routes);out["phase"]="authenticated_full_source_mip_bytes"
    a.private.mkdir(mode=0o700);ed=a.unity_project/"Assets/Editor";ed.mkdir(parents=True)
    cfg=dict(run_id=a.run_id,items=[],calibration=[],D_report_sha=c["report_sha"])
    for name,req in sorted(requests.items()):
        rec=src.records[prestage.exact_rel(name)]
        data=mip.capture(a.original/"Raft_Data"/name,(rec[1],rec[2]),req)
        for i,_,size in req:
            raw=bytes(data.pop(i));item=items[i];file=f"source{i}.raw"
            need(len(raw)==size,"native_D_source_extent")
            (a.private/file).write_bytes(raw)
            item.update(label=f"source{i}",raw_file=file,raw_sha256=base.digest(raw),levels=base.reference(raw,item["width"],item["height"],item["mips"],item["format"]))
    cfg["items"]=[items[i] for i in range(12)]
    for i,(fmt,srgb) in enumerate(((10,False),(12,True))):
        raw,item=base.calibration(fmt,srgb);name=f"cal{i}.raw";(a.private/name).write_bytes(raw)
        item.update(label=f"cal{i}",raw_file=name,raw_sha256=base.digest(raw));cfg["calibration"].append(item)
    path=Path(base.__file__).parent
    s=(path/"MipImportValidation.cs").read_text()
    need(s.count("public static class MipImportValidation {")==1 and s.count("public static void Run(){")==1,"native_D_editor_source")
    (ed/"MipImportValidation.cs").write_text(s.replace("public static class MipImportValidation {","public static partial class MipImportValidation {").replace("public static void Run(){","public static void UnusedPriorRun(){"))
    (ed/"WM01NativeMip.cs").write_bytes((HERE/"WM01NativeMip.cs").read_bytes())
    (a.unity_project/"Assets/MipRead.compute").write_bytes((path/"MipRead.compute").read_bytes())
    for rel,data in {"Packages/manifest.json":b'{"dependencies":{}}\n',"ProjectSettings/ProjectVersion.txt":b"m_EditorVersion: 2021.3.45f2\n",
       "ProjectSettings/ProjectSettings.asset":b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: WM01\n  productName: NativeMipDiagnostic\n  m_ActiveColorSpace: 1\n"}.items():
        dest=a.unity_project/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    (a.private/"input.json").write_bytes(bundle.packed(cfg))
    need(batch.inventory.inventory(a.project)==before and d.large.stage_inventory(a,src)==inv,"native_D_export_unchanged")
    out.update(status=PRE,phase="complete",source_texture_targets=12,source_mip_levels=sum(x["mips"] for x in cfg["items"]),
        source_raw_bytes=sum((a.private/x["raw_file"]).stat().st_size for x in cfg["items"]),source_stream_providers=len(requests),
        source_chain_extent_exact=True,original_export_bytes_unchanged=True,source_sampler_descriptors_exact=True)

def compare(item,row,native):
    need(row["label"]==item["label"] and row["raw_sha256"]==item["raw_sha256"],"native_D_asset_identity")
    if native:need(all(row[k] is True for k in ("persistent_exact","geometry_exact","sampler_exact","raw_exact","deleted_exact")) and row.get("deleted_guid_lookup") in {"empty","cached_deleted_path"},"native_D_asset_identity")
    need(len(row["levels"])==len(item["levels"])==item["mips"],"native_D_readback_population")
    points=bad=0
    for x,y in zip(item["levels"],row["levels"],strict=True):
        need(all(x[k]==y[k] for k in ("level","width","height")),"native_D_readback_population")
        points+=len(x["points"]);bad+=sum(base.raw_match(y["samples"],x["expected"],item["srgb"]))
    return points,bad

def progress_summary(cfg,rows):
    need(type(rows) is list and len(rows)<=len(cfg["items"]),"native_D_progress_schema")
    phases=Counter();failures=Counter();formats=Counter();sampler=Counter();lookups=Counter()
    for i,row in enumerate(rows):
        need(row.get("index")==i and row.get("format")==cfg["items"][i]["format"] and row.get("phase") in PROGRESS_PHASES,"native_D_progress_schema")
        phase=row["phase"];phases[phase]+=1
        formats[str(row["format"])]+=1
        if row.get("completed") is not True:failures[phase]+=1
        if phase in {"saved_identity","delete_asset","refresh_deleted","verify_deleted","complete"}:
            for field in ("filter","aniso","bias","wrap_u","wrap_v","wrap_w"):
                if row.get(field+"_exact") is not True:sampler[field]+=1
        lookup=row.get("deleted_guid_lookup")
        if lookup in GUID_LOOKUPS:lookups[lookup]+=1
    return dict(native_attempted=len(rows),native_completed=sum(x.get("completed") is True for x in rows),
        native_attempted_formats=dict(formats),native_phase_counts=dict(phases),native_failure_phase_counts=dict(failures),
        native_sampler_mismatch_fields=dict(sampler),native_deleted_guid_lookup_counts=dict(lookups),
        native_cleanup_exact_count=sum(x.get("cleanup_exact") is True for x in rows))

def verify(a,out):
    history();v=old.load(a.D_verify)
    need(v["status"]==d.PASS and v["same_run_distinct_android_bundle_admission_verified"] is True,"native_D_commitment")
    state=base.private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation","native_D_editor_guard")
    cfg=old.load(a.private/"input.json");commit=old.load(a.bundle_private/"wm01-D-stage.json");r=old.load(a.private/"receipt.json")
    need(cfg["run_id"]==commit["run_id"]==r["run_id"]==a.run_id and cfg["D_report_sha"]==commit["report_sha"],"native_D_commitment")
    out.update(editor_phase=r.get("phase"),editor_failure_category=r.get("failure_category") if r.get("failure_category") in ("InvalidOperationException","ArgumentException","UnityException","IOException","NullReferenceException","FileNotFoundException","OutOfMemoryException") else None,
               native_observed=len(r.get("native") or []),calibration_observed=len(r.get("calibration") or []))
    out["phase"]="editor_observations"
    need(r["private_guard"] is True and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2","native_D_editor_receipt")
    out.update(progress_summary(cfg,r.get("progress",[])))
    need(len(cfg["calibration"])==len(r["calibration"])==2,"native_D_readback_population")
    cal=[compare(x,y,False) for x,y in zip(cfg["calibration"],r["calibration"],strict=True)]
    out.update(calibration_points=sum(x[0] for x in cal),calibration_mismatch_channels=sum(x[1] for x in cal))
    need(not any(x[1] for x in cal),"native_D_calibration")
    items={x["label"]:x for x in cfg["items"]};seen=set();vals=[]
    for y in r["native"]:
        label=y["label"]
        need(label in items and label not in seen,"native_D_readback_population")
        seen.add(label);vals.append(compare(items[label],y,True))
    out.update(native_partial_gpu_sample_points=sum(x[0] for x in vals),native_partial_gpu_mismatch_channels=sum(x[1] for x in vals),
        native_partial_verified_levels=sum(items[k]["mips"] for k in seen))
    need(r["status"]=="OBSERVED" and (a.private/"editor-exit-code").read_text().strip()=="0","native_D_editor_receipt")
    need(len(cfg["items"])==len(r["native"])==out["native_completed"]==out["native_cleanup_exact_count"]==12,"native_D_readback_population")
    out.update(native_gpu_sample_points=sum(x[0] for x in vals),native_gpu_mismatch_channels=sum(x[1] for x in vals),
        calibration_points=sum(x[0] for x in cal),calibration_mismatch_channels=sum(x[1] for x in cal),native_gpu_levels=sum(x["mips"] for x in cfg["items"]))
    need(not any(x[1] for x in cal),"native_D_calibration")
    need(not any(x[1] for x in vals),"native_D_gpu_oracle")
    need(r["native_assets_removed"] is True,"native_D_rollback")
    out.update(status=PASS,phase="complete",native_saved_assets_exact=12,native_source_raw_and_sampler_exact=12,
        same_run_D_Android_shader_gate=True,all_native_mip_gpu_sample_oracles_exact=True,native_assets_removed=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","plan-private","bundle-private","D-receipt","D-verify","private","unity-project","out"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",android_device=False,original_game_runtime_verified=False,material_native_rebinding_verified=False,original_renderer_draw_verified=False,production=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.out.parent/("wm01-native-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_NATIVE_MIP_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
