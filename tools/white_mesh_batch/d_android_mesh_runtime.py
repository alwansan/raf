"""Host verifier for future Android MeshData readback.
Requires exact material and mesh bundle commitments and a source-verified
descriptor for each of four single-material cases. No renderer draw proof.
"""
from tools.white_mesh_batch.d_android_mesh_contract import HEX,integer
from tools.white_mesh_batch.d_draw_slot_contract import need
import re
def strict_equal(a,b):
    # Python bool/int and int/float equality must never admit a receipt.
    if type(a) is not type(b):return False
    if type(a) is dict:
        return a.keys()==b.keys() and all(strict_equal(a[k],b[k]) for k in a)
    if type(a) is list:
        return len(a)==len(b) and all(strict_equal(x,y) for x,y in zip(a,b))
    return a==b
def spec_rows(stage):
    rows=stage["rows"]
    need(type(rows) is list and len(rows)==4,"mesh_runtime_population")
    ordinals=[x["material_ordinal"] for x in rows]
    need(all(integer(i) and 0<=i<5 for i in ordinals) and ordinals==sorted(set(ordinals)),"mesh_runtime_population")
    need(all(type(x.get("descriptor")) is dict for x in rows),"mesh_runtime_layout_ineligible")
    return [dict(material_ordinal=x["material_ordinal"],geometry=x["descriptor"]) for x in rows]
def verify(stage,run,material_sha,mesh_sha,input_sha,receipt):
    need(type(run) is str and bool(re.fullmatch(r"[0-9]+-[0-9]+",run)) and stage["run_id"]==run and receipt.get("run_id")==run,"mesh_runtime_commitment")
    need(all(type(x) is str and HEX.fullmatch(x) for x in (material_sha,mesh_sha,input_sha)) and material_sha!=mesh_sha
         and receipt.get("material_bundle_sha256")==material_sha and receipt.get("mesh_bundle_sha256")==mesh_sha and receipt.get("input_sha256")==input_sha,"mesh_runtime_commitment")
    need(receipt.get("android_player") is True and receipt.get("backend")=="Vulkan" and receipt.get("device_family")=="lavapipe" and receipt.get("unity_version")=="2021.3.45f2" and receipt.get("guest_api")==30 and type(receipt.get("guest_api")) is int,"mesh_runtime_environment")
    expected=spec_rows(stage);observed=receipt.get("rows")
    need(type(observed) is list and len(observed)==4,"mesh_runtime_population")
    total_v=total_i=0
    for e,o in zip(expected,observed,strict=True):
        need(type(o) is dict and type(o.get("material_ordinal")) is int and o["material_ordinal"]==e["material_ordinal"] and all(o.get(k) is True for k in ("readable","single_stream","mesh_material_binding_exact")),"mesh_runtime_identity")
        need(strict_equal(o.get("geometry"),e["geometry"]),"mesh_runtime_descriptor_drift")
        total_v+=e["geometry"]["vertex_bytes"];total_i+=e["geometry"]["index_bytes"]
    need(receipt.get("status")=="OBSERVED_MESH_READBACK_ONLY" and receipt.get("phase")=="complete" and receipt.get("distinct_mesh_objects") is True and receipt.get("distinct_material_objects") is True and not receipt.get("failure_category"),"mesh_runtime_incomplete")
    return dict(status="OBSERVED_WM01_ANDROID_SINGLE_MESH_READBACK",mesh_rows_exact=4,vertex_buffer_bytes_exact=total_v,index_buffer_bytes_exact=total_i,ordered_material_edges_exact=4,original_renderer_draw_verified=False,original_game_runtime_verified=False,physical_phone=False,XAPK=False,original_payload_exported=False)
