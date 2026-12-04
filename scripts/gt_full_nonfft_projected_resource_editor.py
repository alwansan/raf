"""Full-export same-instance staging for scoped seven-compute Resources editor witness.

No full project import, scene execution, dispatch or production mutation.
"""
import argparse,hashlib,json,shutil,tempfile
from pathlib import Path
from types import SimpleNamespace
from scripts.gt_full_nonfft_consumer_census import ALL,OWNERS,source_candidates,target_classes,full_trace,identify,snapshot,project_plan,fingerprint,safe,text_file
from scripts.gt_nonfft_same_export_importer import plan,source_rows,admit,admit_diagnostic,stage
from scripts.gt_full_nonfft_scene_admission import admit as admit_install
from scripts.gt_full_nonfft_projected_resource_editor_query import editor_query
from scripts.gt_nonfft_singleton_editor import RUN,read,write

def need(ok,code="contract"):
    if not ok:raise ValueError(code)

def admit_scene(r):
    need(r["actual_run"]==47241819299 and r["conclusions"]["actual"]=="success"
         and r["independent_verifier_passed"] is True and r["private_cleanup_success"] is True,"prior_scene")
    o=r["observed"]
    need(o["status"]=="COMPLETE_FULL_NONFFT_STRUCTURAL_SCENE_AB" and o["structural_admission"] is True
         and o["structural_reference_rows"]==o["structural_AB_identical_rows"]==o["class114_reference_rows"]==o["distinct_field_paths"]==9
         and o["monobehaviour_script_pointer_shape_rows"]==9 and o["reference_rows_per_scene_sorted"]==[3,3,3]
         and o["full_export_unchanged"] is True and o["source_rehash_verified"] is True
         and o["original_script_identity_verified"] is False and o["unity"] is False,"prior_scene")
    return o

def snap_digest(value):
    files,dirs=value
    return hashlib.sha256(json.dumps([files,sorted(dirs)],sort_keys=True,separators=(",",":")).encode()).hexdigest()

def prepare(a):
    need(RUN.fullmatch(a.run) and not a.private.exists() and not a.state.exists(),"scope")
    admit_scene(read(a.scene,65536));admit_install(read(a.install,65536))
    admit(read(a.managed,65536));admit_diagnostic(read(a.diagnostic,65536))
    for p in (a.source,a.project,a.trace,a.private,a.state,a.scratch):safe(p)
    need(not a.private.resolve().is_relative_to(a.project.resolve()) and not a.scratch.resolve().is_relative_to(a.project.resolve()),"scope")
    with tempfile.TemporaryDirectory(prefix="gt-projected-editor-",dir=a.scratch) as td:
        tmp=Path(td);core=tmp/"core";extra=tmp/"extra";work=tmp/"stage"
        for p in (core,extra,work):p.mkdir()
        for n,pin in ALL.items():
            p=a.source/n;need(fingerprint(p)==pin,"source")
            dst=(core if n in OWNERS else extra)/n;shutil.copyfile(p,dst);need(fingerprint(dst)==pin,"source")
        names,candidates=source_candidates(core,extra);groups=target_classes(core)
        gids,_,_,foreign=full_trace(json.loads(text_file(a.trace,256*1024*1024)),names)
        paths=identify(a.project/"Assets",names,gids);before=snapshot(a.project)
        need(foreign==4 and len(gids)==9 and len(before[0])==41177 and len(before[1])==669
             and project_plan(paths,groups,before)==(0,7,7),"identity")
        print("GT_PROJECTED_RESOURCE_EDITOR_PHASE identity_pass",flush=True)
        stage(SimpleNamespace(root=core,private=a.private,state=a.state,prior=a.prior,helper=a.helper,
                              compiler=a.compiler,scratch=work,run=a.run))
        pairs,qrows,_,protected=plan(a.project,source_rows(core),a.trace,a.private)
        need(protected=={p for k in groups if groups[k]!=0 for p in ("Assets/"+paths[k],"Assets/"+paths[k]+".meta")},"protected")
        rows,counts=editor_query(candidates,paths,groups,before,gids,pairs,qrows,a.project)
        need(counts["unique_original_key_joins"]==5 and counts["admitted_without_unique_original_key"]==2
             and counts["excluded_conflict_key_joins"]==1 and counts["projected_index_exact"] is True
             and sum(len(r["kernels"]) for r in rows)==10,"query")
        (a.private/"query.json").write_text(json.dumps({"objects":rows},sort_keys=True)+"\n",encoding="utf-8")
        for r in rows:
            need(fingerprint(a.private/r["file"])[1]==r["sha"] and fingerprint(a.private/(r["file"]+".meta"))[1]==r["metaSha"],"query_digest")
        need(snapshot(a.project)==before,"snapshot")
        need(all(fingerprint(a.source/n)==pin and fingerprint((core if n in OWNERS else extra)/n)==pin for n,pin in ALL.items()),"source")
        saved=dict(run=a.run,snapshot_digest=snap_digest(before),inputs={p.name:list(fingerprint(p)) for p in a.private.iterdir()},
                   counts=counts,project_files=len(before[0]),project_dirs=len(before[1]))
        a.state.write_text(json.dumps(saved,sort_keys=True)+"\n",encoding="utf-8")
    print("GT_PROJECTED_RESOURCE_EDITOR_STAGE_PASS objects=7 entries=10 original_keys=5 path_only=2",flush=True)

