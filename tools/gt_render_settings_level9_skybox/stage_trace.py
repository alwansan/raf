"""Stage one exact level9 class104 trace without changing W1/B02."""
import argparse
import hashlib
from pathlib import Path
from tools.gt_ambient_level38_same_export import stage_trace as base

def render(raw):
    text=base.render(raw).decode("utf8")
    text=base.once(text,'asset.Collection.Name != "level38"','asset.Collection.Name != "level9"')
    return text.encode("utf8")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--base-helper",type=Path,required=True)
    p.add_argument("--destination",type=Path,required=True)
    x=p.parse_args()
    if x.base_helper.is_symlink() or x.destination.exists() or x.destination.is_symlink() or x.destination.parent.is_symlink():
        raise ValueError("unsafe_private_destination")
    out=render(x.base_helper.read_bytes())
    with x.destination.open("xb") as f:f.write(out)
    print("GT_LEVEL9_SKYBOX_HELPER_SHA256="+hashlib.sha256(out).hexdigest())
