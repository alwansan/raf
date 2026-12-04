"""Pure serialized Mesh geometry admission; no UnityPy dependency in unit tests.
Observe the actual binary mesh independently; never repack to force a match.
"""
from hashlib import sha256
from pathlib import Path
import json
from tools.white_mesh_batch.d_android_mesh_contract import descriptor,serialized_descriptor
from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
from tools.white_mesh_batch.d_draw_slot_contract import need
FIELDS=("stream","offset","format","dimension")
SUB=("firstByte","indexCount","topology","baseVertex","firstVertex","vertexCount")
CAP=64*1024**2
def payload(x):
    need(type(x) in (bytes,bytearray,list,tuple) and 0<=len(x)<=CAP,"mesh_bundle_byte_extent")
    if type(x) in (list,tuple):
        need(all(type(v) is int and 0<=v<=255 for v in x),"mesh_bundle_byte_type")
    return bytes(x)
def observe_geometry(tree,read_stream):
    vertex=tree["m_VertexData"];raw=payload(vertex["m_DataSize"]);index=payload(tree["m_IndexBuffer"])
    stream=tree["m_StreamData"]
    off,size,path=stream["offset"],stream["size"],stream["path"]
    need(type(off) is int and type(size) is int and off>=0 and 0<=size<=CAP and type(path) is str,"mesh_bundle_stream_extent")
    if size:
        need(bool(path),"mesh_bundle_stream_extent")
        streamed=payload(read_stream(path,off,size))
        need(len(streamed)==size and (not raw or raw==streamed),"mesh_bundle_stream_drift")
        raw=streamed
    else:need(off==0 and not path,"mesh_bundle_stream_extent")
    g=dict(vertex_count=vertex["m_VertexCount"],vertex_channels=tuple(tuple(a[k] for k in FIELDS) for a in vertex["m_Channels"]),
        vertex_buffer=(len(raw),sha256(raw).hexdigest()),index_format=tree["m_IndexFormat"],
        index_buffer=(len(index),sha256(index).hexdigest()),submesh_ranges=tuple(tuple(a[k] for k in SUB) for a in tree["m_SubMeshes"]))
    return g

def observe(tree,read_stream):
    need(tree.get("m_IsReadable") is True,"mesh_bundle_not_readable")
    g=observe_geometry(tree,read_stream)
    # The only accepted layout is the source-admitted single material slot.
    # This placeholder is local to the descriptor shape, not an asset identity.
    return descriptor(g,g,[("shape",1)],[("shape",1)],0)
def exact(expected,tree,read_stream):
    observed=observe(tree,read_stream)
    need(strict_equal(expected,observed),"mesh_bundle_geometry_drift")
    return observed


SERIALIZED_FIELDS=("vertex_count","vertex_bytes","vertex_sha256","channels","index_bytes","index_sha256","index_format","submesh_ranges")
def geometry_comparison(expected,observed):
    """Only flags/counts; no original hash, channel value or mesh identity."""
    need(type(expected) is dict and type(observed) is dict and set(expected)==set(observed)==set(SERIALIZED_FIELDS),"mesh_bundle_descriptor_schema")
    flags={k:strict_equal(expected[k],observed[k]) for k in SERIALIZED_FIELDS}
    for key in ("channels","submesh_ranges"):
        need(type(expected[key]) is list and type(observed[key]) is list and len(expected[key])<=32 and len(observed[key])<=32,"mesh_bundle_descriptor_schema")
    a,b=expected["channels"],observed["channels"]
    # Discriminator only: the low-nibble hypothesis earns no admission.
    # Preserve the exact original byte and do not infer Unity flag semantics.
    low_only=0;other=0
    for x,y in zip(a,b):
        if strict_equal(x,y):continue
        if (type(x) is list and type(y) is list and len(x)==len(y)==4
            and all(type(k) is int and 0<=k<=255 for k in x+y) and x[:3]==y[:3]
            and x[3]>=16 and 1<=x[3]%16<=4 and y[3]==x[3]%16):low_only+=1
        else:other+=1
    return dict(fields_exact=flags,all_fields_exact=all(flags.values()),
        low_nibble_only_changed_channel_rows=low_only,other_changed_channel_rows=other,
        low_nibble_only_hypothesis=(len(a)==len(b) and low_only>0 and other==0 and all(v for k,v in flags.items() if k!="channels")),
        channel_rows_different=abs(len(expected["channels"])-len(observed["channels"]))+sum(not strict_equal(x,y) for x,y in zip(expected["channels"],observed["channels"])),
        submesh_rows_different=abs(len(expected["submesh_ranges"])-len(observed["submesh_ranges"]))+sum(not strict_equal(x,y) for x,y in zip(expected["submesh_ranges"],observed["submesh_ranges"])))
