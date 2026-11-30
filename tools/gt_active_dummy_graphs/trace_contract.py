"""Strict unfiltered same-instance trace admission. No original IDs leave the runner."""
import argparse,json
from collections import Counter
from pathlib import Path
from scripts.t3_same_export_material_texenv import combine_same_export
from tools.gt_top_original_renderer import probe as graph

def check(w1,b02,renderer):
    combined=combine_same_export(w1,b02)
    if (type(renderer) is not dict or renderer.get("schema_version")!=1
        or renderer.get("export_instance")!=w1["export_instance"]
        or type(renderer.get("objects")) is not list or not renderer["objects"]):
        raise ValueError("renderer_trace_instance_or_schema")
    counts=Counter()
    for row in renderer["objects"]:
        if type(row) is not dict or type(row.get("class_id")) is not int or row["class_id"] not in (23,33,43):
            raise ValueError("renderer_trace_class")
        counts[row["class_id"]]+=1
    if not all(counts[c]>0 for c in (23,33,43)):
        raise ValueError("renderer_trace_population")
    typed=graph.trace_map(renderer,{23,33,43})
    if len(typed)!=len(renderer["objects"]):
        raise ValueError("renderer_trace_population")
    if len(combined["objects"])!=len(w1["objects"])+len(b02["objects"]):
        raise ValueError("unexpected_join_population")
    return dict(status="OBSERVED_EXACT_B02_AND_RENDERER_TRACE_CONTRACT",same_export_instance=True,
                texture2d_trace_rows=len(b02["objects"]),renderer_trace_rows=counts[23],
                filter_trace_rows=counts[33],mesh_trace_rows=counts[43],
                trace_rows_discarded=0,original_payload_exported=False,original_identifiers_exported=False,
                original_renderer_draw_verified=False,white_mesh_repair_verified=False,production=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for name in ("w1","b02","renderer","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    if a.out.exists() or any(x.is_symlink() for x in (a.out,*a.out.parents)):
        raise ValueError("unsafe_output")
    try:
        raw=[]
        for path in (a.w1,a.b02,a.renderer):
            if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=128*1024*1024:
                raise ValueError("trace_extent")
            raw.append(json.loads(path.read_text(encoding="utf8")))
        result=check(*raw)
    except Exception as e:
        safe={"renderer_trace_instance_or_schema","renderer_trace_class","renderer_trace_population",
              "unexpected_join_population","trace_extent","Texture trace lacks real Texture2D28 lineage",
              "Different exporter instances cannot be compared","W1 trace contains unexpected asset classes",
              "Malformed private source/export trace"}
        result=dict(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe else "private_failure_"+type(e).__name__,
                    original_payload_exported=False,original_identifiers_exported=False,
                    original_renderer_draw_verified=False,white_mesh_repair_verified=False,production=False,XAPK=False)
    with a.out.open("x",encoding="utf8") as f:json.dump(result,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_ACTIVE_DUMMY_TRACE_CONTRACT "+json.dumps(result,sort_keys=True))
    return 0 if result["status"]=="OBSERVED_EXACT_B02_AND_RENDERER_TRACE_CONTRACT" else 2
if __name__=="__main__":raise SystemExit(main())