COUNTS7=("objects","importedObjects","importerMatches","guidMatches","localFileIdMatches","metaByteMatches","originalNameMatches","sourceUnchanged")
COUNTS10=("entries","hasKernel","indexExact","workgroupReturned","workgroupExact")
COUNTS5=("joinedObjects","baselineSourceNull","baselineExportNull","sourceKeyLoads","exportKeyLoads","sameImportedObject")
FLAGS=("guardVerified","vulkan","controlPass","targetsRemoved")
RESTART7=("guidMissing","existingGuidMissing","assetDatabaseNull")
RESTART5=("sourceKeyNull","exportKeyNull")
def editor_results(r,z,run):
    need(set(r)=={"runId","unityVersion","phase","singletonExact","multiExact",*COUNTS7,*COUNTS10,*COUNTS5,*FLAGS},"editor_schema")
    need(set(z)=={"runId","unityVersion","phase","guardVerified","targetsAbsent",*RESTART7,*RESTART5},"restart_schema")
    need(all(v["runId"]==run and v["unityVersion"]=="2021.3.45f2" and v["phase"]=="complete" for v in (r,z)),"editor_phase")
    need(all(r[k] is True for k in FLAGS) and z["guardVerified"] is True and z["targetsAbsent"] is True,"editor_flags")
    for keys,expected,row in ((COUNTS7,7,r),(COUNTS10,10,r),(COUNTS5,5,r),(RESTART7,7,z),(RESTART5,5,z)):
        need(all(type(row[k]) is int and row[k]==expected for k in keys),"editor_count")
    need(type(r["singletonExact"]) is int and r["singletonExact"]==4 and type(r["multiExact"]) is int and r["multiExact"]==6,"editor_count")
    return {k:r[k] for k in (*COUNTS7,*COUNTS10,*COUNTS5,"singletonExact","multiExact")}

def verify(a):
    s=read(a.state,65536);need(s["run"]==a.run and RUN.fullmatch(a.run),"scope")
    need(a.outcome=="success" and a.restart_outcome=="success","editor_outcome")
    need((a.private/"editor-output-private").read_text().strip()==a.run,"guard")
    files,dirs=snapshot(a.project)
    need(len(files)==s["project_files"]==41177 and len(dirs)==s["project_dirs"]==669 and snap_digest((files,dirs))==s["snapshot_digest"],"snapshot")
    need(all(fingerprint(a.source/n)==pin for n,pin in ALL.items()),"source")
    need(all(list(fingerprint(a.private/n))==v for n,v in s["inputs"].items()),"private_inputs")
    need(set(s["inputs"])=={"query.json",*(str(i)+ext for i in range(7) for ext in (".compute",".compute.meta"))},"private_inputs")
    assets=a.editor/"Assets"
    need(all(not (assets/n).exists() for n in ("Probe","Probe.meta","Resources","Resources.meta"))
         and not any(assets.rglob("*.compute")) and not any(assets.rglob("*.compute.meta")),"cleanup")
    r=read(a.private/"result.json",8192);z=read(a.private/"cleanup-result.json",8192)
    observed=editor_results(r,z,a.run)
    out=dict(status="PASS_FULL_NONFFT_PROJECTED_RESOURCE_EDITOR_ABA",**observed,
             original_resource_key_joins=5,path_only_objects=2,excluded_conflict_key_joins=1,
             fresh_editor_cleanup_counts=[z[k] for k in (*RESTART7,*RESTART5)],full_export_files=len(files),
             full_export_dirs=len(dirs),full_export_unchanged=True,source_rehash_verified=True,
             private_inputs_unchanged=True,projected_index_exact=True,isolated_editor_resource_resolution_verified=True,
             full_export_editor_import_verified=False,original_game_resource_resolution_verified=False,
             original_resource_bindings_verified=False,original_runtime_indices_verified=False,
             declared_managed_field_type_verified=False,full_dependency_closure=False,dispatch_executed=False,
             unity=True,production=False,device=False,XAPK=False)
    write(a.output,(json.dumps(out,sort_keys=True)+"\n").encode())
    print("GT_PROJECTED_RESOURCE_EDITOR "+json.dumps(out,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for n in ("source","project","trace","private","state","scratch","scene","install","managed","diagnostic","prior","helper","compiler","editor","output"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run",required=True);p.add_argument("--outcome");p.add_argument("--restart-outcome")
    a=p.parse_args()
    try:
        if a.mode=="prepare":prepare(a)
        else:verify(a)
    except Exception as e:
        codes={"contract","prior_scene","scope","source","identity","protected","query","query_digest","snapshot","editor_schema","restart_schema","editor_phase","editor_flags","editor_count","editor_outcome","guard","private_inputs","cleanup","population","source_keys","source_subset","asset_pair","collision","resource_key_changed","index_projection","source_key_collision","source_key_join","projected_key_join","nested_resources","joined_subset","unjoined_subset","guid_population","pair_population","admitted_pair","pair_identity","pair_shape","key_join","editor_collision","query_partition"}
        code=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in codes else type(e).__name__
        print("GT_PROJECTED_RESOURCE_EDITOR_INCONCLUSIVE "+a.mode+" "+code,flush=True);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
