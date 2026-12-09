"""Private opt-in class1 exportable-asset capture, same export instance.
Preserve existing scene/compute/script/mesh trace and original exporter.
"""
import argparse,tempfile,unittest
from pathlib import Path
from scripts.gt_patch_compute_scene_consumer_lineage import compose as prior
from scripts.patch_export_lineage import patch,MESH_CAPTURE,w1
from scripts.gt_zip2_payloads import safe
ANCHOR='            CaptureMeshes(container, collections, meshPath, instance);'
CALL='''
        string? gameObjectPath = Environment.GetEnvironmentVariable("RAFT_PRIVATE_EXPORT_GAMEOBJECT_LINEAGE");
        if (!string.IsNullOrEmpty(gameObjectPath))
        {
            CaptureGameObjects(container, collections, gameObjectPath, instance);
        }
'''
def capture():
    s=MESH_CAPTURE.replace("CaptureMeshes","CaptureGameObjects").replace('"meshes"','"gameobjects"').replace(
        'asset.ClassID != 43','asset.ClassID != 1').replace(
        '            foreach (IUnityObjectBase asset in collection.Assets)',
        '            if (!collection.Exportable)\n                continue;\n            foreach (IUnityObjectBase asset in collection.ExportableAssets)').replace(
        '                Identity(json, "source", asset);',
        '                json.WriteNumber("class_id", asset.ClassID);\n                Identity(json, "source", asset);\n                json.WriteString("collection_type", collection.GetType().FullName);')
    if s.count("collection.ExportableAssets")!=1 or s.count("asset.ClassID != 1")!=1 or s.count("CreateExportPointer")!=1:raise ValueError("capture_anchor")
    return s
def compose(raw):
    s=prior(raw).decode("utf-8");body=capture()
    if s.count(ANCHOR)!=1 or s.count(w1.METHOD_ANCHOR)!=1 or "CaptureGameObjects" in s:raise ValueError("gameobject_anchor")
    out=s.replace(ANCHOR,ANCHOR+CALL,1).replace(w1.METHOD_ANCHOR,body+w1.METHOD_ANCHOR,1)
    if out.replace(CALL,"",1).replace(body,"",1)!=s:raise ValueError("gameobject_preservation")
    return out.encode("utf-8")
class Controls(unittest.TestCase):
    def test_capture_scope(self):
        s=capture();self.assertIn("collection.ExportableAssets",s);self.assertIn("asset.ClassID != 1",s);self.assertNotIn("asset.ClassID != 43",s)
    def test_preserve(self):
        p=Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs");raw=p.read_bytes()
        self.assertEqual(compose(raw).decode().replace(CALL,"",1).replace(capture(),"",1),prior(raw).decode())
    def test_unpinned_helper_reject(self):
        with self.assertRaises(ValueError):compose(b"fixture")
def main():
    p=argparse.ArgumentParser();p.add_argument("--tool-source",type=Path,required=True);p.add_argument("--helper",type=Path,required=True)
    a=p.parse_args();safe(a.tool_source);safe(a.helper)
    with tempfile.TemporaryDirectory(prefix="gt-gameobject-helper-") as td:
        h=Path(td)/"RaftExportLineage.cs";h.write_bytes(compose(a.helper.read_bytes()))
        patch(a.tool_source,h,native_texture_arrays=True)
    print("GT_GAMEOBJECT_LINEAGE_PATCH_PREPARED",flush=True)
if __name__=="__main__":main()
