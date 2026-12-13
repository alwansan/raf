#!/usr/bin/env python3
"""Source-only all-original Shader48 program inventory, exact pointer-weighted.

No shader source, identifier, per-object digest, or original bytes leave the
runner. Serialized PC stage linkage is not Android program equivalence.
"""
import argparse
import contextlib
import gc
import hashlib
import json
from collections import Counter
from pathlib import Path
from scripts import gt_p03_shader_dependency_graph as dep
from tools.gt_full_b46_native_arrays import shader_program_census as pc

PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-expanded-shader-pointer-closure-actual-49067826587.json")
SAFE_REASONS=frozenset(("compressed_budget","platform_schema","platform_arrays","segment_arrays","segment_range","decoded_budget",
    "parsed_form","subshader_schema","pass_schema","pass_budget","program_schema","variant_schema","variant_budget","variant_metadata","stage_partition",
    "Both editor and player program tables populated; explicit choice required"))
def need(ok,code):
    if not ok:raise ValueError(code)
def canonical(q):
    return "sha256:"+hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def admission():
    q=json.loads(PROOF.read_text())
    need(q["run"]==49067826587 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["artifact_crc_verified"] and q["independent_aggregate_pass"] and canonical(q["observed"])==q["canonical_observed_json_digest"],"prior_receipt")
    e=q["observed"]["expanded_shader_graph"]
    need(e["known_shader_objects"]==225 and e["expanded_pointer_closure_shaders"]==12 and e["supplemental_metadata_readable"]==60 and e["alias_rows_promoted"]==0,"prior_scope")
    return q["observed"]
def source_target(owner,ptr,tables,provider_types,known):
    k,how=dep.resolve(owner,ptr,tables)
    if k in known:return k
    k=dep.exact_supplemental(owner,ptr,tables,provider_types)
    return k if k in known else None
def inventory_shader(tree):
    # Read source platform presence without treating a table enum as Android
    # compatibility. Empty/stripped program schema is not a successful link.
    platform=tree.get("platforms")
    platforms=tuple(sorted(set(platform))) if type(platform) is list and len(platform)<=64 and all(type(x) is int and 0<=x<=255 for x in platform) else None
    try:
        q,u=pc.observe(tree)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError) as e:
        reason=str(e)
        return dict(status="program_schema_or_budget_unproven",reason=reason if reason in SAFE_REASONS else "other_program_schema",platforms=platforms),set()
    n=sum(q["stage_counts"].values());linked=q["link_states"].get("linked_exact_stage_dxbc",0)
    need(0<=linked<=n and sum(q["link_states"].values())==n,"program_partition")
    status="all_serialized_slots_linked" if n and n==linked else "no_serialized_slots" if not n else "some_slots_unproven" if linked else "no_slots_linked"
    return dict(status=status,platforms=platforms,observation=q),u
def aggregate(keys,rows,weights,unique_by_key):
    status=Counter();weighted=Counter();tables=Counter();reasons=Counter();stages=Counter();links=Counter();routes=Counter();platforms=Counter();unique=set();nsub=npass=0
    unknown_platform=0;checked=0
    for k in keys:
        r=rows[k];status[r["status"]]+=1;weighted[r["status"]]+=weights.get(k,0)
        p=r["platforms"]
        if p is None:unknown_platform+=1
        else:
            for x in p:platforms[str(x)]+=1
        if "observation" not in r:reasons[r["reason"]]+=1;continue
        q=r["observation"];checked+=1;nsub+=q["subshaders"];npass+=q["passes"]
        tables[q["table_state"]]+=1;stages.update(q["stage_counts"]);links.update(q["link_states"]);routes.update(q["route_states"]);unique.update(unique_by_key[k])
    n=sum(stages.values());linked=links["linked_exact_stage_dxbc"]
    need(sum(status.values())==len(keys) and sum(weighted.values())==sum(weights.get(k,0) for k in keys) and n==sum(links.values()) and checked+sum(reasons.values())==len(keys),"aggregate_partition")
    return dict(shader_objects=len(keys),direct_material_links=sum(weighted.values()),status_counts=dict(status),weighted_material_status_counts=dict(weighted),
        program_observations=checked,unproven_schema_reasons=dict(reasons),source_platform_enum_presence=dict(platforms),source_platform_unknown=unknown_platform,
        source_subshaders=nsub,source_passes=npass,source_stage_slots=n,linked_stage_slots=linked,unlinked_stage_slots=n-linked,
        source_stage_counts=dict(stages),stage_link_states={k:v for k,v in links.items() if v},program_table_states=dict(tables),variant_pair_states=dict(routes),
        distinct_linked_stage_programs=len(unique))
