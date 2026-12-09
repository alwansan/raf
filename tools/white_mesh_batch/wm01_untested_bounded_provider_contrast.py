"""One authenticated bounded fresh export of the actual optimal new-set batch.
Rejoin private selected identities, add exactly three manifest-pinned providers,
measure all selected material closures and bounded top-pixel equality. No
candidate installation, Unity build, Android runtime, or original data upload.
"""
import argparse,json,os,shutil,subprocess,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_untested_provider_overlap as overlap
from scripts.gt_zip2_payloads import fingerprint

dep=overlap.dep;domain=dep.domain;census=dep.census;tx=dep.tx;single=overlap.single
audit=dep.audit;pre=dep.pre;need=dep.need;load=dep.load
STATUS="OBSERVED_WM01_UNTESTED_BOUNDED_PROVIDER_CONTRAST"
ROOT=tx.ROOT/"untested-provider-contrast"
EXPECTED={"overlap_shared_provider_count":6,"overlap_novel_provider_count":1,"overlap_novel_provider_bytes":9989008,"overlap_strict_planning_materials":70,"overlap_strict_planning_slots":2176,"overlap_best_batch_provider_count":3,"overlap_best_batch_provider_bytes":2084902848,"overlap_best_batch_novel_provider_count":1,"overlap_best_batch_novel_provider_bytes":9989008,"overlap_best_batch_materials":48,"overlap_best_batch_slots":1872,"overlap_best_batch_added_materials":42,"overlap_best_batch_added_slots":1872,"overlap_best_batch_missing_physical_targets":109}

