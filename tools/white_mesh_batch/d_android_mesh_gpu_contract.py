"""Private GPU-layout candidate and receipt boundary, not yet activated.
Only the four historically observed original single-material cases are eligible.
Raw serialization stays separate; no expected geometry is sent to the guest.
"""
import re,json
from pathlib import Path
from tools.white_mesh_batch.d_android_mesh_contract import HEX,staged_mesh_rows
from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
from tools.white_mesh_batch.d_android_mesh_bundle_contract import original_transform_history,observed_single_stream_descriptor
from tools.white_mesh_batch.d_draw_slot_contract import need

ORDINALS=[0,1,2,4]
PLAN="PREPARED_WM01_ORIGINAL_GPU_MESH_CANDIDATE"
PASS="OBSERVED_WM01_ORIGINAL_GPU_MESH_READBACK"
def commitment(run,*hashes):
    need(type(run) is str and re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and all(type(x) is str and HEX.fullmatch(x) for x in hashes),"mesh_gpu_commitment")
def make_plan(stage,observed,run,stage_sha,mesh_sha,*,history=True):
    # Caller must derive observed from independently read actual local Mesh43
    # objects, and stage/bundle SHA from the immutable same-run private files.
    # This function is not an AssetBundle parser or admission by itself.
    if history:original_transform_history()
    commitment(run,stage_sha,mesh_sha)
    need(stage["run_id"]==run and type(observed) is list and len(observed)==4,"mesh_gpu_plan")
    rows=staged_mesh_rows(stage)
    need(strict_equal([x["material_ordinal"] for x in rows],ORDINALS) and strict_equal([x["material_ordinal"] for x in observed],ORDINALS),"mesh_gpu_plan")
    out=[]
    for s,o in zip(rows,observed,strict=True):
        i=s["material_ordinal"]
        need(all(s.get(k) is False for k in ("source_readable","export_readable")) and o.get("bundle_readable") is False and o.get("streamed") is (i in (2,4)),"mesh_gpu_readability")
        c=observed_single_stream_descriptor(s["serialized_descriptor"],o["serialized_descriptor"],i)
        out.append(dict(material_ordinal=i,**c))
    return dict(status=PLAN,run_id=run,stage_sha256=stage_sha,mesh_bundle_sha256=mesh_sha,rows=out,
        raw_serialization_exact_rows=sum(x["raw_serialization_exact"] for x in out),
        observed_dimension_transform_rows=sum(x["observed_dimension_transform"] for x in out),
        original_gpu_mesh_readback_verified=False,renderer_draw_verified=False,game_runtime=False,XAPK=False)

def verify(plan,run,material_sha,mesh_sha,input_sha,receipt):
    commitment(run,material_sha,mesh_sha,input_sha,plan["stage_sha256"])
    need(material_sha!=mesh_sha and plan["status"]==PLAN and plan["run_id"]==receipt.get("run_id")==run and plan["mesh_bundle_sha256"]==receipt.get("mesh_bundle_sha256")==mesh_sha and receipt.get("material_bundle_sha256")==material_sha and receipt.get("input_sha256")==input_sha,"mesh_gpu_commitment")
    need(receipt.get("android_player") is True and receipt.get("backend")=="Vulkan" and receipt.get("device_family")=="lavapipe" and receipt.get("unity_version")=="2021.3.45f2" and type(receipt.get("guest_api")) is int and receipt["guest_api"]==30,"mesh_gpu_environment")
    expected,actual=plan["rows"],receipt.get("rows")
    need(type(expected) is list and type(actual) is list and len(expected)==len(actual)==4 and strict_equal([x["material_ordinal"] for x in expected],ORDINALS) and strict_equal([x["material_ordinal"] for x in actual],ORDINALS),"mesh_gpu_population")
    need(plan["raw_serialization_exact_rows"]==2 and plan["observed_dimension_transform_rows"]==2 and plan["original_gpu_mesh_readback_verified"] is False,"mesh_gpu_plan")
    vb=ib=0
    for e,o in zip(expected,actual,strict=True):
        changed=e["material_ordinal"] in (2,4)
        need(e["raw_serialization_exact"] is (not changed) and e["observed_dimension_transform"] is changed and e["runtime_readback_verified"] is False,"mesh_gpu_plan")
        need(o.get("readable") is False and all(o.get(k) is True for k in ("single_stream","mesh_material_binding_exact","default_buffer_targets","vertex_read","index_read","vertex_released","index_released")) and o.get("phase")=="complete" and not o.get("failure_category"),"mesh_gpu_readback")
        need(strict_equal(o.get("geometry"),e["geometry"]),"mesh_gpu_geometry_drift")
        vb+=e["geometry"]["vertex_bytes"];ib+=e["geometry"]["index_bytes"]
    need(receipt.get("status")=="OBSERVED_ORIGINAL_GPU_MESH_ATTEMPTS" and receipt.get("phase")=="complete" and not receipt.get("failure_category") and all(receipt.get(k) is True for k in ("distinct_mesh_objects","distinct_material_objects","bundle_unloaded")),"mesh_gpu_incomplete")
    return dict(status=PASS,mesh_rows_exact=4,vertex_buffer_bytes_exact=vb,index_buffer_bytes_exact=ib,ordered_material_edges_exact=4,
        raw_serialization_exact_rows=2,observed_dimension_transform_rows=2,all_four_raw_serialization_exact=False,
        original_gpu_mesh_readback_verified=True,renderer_draw_verified=False,game_runtime=False,physical_phone=False,XAPK=False,original_payload_exported=False)

