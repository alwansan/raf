#!/usr/bin/env python3
"""Rank-two source route/parameter census, independent of rank-one pairing rules.
Never compose, project, compile or install a replacement; no private names leave CI.
"""
import argparse, contextlib, hashlib, json
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts.w1_recover_depth_passes import variant_key
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.gt_original_921_semantics import verify_varyings
from scripts.gt_keyword_candidate_plan import mode_of
from scripts.probe_original_compute_containers import scan_blob
from scripts.run_original_dxbc_translation_probe import version_tokens

need=second.need
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-translation-actual-49094906931.json")

def prior():
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49094906931 and r["head"]=="3f74450f881765ec9d5619c49fcac5a561d050cf" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    need(q["rank"]==2 and q["source_unique_programs"]==58 and q["source_stage_slots"]==74 and q["source_stage_occurrences"]=={"0":33,"1":41} and q["source_variant_pair_states"]=={"unique_linked_vertex_fragment":33,"unpaired_permutation":8} and q["all_original_stages_roundtrip_valid"],"prior_scope")
    return q

def bits(meta,names):
    if meta.get("m_GlobalKeywordIndices") or meta.get("m_LocalKeywordIndices"):
        return None
    x=meta.get("m_KeywordIndices")
    if type(x) is not list or any(type(i) is not int or not 0<=i<len(names) for i in x) or len(x)!=len(set(x)):
        return None
    return frozenset(x)

def envelope(row):
    return (row["bucket"],row["meta"].get("m_ShaderHardwareTier"))

def compare_orphan(row,opposite,names):
    same=[x for x in opposite if envelope(x)==envelope(row)]
    out={"same_bucket_tier":len(same),"comparable":0,"nearest":0,"distance":None,"signature":"not_tested"}
    a=bits(row["meta"],names)
    if a is None:
        return dict(out,kind="keyword_scope_unproved"),None
    matches=[(x,bits(x["meta"],names)) for x in same]
    if any(b is None for x,b in matches):
        return dict(out,kind="opposite_keyword_scope_unproved"),None
    out["comparable"]=len(matches)
    if not matches:return dict(out,kind="no_same_bucket_tier"),None
    dist=min(len(a^b) for _,b in matches)
    nearest=[(x,b) for x,b in matches if len(a^b)==dist]
    out.update(nearest=len(nearest),distance=dist)
    if dist==0:return dict(out,kind="same_set_different_serialized_metadata"),None
    if len(nearest)!=1:return dict(out,kind="ambiguous_nearest"),None
    x,b=nearest[0]
    if dist!=1:return dict(out,kind="multiple_bit_difference"),None
    return dict(out,kind="unique_one_bit_orphan_superset" if b<a else "unique_one_bit_orphan_subset"),x

def metadata(row,program,state,table,cache):
    """Raw serialized named metadata only, not shader binding reflection."""
    if row["bucket"] is None:return {"state":"legacy_parameter_index_unproved"}
    try:
        i=program["m_ParameterBlobIndices"][row["bucket"]][row["ordinal"]]
        need(type(i) is int and 0<=i<len(table),"parameter_index")
        if i not in cache:
            layout={}
            q=parse_parameter_blob(table[i][1],private_layout=layout)
            need(q["complete_original_parameter_schema"] and q["bytes_consumed"]==len(table[i][1]),"parameter_extent")
            cache[i]=(q,layout)
        q,layout=cache[i]
        names=original_name_registry(state["m_NameIndices"])
        common=program["m_CommonParameters"]
        tex=common["m_TextureParams"];cb=common["m_ConstantBuffers"];bind=common["m_ConstantBufferBindings"]
        need(all(type(x) is list for x in (tex,cb,bind)),"common_schema")
        refs=[x["m_NameIndex"] for x in tex+cb+bind]
        for b in cb:
            for field in ("m_VectorParams","m_MatrixParams"):
                refs.extend(x["m_NameIndex"] for x in b[field])
        need(all(type(i) is int and i in names for i in refs),"common_name_reference")
        return dict(state="decoded",parameter_blob_index=i,common_name_references=len(refs),
            common_textures=len(tex),common_sampler_index_nonnegative=sum(type(t.get("m_SamplerIndex")) is int and t["m_SamplerIndex"]>=0 for t in tex),
            common_constant_buffers=len(cb),common_cb_bindings=len(bind),
            variant_numeric=q["numeric_parameter_count"],variant_nested_numeric=q["struct_numeric_member_count"],
            variant_textures=q["texture_count"],variant_explicit_samplers=q["explicit_sampler_binding_count"],
            variant_cb_bindings=q["constant_buffer_binding_count"],variant_resource_records=q["resource_parameter_count"])
    except (ValueError,TypeError,IndexError,KeyError,OverflowError,AttributeError) as e:
        return {"state":"unproved_"+type(e).__name__}

