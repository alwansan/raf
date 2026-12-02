"""Adapt the pinned class104 capture to exactly thirteen owner names, privately."""
import argparse
import hashlib
from pathlib import Path
from tools.gt_ambient_level38_same_export import stage_trace as base
from tools.gt_render_settings_thirteen_scene_export.audit import OWNERS

def render(raw):
    s=base.render(raw).decode("utf8")
    guard='if (asset.ClassID != 104 || asset.Collection.Name != "level38") // Exact RenderSettings only.'
    selected=" && ".join('asset.Collection.Name != "'+o+'"' for o in OWNERS)
    s=base.once(s,guard,"if (asset.ClassID != 104 || ("+selected+")) // Exact selected RenderSettings only.")
    if s.count('json.WriteString("export_instance", exportInstance);')!=3 or s.count("FileMode.CreateNew")!=3:
        raise ValueError("trace_preservation")
    return s.encode("utf8")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--base-helper",type=Path,required=True)
    p.add_argument("--destination",type=Path,required=True)
    x=p.parse_args()
    if x.base_helper.is_symlink() or x.destination.exists() or x.destination.is_symlink() or x.destination.parent.is_symlink():
        raise ValueError("unsafe_private_destination")
    out=render(x.base_helper.read_bytes())
    with x.destination.open("xb") as f:f.write(out)
    print("GT_RENDER_SETTINGS_THIRTEEN_HELPER_SHA256="+hashlib.sha256(out).hexdigest())
