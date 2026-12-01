"""Private opt-in extension of the reviewed same-instance W1/B02/renderer helper.
Only W1's optional filter changes; B02 and the production exporter stay unchanged.
"""
import argparse
from pathlib import Path
from tools.gt_top_original_renderer import stage as prior

FLAG='"RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE") == "1";'
NEW='"RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE") == "1";'
OLD_CLASSES='asset.ClassID is (28 or 84 or 89 or 117 or 187)'
NEW_CLASSES='asset.ClassID is (28 or 84 or 86 or 89 or 117 or 187 or 188)'

def render(base):
    text=prior.render(base).decode("utf-8")
    for old,new in ((FLAG,NEW),(OLD_CLASSES,NEW_CLASSES)):
        if text.count(old)!=1 or new in text:
            raise ValueError("provenance_trace_anchor")
        text=text.replace(old,new)
    if text.count('json.WriteBoolean("exportable", collection.Exportable);')!=1:
        raise ValueError("provenance_exportable_anchor")
    return text.encode("utf-8")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base-helper",type=Path,required=True)
    p.add_argument("--destination",type=Path,required=True)
    a=p.parse_args()
    if a.base_helper.is_symlink() or any(x.is_symlink() for x in (a.destination,*a.destination.parents)):
        raise ValueError("unsafe_provenance_stage")
    with a.destination.open("xb") as f:
        f.write(render(a.base_helper.read_bytes()))
    print("GT_B46_ALL_TEXTURE_PROVENANCE_STAGED=true")
if __name__=="__main__":main()