def raw_inventory(table,referenced):
    all_programs=set();unreferenced=set();entries=Counter()
    for i,(_,raw) in enumerate(table):
        for hit in scan_blob(raw)["valid_dxbc_containers"]:
            off=hit["offset_in_original_object"];code=raw[off:off+hit["bytes"]]
            v=version_tokens(code);need(len(v)==1,"raw_stage")
            st=v[0]["shader_stage_code"];key=(st,hashlib.sha256(code).digest())
            all_programs.add(key);entries[str(st)]+=1
            if i not in referenced:unreferenced.add(key)
    return all_programs,unreferenced,dict(entries)

def audit_tree(tree,private):
    p=prior();pc=second.pc
    report,unique=second.census.inventory_shader(tree)
    need(report["status"]=="all_serialized_slots_linked" and report["observation"]["route_states"]==p["source_variant_pair_states"] and len(unique)==58,"census_replay")
    parsed=tree["m_ParsedForm"];subs,slots=pc.pass_slots(tree)
    rawpasses=[x for sub in parsed["m_SubShaders"] for x in sub["m_Passes"]]
    names=parsed["m_KeywordNames"]
    need(type(names) is list and len(names)<=8192 and all(type(n) is str for n in names) and len(names)==len(set(names)),"keyword_registry")
    tables=[pc.records(parts) for platform,parts in pc.decoded_platforms(tree) if platform==4]
    need(subs==1 and len(rawpasses)==len(slots)==4 and len(tables)==1,"topology")
    table=tables[0];programs=set();refs=set();cache={};metadata_states=Counter();metadata_totals=Counter();out=[];projection_counts=Counter()
    for index,(state,stage_slots) in enumerate(zip(rawpasses,slots,strict=True)):
        groups=defaultdict(dict);by_stage={0:[],1:[]};stage_counts=Counter();mdcounts=Counter();projection=[];exact_signature=Counter()
        for field,st,bucket,ordinal,meta in stage_slots:
            need(st in (0,1),"stage_scope")
            key=(bucket,variant_key(meta))
            need(st not in groups[key],"duplicate_exact_route")
            code,origin=pc.linked_program(meta,table,st)
            ident=(st,hashlib.sha256(code).digest());programs.add(ident);refs.add(origin["blob_index"])
            row=dict(stage=st,bucket=bucket,ordinal=ordinal,meta=meta,code=code)
            groups[key][st]=row;by_stage[st].append(row);stage_counts[str(st)]+=1
            md=metadata(row,state[field],state,table,cache);metadata_states[md["state"]]+=1;mdcounts[md["state"]]+=1
            if md["state"]=="decoded":
                for k,v in md.items():
                    if k not in ("state","parameter_blob_index"):metadata_totals[k]+=v
        need(dict(stage_counts)==p["source_stage_slots_by_pass"][index],"stage_occurrence_replay")
        n=0;orphans=Counter()
        for group in groups.values():
            if set(group)=={0,1}:
                n+=1
                try:exact_signature["compatible"]+=1;exact_signature["varying_records"]+=verify_varyings(group[1]["code"],group[0]["code"])
                except ValueError:
                    exact_signature["compatible"]-=1;exact_signature["unproved"]+=1
                continue
            need(len(group)==1,"pair_partition")
            st,row=next(iter(group.items()));orphans[str(st)]+=1
            r,c=compare_orphan(row,by_stage[1-st],names)
            if c is not None:
                v,f=(row,c) if st==1 else (c,row)
                try:
                    r["varying_records"]=verify_varyings(v["code"],f["code"]);r["signature"]="compatible"
                except ValueError:r["signature"]="incompatible"
            r["stage"]=st;projection.append(r);projection_counts[r["kind"]]+=1
        try:mode=mode_of(state["m_State"]) or "unproved"
        except (ValueError,KeyError,TypeError):mode="unproved"
        out.append(dict(pass_ordinal=index,source_pass_mode=mode,normal_pass=state.get("m_Type")==0,stage_occurrences=dict(stage_counts),exact_pairs=n,orphan_stages=dict(orphans),exact_signature=dict(exact_signature),metadata_states=dict(mdcounts),anonymous_orphan_observations=projection))
    need(programs==unique and sum(x["exact_pairs"] for x in out)==33 and sum(sum(x["orphan_stages"].values()) for x in out)==8,"population_replay")
    raw,unref,entries=raw_inventory(table,refs)
    need(programs<=raw,"raw_table_coverage")
    return dict(source_unique_programs=58,source_stage_slots=74,source_stage_occurrences=p["source_stage_occurrences"],
        source_variant_pair_states=p["source_variant_pair_states"],source_stage_slots_by_pass=p["source_stage_slots_by_pass"],passes=out,
        projection_population=dict(projection_counts),declared_keyword_count=len(names),
        metadata_states=dict(metadata_states),metadata_totals=dict(metadata_totals),distinct_decoded_parameter_blobs=len(cache),
        raw_d3d11_record_count=len(table),raw_distinct_programs=len(raw),raw_stage_entries=entries,
        raw_distinct_unreferenced_programs_by_stage=dict(Counter(str(st) for st,h in unref-programs)),
        repeated_full_stage_translation=False,original_stage_sharing_verified=False,original_runtime_keyword_mapping_verified=False,
        named_metadata_is_not_runtime_binding_proof=True,numeric_or_visual_equivalence=False)