def selftest():
    from unittest.mock import patch
    admission()
    p={"subshaders":1,"passes":1,"stage_counts":{"progVertex":1,"progFragment":1},"link_states":{"linked_exact_stage_dxbc":2},"table_state":"d3d11_table_observed","route_states":{"unique_linked_vertex_fragment":1}}
    with patch.object(pc,"observe",return_value=(p,{(1,b"a"),(0,b"b")})):
        a,u=inventory_shader({"platforms":[4,4,9]})
    assert a["status"]=="all_serialized_slots_linked" and a["platforms"]==(4,9) and len(u)==2
    with patch.object(pc,"observe",side_effect=ValueError("segment_range")):
        b,v=inventory_shader({"platforms":[4]})
    assert b["status"]=="program_schema_or_budget_unproven" and b["reason"]=="segment_range" and not v
    with patch.object(pc,"observe",return_value=(dict(p,stage_counts={},link_states={},route_states={"no_serialized_stage_slots":1}),set())):
        c,w=inventory_shader({"platforms":[]})
    assert c["status"]=="no_serialized_slots"
    with patch.object(pc,"observe",return_value=(dict(p,link_states={"linked_exact_stage_dxbc":1,"stage_record_unproven":1}),{(1,b"a")})):
        d,x=inventory_shader({"platforms":[4]})
    assert d["status"]=="some_slots_unproven"
    with patch.object(pc,"observe",return_value=(dict(p,link_states={"d3d11_table_unavailable":2}),set())):
        e,y=inventory_shader({"platforms":[9]})
    assert e["status"]=="no_slots_linked"
    q=aggregate({0,1,2,3,4},{0:a,1:b,2:c,3:d,4:e},{0:3,1:5,2:0,3:2,4:1},{0:u,1:v,2:w,3:x,4:y})
    assert q["shader_objects"]==5 and q["direct_material_links"]==11 and q["program_observations"]==4
    assert q["source_stage_slots"]==6 and q["linked_stage_slots"]==3 and q["unlinked_stage_slots"]==3
    assert q["distinct_linked_stage_programs"]==2 and q["weighted_material_status_counts"]["program_schema_or_budget_unproven"]==5
    pth=dep.SUPPLEMENTAL[0];tables={"level0":[pth,"library/unity default resources"]};types={z:{} for z in dep.SUPPLEMENTAL};types[pth]={9:"Shader"}
    assert source_target("level0",(1,9),tables,types,{(pth,9)})==(pth,9)
    assert source_target("level0",(2,9),tables,types,{(pth,9)}) is None
    print("GT_P05_FULL_SHADER_PROGRAM_CENSUS_CONTROLS_PASS")
