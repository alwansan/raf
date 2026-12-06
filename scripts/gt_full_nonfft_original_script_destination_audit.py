"""Original scene custom field generated layout and full byte roundtrip census."""
import argparse,json,shutil,tempfile
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
from scripts.gt_full_nonfft_consumer_census import (
    ALL,OWNERS,source_candidates,target_classes,full_trace,identify,snapshot,
    patterns,fingerprint,safe,text_file,project_plan,
)
from scripts.gt_full_nonfft_private_install import offsets
from scripts.gt_full_nonfft_scene_documents import scene_rows,header_census
from scripts.gt_full_nonfft_scene_script_lineage import script_rows
from scripts.gt_nonfft_nonexportable_script import examine
from scripts.gt_nonfft_script_redirect_destination import census
from scripts.gt_nonfft_original_script_declared_fields import report as managed_report
from scripts.gt_nonfft_script_engine_type_resolution import exact_path,inspect as resolve_engine
from scripts.gt_nonfft_original_scene_consumer import report as consumer_report
from scripts.gt_nonfft_generated_scene_assets_tools_full import report as generated_report
from scripts.gt_full_nonfft_projected_resource_editor import admit_scene
from scripts.gt_zip2_payloads import manifest
from scripts.gt_zip2_export_resources import choose
from scripts.gt_original_script_editor_projection import prepare as project_script
from scripts.gt_original_script_scene_destination_join import capture

def need(ok,code):
    if not ok:raise ValueError(code)

def admit_editor(r):
    need(r["actual_run"]==47244581867 and r["conclusions"]["actual"]=="success"
         and r["independent_verifier_passed"] is True and r["private_cleanup_success"] is True,"prior_editor")
    o=r["observed"]
    need(o["status"]=="PASS_FULL_NONFFT_PROJECTED_RESOURCE_EDITOR_ABA"
         and o["importedObjects"]==o["guidMatches"]==o["localFileIdMatches"]==7
         and o["sourceKeyLoads"]==o["sameImportedObject"]==5
         and o["workgroupExact"]==o["indexExact"]==10
         and o["fresh_editor_cleanup_counts"]==[7,7,7,5,5]
         and o["full_export_unchanged"] is True and o["unity"] is True
         and o["full_export_editor_import_verified"] is False,"prior_editor")

def owner_path(owner,known):
    # Accept a trace owner only when its exact basename has one authenticated
    # serialized-owner candidate; never choose by fuzzy name or GUID.
    need(isinstance(owner,str) and 0<len(owner)<=1024 and not any(c in owner for c in "\0\r\n"),"owner_shape")
    n=PurePosixPath(owner.replace("\\","/")).name
    hits=[p for p in known if PurePosixPath(p).name==n]
    return hits[0] if len(hits)==1 else None

def script_metadata(raw):
    if type(raw) is not dict:return None
    keys=("m_AssemblyName","m_Namespace","m_ClassName")
    if any(type(raw.get(k)) is not str for k in keys):return None
    a,n,c=(raw[k] for k in keys)
    if not (0<len(a)<=128 and len(n)<=512 and 0<len(c)<=256):return None
    if any(any(x in v for x in "\0\r\n") for v in (a,n,c)):return None
    return (a,n,c)

def authenticate_sources(rows,source,records,known):
    import UnityPy
    groups=defaultdict(list);buckets=Counter();metadata=set();providers=0
    for r in rows:
        rel=owner_path(r["source_owner"],known)
        if rel is None:buckets["owner_not_unique"]+=1
        else:groups[rel].append(r)
    for rel,rs in groups.items():
        p=source/rel[len("Raft_Data/"):]
        _,size,sha=records[rel];need(fingerprint(p)==(size,sha),"script_provider_digest")
        providers+=1
        env=UnityPy.load(str(p));objs=env.file.objects
        cache={}
        for r in rs:
            k=r["source_path_id"]
            if k not in cache:
                obj=objs.get(k)
                if obj is None:cache[k]=("source_object_absent",None)
                elif obj.type.name!="MonoScript":cache[k]=("source_wrong_class",None)
                elif not 0<obj.byte_size<=1024*1024:cache[k]=("source_object_bound",None)
                else:
                    try:m=script_metadata(obj.read_typetree(check_read=True))
                    except Exception:m=None
                    cache[k]=("metadata_exact" if m is not None else "metadata_unreadable",m)
            kind,m=cache[k];buckets[kind]+=1
            if m is not None:metadata.add(m)
        del env
        need(fingerprint(p)==(size,sha),"script_provider_digest")
    order=("owner_not_unique","source_object_absent","source_wrong_class","source_object_bound","metadata_unreadable","metadata_exact")
    need(sum(buckets.values())==len(rows),"source_partition")
    return dict(source_auth_categories=[buckets[k] for k in order],
                source_providers_rehashed=providers,distinct_exact_script_metadata=len(metadata),
                original_monoscript_bytes_authenticated=len(rows)>0 and buckets["metadata_exact"]==len(rows),
                original_monoscript_metadata_rows=buckets["metadata_exact"]), metadata