def compare_serialized(expected,tree,read_stream):
    g=observe_geometry(tree,read_stream)
    observed=serialized_descriptor(g,g,[("shape",1)],[("shape",1)],0)
    return observed,geometry_comparison(expected,observed)
def exact_serialized(expected,tree,read_stream):
    observed,comparison=compare_serialized(expected,tree,read_stream)
    need(comparison["all_fields_exact"] is True,"mesh_bundle_geometry_drift")
    return observed

def layout_receipt_gate(r):
    o=r["observation"];classes={"142":1,"200":1,"21":1,"28":2,"43":1,"48":1}
    need(r["run"]==47298123106 and r["job"]==144922624465 and r["head"]=="5fe05466cd57367f38a9181eb436f1a9f129a8bc" and r["conclusion"]=="success" and r["artifact"]["id"]==15823606841 and r["authored_controls"]==8
         and o["status"]=="OBSERVED_AUTHORED_BUNDLE_LAYOUT" and o["unity_version"]=="2021.3.45f2" and o["module_mode"]=="assetbundle"
         and o["direct_class_ids"]==o["environment_class_ids"]==classes and o["container_rows"]==o["address_matches"]==o["local_typed_addresses"]==6
         and o["mesh_vertex_bytes"]==60 and o["mesh_index_bytes"]==6 and o["mesh_vertex_attributes"]==2 and o["mesh_submeshes"]==1
         and all(o[k] is True for k in ("manifest_preserved","exact_address_table_verified","authored_mesh_geometry_exact","authored_uv_exact","material_signed_parser_exact","source_assets_authored","mesh_probe"))
         and all(o[k] is False for k in ("mesh_streamed","mesh_runtime_readback","mesh_draw_verified","original_payload_exported","game_runtime"))
         and all(v is False for v in r["limits"].values()),"mesh_bundle_layout_history")
def layout_history():
    layout_receipt_gate(json.loads(Path("clients/WHITE_MESH/actual-47298123106.json").read_text()))

def original_runtime_receipt_gate(r):
    o=r["runtime"];g=r["guest"];p=r["pack"];d=r["D_graph"];b=r["build"];c=o["partial_observation"]
    need(r["run"]==47293898667 and r["job"]==144908628369 and r["head"]=="b6d46cdf4582717ccc1b36460e9d7041da928b4c" and r["conclusion"]=="success" and r["artifact"]["id"]==15823591758
         and o["status"]=="OBSERVED_WM01_D_ANDROID_NATIVE_RUNTIME" and o["guest_api"]==30 and o["guest_abi"]=="x86_64" and o["observed_device_family"]=="lavapipe"
         and o["native_textures"]==12 and o["mips"]==134 and o["gpu_points"]==6524 and o["gpu_mismatch_channels"]==0 and o["calibration_points"]==170 and o["calibration_mismatch_channels"]==0 and o["original_materials"]==5 and o["runtime_texture_uv_edges"]==29
         and o["device_runtime_verified"] is True and all(o[k] is False for k in ("original_renderer_draw_verified","original_game_runtime_verified","physical_phone","production","XAPK","original_payload_exported"))
         and g["transport_mode"]=="actual" and g["observed_android_api"]==30 and g["original_assets_loaded"] is True and g["actual_runtime_receipt_pulled"] is True and g["exit"]==0 and g["apk_sha256"]==b["build"]["apk_sha256"]
         and p["status"]=="OBSERVED_WM01_D_ANDROID_NATIVE_BUNDLE" and p["material_rows_exact"]==5 and p["material_uv_slots_exact"]==45 and p["native_slots_exact"]==29 and p["null_slots_exact"]==16 and p["compressed_mip_levels"]==134
         and c["receipt_commitment_exact"] is True and c["observations_are_admission"] is False and c["textures"]["rows_complete_exact"]==12 and c["textures"]["levels_exact"]==134
         and d["distinct_mesh_geometry_exact"]==5 and d["multi_material_graphs"]==1 and d["selected_graph_counts"]=={"source_export_active_graph_exact":5} and d["ordered_material_edges_exact"] is True and d["rollback_exact"] is True,"mesh_original_runtime_history")
