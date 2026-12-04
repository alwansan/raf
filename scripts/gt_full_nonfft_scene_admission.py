"""Join structural original scene fields to exact full-export ComputeShader identities.

Read-only source/export, private copies of three scene files only. No Unity or dispatch.
"""
import argparse,json,shutil,tempfile
from collections import Counter
from pathlib import Path
from scripts.gt_full_nonfft_consumer_census import (
    ALL,OWNERS,source_candidates,target_classes,full_trace,identify,snapshot,
    patterns,fingerprint,safe,text_file,project_plan,
)
from scripts.gt_full_nonfft_private_install import offsets,projected_hash
from scripts.gt_full_nonfft_scene_documents import scene_rows,header_census

def need(ok,code="contract"):
    if not ok:raise ValueError(code)

def admit(r):
    need(r["actual_run"]==47234257058 and r["conclusions"]["actual"]=="success"
         and r["independent_verifier_passed"] is True and r["private_cleanup_success"] is True,"prior")
    o=r["observed"]
    need(o["original_pairs"]==7 and o["candidate_entries"]==10 and o["reference_files"]==3
         and o["converted_type2"]==9 and o["oversized_converted_type2"]==6
         and o["oversized_yaml_mapped"]==2 and o["protected_pairs_unchanged"]==2
         and o["project_files"]==41177 and o["project_dirs"]==669
         and o["byte_exact_B_snapshot"] is True and o["private_transaction_rollback_exact"] is True
         and o["full_export_unchanged_after_rollback"] is True and o["source_rehash_verified"] is True,"prior")
    return o

def paired_scene(path,guids,positions,copy,max_documents=200000):
    need(path!=copy and not copy.exists() and len(positions)>0,"scope")
    a=scene_rows(path,guids,2,max_documents=max_documents)
    need(len(a)==len(positions),"structural_count")
    expected=projected_hash(path,positions)
    shutil.copyfile(path,copy);need(fingerprint(copy)==fingerprint(path),"copy")
    with copy.open("r+b") as f:
        for pos in positions:
            f.seek(pos);need(f.read(1)==b"2","byte")
            f.seek(pos);need(f.write(b"3")==1,"byte")
    need(fingerprint(copy)==expected,"copy_B_hash")
    b=scene_rows(copy,guids,3,max_documents=max_documents)
    need(a==b and offsets(copy,patterns(guids))==([],len(a)),"structural_B")
    return a

def audit_scenes(project,files,guids,tmp):
    pats=patterns(guids);found=[];scene_population=0
    for rel in files:
        p=project/rel
        if rel.endswith(".unity"):
            scene_population+=1
            o=offsets(p,pats)
            need(o is not None and o[1]==0,"scene_shape")
            if o[0]:
                found.append((rel,o[0]))
    need(len(found)==3 and sum(len(pos) for _,pos in found)==9,"scene_partition")
    need(sum(len(pos) for rel,pos in found if files[rel][0]>64*1024*1024)==6,"large_partition")
    diagnostics=[]
    for rel,pos in found:
        row=header_census(project/rel,guids)
        need(row["target_rows"]==len(pos),"header_partition")
        diagnostics.append(row)
    diagnostic_counts=sorted(diagnostics,key=lambda r:tuple(r[k] for k in sorted(r)))
    print("GT_FULL_NONFFT_SCENE_HEADER_CENSUS "+json.dumps(diagnostic_counts,sort_keys=True),flush=True)
    base=dict(scene_files_examined=scene_population,consumer_scenes=3,header_census=diagnostic_counts,
              header_census_complete=True,oversized_scene_reference_rows=6,all_original_scene_bytes_unchanged=True)
    # Do not permit any duplicated scene-local ID, even outside the target document.
    if any(r["duplicate_headers"] for r in diagnostics):
        return dict(base,structural_admission=False,structural_rejection="duplicate_scene_ids")
    if not any(r["first_legacy_rejection"]=="population" for r in diagnostics):
        return dict(base,structural_admission=False,structural_rejection="legacy_rejection_not_reproduced")
    classes=Counter();components=set();targets=set();script_shapes=0;paths=set();total=0
    per_scene=[]
    for i,(rel,pos) in enumerate(found):
        original=project/rel;need(fingerprint(original)==files[rel],"source_scene")
        rows=paired_scene(original,guids,pos,tmp/(str(i)+".unity"),max_documents=diagnostics[i]["headers"])
        need(fingerprint(original)==files[rel],"source_scene")
        for cls,local,field,g,script_shape in rows:
            classes[cls]+=1;components.add((rel,local));targets.add(g)
            paths.add((rel,local,field));script_shapes+=int(script_shape)
        total+=len(rows);per_scene.append(len(rows))
    need(total==len(paths)==9 and len(targets)==1,"field_partition")
    return dict(base,structural_admission=True,structural_rejection="none",structural_reference_rows=total,
                structural_AB_identical_rows=total,distinct_target_guids=len(targets),
                distinct_scene_documents=len(components),distinct_field_paths=len(paths),
                reference_rows_per_scene_sorted=sorted(per_scene),
                class114_reference_rows=classes[114],other_class_reference_rows=total-classes[114],
                monobehaviour_script_pointer_shape_rows=script_shapes,exact_patched_copy_hashes=3)

