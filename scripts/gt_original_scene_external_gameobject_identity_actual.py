"""One CPU-only exact export replay of the two residual G4 external tuples.
Reuse historical compiler evidence only as history, never claim a new compiled
script identity. Reauthenticate original MonoScript source and exact destination
in this export before comparing the entire prior bounded aggregate.
"""
import argparse,json,shutil,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from scripts.gt_full_nonfft_consumer_census import (
    ALL,OWNERS,source_candidates,target_classes,full_trace,identify,snapshot,
    patterns,fingerprint,safe,text_file,project_plan,
)
from scripts.gt_full_nonfft_private_install import offsets
from scripts.gt_full_nonfft_scene_documents import scene_rows,header_census
from scripts.gt_full_nonfft_scene_script_lineage import script_rows,lineage_index
from scripts.gt_full_nonfft_original_scene_consumer_audit import authenticate_sources
from scripts.gt_nonfft_nonexportable_script import examine
from scripts.gt_nonfft_script_engine_type_resolution import expected_path,exact_path,inspect as resolve_engine
from scripts.gt_nonfft_original_scene_consumer import report as consumer_report
from scripts.gt_original_scene_external_pointer_boundary import scene,classify,partition,metas,need
from scripts.gt_original_scene_external_residual import prior,summarize
from scripts.gt_original_scene_external_residual_source_join import prior as prior_residual
from scripts.gt_original_scene_external_gameobject_identity import observe as join_residual
from scripts.gt_original_scene_consumer_admission import scan,parse_document,pointers
from scripts.gt_zip2_payloads import manifest
from scripts.gt_zip2_export_resources import choose

def direct_refs(path,rows,guids):
    seeds={r["scene_local_id"] for r in rows}
    headers,docs=scan(path,seeds,guids);out=Counter()
    need(set(docs)==seeds,"direct_docs")
    for local,body in docs.items():
        need(headers[local]==(114,False),"direct_class")
        for _,(file,g,t) in pointers(parse_document(body,"MonoBehaviour")):
            if g is not None:out[(g,file,t)]+=1
    return out