def original_runtime_history():
    original_runtime_receipt_gate(json.loads(Path("clients/WHITE_MESH/actual-47293898667.json").read_text()))

def previous_mesh_stage_failure_gate():
    r=json.loads(Path("clients/WHITE_MESH/actual-47301127948.json").read_text())
    need(r["run"]==47301127948 and r["job"]==144932649793 and r["head"]=="24e818cc7d07a64da28c5a2ac702c93d95c1c1fa" and r["conclusion"]=="failure"
        and r["D_graph"]["distinct_mesh_geometry_exact"]==5 and r["D_graph"]["mesh_geometry"]=={"mesh_geometry_exact":5}
        and r["mesh_stage"]=={"status":"INCONCLUSIVE","phase":"mesh_stage_descriptor","failure_reason":"mesh_channel_layout","failure_type":"ValueError","completed_meshes":2,"material_ordinal":2}
        and r["secondary_verify"]["failure_reason"]=="trace_extent" and all(v is False for v in r["limits"].values()),"mesh_previous_stage_failure")

def actual_mesh_drift_receipt_gate(r):
    s=r["stage"];m=r["mesh"];p=r["pack"]
    need(r["run"]==47305585994 and r["job"]==144947627063 and r["head"]=="e8521a5842921b67cfb778f6b209293de767dd33" and r["conclusion"]=="failure" and r["artifact"]["id"]==15828329084
        and s["status"]=="PREPARED_WM01_ANDROID_SINGLE_MESH_STAGE" and s["single_material_meshes"]==4 and s["source_export_geometry_fields_exact"]==40 and s["ordered_material_edges_exact"]==4 and s["source_and_export_unchanged"] is True
        and s["runtime_single_stream_eligible"]==s["runtime_single_stream_deferred"]==2
        and [(x["material_ordinal"],x["active_stream_count"],x["dimensions_outside_one_to_four"]) for x in s["layout_observations"]]==[(0,1,0),(1,1,0),(2,1,1),(4,1,1)]
        and m["status"]=="INCONCLUSIVE" and m["failure_reason"]=="mesh_bundle_geometry_drift" and m["container_exact_address_matches"]==4 and m["container_local_classes"]=={"Mesh":4}
        and [(x["material_ordinal"],x["geometry_exact"],x["mesh_readable"]) for x in m["mesh_observations"]]==[(0,True,False),(1,True,False)]
        and p["status"]=="OBSERVED_WM01_D_ANDROID_NATIVE_BUNDLE" and p["material_rows_exact"]==5 and p["compressed_mip_levels"]==134 and p["native_slots_exact"]==29 and p["null_slots_exact"]==16
        and r["native_transfer_status"]=="OBSERVED_WM01_D_NATIVE_TRANSFER_ABA" and all(v is False for v in r["limits"].values()),"mesh_actual_drift_history")
