"""Stage a private extension of pinned owner and cast tools, without modifying either."""
import argparse
from pathlib import Path
from tools.gt_original_script_default_cast.stage import EDITS as CAST_EDITS

EDITS = (
    ("public CastResult Cast=new CastResult();",
     "public CastResult Cast=new CastResult();\n        public List<BaseGenericRow> GenericRows=new();"),
    ("r.Cast.Rows.Add(ScanCast(methods[0],CastShape(t),token));",
     "r.Cast.Rows.Add(ScanCast(methods[0],CastShape(t),token));r.GenericRows.Add(ScanBaseGeneric(methods[0],CastShape(t),token));"),
    ("Selftest();CastSelftest();return 0;",
     "Selftest();CastSelftest();BaseGenericSelftest();return 0;"),
    ("JsonSerializer.Serialize(r.Cast.Report(),new JsonSerializerOptions{IncludeFields=true})",
     "JsonSerializer.Serialize(new {cast=r.Cast.Report(),generic_rows=r.GenericRows,semantic_binding_verified=false,exact_instruction_mapping_verified=false,stack_provenance_verified=false},new JsonSerializerOptions{IncludeFields=true})"),
)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--destination",type=Path,required=True)
    a=p.parse_args()
    s=a.source.read_text(encoding="utf8")
    for old,new in CAST_EDITS+EDITS:
        if s.count(old)!=1: raise ValueError("base_generic_stage_anchor")
        s=s.replace(old,new,1)
    if a.destination.exists(): raise ValueError("base_generic_stage_destination")
    a.destination.write_text(s,encoding="utf8")
if __name__=="__main__":main()