def actual(a):
    import UnityPy
    prior=admission()
    # Existing immutable acquisition/replay proves the same exact 85-file
    # population, original pointers and dependency classification.
    replay={"status":"INCONCLUSIVE","phase":"admission"}
    dep.actual(a,replay);need(replay==prior,"prior_graph_replay")
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    rows={};programs={};metas={};tables={};provider_types={};materials={};arrays=set()
    owners=sorted(set(dep.OWNERS)|set(dep.SUPPLEMENTAL))
    for owner in owners:
        path=root/owner
        need(dep.zip2.fingerprint(path)==pins["Raft_Data/"+owner][1:],"owner_pin")
        env=UnityPy.load(str(path));tables[owner]=[r.path for r in env.file.externals]
        if owner in dep.SUPPLEMENTAL:provider_types[owner]={pid:obj.type.name for pid,obj in env.file.objects.items()}
        for pid,obj in env.file.objects.items():
            key=(owner,pid)
            if obj.type.name=="Shader":
                t=obj.read_typetree();metas[key]=dep.shader_meta(t)
                rows[key],programs[key]=inventory_shader(t)
            elif obj.type.name=="Material" and owner in dep.OWNERS:
                t=obj.read_typetree(check_read=False)
                materials[key]=(dep.typed_pointer(t["m_Shader"]),dep.normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
            elif obj.type.name=="Texture2DArray" and owner in dep.OWNERS:arrays.add(key)
        del env;gc.collect()
    known=set(rows);original={k for k in known if k[0] in dep.OWNERS};extra=known-original
    need((len(original),len(extra),len(materials),len(arrays))==(165,60,1556,9),"source_population")
    weights=Counter();array_weights=Counter();unresolved=0;slots=0;array_materials=0
    for (owner,_),(ptr,texenv) in materials.items():
        k=source_target(owner,ptr,tables,provider_types,known)
        if k is None:unresolved+=1
        else:weights[k]+=1
        n=sum(dep.resolve(owner,p,tables)[0] in arrays for p,_ in texenv.values())
        if n:
            need(k is not None,"array_root_missing")
            array_weights[k]+=n;slots+=n;array_materials+=1
    need(sum(weights.values())==1542 and unresolved==14 and (len(array_weights),slots,array_materials)==(5,28,24),"material_population")
    edges={k:{v for p in metas[k]["ptrs"] if (v:=source_target(k[0],p,tables,provider_types,known)) is not None} for k in known}
    roots=set(array_weights);closure=dep.closure(roots,edges)
    need(len(closure)==12 and len(closure&extra)==3 and sum(map(len,edges.values()))==116,"closure_replay")
    scopes={"all":known,"original_82":original,"supplemental_3":extra,"array_roots":roots,"array_dependency_only":closure-roots,"outside_array_closure":known-closure}
    result={name:aggregate(keys,rows,weights,programs) for name,keys in scopes.items()}
    q=result["array_roots"]
    need((q["source_passes"],q["source_stage_slots"],q["linked_stage_slots"],q["distinct_linked_stage_programs"])==(20,874,874,450),"root_program_replay")
    # Anonymous weights rank actual source gaps, not exported Dummy materials.
    gap_weights=sorted((weights[k] for k in known if rows[k]["status"]!="all_serialized_slots_linked" and weights[k]),reverse=True)
    need(sum(gap_weights)==sum(v for k,v in result["all"]["weighted_material_status_counts"].items() if k!="all_serialized_slots_linked"),"weighted_gap_partition")
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    return dict(status="OBSERVED_P05_FULL_ORIGINAL_SHADER_PROGRAM_CENSUS",source_owner_files=85,source_owner_bytes=827279147,
        prior_graph_replay_exact=True,source_materials=1556,source_exact_material_links=1542,unresolved_material_aliases=14,
        source_array_materials=24,source_array_slots=28,source_closure_shaders=12,cohorts=result,
        linked_program_gap_material_weights=gap_weights,original_source_unchanged=True,
        source_only=True,shader_program_android_equivalence_verified=False,material_runtime_binding_verified=False,
        original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-full-shader-census-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_FULL_SHADER_PROGRAM_CENSUS_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        safe={"prior_receipt","prior_scope","prior_graph_replay","program_partition","aggregate_partition","owner_pin","source_population","material_population","array_root_missing","closure_replay","root_program_replay","weighted_gap_partition","source_mutation","paths"}
        print("GT_P05_FULL_SHADER_PROGRAM_CENSUS_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
