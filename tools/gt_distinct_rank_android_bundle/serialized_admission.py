"""Rank2-only exact serialized keyword dialect, grounded in Actual46614333983.
No projection of an actual row. The existing strict verifier still checks
every complete serialized key, using independently source-derived expected sets.
"""
from scripts.gt_runtime_keyword_contract import keyword_set

COUNTS=(8,13,8,4)
FIXED=(frozenset(("DIRECTIONAL",)),frozenset(),frozenset(),frozenset(("UNITY_PASS_SHADOWCASTER",)))
RELATIONS=("source_full_only","both","both","engine_only")
def need(ok,why):
    if not ok:raise ValueError(why)

def exact_serialized_keys(src,engine_sets,pairs):
    need(len(src["routes"])==len(engine_sets)==len(pairs)==4,"serialized_fixed_route_population")
    expected=[]
    for i,(row,engine,pair,n,fixed) in enumerate(zip(src["routes"],engine_sets,pairs,COUNTS,FIXED,strict=True)):
        original=[keyword_set(x["enabled"]) for x in row["routes"]]
        need(len(original)==len(set(original))==len(engine)==len(pair["variants"])==n,"serialized_fixed_route_population")
        # Only these original pass-fixed keys have an independently bound
        # relation. All other keywords must remain present in the exact set.
        need(all(fixed<=f for f in original),"serialized_fixed_route_contract")
        mapped=[f-fixed for f in original]
        need(len(set(mapped))==n and set(mapped)==engine,"serialized_fixed_route_contract")
        need(all(keyword_set(v["sourceKeywords"])==f and keyword_set(v["engineKeywords"])==e
                 for v,f,e in zip(pair["variants"],original,mapped,strict=True)),"serialized_fixed_route_contract")
        expected.append(set(original) if i==0 else set(mapped))
    return expected

def check_census(r):
    need(r.get("serialized_census_complete") is True and r.get("serialized_census_is_admission") is False
         and r.get("serialized_census_blob_decode_failures")==0
         and r.get("serialized_census_distinct_blobs")==33,"serialized_fixed_route_census")
    rows=r.get("serialized_census_rows")
    need(type(rows) is list and len(rows)==8,"serialized_fixed_route_census")
    for i,n in enumerate(COUNTS):
        for s,stage in enumerate(("Vertex","Fragment")):
            row=rows[2*i+s];relation=RELATIONS[i];total=row.get("serialized_rows")
            need(row.get("pass_index")==i and row.get("stage")==stage
                 and type(total) is int and total>=n
                 and row.get("key_relations")=={relation:total}
                 and row.get("key_relation_program_status")=={relation+":decoded_stage_present":total}
                 and row.get("exact_source_or_engine_routes_with_stage")==n
                 and row.get("exact_engine_routes_with_stage")== (0 if i==0 else n)
                 and row.get("exact_routes_with_multiple_module_digests")==0
                 and row.get("exact_routes_with_multiple_blob_indices")==0
                 and row.get("active_source_flag_mismatches")==0
                 and row.get("active_non_source_keyword_names")==0
                 and row.get("combined_vertex_table") is (stage=="Fragment"),
                 "serialized_fixed_route_census")
    return True