def run(a,mark):
    old=prior(a.prior);closed=json.loads(text_file(a.closure,65536))
    need(closed["run"]==47615118116 and closed["conclusion"]=="success"
         and closed["independent_aggregate_pass"] is True and closed["cleanup_pass"] is True,"closure_prior")
    for p in (a.project,a.source,a.trace,a.scratch,a.zip2):safe(p)
    need(not a.scratch.is_relative_to(a.project) and not a.scratch.is_relative_to(a.source),"scope")
    records=manifest(a.zip2);known_owners=choose(records,"full")
    need(len(known_owners)==134 and sum(records[n][1] for n in known_owners)==7532909297,"source_population")
    mark("identity")
    with tempfile.TemporaryDirectory(prefix="gt-residual-source-",dir=a.scratch) as td:
        root=Path(td);core=root/"core";extra=root/"extra";core.mkdir();extra.mkdir()
        for n,pin in ALL.items():
            p=a.source/n;need(fingerprint(p)==pin,"source_pin")
            dest=(core if n in OWNERS else extra)/n;shutil.copyfile(p,dest);need(fingerprint(dest)==pin,"source_copy")
        names,_=source_candidates(core,extra);groups=target_classes(core)
    trace_pin=fingerprint(a.trace);trace=json.loads(text_file(a.trace,256*1024*1024))
    gids,_,_,foreign=full_trace(trace,names);paths=identify(a.project/"Assets",names,gids);before=snapshot(a.project)
    need(foreign==4 and len(gids)==9 and len(before[0])==41177 and len(before[1])==669
         and project_plan(paths,groups,before)==(0,7,7),"identity")
    targets={gids[k]:"Assets/"+paths[k] for k in groups if groups[k]==0}
    need(len(targets)==7,"target_count")
    guids=set(targets);pats=patterns(guids);rows=[];counts=[];scenes=0
    mark("direct_scene_rows")
    for rel in before[0]:
        if not rel.endswith(".unity"):continue
        scenes+=1;path=a.project/rel;o=offsets(path,pats)
        need(o is not None and o[1]==0,"scene_shape")
        if not o[0]:continue
        hc=header_census(path,guids)
        need(hc["duplicate_headers"]==0 and hc["target_rows"]==len(o[0])==3,"scene_partition")
        extracted=script_rows(path,scene_rows(path,guids,2,max_documents=hc["headers"]),guids)
        need(len(extracted)==3 and fingerprint(path)==before[0][rel],"scene_replay")
        rows.extend(dict(v,scene_rel=rel) for v in extracted);counts.append(hc["headers"])
    need(scenes==40 and sorted(counts)==[70558,144979,253309] and len(rows)==9
         and len({r["target_guid"] for r in rows})==1,"scene_population")
    mark("original_script_source")
    resolved,diag=examine(rows,trace)
    auth,metadata=authenticate_sources(resolved,a.source,records,known_owners)
    need(len(resolved)==9 and len(metadata)==1 and auth["source_auth_categories"]==[0,0,0,0,0,9]
         and auth["source_providers_rehashed"]==1 and diag["nonexportable_detail_counts"]==[0,0,9]
         and diag["distinct_script_pointers"]==diag["distinct_diagnostic_sources"]==1
         and diag["field_shape_counts"]==[9,0,0],"script_source")
    script_key=rows[0]["script_pointer"];need(type(script_key) is tuple and script_key[1:]==(11500000,3)
         and all(r["script_pointer"]==script_key for r in rows),"script_tuple")
    md=next(iter(metadata));path=expected_path(md)
    need(path is not None and exact_path(a.project,before,md,script_key),"script_destination")
    engine=resolve_engine(md,[r["field"] for r in rows],a.source/"Managed",records)
    need(engine["engine_type_resolution_categories"]==[9,0,0,0,0,0,0,0]
         and engine["public_instance_serializable_shape_rows"]==9,"script_declared_fields")
    # Current original class114 owner and script pointer join; native custom
    # fields may be unreadable here. Do not require regenerated compiler proof.
    consumer=consumer_report(resolved,trace,a.project,before,a.source,records,known_owners,gids)
    need(consumer["original_consumer_join_categories"]==[0,0,0,0,9]
         and consumer["original_consumer_script_header_categories"]==[0,0,9],"consumer_source")
    mark("bounded_replay")
    results=[];all_refs=Counter();all_direct=Counter();closure_rows=[]
    for rel in sorted({r["scene_rel"] for r in rows}):
        selected=[r for r in rows if r["scene_rel"]==rel]
        p=a.project/rel;need(fingerprint(p)==before[0][rel],"scene_pin")
        c,refs=scene(p,selected,targets,script_key[0]);direct=direct_refs(p,selected,guids)
        closure_rows.append(c);results.append((refs,direct));all_refs.update(refs);all_direct.update(direct)
        need(fingerprint(p)==before[0][rel],"scene_rehash")
    sort=lambda x:sorted(x,key=lambda q:json.dumps(q,sort_keys=True))
    need(sort(closure_rows)==closed["observed"]["scene_aggregates"],"closure_replay")
    need(len(results)==3 and len(all_refs)==4 and sum(all_refs.values())==31,"external_population")
    mark("tuple_replay")
    ix=lineage_index(trace);met=metas(a.project/"Assets",{g for g,_,_ in all_refs})
    selected_files=set()
    for candidates in met.values():
        for m in candidates:
            safe(m);selected_files.add(m)
            p=m.with_suffix("");safe(p)
            if p.is_file():selected_files.add(p)
    need(len(selected_files)==8,"selected_count")
    for p in selected_files:
        rel=p.relative_to(a.project).as_posix()
        need(rel in before[0] and fingerprint(p)==before[0][rel],"selected_pin")
    known={(g,7200000,2):(1,p,72) for g,p in targets.items()}
    known[script_key]=(2,path,115)
    # Role3 now means the identical source-authenticated tuple/path shape,
    # NOT a same-run compiled-script verification in this CPU-only replay.
    cls={k:classify(k,ix,met,known,a.project,frozenset((script_key,))) for k in all_refs}
    need(partition(all_refs,cls)==old["global_aggregate"],"global_replay")
    need(sort([partition(refs,cls) for refs,_ in results])==old["scene_aggregates"],"scene_tuple_replay")
    mark("residual")
    report=summarize(all_refs,cls,ix,met,all_direct)
    need(report["residual_occurrences"]==[9,4] and report["residual_distinct"]==[1,1],"residual_population")
    report["scene_residual_partitions"]=sort([summarize(refs,{k:cls[k] for k in refs},ix,met,direct) for refs,direct in results])
    report.update(status="OBSERVED_G4_EXTERNAL_RESIDUAL_EXPORT_ONLY",prior_boundary_replayed=True,
        prior_closure_replayed=True,original_export_unchanged=True,original_script_source_rows=9,
        original_script_destination_replayed=True,original_consumer_source_rows=9,physical_selected_files_rehashed=8,
        scene_count=3,visited_documents=192,compiled_script_reverified_this_run=False,
        unity=False,all_external_dependencies_verified=False)
    need(report==prior_residual(a.residual),"exact_residual_replay")
    safe(a.gameobjects);go_pin=fingerprint(a.gameobjects);need(0<go_pin[0]<=256*1024*1024,"gameobject_trace_bound")
    go=json.loads(text_file(a.gameobjects,256*1024*1024))
    extra,identity=join_residual(a,before,rows,resolved,trace,ix,met,gids,targets,records,known_owners,md,all_refs,cls,mark,go)
    admitted=json.loads(text_file(a.source_join,65536))
    need(admitted["run"]==48215208427 and admitted["conclusion"]=="success" and admitted["independent_aggregate_pass"] is True and admitted["private_cleanup_pass"] is True and extra==admitted["observed"]["source_join"],"source_join_replay")
    mark("rehash")
    need(snapshot(a.project)==before and fingerprint(a.trace)==trace_pin and fingerprint(a.gameobjects)==go_pin
         and all(fingerprint(a.source/n)==pin for n,pin in ALL.items()),"rehash")
    report.update(status="OBSERVED_G4_EXTERNAL_RESIDUAL_EXPORT_ONLY",prior_boundary_replayed=True,
        prior_closure_replayed=True,original_export_unchanged=True,original_script_source_rows=9,
        original_script_destination_replayed=True,original_consumer_source_rows=9,physical_selected_files_rehashed=8,
        scene_count=3,visited_documents=192,compiled_script_reverified_this_run=False,
        unity=False,all_external_dependencies_verified=False)
    return dict(status="OBSERVED_G4_EXTERNAL_GAMEOBJECT_IDENTITY",prior_residual=report,source_join=extra,gameobject_identity=identity,original_export_unchanged=True,source_rehashed=True,unity=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("project","source","trace","scratch","zip2","prior","closure","residual","source-join","gameobjects","output"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();stage="prior"
    def mark(s):
        nonlocal stage
        stage=s
    try:
        r=run(a,mark)
        with a.output.open("x",encoding="utf-8") as f:json.dump(r,f,sort_keys=True)
        print("GT_G4_EXTERNAL_GAMEOBJECT_IDENTITY_ACTUAL "+json.dumps(r,sort_keys=True),flush=True)
        return 0
    except Exception:
        print("GT_G4_EXTERNAL_GAMEOBJECT_IDENTITY_ACTUAL_INCONCLUSIVE="+stage,flush=True)
        return 2
if __name__=="__main__":raise SystemExit(main())
