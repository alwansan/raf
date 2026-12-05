"""Stage exact previously tested owner, cast and generic tools plus forwarding census."""
import argparse
from pathlib import Path
from tools.gt_original_script_default_cast.stage import EDITS as CAST_EDITS
from tools.gt_original_script_base_generic.stage import EDITS as GENERIC_EDITS

EDITS=(
    ("public List<BaseGenericRow> GenericRows=new();",
     "public List<BaseGenericRow> GenericRows=new();\n        public List<ForwardRow> ForwardRows=new();"),
    ("r.GenericRows.Add(ScanBaseGeneric(methods[0],CastShape(t),token));",
     "r.GenericRows.Add(ScanBaseGeneric(methods[0],CastShape(t),token));r.ForwardRows.Add(ScanForward(methods[0],t));"),
    ("Selftest();CastSelftest();BaseGenericSelftest();return 0;",
     "Selftest();CastSelftest();BaseGenericSelftest();ForwardSelftest();return 0;"),
    ("generic_rows=r.GenericRows,semantic_binding_verified=false",
     "generic_rows=r.GenericRows,forward_rows=r.ForwardRows,semantic_binding_verified=false"),
)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True);p.add_argument("--destination",type=Path,required=True)
    a=p.parse_args();s=a.source.read_text(encoding="utf8")
    for old,new in CAST_EDITS+GENERIC_EDITS+EDITS:
        if s.count(old)!=1:raise ValueError("base_forward_stage_anchor")
        s=s.replace(old,new,1)
    if a.destination.exists():raise ValueError("base_forward_stage_destination")
    a.destination.write_text(s,encoding="utf8")
if __name__=="__main__":main()