def history():
    overlap.history()
    p=load(Path("clients/WHITE_MESH/actual-48222581157.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48222581157,148026230528,"112e8255fee9761f5e330217ec5448d9395d8471","success",59,16))
    need(q["status"]==overlap.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need(all(q[k]==v for k,v in EXPECTED.items()) and q["overlap_historical_provider_identity_rejoined"] and q["overlap_provider_acquired"] is False)

def plan(records,chosen,cap,summary):
    need(all(summary.get(k)==v for k,v in EXPECTED.items()))
    need(len(chosen)==3 and all(audit.stream_name(n)==n for n in chosen))
    pins={n:records["Raft_Data/"+n] for n in chosen}
    need(all(0<p[1]<=overlap.CAP for p in pins.values()))
    need(sum(p[1] for p in pins.values())==EXPECTED["overlap_best_batch_provider_bytes"]<=min(cap,overlap.CAP))
    return pins

def observe(a,o,key,source,project,w,refs,cats,slots,physical,states,chosen,rows,summary,progress,*,disjoint_plan=None,combined_cross=None,readiness_hook=None,residual_scope=False,integrated_material=None,integrated_hook=None,integrated_full_scope=False):
    # Default is the original immutable first-batch contract. A disjoint
    # caller independently reidentifies the first batch and passes its exact
    # remaining source identity partition and verified byte requirements.
    integrated=integrated_material is not None
    need(sum((disjoint_plan is not None,combined_cross is not None,residual_scope,integrated))<=1)
    need((integrated_hook is not None)==integrated and (not integrated or readiness_hook is None))
    need(type(integrated_full_scope) is bool and (not integrated_full_scope or integrated))
    if integrated:
        need(rows==set(refs) and integrated_material in rows and not refs[integrated_material])
        used_keys=set().union(*refs.values())
        missing_keys={k for k,v in physical.items() if v=="no_registered_guid"}
        if integrated_full_scope:
            need(len(rows)==450 and sum(slots[k] for k in rows)==34585 and len(chosen)==9)
            # The five historical reference materials can add at most 120
            # distinct targets. Never enlarge the nine-provider union.
            need(1209<=len(used_keys)<=1329 and 1052<=len(missing_keys)<=1172 and set(physical)==used_keys)
            expect_rows,expect_slots,expect_providers,expect_targets,expect_used=450,34585,9,len(missing_keys),len(missing_keys)
        else:
            need(len(rows)==89 and sum(slots[k] for k in rows)==2247 and len(chosen)==7)
            need(len(used_keys)==188 and missing_keys<=used_keys and len(missing_keys)==172)
            expect_rows,expect_slots,expect_providers,expect_targets,expect_used=89,2247,7,172,172
    elif residual_scope:
        # Only the three historical no-candidate rows with nonnull textures.
        # Their eligibility is independently authenticated by the scoped caller.
        need(rows=={k for k in refs if refs[k] and cats[k]==dep.CATS[2]})
        used_keys=set().union(*(refs[k] for k in rows))
        required={states[k][1] for k in used_keys if states[k][0]=="stream_not_in_export_input"}
        need(chosen==required and 1<=len(chosen)<=7)
        selected_keys={k for k,v in physical.items() if v=="no_registered_guid" and states[k][0]=="stream_not_in_export_input" and states[k][1] in chosen}
        expect_rows,expect_slots,expect_providers,expect_targets,expect_used=3,18,len(chosen),len(selected_keys),len(used_keys&selected_keys)
        need(0<expect_used<=expect_targets<=172)
    elif combined_cross is not None:
        need(combined_cross<=rows and len(combined_cross)==4 and sum(slots[k] for k in combined_cross)==56)
        used_keys=set().union(*(refs[k] for k in rows))
        missing_keys={k for k,v in physical.items() if v=="no_registered_guid"}
        expect_rows,expect_slots,expect_providers,expect_targets,expect_used=70,2176,7,172,len(used_keys&missing_keys)
    elif disjoint_plan is None:
        expect_rows,expect_slots,expect_providers,expect_targets,expect_used=48,1872,3,112,109
    else:
        expect_rows,expect_slots,expect_providers,expect_targets,expect_used=disjoint_plan
        need(0<=expect_rows<=22 and 0<=expect_slots<=304 and expect_providers==4 and expect_targets==60 and 0<=expect_used<=60)
    eligible_cats=dep.CATS if integrated else (dep.CATS[2],) if residual_scope else dep.CATS[:2]
    need(len(rows)==expect_rows and sum(slots[k] for k in rows)==expect_slots and all(cats[k] in eligible_cats for k in rows))
    keys=set(physical);need(len(keys)==(len(used_keys) if integrated_full_scope else 188) and set(states)==keys)
    selected={k for k in keys if physical[k]=="no_registered_guid" and states[k][0]=="stream_not_in_export_input" and states[k][1] in chosen}
    used=set().union(*(refs[k] for k in rows));need(len(selected)==expect_targets and len(used&selected)==expect_used)
    need(all(all(physical[k] in ("png_importer","no_registered_guid") and (states[k][0] in audit.READY or k in selected or (integrated_full_scope and states[k][0]=="stream_not_in_export_input" and states[k][1] in chosen)) for k in refs[mk]) for mk in rows))
    original=source.a.original;folder=original/"Raft_Data"
    before=single.folder_inventory(folder,source.records);need(set(p.name for p in original.iterdir())=={"Raft_Data"})
    old_export=tx.transfer.inventory(project)
    free=shutil.disk_usage(project).free
    cost=sum(v[0] for v in before.values())+sum(v[0] for v in old_export[0].values())
    cap=min(3938953056 if integrated_full_scope else 3858934672 if combined_cross is not None or residual_scope or integrated else overlap.CAP,(free-cost-4*1024**3-1)//3,(free-3*1024**3)//2)
    if residual_scope:
        known={v[1] for v in states.values() if v[0]=="stream_not_in_export_input"}
        need(len(known)==7 and chosen<=known and all(audit.stream_name(n)==n for n in known))
        need(sum(source.records["Raft_Data/"+n][1] for n in known)==3858934672)
        pins={n:source.records["Raft_Data/"+n] for n in chosen}
        need(all(0<p[1]<=overlap.CAP for p in pins.values()) and sum(p[1] for p in pins.values())<=cap)
    elif combined_cross is not None or integrated:
        need(len(chosen)==(9 if integrated_full_scope else 7) and all(audit.stream_name(n)==n for n in chosen))
        pins={n:source.records["Raft_Data/"+n] for n in chosen}
        need(all(0<p[1]<=overlap.CAP for p in pins.values()) and sum(p[1] for p in pins.values())==(3938953056 if integrated_full_scope else 3858934672)<=cap)
    elif disjoint_plan is None:pins=plan(source.records,chosen,cap,summary)
    else:
        need(len(chosen)==4 and all(audit.stream_name(n)==n for n in chosen))
        pins={n:source.records["Raft_Data/"+n] for n in chosen}
        need(all(0<p[1]<=overlap.CAP for p in pins.values()))
        need(sum(p[1] for p in pins.values())==1774031824<=min(cap,overlap.CAP))
    need(not set(pins)&set(before) and not ROOT.exists())
    progress["phase"]="untested_contrast_acquire"
    o.update(untested_selected_materials=expect_rows,untested_selected_source_slots=expect_slots,untested_selected_missing_targets=len(selected),untested_selected_used_missing_targets=expect_used,untested_selected_provider_count=expect_providers,untested_selected_provider_bytes=sum(p[1] for p in pins.values()))
    ROOT.mkdir(mode=0o700);(ROOT/"acquire").mkdir(mode=0o700)
    new_input=ROOT/"input";shutil.copytree(original,new_input);new_folder=new_input/"Raft_Data"
    need(single.folder_inventory(new_folder,source.records)==before)
    for i,n in enumerate(sorted(pins)):
        work=ROOT/"acquire"/str(i);work.mkdir(mode=0o700);p={}
        provider=audit.direct.acquire_streams(a,work,source.records,{n},p)
        need(p["stream_provider_bytes_authenticated"]==pins[n][1] and p["stream_providers_authenticated"]==1)
        need(fingerprint(provider/n)==tuple(pins[n][1:]) and not (new_folder/n).exists())
        shutil.move(str(provider/n),str(new_folder/n));shutil.rmtree(work)
        o["untested_provider_batches_authenticated"]=i+1
    after=single.folder_inventory(new_folder,source.records);need(single.verify_additions(before,after,pins))
    progress["phase"]="untested_contrast_fresh_export"
    w2=ROOT/"w1.json";b2=ROOT/"b02.json";t2=ROOT/"renderer.json";export=ROOT/"export"
    env=os.environ.copy();env.update(DOTNET_PROCESSOR_COUNT="2",RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE="1",RAFT_PRIVATE_EXPORT_LINEAGE=str(w2.absolute()),RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE=str(b2.absolute()),RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE=str(t2.absolute()))
    if integrated:
        from tools.white_mesh_batch import wm01_redirect_exporter_patch as patch
        need(patch.OWNER_ENV not in env and patch.PATH_ENV not in env)
        owner,pid=integrated_material
        need(type(owner) is str and bool(owner) and "\\0" not in owner and type(pid) is int and pid!=0)
        env.update({patch.OWNER_ENV:owner,patch.PATH_ENV:str(pid)})
    with (ROOT/"export.log").open("xb") as log:
        rc=subprocess.run(["dotnet",str(a.tool),str(new_input),str(export)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=2400).returncode
    need(rc==0)
    ww,bb,tt=(load(p) for p in (w2,b2,t2))
    need(ww["export_instance"]==bb["export_instance"]==tt["export_instance"] and ww["export_instance"]!=w["export_instance"])
    tx.traces.trace_indexes(ww,bb)
    new_project=export/"ExportedProject";snap=tx.transfer.inventory(new_project);idx=tx.transfer.meta_index(new_project,*snap)
    staged={k for k in before if not k.endswith((".resS",".resource"))}
    trace,rejected=single.trace_map(ww,bb,keys,staged)
    need(not rejected and len(trace)==len(keys))
    mt=tx.join.inspect_targets(ww,{(48,*key)}|{(21,*k) for k in rows})
    st=mt[(48,*key)];need(st[0]["classification"] in ("engine_redirect","exportable_physical_candidate") and st[1] is not None)
    rev=defaultdict(set)
    for r in ww["objects"]:
        if r["class_id"]==21 and r["exportable"]:rev[tx.traces.row_pointer(r)[:2]].add(tx.traces.row_source(r))
    matptr={}
    for mk in rows:
        info,p,_=mt[(21,*mk)]
        if info["classification"]=="exportable_physical_candidate" and p is not None and p[0]==2100000 and p[2] in ("2","3") and rev[p[:2]]=={mk}:matptr[mk]=p
    ix=tx.resources.file_index(new_project,{p[1] for p in trace.values()}|{p[1] for p in matptr.values()})
    current={k[1:]:audit.physical_state(p[1],p,idx,ix,tx.transfer.reg) for k,p in trace.items()}
    o.update(single.transition(physical,current,states,chosen,selected))
    need(all(current[k]=="png_importer" for k in selected) and all(current[k]=="png_importer" for k in keys if physical[k]=="png_importer"))
    progress["phase"]="untested_contrast_exact_material_closures"
    new_source=tx.candidate.Frozen(SimpleNamespace(original=new_input,manifest=a.manifest,out=a.out))
    complete=set();counts=Counter()
    for mk in sorted(rows):
        try:
            fid,g,_=matptr[mk];tree,env,ts=dep.source_refs(new_source,mk);need(ts==refs[mk])
            need(new_source.resolve(mk[0],tree["m_Shader"])==key)
            body=tx.resources.document(ix[g][0],fid,21)
            exp=pre.scope.scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
            need(tx.join.compare_pointer(exp["m_Shader"],g,st[1]) in ("exact_engine_reference","exact_physical_reference"))
            m=tx.join.material_measure(tree,exp,typed,mk[0],g,new_source.resolve,trace,ix)
            edge,closed=dep.material_gate(m,env)
            need(edge);counts["untested_material_edges_exact"]+=1
            if closed and all(current[k]=="png_importer" for k in ts):
                complete.add(mk);counts["untested_material_physical_closure"]+=1;counts["untested_material_closed_source_slots"]+=slots[mk]
                counts["untested_"+cats[mk]+"_closed_materials"]+=1
                counts["untested_"+cats[mk]+"_closed_slots"]+=slots[mk]
        except Exception:counts["untested_material_edges_unproved"]+=1
    o.update(counts);need(counts["untested_material_edges_exact"]+counts["untested_material_edges_unproved"]==expect_rows)
    progress["phase"]="untested_contrast_bounded_top_pixels"
    tested={};passed=0;pixel_slots=0;counts=Counter()
    pixel_rows={k for k in complete if refs[k]} if integrated else complete if combined_cross is None else complete&combined_cross
    if combined_cross is not None:o.update(combined_cross_closed_materials=len(pixel_rows),combined_cross_closed_slots=sum(slots[k] for k in pixel_rows))
    samples,budget,n=single.select_pixel_materials(pixel_rows,refs,new_source,current,slots,selected) if pixel_rows else ([],0,0)
    for _,row in samples:
        mk=row["key"]
        for k in sorted(refs[mk]):
            if k in tested:continue
            fid,g,kind=trace[(28,*k)]
            try:
                path,meta=ix[g]
                q=tx.resources.texture_check(new_source,k,path,meta,fid,int(kind),semantic_observation=True)
                label=q["source_declared_export_semantics"]["status"]
                if label not in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH","UNPROVEN"):label="other"
            except Exception:label="UNPROVEN"
            tested[k]=label;counts["untested_pixel_"+label]+=1
        if all(tested[k] in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH") for k in refs[mk]):
            passed+=1;pixel_slots+=slots[mk]
    need(len(tested)==n==sum(counts.values()))
    o.update(counts,untested_pixel_test_materials=len(samples),untested_pixel_test_textures=n,untested_pixel_budget=budget,untested_pixel_exact_materials=passed,untested_pixel_exact_source_slots=pixel_slots)
    if readiness_hook is not None:
        need(disjoint_plan is None and combined_cross is None and not residual_scope)
        readiness_hook(new_source,new_project,ww,bb,tt,key,matptr,complete,refs,slots,tested,samples,trace,ix,o)
    if integrated:
        integrated_hook(new_source,new_project,ww,bb,tt,key,matptr,complete,refs,slots,tested,samples,trace,ix,o,progress)
    progress["phase"]="untested_contrast_final_rehash"
    need(single.folder_inventory(folder,source.records)==before and single.folder_inventory(new_folder,source.records)==after)
    need(tx.transfer.inventory(project)==old_export and tx.transfer.inventory(new_project)==snap)
    o.update(untested_input_exact_additions=True,untested_both_inputs_rehashed=True,untested_both_exports_unchanged=True,untested_distinct_export_instances=True,untested_source_identity_rejoined=True,untested_full_mip_sampler_import_verified=False,untested_installation_admitted=False,untested_provider_acquired=True)

def main(*,partition_hook=None,history_hook=None,status=STATUS,readiness_hook=None,program_hook=None,finalize_hook=None,context_partition_hook=None,marker="WM01_UNTESTED_PROVIDER_CONTRAST"):
    need(sum(x is not None for x in (readiness_hook,partition_hook,context_partition_hook))<=1)
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={};planned={};actual={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def measure(*args):
            def project(*p):
                key=p[4]
                def planning(*q):
                    if context_partition_hook is not None:
                        planned.update(overlap.inspect(*q,partition_hook=lambda *z:context_partition_hook(a,actual,key,*z,context=p)))
                    elif partition_hook is None:
                        ready=None if readiness_hook is None else lambda *z:readiness_hook(p[6],*z)
                        planned.update(overlap.inspect(*q,selection_hook=lambda *z:observe(a,actual,key,*z,readiness_hook=ready)))
                    else:planned.update(overlap.inspect(*q,partition_hook=lambda *z:partition_hook(a,actual,key,*z)))
                extra.update(dep.inspect(*p,planning_hook=planning))
            return domain.inspect(*args,projection_hook=project,program_hook=program_hook)
        captured.update(census.observe(src,chosen,o,measure));o["phase"]="inherited_source_rehash";return base
    try:
        history()
        if history_hook is not None:history_hook()
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and actual["untested_both_inputs_rehashed"] and actual["untested_both_exports_unchanged"])
        need(not set(extra)&set(captured) and not set(planned)&(set(extra)|set(captured)) and not set(actual)&(set(extra)|set(captured)|set(planned)))
        o.update(captured);o.update(extra);o.update(planned);o.update(actual)
        if finalize_hook is not None:finalize_hook(a,o)
        o.update(status=status,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(actual);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print(marker+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==status else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_batch_budget(self):
        names={"a.resS","b.resS","c.resS"}
        # Derive the synthetic remainder from the fixed independently measured
        # total, then explicitly test a wrong-total pin set.
        total=2084902848
        values=(9989008,1000000000,total-9989008-1000000000)
        self.assertEqual(sum(values),total)
        pins={n:("x",v,"a"*64) for n,v in zip(sorted(names),values)}
        records={"Raft_Data/"+n:p for n,p in pins.items()}
        self.assertEqual(plan(records,names,overlap.CAP,EXPECTED),pins)
        with self.assertRaises(ValueError):plan(records,names,2000000000,EXPECTED)
        wrong=dict(records)
        wrong["Raft_Data/c.resS"]=("x",values[2]+100000,"a"*64)
        with self.assertRaises(ValueError):plan(wrong,names,overlap.CAP,EXPECTED)
    def test_no_plan_without_exact_history_summary(self):
        with self.assertRaises(ValueError):plan({},set(),overlap.CAP,dict(EXPECTED,overlap_best_batch_slots=1871))

if __name__=="__main__":raise SystemExit(main())