def authored_meshdata_receipt_gate(r):
    o=r["observation"];b=r["build"];g=r["guest"]
    need(r["run"]==47308817207 and r["job"]==144958590446 and r["head"]=="41d75a3a9b3d93d415217456a30ce2401d35cb4c" and r["conclusion"]=="success" and r["artifact"]["id"]==15827358799 and r["authored_controls"]==14
        and o["status"]=="OBSERVED_AUTHORED_INTERNAL_TRANSPORT" and o["guest_api"]==30 and o["guest_abi"]=="x86_64" and o["actual_backend"]=="Vulkan" and o["device_family"]=="lavapipe"
        and o["mesh_cases_exact"]==2 and o["mesh_streams_exact"]==4 and o["mesh_vertex_bytes_exact"]==140 and o["mesh_index_bytes_exact"]==18 and o["payload_bytes"]==5500000 and o["distinct_payload_byte_values"]==256
        and all(o[k] is True for k in ("authored_mesh_data_exact","bundle_guest_bytes_exact","input_guest_bytes_exact","unity_final_hashes_exact")) and all(o[k] is False for k in ("original_assets_loaded","serialized_to_runtime_verified","mesh_draw_verified","game_runtime","physical_phone","XAPK","gpu_readback_verified"))
        and b["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" and b["child_exit"]==0 and b["compiler_error_codes"]==[] and b["build"]["apk_sha256"]==g["apk_sha256"] and g["transport_mode"]=="control" and g["exit"]==0 and g["actual_runtime_receipt_pulled"] is True and "authored_mesh_calibration_complete" in g["markers"],"mesh_authored_runtime_history")
def latest_mesh_history():
    for name,gate in (("actual-47305585994.json",actual_mesh_drift_receipt_gate),("actual-47308817207.json",authored_meshdata_receipt_gate)):
        gate(json.loads((Path("clients/WHITE_MESH")/name).read_text()))

def authored_flag_receipt_gate(r):
    o=r["observation"];rows=o["flag_observations"]
    need(r["run"]==47314854059 and r["job"]==144979161179 and r["head"]=="b71079ddbbb3bf05f1cc1957f99bf0836669e168" and r["conclusion"]=="success" and r["artifact"]["id"]==15829184488 and r["authored_controls"]==17
        and o["status"]=="OBSERVED_AUTHORED_BUNDLE_LAYOUT" and o["unity_version"]=="2021.3.45f2" and o["flag_rows_observed"]==3 and o["exact_address_table_verified"] is True and o["local_typed_addresses"]==10 and o["direct_class_ids"]["43"]==5 and len(rows)==3
        and all(o[k] is True for k in ("flag_probe","hypothesis_discriminator_only","authored_mesh_geometry_exact")) and all(o[k] is False for k in ("original_flag_encoding_verified","original_readability_change_authorized","mesh_runtime_readback","mesh_draw_verified","game_runtime","original_payload_exported")),"mesh_authored_flag_history")
    for i,x in enumerate(rows):
        need(x["ordinal"]==i and x["input_dimension_high"] is (i!=1) and x["input_readable"] is (i==0)
            and x["editor_readable"] is (i==0) and x["bundle_readable"] is (i==0) and x["editor_uv_dimension"]==2 and x["bundle_uv_dimension"]==(2 if i==1 else 18)
            and all(x[k] is True for k in ("editor_geometry_metadata_exact","readability_exact","staged_bytes_preserved")) and x["geometry_vs_input"]["all_fields_exact"] is True
            and all(v is True for v in x["geometry_vs_input"]["fields_exact"].values())
            and x["geometry_vs_baseline"]["all_fields_exact"] is (i==1),"mesh_authored_flag_history")
def authored_flag_history():
    authored_flag_receipt_gate(json.loads(Path("clients/WHITE_MESH/actual-47314854059.json").read_text()))
    r=json.loads(Path("clients/WHITE_MESH/actual-47312002970.json").read_text())
    need(r["run"]==47312002970 and r["job"]==144969428077 and r["head"]=="1ba5d5ae5b7aa05794c40127fd063a9ccc5e0598" and r["conclusion"]=="failure" and r["stage"]=={"status":"INCONCLUSIVE","phase":"mesh_stage_geometry","failure_type":"AttributeError","failure_reason":"private_failure","completed_meshes":0,"material_ordinal":0,"layout_observations":[]} and r["source_audit"]["mesh_identity_only_body_is_none"] is True and all(v is False for v in r["limits"].values()),"mesh_authored_flag_history")

def original_channel_transform_gate(r):
    s,m=r["stage"],r["mesh"];rows=m["mesh_observations"];layout=s["layout_observations"]
    need(r["run"]==47316669921 and r["job"]==144985378533 and r["head"]=="73b49346873c123f996c613447ef17fbfa17e5e1" and r["conclusion"]=="failure" and r["artifact"]["id"]==15833875563
        and r["D_status"]=="OBSERVED_WM01_FIVE_MATERIAL_D_ANDROID_ADMITTED_ABA" and s["status"]=="PREPARED_WM01_ANDROID_SINGLE_MESH_STAGE" and s["completed_meshes"]==4 and s["source_export_geometry_fields_exact"]==40 and s["ordered_material_edges_exact"]==4 and s["source_and_export_unchanged"] is True
        and m["status"]=="INCONCLUSIVE" and m["failure_reason"]=="mesh_bundle_geometry_drift" and m["container_exact_address_matches"]==4 and m["container_local_classes"]=={"Mesh":4} and m["mesh_rows_compared"]==4 and m["mesh_rows_exact"]==2 and m["low_nibble_only_hypothesis_rows"]==2 and m["mesh_rows_readable"]==0 and len(rows)==len(layout)==4
        and all(v is False for v in r["limits"].values()),"mesh_original_transform_history")
    for x,y,i in zip(rows,layout,(0,1,2,4),strict=True):
        changed=i in (2,4)
        need(x["material_ordinal"]==y["material_ordinal"]==i and y["active_stream_count"]==1 and y["dimension_low_nibble_in_one_to_four"]==int(changed)
            and all(x[k] is False for k in ("source_readable","export_readable","editor_import_readable","mesh_readable","runtime_single_stream_eligible"))
            and x["geometry_exact"] is (not changed) and x["low_nibble_only_hypothesis"] is changed and x["streamed"] is changed
            and x["low_nibble_only_changed_channel_rows"]==int(changed) and x["other_changed_channel_rows"]==x["submesh_rows_different"]==0
            and set(x["fields_exact"])==set(SERIALIZED_FIELDS) and all(v is (not changed if k=="channels" else True) for k,v in x["fields_exact"].items()),"mesh_original_transform_history")
def authored_gpu_readback_gate(r):
    o,g,b=r["observation"],r["guest"],r["build"]
    need(r["run"]==47319555295 and r["job"]==144995207919 and r["head"]=="e034fdcf21078215ca0fb0b32b3de26490da10e5" and r["conclusion"]=="success" and r["artifact"]["id"]==15833821595 and r["authored_controls"]==15
        and o["status"]=="OBSERVED_AUTHORED_INTERNAL_TRANSPORT" and o["guest_api"]==30 and o["guest_abi"]=="x86_64" and o["actual_backend"]=="Vulkan" and o["device_family"]=="lavapipe"
        and all(o[k] is True for k in ("authored_gpu_mesh_readback_exact","unreadable_gpu_mesh_readback_exact","gpu_mesh_handles_released","gpu_mesh_control_complete"))
        and all(o[k] is False for k in ("original_bundle_gpu_mesh_verified","original_assets_loaded","mesh_draw_verified","game_runtime","physical_phone","XAPK"))
        and g["apk_sha256"]==b["build"]["apk_sha256"] and g["actual_runtime_receipt_pulled"] is True and g["exit"]==0 and b["child_exit"]==0 and len(o["gpu_mesh_rows"])==2,"mesh_authored_gpu_history")
    for i,x in enumerate(o["gpu_mesh_rows"]):
        need(x["ordinal"]==i and x["readable"] is (i==0) and x["phase"]=="complete" and all(x[k] is True for k in ("vertex_bytes_exact","index_bytes_exact","metadata_exact","index_attempted","vertex_release_ok","index_release_ok","all_exact")),"mesh_authored_gpu_history")
def original_transform_history():
    for name,gate in (("actual-47316669921.json",original_channel_transform_gate),("actual-47319555295.json",authored_gpu_readback_gate)):
        gate(json.loads((Path("clients/WHITE_MESH")/name).read_text()))

def observed_single_stream_descriptor(expected,observed,ordinal):
    """Separate, narrowly bounded semantic GPU-layout candidate.
    Never returns a raw-serialization pass and never grants runtime credit.
    Re-observe the actual pair; do not mutate input or guess a missing channel.
    """
    need(type(ordinal) is int and ordinal in (0,1,2,4),"mesh_observed_transform_scope")
    comparison=geometry_comparison(expected,observed)
    changed=ordinal in (2,4)
    need((comparison["low_nibble_only_hypothesis"] is True and comparison["low_nibble_only_changed_channel_rows"]==1 and comparison["other_changed_channel_rows"]==0) if changed else comparison["all_fields_exact"] is True,"mesh_observed_transform_scope")
    g=dict(vertex_count=observed["vertex_count"],vertex_channels=observed["channels"],vertex_buffer=(observed["vertex_bytes"],observed["vertex_sha256"]),
        index_buffer=(observed["index_bytes"],observed["index_sha256"]),index_format=observed["index_format"],submesh_ranges=observed["submesh_ranges"])
    candidate=descriptor(g,g,[("shape",1)],[("shape",1)],0)
    return dict(geometry=candidate,raw_serialization_exact=comparison["all_fields_exact"],observed_dimension_transform=changed,runtime_readback_verified=False)