def run(a):
    old=admit(json.loads(text_file(a.prior,65536)))
    for p in (a.source,a.project,a.trace,a.scratch,a.output):safe(p)
    need(not a.output.exists() and not a.scratch.is_relative_to(a.project)
         and not a.scratch.is_relative_to(a.source) and not a.output.is_relative_to(a.project),"scope")
    with tempfile.TemporaryDirectory(prefix="gt-scene-admit-",dir=a.scratch) as td:
        tmp=Path(td);core=tmp/"core";extra=tmp/"extra";copies=tmp/"copies"
        for p in (core,extra,copies):p.mkdir()
        for n,pin in ALL.items():
            src=a.source/n;need(fingerprint(src)==pin,"source")
            d=(core if n in OWNERS else extra)/n;shutil.copyfile(src,d);need(fingerprint(d)==pin,"source")
        names,_=source_candidates(core,extra);groups=target_classes(core)
        gids,_,_,foreign=full_trace(json.loads(text_file(a.trace,256*1024*1024)),names)
        paths=identify(a.project/"Assets",names,gids);before=snapshot(a.project)
        need(foreign==4 and len(gids)==9 and len(before[0])==old["project_files"]
             and len(before[1])==old["project_dirs"] and project_plan(paths,groups,before)==(0,7,7),"identity")
        guids={gids[k] for k in groups if groups[k]==0};need(len(guids)==7,"identity")
        print("GT_FULL_NONFFT_SCENE_PHASE identity_pass",flush=True)
        r=audit_scenes(a.project,before[0],guids,copies)
        need(snapshot(a.project)==before,"snapshot")
        need(all(fingerprint(a.source/n)==pin and fingerprint((core if n in OWNERS else extra)/n)==pin
                 for n,pin in ALL.items()),"source")
        return dict(r,status="COMPLETE_FULL_NONFFT_STRUCTURAL_SCENE_AB" if r["structural_admission"] else "COMPLETE_FULL_NONFFT_SCENE_HEADER_DIAGNOSTIC",project_files=len(before[0]),
                    source_owners_rehashed=5,authenticated_source_objects=9,admitted_targets=7,
                    full_export_unchanged=True,source_rehash_verified=True,
                    structural_export_pointer_verified=r["structural_admission"],declared_managed_field_type_verified=False,
                    original_script_identity_verified=False,original_resource_bindings_verified=False,
                    original_runtime_indices_verified=False,full_export_editor_import_verified=False,
                    full_dependency_closure=False,dispatch_executed=False,unity=False,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for n in ("source","project","trace","scratch","prior","output"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    try:
        r=run(a);data=json.dumps(r,sort_keys=True)
        with a.output.open("x",encoding="utf-8") as f:f.write(data+"\n")
        print("GT_FULL_NONFFT_STRUCTURAL_SCENE "+data,flush=True)
    except Exception as e:
        codes={"contract","prior","scope","structural_count","copy","byte","copy_B_hash","structural_B",
               "scene_shape","scene_partition","large_partition","source_scene","field_partition",
               "source","identity","snapshot","long_line_target","yaml_token","yaml_document","root",
               "mapping_key","root_component","node_bound","pointer_shape","node_kind","target_document_bound",
               "structural_partition","edge_bound","document_identity","document_header","lexical_partition",
               "duplicate_field_path","reference_bound","reference_shape","reference_byte","args",
               "duplicate_document_id","document_count_bound","diagnostic_header_bound","header_partition"}
        code=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in codes else type(e).__name__
        print("GT_FULL_NONFFT_STRUCTURAL_SCENE_INCONCLUSIVE "+code,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
