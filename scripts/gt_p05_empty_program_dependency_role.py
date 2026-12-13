#!/usr/bin/env python3
"""Private source role of the sole program-empty dependency reached by Materials.

Exact pointer reachability, separate name-based candidate edges, no inferred
runtime fallback activation. Never print original names, IDs, or payloads.
"""
import argparse,contextlib,gc,json
from collections import Counter,defaultdict,deque
from pathlib import Path
from scripts import gt_p05_transitive_program_gap_boundary as previous
from scripts import gt_p05_full_original_shader_program_census as census
from scripts import gt_p03_shader_dependency_graph as dep
from tools.gt_full_b46_native_arrays import shader_program_census as pc
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-transitive-program-gap-platform-boundary-actual-49070349133.json")
def need(ok,code):
    if not ok:raise ValueError(code)
def admission():
    r=json.loads(PRIOR.read_text())
    need(r["run"]==49070349133 and r["conclusion"]=="success" and r["artifact_digest_locally_verified"] and r["artifact_crc_verified"] and r["log_canonical_matches_local_archive"] and r["independent_aggregate_pass"] and census.canonical(r["observed"])==r["canonical_observed_json_digest"],"prior_receipt")
    q=r["observed"];a=q["reachability"]
    need(a["reached_gap_status_counts"]=={"no_serialized_slots":1} and a["reached_gap_material_weights"]==[4] and a["array_slot_root_counts"]["transitive_gap_only"]==8 and q["gap_stage_rows"]==67,"prior_scope")
    return q
def route_candidates(meta,allmeta,program_states,exact):
    byname=defaultdict(set)
    for k,row in allmeta.items():byname[row["name"]].add(k)
    out=Counter();targets=set()
    for kind,name in meta["named"]:
        if kind=="usepass":
            sh,sep,pas=name.rpartition("/")
            matches={k for k in byname.get(sh,()) if pas in allmeta[k]["pass_names"]} if sep else set()
        else:matches=byname.get(name,set())
        if not matches:code="unresolved_name"
        elif len(matches)>1:code="ambiguous_name"
        else:
            k=next(iter(matches));targets.add(k)
            code=("pointer_corroborated_" if k in exact else "name_only_")+program_states[k]["status"]
        out[kind+"_"+code]+=1
    return dict(out),targets
def distances(roots,edges,goal):
    out={}
    for root in roots:
        visited={root};queue=deque([(root,0)])
        while queue:
            key,n=queue.popleft()
            if key==goal:out[root]=n;break
            for nxt in edges[key]-visited:
                visited.add(nxt);queue.append((nxt,n+1))
    return out
def structural(tree):
    parsed=tree["m_ParsedForm"];n,passes=pc.pass_slots(tree);pc.platform_budget(tree)
    q=Counter();table=Counter()
    for sub in parsed["m_SubShaders"]:
        for pas in sub["m_Passes"]:
            typ=pas.get("m_Type")
            key=str(typ) if type(typ) is int and 0<=typ<=255 else "unsupported"
            q["pass_type_enum_"+key]+=1
            q["pass_use_name_nonempty" if isinstance(pas.get("m_UseName"),str) and pas["m_UseName"] else "pass_use_name_absent_or_empty"]+=1
            q["pass_name_nonempty" if isinstance(pas.get("m_Name"),str) and pas["m_Name"] else "pass_name_absent_or_empty"]+=1
    for platform,segments in pc.decoded_platforms(tree):
        try:entries=pc.records(segments)
        except Exception:table["unproven_platform_table"]+=1;continue
        table["decoded_platform_tables"]+=1
        table["program_table_entries"]+=len(entries)
        if platform==4:
            table["d3d11_entries"]+=len(entries)
            for _,entry in entries:
                try:rows=pc.linked_program({"m_BlobIndex":0},[(0,entry)],1)
                except Exception:
                    try:rows=pc.linked_program({"m_BlobIndex":0},[(0,entry)],0)
                    except Exception:table["d3d11_entry_without_exact_vertex_or_fragment_dxbc"]+=1;continue
                table["d3d11_entry_with_exact_vertex_or_fragment_dxbc"]+=1
    return dict(subshaders=n,passes=len(passes),serialized_stage_slots=sum(map(len,passes)),pass_metadata=dict(q),storage_table_counts=dict(table),
        fallback_name_present=bool(parsed.get("m_FallbackName")),named_dependency_rows=len(dep.shader_meta(tree)["named"]),serialized_shader_dependency_rows=len(dep.shader_meta(tree)["ptrs"]))
