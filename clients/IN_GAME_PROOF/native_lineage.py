"""Compose native mesh and compute lineage with the proven target trace.
Only a disposable public exporter copy is modified. No game source emitted.
"""
import argparse
from pathlib import Path
from scripts import patch_export_lineage as native
from scripts.b02_stage_texture_lineage import METHOD_ANCHOR
from tools.gt_rank2_b46_provenance import stage as target

def render(raw):
    text=target.render(raw).decode("utf-8")
    a='        string? rendererPath = Environment.GetEnvironmentVariable("RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE");'
    b='        if (string.IsNullOrEmpty(path) && string.IsNullOrEmpty(texturePath) && string.IsNullOrEmpty(rendererPath))'
    c='        string exportInstance = Guid.NewGuid().ToString("N");'
    for x in (a,b,c,METHOD_ANCHOR):
        if text.count(x)!=1:raise ValueError("native_lineage_anchor")
    text=text.replace(a,a+'\n        string? meshPath = Environment.GetEnvironmentVariable("RAFT_PRIVATE_EXPORT_MESH_LINEAGE");')
    text=text.replace(b,b[:-1]+' && string.IsNullOrEmpty(meshPath))')
    text=text.replace(c,c+'\n        if (!string.IsNullOrEmpty(meshPath))\n            CaptureMeshes(container, collections, meshPath, exportInstance);')
    text=text.replace(METHOD_ANCHOR,native.MESH_CAPTURE+METHOD_ANCHOR)
    result=native.add_compute_lineage(text.encode())
    if result.count(b'json.WriteString("export_instance", exportInstance);')!=3 or result.count(b'CaptureMeshes(')!=2 or result.count(b'RAFT_PRIVATE_EXPORT_COMPUTE_LINEAGE')!=1:
        raise ValueError("native_lineage_composition")
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--base-helper",type=Path,required=True);p.add_argument("--destination",type=Path,required=True)
    a=p.parse_args()
    if a.base_helper.is_symlink() or a.destination.exists() or a.destination.is_symlink():raise ValueError("unsafe_native_helper")
    raw=render(a.base_helper.read_bytes())
    with a.destination.open("xb") as f:f.write(raw)
    print("RAFT_INDEPENDENT_NATIVE_LINEAGE_COMPOSED=true")
if __name__=="__main__":main()
