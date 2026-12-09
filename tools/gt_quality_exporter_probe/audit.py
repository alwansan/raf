"""Independently compare compiled public table with pinned C# and prior aggregate."""
import argparse,json,re
from pathlib import Path
def need(ok,code):
    if not ok:raise ValueError(code)
def main():
    p=argparse.ArgumentParser();p.add_argument("--log",type=Path,required=True);p.add_argument("--upstream",type=Path,required=True);p.add_argument("--prior",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    prefix="GT_QUALITY_EXPORTER_EXACT_MAP "
    lines=[x[len(prefix):] for x in a.log.read_text().splitlines() if x.startswith(prefix)]
    need(len(lines)==1,"one_observation");q=json.loads(lines[0])
    need(q["status"]=="OBSERVED_PUBLIC_EXPORTER_EXACT_DEFAULT_TABLE" and q["clear_rebuild_controls"]==4 and q["repeated_table_exact"] is True,"controls")
    root=a.upstream/"Source/AssetRipper.SourceGenerated.Extensions"
    e=(root/"QualitySettingsExtensions.cs").read_text(encoding="utf-8-sig")
    t=(root/"BuildTargetGroup.cs").read_text(encoding="utf-8-sig")
    pairs=re.findall(r"dictionary\.Add\(BuildTargetGroup\.(\w+), QualityLevel\.(\w+)\);",e)
    aliases=dict(re.findall(r'BuildTargetGroup\.(\w+)\s*=>\s*"([^"]+)"',t))
    enum=q["exact_enums"]
    need(set(enum)=={"Simple","Good","Fantastic"} and all(type(v) is int for v in enum.values()) and len(set(enum.values()))==3,"enum")
    expected={aliases[group]:enum[label] for group,label in pairs}
    need(len(pairs)==len(expected)==14 and q["public_map"]==expected and q["public_entries"]==14,"exact_public_map")
    valid=sum(0<=v<5 for v in expected.values());invalid=len(expected)-valid
    prior=json.loads(a.prior.read_text())["observed"]
    need(prior["prior_run"]==48262315777 and prior["actual_valid"]==valid==q["valid_for_five"]==6 and prior["actual_out_of_range"]==invalid==q["invalid_for_five"]==8,"prior_counts")
    need(0<=expected["Android"]<5 and not 0<=expected["Standalone"]<5,"prior_platform_class")
    need(all(q[k] is False for k in ("original_private_rows_compared","original_runtime_verified","production","device","XAPK")),"scope")
    q["independent_public_source_join"]=True
    q["matches_actual_aggregate_only"]=True
    q["prior_original_export_run"]=48262315777
    q["selected_policy"]=False
    a.output.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("GT_QUALITY_EXPORTER_EXACT_INDEPENDENT_PASS")
if __name__=="__main__":main()