def loaded_gpu_receipt_gate(r):
    o,g,b=r["observation"],r["guest"],r["build"]
    need(r["run"]==47321332716 and r["job"]==145001287726 and r["head"]=="71cea0330cbcb994009df917617c310adabe401c" and r["conclusion"]=="success" and r["artifact"]["id"]==15833894049 and r["authored_controls"]==15
        and o["status"]=="OBSERVED_AUTHORED_INTERNAL_TRANSPORT" and o["guest_api"]==30 and o["guest_abi"]=="x86_64" and o["actual_backend"]=="Vulkan" and o["device_family"]=="lavapipe"
        and all(o[k] is True for k in ("authored_loaded_bundle_gpu_mesh_exact","authored_loaded_bundle_sha_exact","authored_loaded_default_targets_required","gpu_mesh_control_complete"))
        and all(o[k] is False for k in ("original_bundle_gpu_mesh_verified","original_assets_loaded","mesh_draw_verified","game_runtime","physical_phone","XAPK"))
        and b["child_exit"]==0 and b["build"]["apk_sha256"]==g["apk_sha256"] and g["actual_runtime_receipt_pulled"] is True and g["exit"]==0 and "authored_loaded_mesh_complete" in g["markers"] and len(o["authored_loaded_gpu_mesh_rows"])==2,"mesh_loaded_gpu_history")
    for i,x in enumerate(o["authored_loaded_gpu_mesh_rows"]):
        need(x["ordinal"]==i and x["readable"] is (i==0) and x["phase"]=="complete" and all(x[k] is True for k in ("vertex_bytes_exact","index_bytes_exact","metadata_exact","index_attempted","vertex_release_ok","index_release_ok","all_exact")),"mesh_loaded_gpu_history")
def loaded_gpu_history():
    original_transform_history()
    loaded_gpu_receipt_gate(json.loads(Path("clients/WHITE_MESH/actual-47321332716.json").read_text()))

PACK="OBSERVED_WM01_ANDROID_MESH_GPU_CANDIDATE"
def gpu_request(stage,stage_sha,pack,plan,plan_sha,run,mesh_sha,material_sha):
    loaded_gpu_history()
    commitment(run,stage_sha,plan_sha,mesh_sha,material_sha)
    need(stage["run_id"]==run and mesh_sha!=material_sha and plan["status"]==PLAN and plan["run_id"]==run and plan["stage_sha256"]==stage_sha and plan["mesh_bundle_sha256"]==mesh_sha
        and pack["status"]==PACK and pack["phase"]=="complete" and pack["run_id"]==run and pack["stage_sha256"]==stage_sha and pack["bundle_sha256"]==mesh_sha and pack["gpu_plan_sha256"]==plan_sha
        and pack["container_entries"]==pack["container_exact_address_matches"]==4 and pack["container_external_or_null"]==0 and pack["container_local_classes"]=={"Mesh":4}
        and pack["mesh_rows_compared"]==4 and pack["mesh_rows_exact"]==2 and pack["mesh_rows_readable"]==0 and pack["low_nibble_only_hypothesis_rows"]==2
        and pack["device_runtime_verified"] is False and plan["original_gpu_mesh_readback_verified"] is False and plan["raw_serialization_exact_rows"]==2 and plan["observed_dimension_transform_rows"]==2
        and strict_equal([x["material_ordinal"] for x in staged_mesh_rows(stage)],ORDINALS) and strict_equal([x["material_ordinal"] for x in plan["rows"]],ORDINALS),"mesh_gpu_commitment")
    return dict(mesh_probe=True,mesh_gpu_probe=True,mesh_bundle_sha256=mesh_sha,mesh_ordinals=ORDINALS[:])


