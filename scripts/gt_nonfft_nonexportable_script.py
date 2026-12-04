"""Diagnostic only: do not admit a nonexportable exact tuple."""
from collections import Counter
from scripts.gt_full_nonfft_scene_script_lineage import lineage_index,join_script_trace

def examine(rows,trace):
    admitted,baseline=join_script_trace(rows,trace)
    if admitted or baseline["script_trace_categories"]!=[0,0,0,len(rows),0,0]:
        raise ValueError("prior_partition_changed")
    idx=lineage_index(trace)
    out=[];counts=Counter()
    for r in rows:
        hits=idx[r["script_pointer"]]
        if len(hits)!=1 or hits[0].get("class_id")!=115:
            raise ValueError("prior_partition_changed")
        hit=hits[0]
        if hit.get("exportable") is not False:
            counts["flag_not_explicit_false"]+=1
            continue
        s=hit.get("source")
        if not (type(s) is dict and set(s)=={"owner","path_id"} and
                isinstance(s["owner"],str) and 0<len(s["owner"])<=1024 and
                not any(c in s["owner"] for c in "\0\r\n") and
                type(s["path_id"]) is int and -2**63<=s["path_id"]<2**63 and s["path_id"]!=0):
            counts["invalid_source"]+=1
            continue
        counts["source_shape"]+=1
        out.append(dict(r,source_owner=s["owner"],source_path_id=s["path_id"]))
    order=("flag_not_explicit_false","invalid_source","source_shape")
    if sum(counts.values())!=len(rows):raise ValueError("diagnostic_partition")
    return out,dict(baseline,nonexportable_detail_counts=[counts[k] for k in order],
                    distinct_diagnostic_sources=len({(r["source_owner"],r["source_path_id"]) for r in out}),
                    diagnostic_only=True)