def summarize(rows,meta,edges,weights,aw,empty_tree):
    empty={k for k,v in rows.items() if v["status"]=="no_serialized_slots"}
    need(len(empty)==1,"empty_population");goal=next(iter(empty))
    roots={k for k,w in weights.items() if w>0};d=distances(roots,edges,goal)
    need(sum(weights[k] for k in d)==4 and sum(aw.get(k,0) for k in d)==8 and all(n>0 for n in d.values()),"affected_roots")
    need({k for k in roots if goal in dep.closure({k},edges)}==set(d),"distance_replay")
    incoming={k for k,v in edges.items() if goal in v};witness=Counter();roles=Counter();root_states=Counter()
    for k in incoming:
        codes,_=route_candidates(meta[k],meta,rows,edges[k]);roles.update(codes)
        # Name candidates are corroboration only; exact pointer remains separate.
        for kind,name in meta[k]["named"]:
            if kind=="usepass":
                name,sep,passname=name.rpartition("/")
                match=bool(sep) and name==meta[goal]["name"] and passname in meta[goal]["pass_names"]
            else:match=name==meta[goal]["name"]
            if match:witness[kind+"_target_name_match"]+=1
    for k,n in d.items():root_states[str(n)]+=weights[k]
    goal_names,candidates=route_candidates(meta[goal],meta,rows,edges[goal])
    structure=structural(empty_tree);need(structure["serialized_stage_slots"]==0,"empty_slot_replay")
    return dict(affected_material_root_shaders=len(d),affected_materials=sum(weights[k] for k in d),affected_array_slots=sum(aw.get(k,0) for k in d),
        affected_material_shortest_pointer_distance_counts=dict(root_states),incoming_exact_dependency_shader_objects=len(incoming),incoming_named_target_match_counts=dict(witness),
        incoming_all_named_candidate_classification=dict(roles),empty_shader_structure=structure,empty_shader_exact_outgoing_shader_objects=len(edges[goal]),
        empty_shader_named_candidate_classification=goal_names,empty_shader_distinct_named_candidate_objects=len(candidates),
        empty_shader_outgoing_exact_program_status_counts=dict(Counter(rows[k]["status"] for k in edges[goal])),
        named_identity_promoted=False,runtime_fallback_or_usepass_activation_verified=False)
def selftest():
    admission()
    m={0:dict(name="A",named=[("fallback","C")],pass_names=[]),1:dict(name="B",named=[("usepass","C/P")],pass_names=[]),2:dict(name="C",named=[("fallback","D"),("named_dependency","Missing")],pass_names=["P"]),3:dict(name="D",named=[],pass_names=[]),4:dict(name="D",named=[],pass_names=[])}
    states={k:{"status":"no_serialized_slots" if k==2 else "all_serialized_slots_linked"} for k in m}
    e={0:{1},1:{0,2},2:set(),3:set(),4:set()}
    assert distances({0,1,3},e,2)=={0:2,1:1}
    assert route_candidates(m[0],m,states,e[0])[0]=={"fallback_name_only_no_serialized_slots":1}
    assert route_candidates(m[1],m,states,e[1])[0]=={"usepass_pointer_corroborated_no_serialized_slots":1}
    assert route_candidates(m[2],m,states,e[2])[0]=={"fallback_ambiguous_name":1,"named_dependency_unresolved_name":1}
    m[1]["named"]=[("usepass","C/Absent")]
    assert route_candidates(m[1],m,states,e[1])[0]=={"usepass_unresolved_name":1}
    print("GT_P05_EMPTY_PROGRAM_DEPENDENCY_CONTROLS_PASS")
def actual(a):
    import UnityPy
    prior=admission();need(previous.actual(a)==prior,"previous_replay")
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    rows={};metas={};tables={};types={};materials={};arrays=set();empty_tree=None
    owners=sorted(set(dep.OWNERS)|set(dep.SUPPLEMENTAL))
    for owner in owners:
        f=root/owner;need(dep.zip2.fingerprint(f)==pins["Raft_Data/"+owner][1:],"owner_pin")
        env=UnityPy.load(str(f));tables[owner]=[r.path for r in env.file.externals]
        if owner in dep.SUPPLEMENTAL:types[owner]={i:o.type.name for i,o in env.file.objects.items()}
        for pid,o in env.file.objects.items():
            k=(owner,pid)
            if o.type.name=="Shader":
                t=o.read_typetree();metas[k]=dep.shader_meta(t);rows[k],_=census.inventory_shader(t)
                if rows[k]["status"]=="no_serialized_slots":
                    need(empty_tree is None,"empty_population");empty_tree=t
            elif o.type.name=="Material" and owner in dep.OWNERS:
                t=o.read_typetree(check_read=False);materials[k]=(dep.typed_pointer(t["m_Shader"]),dep.normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
            elif o.type.name=="Texture2DArray" and owner in dep.OWNERS:arrays.add(k)
        del env;gc.collect()
    known=set(rows);need((len(known),len(materials),len(arrays))==(225,1556,9) and empty_tree is not None,"source_population")
    edges={k:{v for p in metas[k]["ptrs"] if (v:=census.source_target(k[0],p,tables,types,known)) is not None} for k in known}
    need(sum(map(len,edges.values()))==116,"edge_population")
    weights=Counter();aw=Counter();unresolved=0
    for (owner,_),(ptr,texenv) in materials.items():
        k=census.source_target(owner,ptr,tables,types,known)
        if k is None:unresolved+=1
        else:weights[k]+=1
        n=sum(dep.resolve(owner,p,tables)[0] in arrays for p,_ in texenv.values())
        if n:
            need(k is not None,"array_root_missing");aw[k]+=n
    need(sum(weights.values())==1542 and unresolved==14 and sum(aw.values())==28,"material_population")
    need(previous.reachability(rows,edges,weights,aw)==prior["reachability"],"reachability_replay")
    result=summarize(rows,metas,edges,weights,aw,empty_tree)
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    return dict(status="OBSERVED_P05_EMPTY_PROGRAM_DEPENDENCY_ROLE",prior_transitive_boundary_replay_exact=True,source_shader_objects=225,source_exact_material_links=1542,source_array_slots=28,
        role=result,source_only=True,original_source_unchanged=True,program_recovered=False,android_program_equivalence_verified=False,original_identifiers_published=False,original_payloads_published=False,
        unity_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-empty-program-role-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_EMPTY_PROGRAM_DEPENDENCY_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        safe={"prior_receipt","prior_scope","empty_population","affected_roots","distance_replay","empty_slot_replay","previous_replay","owner_pin","source_population","edge_population","array_root_missing","material_population","reachability_replay","source_mutation","paths"}
        print("GT_P05_EMPTY_PROGRAM_DEPENDENCY_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
