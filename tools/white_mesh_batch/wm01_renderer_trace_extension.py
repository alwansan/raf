"""Private extension of the pinned W1/B02 renderer lineage to all six
already-supported serialized Renderer classes. Trace only; no export policy
or original source mutation. Private identifiers must never be uploaded.
"""
import argparse,unittest
from pathlib import Path
from tools.gt_rank2_b46_provenance import stage as prior
from scripts.b03_verify_renderer_material_links import RENDERERS

OLD="if (asset.ClassID is not (23 or 33 or 43)) // Native MeshRenderer23, MeshFilter33, Mesh43 only."
NEW="if (asset.ClassID is not (23 or 33 or 43 or 96 or 120 or 137 or 199 or 212)) // WM01 supported renderer classes and native mesh dependencies."

def render(base):
    raw=prior.render(base).decode("utf-8")
    if set(map(int,RENDERERS))!={23,96,120,137,199,212} or raw.count(OLD)!=1 or NEW in raw:
        raise ValueError("renderer_lineage_extension_anchor")
    return raw.replace(OLD,NEW).encode("utf-8")

def main():
    p=argparse.ArgumentParser();p.add_argument("--base-helper",type=Path,required=True);p.add_argument("--destination",type=Path,required=True);a=p.parse_args()
    if a.base_helper.is_symlink() or any(x.is_symlink() for x in (a.destination,*a.destination.parents)):raise ValueError("unsafe_private_trace_stage")
    with a.destination.open("xb") as f:f.write(render(a.base_helper.read_bytes()))
    print("WM01_ALL_SUPPORTED_RENDERER_LINEAGE_STAGED=true")

class Controls(unittest.TestCase):
    def test_only_class_filter_changes(self):
        raw=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
        old=prior.render(raw);new=render(raw)
        self.assertEqual(new.replace(NEW.encode(),OLD.encode()),old)
        self.assertEqual(new.count(NEW.encode()),1)
        self.assertEqual(new.count(b'json.WriteString("export_instance", exportInstance);'),3)
    def test_reject_unpinned_helper(self):
        with self.assertRaises(ValueError):render(b"wrong")

if __name__=="__main__":main()