def partial_observation(plan,run,material_sha,mesh_sha,input_sha,receipt):
    """Bounded diagnostic only. Do not publish hashes, geometry or exception text.
    A partially matching row never substitutes for the joint strict receipt.
    """
    out=dict(receipt_commitment_exact=False,environment_exact=False,observations_are_admission=False,
        rows_observed=0,rows_identity_exact=0,rows_vertex_exact=0,rows_index_exact=0,rows_metadata_exact=0,
        rows_complete_exact=0,rows=[],renderer_draw_verified=False,game_runtime=False)
    if type(receipt) is not dict:return out
    try:
        commitment(run,material_sha,mesh_sha,input_sha,plan["stage_sha256"])
        exact=(material_sha!=mesh_sha and plan["status"]==PLAN and plan["run_id"]==receipt.get("run_id")==run
            and plan["mesh_bundle_sha256"]==receipt.get("mesh_bundle_sha256")==mesh_sha
            and receipt.get("material_bundle_sha256")==material_sha and receipt.get("input_sha256")==input_sha)
    except (KeyError,TypeError,ValueError):exact=False
    out["receipt_commitment_exact"]=exact
    if not exact:return out
    out["environment_exact"]=(receipt.get("android_player") is True and receipt.get("backend")=="Vulkan"
        and receipt.get("device_family")=="lavapipe" and receipt.get("unity_version")=="2021.3.45f2"
        and type(receipt.get("guest_api")) is int and receipt["guest_api"]==30)
    def category(x):
        if type(x) is not str or not x:return None
        return x if x in {"InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","NotSupportedException","ObjectDisposedException","MissingMethodException","EntryPointNotFoundException","TypeLoadException","ArgumentNullException","ArgumentOutOfRangeException","OverflowException","IndexOutOfRangeException","AccessViolationException"} else "other"
    def phase(x,allowed):return x if type(x) is str and x in allowed else "unknown"
    out["phase"]=phase(receipt.get("phase"),{"start","bundle_load","readback","unload","complete"})
    out["failure_category"]=category(receipt.get("failure_category"))
    out["bundle_unloaded"]=receipt.get("bundle_unloaded") is True
    if not out["environment_exact"]:return out
    expected,actual=plan.get("rows"),receipt.get("rows")
    if type(expected) is not list or len(expected)!=4 or type(actual) is not list or len(actual)>4:return out
    if not all(type(x) is dict for x in expected) or not strict_equal([x.get("material_ordinal") for x in expected],ORDINALS):return out
    out["rows_observed"]=len(actual)
    for e,o in zip(expected,actual):
        q=dict(ordinal=e["material_ordinal"],identity_exact=False,vertex_exact=False,index_exact=False,metadata_exact=False,complete_exact=False)
        out["rows"].append(q)
        if type(o) is not dict or not strict_equal(o.get("material_ordinal"),e["material_ordinal"]):continue
        q.update(phase=phase(o.get("phase"),{"entry","metadata","vertex_read","index_read","release","complete"}),
            failure_category=category(o.get("failure_category")),readability_exact=o.get("readable") is False,
            default_buffer_targets=o.get("default_buffer_targets") is True,single_stream=o.get("single_stream") is True,
            binding_exact=o.get("mesh_material_binding_exact") is True,
            vertex_released=o.get("vertex_released") is True,index_released=o.get("index_released") is True)
        # Optional bounded stages from newer diagnostics; historical receipts remain valid.
        allowed_read_stages={"get_handle","handle_check","extent_invalid","extent_smaller","extent_larger","extent_exact","index_range","request","wait","readback_status","copy","length","hash","complete"}
        for prefix in ("vertex","index"):
            k=prefix+"_read_stage"
            if k in o:q[k]=phase(o[k],allowed_read_stages)
            k=prefix+"_failure_category"
            if k in o:q[k]=category(o[k])
        q["identity_exact"]=all(q[k] for k in ("readability_exact","default_buffer_targets","single_stream","binding_exact"))
        if not q["identity_exact"]:continue
        g,x=e.get("geometry"),o.get("geometry")
        if type(g) is not dict or type(x) is not dict:continue
        def fields(keys):return all(k in g and k in x and strict_equal(g[k],x[k]) for k in keys)
        q["vertex_exact"]=o.get("vertex_read") is True and fields(("vertex_bytes","vertex_sha256"))
        q["index_exact"]=o.get("index_read") is True and fields(("index_bytes","index_sha256"))
        q["metadata_exact"]=fields(("vertex_count","vertex_stride","index_format","attributes","submeshes"))
        q["complete_exact"]=all(q[k] for k in ("vertex_exact","index_exact","metadata_exact","vertex_released","index_released")) and q["phase"]=="complete" and not o.get("failure_category") and strict_equal(g,x)
    for k in ("identity_exact","vertex_exact","index_exact","metadata_exact","complete_exact"):
        out["rows_"+k]=sum(q[k] is True for q in out["rows"])
    return out
