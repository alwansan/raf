"""Opt-in class115 instrumentation; retain all prior lineage gates.

Use with a fresh pinned exporter checkout only. This wrapper writes a temporary
helper and delegates all exporter source validation and patching to the
existing pinned implementation. It does not modify the shared helper.
"""
import argparse,hashlib,tempfile
from pathlib import Path
from scripts.patch_export_lineage import patch
from scripts.gt_zip2_payloads import safe

HELPER_GIT_BLOB="4b84a325bb1766583adb4ba6cfd9a23225f23bb9"
COND="asset.ClassID is not (21 or 48) &&"
ANCHOR="        foreach (IExportCollection collection in collections)"
def script_helper(raw):
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=HELPER_GIT_BLOB:
        raise ValueError("helper_pin")
    s=raw.decode("utf-8")
    if s.count(COND)!=1 or s.count(ANCHOR)!=1 or "includeScriptObjects" in s:
        raise ValueError("helper_anchor")
    # Leave the compute instrumentation anchor intact.
    s=s.replace(ANCHOR,'        bool includeScriptObjects = Environment.GetEnvironmentVariable(\n            "RAFT_PRIVATE_EXPORT_SCRIPT_LINEAGE") == "1";\n'+ANCHOR)
    return s.replace(COND,COND+'\n                    !(includeScriptObjects && asset.ClassID == 115) &&').encode("utf-8")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--tool-source",type=Path,required=True);p.add_argument("--helper",type=Path,required=True)
    a=p.parse_args();safe(a.tool_source);safe(a.helper)
    with tempfile.TemporaryDirectory(prefix="gt-script-lineage-helper-") as td:
        h=Path(td)/"RaftExportLineage.cs"
        h.write_bytes(script_helper(a.helper.read_bytes()))
        patch(a.tool_source,h,mesh_lineage=True,native_texture_arrays=True,compute_lineage=True)
    print("GT_SCRIPT_LINEAGE_PATCH_PREPARED",flush=True)
if __name__=="__main__":main()