def selftest():
    second.selftest();prior()
    def row(ids,b=0,t=0,**kw):
        return dict(bucket=b,meta=dict(m_KeywordIndices=ids,m_ShaderHardwareTier=t,**kw))
    names=["a","b","c"]
    assert compare_orphan(row([0,1]),[row([0])],names)[0]["kind"]=="unique_one_bit_orphan_superset"
    assert compare_orphan(row([0]),[row([0,1])],names)[0]["kind"]=="unique_one_bit_orphan_subset"
    assert compare_orphan(row([0,1]),[row([1,0])],names)[0]["kind"]=="same_set_different_serialized_metadata"
    assert compare_orphan(row([0,1]),[row([0]),row([1])],names)[0]["kind"]=="ambiguous_nearest"
    assert compare_orphan(row([0]),[row([0],b=1),row([0],t=1)],names)[0]["kind"]=="no_same_bucket_tier"
    assert compare_orphan(row([0,0]),[row([0])],names)[0]["kind"]=="keyword_scope_unproved"
    assert compare_orphan(row([0]),[row([0],m_LocalKeywordIndices=[1])],names)[0]["kind"]=="opposite_keyword_scope_unproved"
    assert compare_orphan(row([0,1]),[row([2])],names)[0]["kind"]=="multiple_bit_difference"
    print("GT_P05_SECOND_ROUTE_AUDIT_CONTROLS_PASS")

def actual(a):
    p=prior()
    with patch.object(second,"translate_tree",side_effect=audit_tree):
        q=second.actual(a)
    for k in ("source_candidate","source_unique_programs","source_stage_slots","source_stage_occurrences","source_stage_slots_by_pass","source_variant_pair_states","rank","exact_priority_replay","distinct_from_first_target","private_source_candidate_unique","original_source_unchanged"):
        need(q[k]==p[k],"full_source_replay")
    q["status"]="OBSERVED_P05_SECOND_WEIGHTED_RESIDUAL_ROUTE_AUDIT"
    q["prior_translation_run"]=49094906931
    return q

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-second-residual-route-audit-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_ROUTE_AUDIT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","census_replay","keyword_registry","topology","stage_scope","duplicate_exact_route","stage_occurrence_replay","pair_partition","population_replay","raw_table_coverage","raw_stage","full_source_replay","paths"}
        print("GT_P05_SECOND_ROUTE_AUDIT_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