def run(a):
    admit_scene(json.loads(text_file(a.scene,65536)));admit_editor(json.loads(text_file(a.editor,65536)))
    for p in (a.source,a.project,a.trace,a.zip2,a.scratch,a.output):safe(p)
    need(not a.output.exists() and not a.scratch.is_relative_to(a.project)
         and not a.scratch.is_relative_to(a.source),"scope")
    records=manifest(a.zip2);known=choose(records,"full")
    need(len(known)==134 and sum(records[n][1] for n in known)==7532909297,"source_population")
    with tempfile.TemporaryDirectory(prefix="gt-script-audit-",dir=a.scratch) as td:
        tmp=Path(td);core=tmp/"core";extra=tmp/"extra";core.mkdir();extra.mkdir()
        for n,pin in ALL.items():
            p=a.source/n;need(fingerprint(p)==pin,"source")
            d=(core if n in OWNERS else extra)/n;shutil.copyfile(p,d);need(fingerprint(d)==pin,"source")
        names,_=source_candidates(core,extra);groups=target_classes(core)
        trace=json.loads(text_file(a.trace,256*1024*1024))
        gids,_,_,foreign=full_trace(trace,names);paths=identify(a.project/"Assets",names,gids);before=snapshot(a.project)
        need(foreign==4 and len(gids)==9 and len(before[0])==41177 and len(before[1])==669
             and project_plan(paths,groups,before)==(0,7,7),"identity")
        script_trace_rows=sum(r.get("class_id")==115 for r in trace["objects"])
        need(0<script_trace_rows<=500000,"script_trace_population")
        guids={gids[k] for k in groups if groups[k]==0};need(len(guids)==7,"identity")
        pats=patterns(guids);rows=[];counts=[];scenes=0
        print("GT_FULL_NONFFT_SCRIPT_PHASE identity_pass",flush=True)
        for rel in before[0]:
            if not rel.endswith(".unity"):continue
            scenes+=1;p=a.project/rel;o=offsets(p,pats)
            need(o is not None and o[1]==0,"scene_shape")
            if not o[0]:continue
            h=header_census(p,guids)
            need(h["duplicate_headers"]==0 and h["target_rows"]==len(o[0])==3,"scene_partition")
            parsed=scene_rows(p,guids,2,max_documents=h["headers"])
            extracted=script_rows(p,parsed,guids)
            need(len(extracted)==3 and fingerprint(p)==before[0][rel],"scene_replay")
            rows.extend(dict(v,scene_rel=rel) for v in extracted);counts.append(h["headers"])
        need(scenes==40 and sorted(counts)==[70558,144979,253309] and len(rows)==9
             and len({r["target_guid"] for r in rows})==1,"scene_partition")
        resolved,r=examine(rows,trace)
        diagnostic,metadata=authenticate_sources(resolved,a.source,records,known)
        need(len(resolved)==9 and len(metadata)==1 and diagnostic["source_auth_categories"]==[0,0,0,0,0,9]
             and diagnostic["source_providers_rehashed"]==1 and r["nonexportable_detail_counts"]==[0,0,9]
             and r["distinct_script_pointers"]==r["distinct_diagnostic_sources"]==1
             and r["field_shape_counts"]==[9,0,0],"source_auth_replay")
        print("GT_SCRIPT_REDIRECT_PHASE authenticated_source_replay",flush=True)
        r.update(census(a.project,before,rows[0]["script_pointer"]))
        print("GT_SCRIPT_REDIRECT_PHASE destination_census",flush=True)
        r.update(managed_report(next(iter(metadata)),[v["field"] for v in rows],a.source/"Managed",records))
        need(r["destination_categories"]==[0,0,1,0,0,0,0,0] and r["meta_files_scanned"]==18368
             and r["original_exact_typedef_count"]==1 and r["declared_field_name_counts"]==[0,0,9]
             and r["declared_direct_compute_typeref_candidates"]==9,"prior_destination_replay")
        r["exact_export_script_path_matches_source_metadata"]=exact_path(a.project,before,next(iter(metadata)),rows[0]["script_pointer"])
        r.update(resolve_engine(next(iter(metadata)),[v["field"] for v in rows],a.source/"Managed",records))
        need(r["engine_type_resolution_categories"]==[9,0,0,0,0,0,0,0] and r["exact_export_script_path_matches_source_metadata"] is True
             and r["public_instance_serializable_shape_rows"]==9,"engine_replay")
        print("GT_ORIGINAL_CONSUMER_PHASE exact_source_type_replay",flush=True)
        r.update(consumer_report(resolved,trace,a.project,before,a.source,records,known,gids))
        need(r['original_consumer_join_categories']==[0,0,0,0,9] and r['original_consumer_script_header_categories']==[0,0,9] and r['original_consumer_named_field_categories']==[9,0,0,0,0],'opaque_replay')
        args=(resolved,trace,a.project,before,a.source,records,known,gids,next(iter(metadata)))
        r.update(generated_report(*args,r))
        need(r["tools_full_exact_named_pointer_rows"]==9 and r["tools_full_phase_counts"]==[0]*11+[9],"source_full_roundtrip")
        r.update(project_script(a.project,before,a.source,records,resolved,next(iter(metadata)),a.stage,a.private,a.run,a.probe))
        capture(a,rows,resolved,next(iter(metadata)),{gids[k]:"Assets/"+paths[k] for k in groups if groups[k]==0},before,trace,r)
        r.update({"diagnostic_"+k:v for k,v in diagnostic.items()})
        r["original_monoscript_bytes_authenticated"]=False
        need(snapshot(a.project)==before and all(fingerprint(a.source/n)==pin for n,pin in ALL.items()),"snapshot")
        return dict(r,status="COMPLETE_ORIGINAL_SCRIPT_EDITOR_PROJECTION",scene_files_examined=scenes,
                    consumer_scenes=3,script_trace_rows=script_trace_rows,project_files=len(before[0]),
                    full_export_unchanged=True,source_rehash_verified=True,
                    original_script_identity_verified=False,
                    original_resource_bindings_verified=False,full_dependency_closure=False,
                    dispatch_executed=False,full_export_editor_import_verified=False)
