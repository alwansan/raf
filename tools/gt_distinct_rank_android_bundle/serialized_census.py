"""Actual Vulkan row census, not an alternative acceptance verifier."""
from collections import Counter,defaultdict
from hashlib import sha256
import subprocess
from scripts.gt_runtime_keyword_contract import keyword_set
from scripts.w1_recover_depth_passes import stage_variants
from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models

COUNTS=(8,13,8,4)
FIXED=(frozenset(("DIRECTIONAL",)),frozenset(),frozenset(),frozenset(("UNITY_PASS_SHADOWCASTER",)))
STEREO=frozenset(("STEREO_INSTANCING_ON","STEREO_MULTIVIEW_ON","STEREO_CUBEMAP_RENDER_ON","UNITY_SINGLE_PASS_STEREO"))
def need(ok,why):
    if not ok:raise ValueError(why)
def route_map(source,pairs,index):
    full={};engine={}
    for i,v in enumerate(pairs["variants"]):
        f=keyword_set(v["sourceKeywords"]);e=keyword_set(v["engineKeywords"])
        need(e<=f and f-e<=FIXED[index],"census_fixed_source_contract")
        need(f not in full and e not in engine,"census_duplicate_route")
        full[f]=i;engine[e]=i
    need(len(full)==len(engine)==COUNTS[index],"census_route_count")
    need(all(full[k]==engine[k] for k in full.keys()&engine.keys()),"census_alias_collision")
    return full,engine,{keyword_set(x) for x in source.get("unmatched_vertex_keywords",[])}
def row_keys(names,row,full,engine,orphan):
    if any(type(row.get(k,[])) is not list or row.get(k,[]) for k in ("m_GlobalKeywordIndices","m_LocalKeywordIndices")):
        return "unproved_scope",None,None
    indices=row.get("m_KeywordIndices")
    if (type(indices) is not list or any(type(i) is not int or not 0<=i<len(names) for i in indices)
            or len(set(indices))!=len(indices)):
        return "invalid_indices",None,None
    active=keyword_set([names[i] for i in indices])
    f=full.get(active);e=engine.get(active)
    if f is not None and e is not None:
        need(f==e,"census_alias_collision");return "both",f,active
    if f is not None:return "source_full_only",f,active
    if e is not None:return "engine_only",e,active
    if active in orphan:return "original_orphan_only",None,active
    return "neither",None,active
def decode_blob(blob,decoder):
    result=defaultdict(set)
    for data in unity_vulkan_modules(blob):
        if data[:4]==b"LOMS":
            p=subprocess.run([str(decoder)],input=data,capture_output=True,timeout=15)
            need(p.returncode==0,"census_decode_failed");data=p.stdout
        models=spirv_execution_models(data)
        need(bool(models),"census_module_no_entrypoint")
        for model in models:result[model].add(sha256(data).digest())
    need(bool(result),"census_module_no_entrypoint")
    return result
def observe(parsed,entries,source,pairs,decoder,*,decode=decode_blob):
    names=parsed["m_KeywordNames"];keyword_set(names)
    flags=list(parsed["m_KeywordFlags"])
    need(len(names)==len(flags),"census_flag_population")
    orig=dict(zip(source["keyword_names"],source["keyword_flags"],strict=True))
    actual=dict(zip(names,flags,strict=True))
    subs=parsed["m_SubShaders"]
    need(len(subs)==1 and len(subs[0]["m_Passes"])==4,"census_pass_population")
    need(len(entries)<=4096,"census_blob_budget")
    cache={};rows=[];total_rows=0
    for i,item in enumerate(subs[0]["m_Passes"]):
        full,engine,orphan=route_map(source["routes"][i],pairs[i],i)
        route_union=set(full)|set(engine);allnames=set().union(*route_union)
        vt=stage_variants(item["progVertex"]);ft=stage_variants(item["progFragment"])
        for stage,table,model,combined in (("Vertex",vt,0,False),("Fragment",ft or vt,4,not ft)):
            total_rows+=len(table);need(total_rows<=8192,"census_row_budget")
            rel=Counter();program=Counter();joined=defaultdict(set);joined_blobs=defaultdict(set)
            engine_seen=set();joined_seen=set();unexpected=Counter();nearest=Counter();active_names=set()
            for _,_,row in table:
                relation,index,active=row_keys(names,row,full,engine,orphan)
                rel[relation]+=1
                if active is not None:
                    active_names.update(active)
                    if index is None:
                        # Diagnostic distance only: never pick a nearest route.
                        nearest[str(min(len(active^k) for k in route_union))]+=1
                        extra=active-allnames
                        if extra and extra<=STEREO:unexpected["only_public_stereo_extra_names"]+=1
                        if extra and extra<=FIXED[i]:unexpected["only_public_fixed_extra_names"]+=1
                        if extra-orig.keys():unexpected["contains_non_source_extra_name"]+=1
                ix=row.get("m_BlobIndex")
                if type(ix) is not int or not 0<=ix<len(entries):
                    kind="sentinel_no_blob" if type(ix) is int and ix in (-1,4294967295) else "invalid_blob_index"
                else:
                    if ix not in cache:
                        try:cache[ix]=decode(entries[ix][1],decoder)
                        except (ValueError,subprocess.TimeoutExpired,OSError):cache[ix]=None
                    models=cache[ix]
                    if models is None:kind="decode_failed"
                    elif model not in models:kind="required_stage_absent"
                    elif not set(models)<={0,4}:kind="unexpected_stage"
                    else:kind="decoded_stage_present"
                program[relation+":"+kind]+=1
                if kind=="decoded_stage_present" and index is not None:
                    joined_seen.add(index);joined[index].update(models[model]);joined_blobs[index].add(ix)
                    if relation in ("both","engine_only"):engine_seen.add(index)
            rows.append(dict(pass_index=i,stage=stage,combined_vertex_table=combined,
                serialized_rows=len(table),key_relations=dict(sorted(rel.items())),
                key_relation_program_status=dict(sorted(program.items())),
                nearest_route_symmetric_difference_counts=dict(sorted(nearest.items())),
                unexpected_key_diagnostics=dict(sorted(unexpected.items())),
                exact_engine_routes_with_stage=len(engine_seen),exact_source_or_engine_routes_with_stage=len(joined_seen),
                exact_routes_with_multiple_module_digests=sum(len(v)>1 for v in joined.values()),
                exact_routes_with_multiple_blob_indices=sum(len(v)>1 for v in joined_blobs.values()),
                active_source_flag_names_checked=len(active_names&orig.keys()),
                active_source_flag_mismatches=sum(actual[n]!=orig[n] for n in active_names&orig.keys()),
                active_non_source_keyword_names=len(active_names-orig.keys())))
    return dict(serialized_census_rows=rows,serialized_census_complete=True,
        serialized_program_table_entries=len(entries),serialized_census_distinct_blobs=len(cache),
        serialized_census_blob_decode_failures=sum(x is None for x in cache.values()),
        serialized_census_source_or_engine_coverage=[x["exact_source_or_engine_routes_with_stage"] for x in rows],
        serialized_census_is_admission=False)
