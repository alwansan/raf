"""Read the exact Mesh43 YAML, not the identity-only renderer graph entry.
No new parser, no changes to original asset bytes.
"""
from scripts import gt_verify_original_mesh_export as geo
from scripts.compare_exported_mesh_geometry import load_mesh_yaml
from tools.white_mesh_batch.d_android_mesh_contract import readability

def exact_export_observation(path,fid):
    text=path.read_text(encoding="utf-8-sig")
    tree=load_mesh_yaml(geo.full_mesh_document_body(text,fid),document_body=True)
    vertex=tree["m_VertexData"]
    raw=geo.hex_payload(vertex["_typelessdata"])
    geo.require_inline_export_storage(tree,raw)
    indices=geo.hex_payload(tree["m_IndexBuffer"])
    return geo.geometry(tree,raw,indices,exported=True),readability(tree)