def main():
    p=argparse.ArgumentParser()
    for n in ("source","project","trace","zip2","scratch","scene","editor","output"):p.add_argument("--"+n,type=Path,required=True)
    for n in ("stage","private","probe"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run",required=True)
    a=p.parse_args()
    try:
        r=run(a);s=json.dumps(r,sort_keys=True)
        with a.output.open("x",encoding="utf-8") as f:f.write(s+"\n")
        print("GT_ORIGINAL_SCRIPT_EDITOR_PROJECTION "+s,flush=True)
    except Exception as e:
        # Never include exception text or asset identifiers.
        codes={"prior_editor","prior_scene","scope","source_population","source","identity","script_trace_population",
               "scene_shape","scene_partition","scene_replay","owner_shape","script_provider_digest","source_partition","snapshot","prior_partition_changed","diagnostic_partition","source_auth_replay","pointer","meta_bound","meta_drift","meta_population","path","managed_provider_drift","field_input","prior_destination_replay","destination_drift","destination_bound","provider_drift","resolution_partition","original_typedef","engine_replay","scene_meta","scene_guid_partition","consumer_duplicate","consumer_provider_digest","consumer_population","original_script_owner","compute_target_identity","consumer_partition"}
        c=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in codes else type(e).__name__
        print("GT_ORIGINAL_SCRIPT_EDITOR_PROJECTION_INCONCLUSIVE "+c,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
