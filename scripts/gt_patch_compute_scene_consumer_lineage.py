"""Opt-in exact scene MonoBehaviour lineage, composed after class115/mesh/compute."""
import argparse,tempfile
from pathlib import Path
from scripts.gt_patch_compute_script_lineage import script_helper,COND,ANCHOR,MESH_METHOD
from scripts.patch_export_lineage import patch
from scripts.gt_zip2_payloads import safe
DECL='        bool includeSceneConsumerObjects = Environment.GetEnvironmentVariable(\n            "RAFT_PRIVATE_EXPORT_SCENE_CONSUMER_LINEAGE") == "1";\n'
GATE='\n                    !(includeSceneConsumerObjects && asset.ClassID == 114 && collection.GetType().FullName == "AssetRipper.Export.UnityProjects.Project.SceneExportCollection") &&'
def compose(raw):
    s=script_helper(raw).decode("utf-8")
    if s.count(COND)!=1 or s.count(ANCHOR)!=2 or "includeSceneConsumerObjects" in s:raise ValueError("scene_hook_anchor")
    i=s.index(ANCHOR)
    out=(s[:i]+DECL+s[i:]).replace(COND,COND+GATE,1)
    if out.replace(DECL,"",1).replace(GATE,"",1)!=s or out.index(GATE)>=out.index(MESH_METHOD):raise ValueError("scene_hook_preservation")
    return out.encode("utf-8")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--tool-source",type=Path,required=True);p.add_argument("--helper",type=Path,required=True)
    a=p.parse_args();safe(a.tool_source);safe(a.helper)
    with tempfile.TemporaryDirectory(prefix="gt-scene-consumer-helper-") as td:
        h=Path(td)/"RaftExportLineage.cs";h.write_bytes(compose(a.helper.read_bytes()))
        patch(a.tool_source,h,native_texture_arrays=True)
    print("GT_SCENE_CONSUMER_LINEAGE_PATCH_PREPARED",flush=True)
if __name__=="__main__":main()
