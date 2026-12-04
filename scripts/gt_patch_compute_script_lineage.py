"""Compose the opt-in class115 hook only AFTER the pinned mesh/compute hooks.

The original W1 helper is authenticated before any change. The existing
patcher still validates pinned exporter and YAML writer bytes and performs
the native texture array override; only a temporary composed helper is used.
"""
import argparse,hashlib,tempfile
from pathlib import Path
from scripts.patch_export_lineage import patch,add_mesh_lineage,add_compute_lineage
from scripts.gt_zip2_payloads import safe

HELPER_GIT_BLOB="4b84a325bb1766583adb4ba6cfd9a23225f23bb9"
COND="asset.ClassID is not (21 or 48) &&"
ANCHOR="        foreach (IExportCollection collection in collections)"
COMPUTE_GATE="!(includeComputeObjects && asset.ClassID == 72) &&"
SCRIPT_GATE="\n                    !(includeScriptObjects && asset.ClassID == 115) &&"
SCRIPT_DECL='        bool includeScriptObjects = Environment.GetEnvironmentVariable(\n            "RAFT_PRIVATE_EXPORT_SCRIPT_LINEAGE") == "1";\n'
MESH_METHOD="    private static void CaptureMeshes("

def script_helper(raw):
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=HELPER_GIT_BLOB:
        raise ValueError("helper_pin")
    # add_mesh_lineage itself authenticates the pristine helper.
    prior=add_compute_lineage(add_mesh_lineage(raw))
    s=prior.decode("utf-8")
    if (s.count(COND)!=1 or s.count(ANCHOR)!=2 or s.count(MESH_METHOD)!=1
            or s.count(COMPUTE_GATE)!=1 or "includeScriptObjects" in s):
        raise ValueError("helper_anchor")
    first=s.index(ANCHOR);second=s.index(ANCHOR,first+len(ANCHOR))
    if not first<s.index(COND)<s.index(MESH_METHOD)<second:
        raise ValueError("helper_order")
    # Change the original object capture, not the independent mesh capture.
    out=(s[:first]+SCRIPT_DECL+s[first:]).replace(COND,COND+SCRIPT_GATE,1)
    if out.replace(SCRIPT_DECL,"",1).replace(SCRIPT_GATE,"",1)!=s:
        raise ValueError("helper_preservation")
    return out.encode("utf-8")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--tool-source",type=Path,required=True);p.add_argument("--helper",type=Path,required=True)
    a=p.parse_args();safe(a.tool_source);safe(a.helper)
    with tempfile.TemporaryDirectory(prefix="gt-script-lineage-helper-") as td:
        h=Path(td)/"RaftExportLineage.cs"
        h.write_bytes(script_helper(a.helper.read_bytes()))
        # Already composed and pinned above. Do not call mesh composition
        # on modified helper bytes a second time.
        patch(a.tool_source,h,native_texture_arrays=True)
    print("GT_SCRIPT_LINEAGE_PATCH_PREPARED",flush=True)
if __name__=="__main__":main()
