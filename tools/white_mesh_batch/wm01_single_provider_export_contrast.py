"""Authenticated one-provider export-input contrast, not a game repair.

Reproduce the preceding bounded audit. Select exactly its highest-reach
single-provider cohort in memory. Copy the authenticated input, add only the
selected pinned provider, re-export with the same pinned public exporter.
Compare by source identity, never by cross-export GUID equality. Measure
actual PNG top pixels on a bounded high-reach subset. Publish aggregates only.
"""
import argparse,functools,json,os,shutil,subprocess,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_missing_texture_storage_audit as audit
from scripts.gt_zip2_payloads import fingerprint

pre=audit.pre;tx=audit.tx;need=audit.need;load=audit.load
ROOT=tx.ROOT/"provider-contrast"
STATUS="OBSERVED_WM01_SINGLE_PROVIDER_EXPORT_CONTRAST"
EXPECTED=dict(audit_best_provider_pinned_bytes=545736336,audit_best_provider_descriptor_materials=86,audit_best_provider_source_slots=14528,audit_best_provider_missing_targets=263,audit_best_provider_payload_bytes=372424936,audit_missing_source_stream_not_in_export_input=886,audit_physical_png_importer=141,audit_distinct_providers_absent=8,audit_missing_trace_guid_shared=0)

def history():
    audit.history()
    p=load(Path("clients/WHITE_MESH/actual-48195180755.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48195180755,147932970671,"dd9bd54c2bfc7af2ffe32207d28de17b825b07b2","success",63,16))
    need(q["status"]==audit.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"] and q["audit_namespace_valid"])
    need(all(q.get(k)==v for k,v in EXPECTED.items()) and q["audit_new_providers_acquired"] is q["audit_source_payload_decoded"] is q["audit_repair_admitted"] is False)

def folder_inventory(folder,records):
    need(folder.is_dir() and not any(x.is_symlink() for x in (folder,*folder.parents)))
    out={}
    for p in sorted(folder.iterdir()):
        need(p.is_file() and not p.is_symlink() and p.name not in out)
        pin=records.get("Raft_Data/"+p.name);need(pin is not None)
        v=fingerprint(p);need(v==tuple(pin[1:]));out[p.name]=v
    need(bool(out));return out

def verify_additions(before,after,pins):
    need(bool(pins) and not set(pins)&set(before) and set(after)==set(before)|set(pins) and all(after[k]==v for k,v in before.items()))
    need(all(after[k]==tuple(pin[1:]) for k,pin in pins.items()));return True

def verify_one_addition(before,after,name,pin):
    return verify_additions(before,after,{name:pin})

def trace_map(w,b,keys,staged):
    by_ptr,by_guid,_=tx.traces.trace_indexes(w,b)
    targets=pre.inspect_texture_targets(w,keys);rev=defaultdict(set)
    for r in w["objects"]:
        if r["class_id"]==28 and r["exportable"]:
            p=tx.traces.row_pointer(r);rev[(p[1],p[0])].add(tx.traces.row_source(r))
    trace={};rejected=set()
    for k in sorted(keys):
        state,p=pre.texture_trace_state(k,targets,rev,by_ptr,staged)
        if state!="trace_exact" or p is None or p[0]!=2800000 or p[2]!="3" or any(r["class_id"]!=28 or tx.traces.row_source(r)!=k for r in by_guid[p[1]]):
            rejected.add(k);continue
        trace[(28,*k)]=p
    counts=Counter(p[1] for p in trace.values())
    for k,p in list(trace.items()):
        if counts[p[1]]!=1:rejected.add(k[1:]);del trace[k]
    need(len(trace)+len(rejected)==len(keys))
    return trace,rejected

def transition(before,after,source_states,name,selected):
    names={name} if type(name) is str else set(name);need(bool(names))
    counts=Counter()
    need(set(before)==set(after)==set(source_states) and selected<=set(before))
    for k,old in before.items():
        state,provider,_=source_states[k]
        if old=="png_importer":group="present_control"
        elif old=="no_registered_guid" and state=="stream_not_in_export_input":group="added_provider" if provider in names else "absent_control"
        else:raise ValueError("unexpected_baseline_state")
        label=after[k];need(label in ("png_importer","no_registered_guid","trace_unproved","folder_guid","unsupported_pointer","unverified_target_type","other_typed_storage"))
        counts["contrast_"+group+"_targets"]+=1
        counts["contrast_"+group+"_after_"+label]+=1
        if k in selected:
            need(group=="added_provider");counts["contrast_selected_after_"+label]+=1
    return dict(counts)

def select_pixel_materials(rows,refs,source,physical,slots,selected):
    # Max four complete materials; exact per-source texture shape and total
    # distinct top-pixel budget, no blanket decode of hundreds of images.
    group=[]
    for mk in rows:
        keys=refs[mk]
        if not keys&selected or any(physical[k]!="png_importer" for k in keys):continue
        try:
            sizes={}
            for k in keys:
                q=source.obj(k,"Texture2D").read_typetree(check_read=False)
                w,h=q["m_Width"],q["m_Height"]
                need(type(w) is type(h) is int and w>0 and h>0 and w*h<=audit.MAX_PIXELS)
                sizes[k]=w*h
            group.append(dict(key=mk,texture_pixels=sizes))
        except Exception:continue
    return pre.select({0:group},slots,set())

def contrast(a,source,project,w,b,t,key,mats,refs,slots,old_trace,old_physical,states,eligible,selection,baseline,o,*,batch_plan=None,combined_plan=None,focus_plan=None,admission_hook=None):
    need(all(baseline.get(k)==v for k,v in EXPECTED.items()))
    name,first_rows=selection;first_rows=set(first_rows)
    need(len(first_rows)==86 and sum(slots[k] for k in first_rows)==14528 and audit.stream_name(name)==name)
    first_targets={k for mk in first_rows for k in refs[mk] if old_physical[k]=="no_registered_guid"}
    need(len(first_targets)==263 and sum(states[k][2] for k in first_targets)==372424936 and all(states[k][:2]==("stream_not_in_export_input",name) and eligible[k]=="no_registered_guid" for k in first_targets))
    need(source.records["Raft_Data/"+name][1]==545736336)
    original=source.a.original;folder=original/"Raft_Data"
    before=folder_inventory(folder,source.records);need(name not in before and set(p.name for p in original.iterdir())=={"Raft_Data"})
    old_export=tx.transfer.inventory(project)
    cost=sum(v[0] for v in before.values())+sum(v[0] for v in old_export[0].values())
    free=shutil.disk_usage(project).free
    cap=min(audit.MAX_PROVIDER,(free-cost-4*1024**3-1)//3,(free-3*1024**3)//2)
    need(sum(x is not None for x in (batch_plan,combined_plan,focus_plan))<=1)
    need((focus_plan is None)==(admission_hook is None))
    if focus_plan is not None:
        batches,rows,selected=focus_plan(name,first_rows,first_targets,refs,slots,states,eligible,source.records)
        batches=[set(x) for x in batches];names=set().union(*batches);rows=set(rows);selected=set(selected)
        need(1<=len(batches)<=3 and len(names)==sum(map(len,batches))<=8 and (len(rows)==4 or (len(rows)==1 and sum(slots[k] for k in rows)==5695)) and rows<=set(refs))
        need(selected=={k for k,v in states.items() if v[0]=="stream_not_in_export_input" and v[1] in names} and all(eligible[k]=="no_registered_guid" for k in selected))
        need(all(refs[k]&selected and all(eligible[t] in ("no_registered_guid","png_importer") and (states[t][0] in audit.READY or t in selected) for t in refs[k]) for k in rows))
        need(all(0<sum(source.records["Raft_Data/"+n][1] for n in batch)<=audit.MAX_PROVIDER for batch in batches))
        cap=min(3928964048,(free-cost-4*1024**3-1)//3,(free-3*1024**3)//2)
        o.update(contrast_high_use_focus=True,contrast_acquisition_batches=len(batches),contrast_total_scope_budget_bytes=cap)
    elif combined_plan is not None:
        batches,rows,selected,pixel_rows=combined_plan(name,first_rows,first_targets,refs,slots,states,eligible,source.records)
        batches=[set(x) for x in batches];names=set().union(*batches);rows=set(rows);selected=set(selected);pixel_rows=set(pixel_rows)
        need(len(batches)==3 and len(names)==sum(map(len,batches))==8 and rows==set(refs) and len(rows)==356 and pixel_rows<=rows)
        need(selected=={k for k,v in states.items() if v[0]=="stream_not_in_export_input"} and len(selected)==886 and all(eligible[k]=="no_registered_guid" for k in selected))
        need(all(0<sum(source.records["Raft_Data/"+n][1] for n in batch)<=audit.MAX_PROVIDER for batch in batches))
        cap=min(3928964048,(free-cost-4*1024**3-1)//3,(free-3*1024**3)//2)
        o.update(contrast_combined_scope=True,contrast_acquisition_batches=3,contrast_cross_batch_pixel_materials_planned=len(pixel_rows),contrast_total_scope_budget_bytes=cap)
    elif batch_plan is None:
        names={name};rows=first_rows;selected=first_targets
    else:
        names,rows,selected=batch_plan(name,refs,slots,states,eligible,source.records,cap)
        names=set(names);rows=set(rows);selected=set(selected)
        need(names and name not in names and not first_targets&selected and not first_rows&rows)
        need(selected=={k for k,v in states.items() if v[0]=="stream_not_in_export_input" and v[1] in names})
        need(all(eligible[k]=="no_registered_guid" for k in selected))
        need(rows and all(refs[k]&selected and all(eligible[t] in ("no_registered_guid","png_importer") and (states[t][0] in audit.READY or (states[t][0]=="stream_not_in_export_input" and states[t][1] in names)) for t in refs[k]) for k in rows))
        o.update(contrast_prior_provider_excluded=True,contrast_prior_targets_excluded=263,contrast_batch_budget_bytes=cap)
    pins={n:source.records["Raft_Data/"+n] for n in names}
    total=sum(p[1] for p in pins.values())
    need(not names&set(before) and all(audit.stream_name(n)==n for n in names) and 0<total<=cap and not ROOT.exists())
    o.update(phase="contrast_authenticate_original_input",contrast_selected_materials=len(rows),contrast_selected_source_slots=sum(slots[k] for k in rows),contrast_selected_missing_targets=len(selected),contrast_selected_payload_bytes=sum(states[k][2] for k in selected),contrast_selected_provider_count=len(names))
    ROOT.mkdir(mode=0o700);(ROOT/"acquire").mkdir(mode=0o700)
    new_input=ROOT/"input";shutil.copytree(original,new_input)
    new_folder=new_input/"Raft_Data";need(folder_inventory(new_folder,source.records)==before)
    o["phase"]="contrast_acquire_pinned_providers"
    if combined_plan is None and focus_plan is None:batches=[names]
    authenticated=0
    for i,batch in enumerate(batches):
        work=ROOT/"acquire"/str(i);work.mkdir(mode=0o700)
        progress={};provider=audit.direct.acquire_streams(a,work,source.records,batch,progress)
        need(progress["stream_provider_bytes_authenticated"]==sum(pins[n][1] for n in batch) and progress["stream_providers_authenticated"]==len(batch))
        for n in batch:
            pin=pins[n];need(fingerprint(provider/n)==tuple(pin[1:]) and not (new_folder/n).exists())
            shutil.move(str(provider/n),str(new_folder/n))
        authenticated+=len(batch);o["contrast_providers_authenticated_so_far"]=authenticated
        shutil.rmtree(work)
    need(authenticated==len(names))
    after=folder_inventory(new_folder,source.records);verify_additions(before,after,pins)
    o.update(contrast_provider_authenticated=True,contrast_provider_bytes=total,contrast_input_single_addition=len(names)==1,contrast_input_exact_additions=True)
    o["phase"]="contrast_second_export"
    w2=ROOT/"w1.json";b2=ROOT/"b02.json";t2=ROOT/"renderer.json";export=ROOT/"export"
    env=os.environ.copy();env.update(DOTNET_PROCESSOR_COUNT="2",RAFT_PRIVATE_EXPORT_ALL_TEXTURE_PROVENANCE="1",RAFT_PRIVATE_EXPORT_LINEAGE=str(w2.absolute()),RAFT_PRIVATE_EXPORT_TEXTURE_LINEAGE=str(b2.absolute()),RAFT_PRIVATE_EXPORT_RENDERER_LINEAGE=str(t2.absolute()))
    with (ROOT/"export.log").open("xb") as log:
        rc=subprocess.run(["dotnet",str(a.tool),str(new_input),str(export)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=2400).returncode
    need(rc==0)
    ww,bb,tt=(load(p) for p in (w2,b2,t2))
    need(ww["export_instance"]==bb["export_instance"]==tt["export_instance"] and ww["export_instance"]!=w["export_instance"])
    tx.traces.trace_indexes(ww,bb)
    new_project=export/"ExportedProject";snap=tx.transfer.inventory(new_project);idx=tx.transfer.meta_index(new_project,*snap)
    staged={k for k in before if not k.endswith((".resS",".resource"))}
    keys=set(old_physical);need(len(keys)==1027 and set(old_trace)=={(28,*k) for k in keys})
    o["phase"]="contrast_rejoin_source_texture_identities"
    trace,rejected=trace_map(ww,bb,keys,staged)
    mt=tx.join.inspect_targets(ww,{(48,*key)}|{(21,*k) for k in rows})
    st=mt[(48,*key)];need(st[0]["classification"] in ("engine_redirect","exportable_physical_candidate") and st[1] is not None)
    matptr={}
    rev=defaultdict(set)
    for r in ww["objects"]:
        if r["class_id"]==21 and r["exportable"]:rev[tx.traces.row_pointer(r)[:2]].add(tx.traces.row_source(r))
    for mk in rows:
        info,p,_=mt[(21,*mk)]
        if info["classification"]=="exportable_physical_candidate" and p is not None and p[0]==2100000 and p[2] in ("2","3") and rev[p[:2]]=={mk}:matptr[mk]=p
    guids={p[1] for p in trace.values()}|{p[1] for p in matptr.values()}
    ix=tx.resources.file_index(new_project,guids)
    physical={k:"trace_unproved" for k in rejected}
    for k in keys-rejected:
        p=trace[(28,*k)];physical[k]=audit.physical_state(p[1],p,idx,ix,tx.transfer.reg)
    o.update(transition(old_physical,physical,states,names,selected))
    o["phase"]="contrast_exact_material_edges"
    new_source=tx.candidate.Frozen(SimpleNamespace(original=new_input,manifest=a.manifest,out=a.out))
    complete=set();material_counts=Counter()
    for mk in sorted(rows):
        try:
            fid,g,_=matptr[mk];need(g in ix)
            tree=new_source.obj(mk,"Material").read_typetree(check_read=False)
            # Serialized owner bytes are identical; also check exact shader edge.
            need(new_source.resolve(mk[0],tree["m_Shader"])==key)
            body=tx.resources.document(ix[g][0],fid,21)
            exp=pre.scope.scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
            need(tx.join.compare_pointer(exp["m_Shader"],g,st[1]) in ("exact_engine_reference","exact_physical_reference"))
            m=tx.join.material_measure(tree,exp,typed,mk[0],g,new_source.resolve,trace,ix);cc=m["slot_counts"]
            env=pre.scope.normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
            need(m["saved_keywords_exact"] and all(x=="MATCH" for x in m["numeric_container_status"].values()) and cc.get("missing_slots",0)==cc.get("extra_slots",0)==0 and cc.get("uv_exact",0)==len(env))
            need(sum(cc.get(x,0) for x in ("null_exact","nonnull_pointer_uv_physical_exact","nonnull_pointer_uv_target_missing"))==len(env))
            material_counts["contrast_material_edges_exact"]+=1
            if cc.get("nonnull_pointer_uv_target_missing",0)==0 and all(physical[k]=="png_importer" for k in refs[mk]):
                complete.add(mk);material_counts["contrast_material_physical_closure"]+=1;material_counts["contrast_material_closed_source_slots"]+=slots[mk]
        except Exception:material_counts["contrast_material_edges_unproved"]+=1
    need(material_counts["contrast_material_edges_exact"]+material_counts["contrast_material_edges_unproved"]==len(rows))
    o.update(material_counts)
    o["phase"]="contrast_bounded_source_pixel_semantics"
    chosen,budget,n=select_pixel_materials(complete if combined_plan is None else complete&pixel_rows,refs,new_source,physical,slots,selected)
    tested={};passed=0;count=Counter()
    for _,row in chosen:
        mk=row["key"]
        for k in sorted(refs[mk]):
            if k in tested:continue
            fid,g,kind=trace[(28,*k)]
            try:
                path,meta=ix[g]
                r=tx.resources.texture_check(new_source,k,path,meta,fid,int(kind),semantic_observation=True)
                status=r["source_declared_export_semantics"]["status"]
                label=status if status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH","UNPROVEN") else "other"
            except Exception:label="UNPROVEN"
            tested[k]=label;count["contrast_pixel_"+label]+=1
        if all(tested[k] in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH") for k in refs[mk]):
            passed+=1;count["contrast_pixel_exact_source_slots"]+=slots[mk]
    need(len(tested)==n and sum(v for k,v in count.items() if k!="contrast_pixel_exact_source_slots")==n)
    o.update(count,contrast_pixel_test_materials=len(chosen),contrast_pixel_test_distinct_targets=n,contrast_pixel_budget=budget,contrast_pixel_exact_materials=passed,contrast_pixel_newly_restored_targets=sum(k in selected and v in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH") for k,v in tested.items()))
    if combined_plan is not None:
        o.update(contrast_combined_all_targets_present=all(v=="png_importer" for v in physical.values()),contrast_combined_all_materials_closed=complete==set(refs),contrast_cross_batch_materials_closed=len(complete&pixel_rows),contrast_cross_batch_pixel_materials_exact=passed)
    if admission_hook is not None:
        o["phase"]="contrast_high_use_scene_readiness"
        admission_hook(new_source,new_project,ww,bb,tt,key,matptr,complete,refs,slots,tested,o)
    o["phase"]="contrast_final_rehash"
    need(folder_inventory(folder,source.records)==before and folder_inventory(new_folder,source.records)==after)
    need(tx.transfer.inventory(project)==old_export and tx.transfer.inventory(new_project)==snap)
    o.update(contrast_original_input_unchanged=True,contrast_augmented_input_rehashed=True,contrast_both_export_inventories_unchanged=True,contrast_distinct_export_instances=True,contrast_original_ids_rejoined=True,contrast_exporter_internal_skip_cause_confirmed=False,contrast_full_mip_sampler_import_verified=False,contrast_material_installation_admitted=False)

def main(*,batch_plan=None,combined_plan=None,status=STATUS):
    need((batch_plan is None and combined_plan is None and status==STATUS) or (combined_plan is None and callable(batch_plan) and status in ("OBSERVED_WM01_DISJOINT_PROVIDER_EXPORT_CONTRAST","OBSERVED_WM01_REMAINING_PROVIDER_EXPORT_CONTRAST")) or (batch_plan is None and callable(combined_plan) and status=="OBSERVED_WM01_COMBINED_PROVIDER_EXPORT_CONTRAST"))
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={}
    # Contrast progress is intentionally separate from the scalar census and
    # only merged after both the new and inherited source/inventory gates.
    def run_contrast(*args):
        contrast(a,*args[:-1],extra,batch_plan=batch_plan,combined_plan=combined_plan)
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        captured.update(pre.census.observe(src,chosen,o,functools.partial(audit.inspect,contrast_hook=run_contrast)))
        o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["contrast_both_export_inventories_unchanged"] and extra["contrast_augmented_input_rehashed"])
        need(not set(extra)&set(captured)-{"phase"})
        o.update(captured);o.update(extra);o.update(status=status,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:
        # Fixed phase/count fields only; no path or exception text.
        o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print(status.removeprefix("OBSERVED_")+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==status else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_one_addition(self):
        b={"a":(2,"a"*64)};pin=("single",3,"b"*64);v=(3,"b"*64)
        self.assertTrue(verify_one_addition(b,dict(b,p=v),"p",pin))
        for after in (dict(b,p=v,q=v),{"p":v},dict(b,a=v,p=v),dict(b,p=(3,"c"*64))):
            with self.assertRaises(ValueError):verify_one_addition(b,after,"p",pin)
    def test_source_identity_transition_not_guid(self):
        old={1:"png_importer",2:"no_registered_guid",3:"no_registered_guid",4:"no_registered_guid"}
        new={1:"png_importer",2:"png_importer",3:"no_registered_guid",4:"trace_unproved"}
        states={1:("stream_export_input_verified","z",1),2:("stream_not_in_export_input","p",2),3:("stream_not_in_export_input","q",3),4:("stream_not_in_export_input","p",4)}
        o=transition(old,new,states,"p",{2,4})
        self.assertEqual((o["contrast_selected_after_png_importer"],o["contrast_selected_after_trace_unproved"],o["contrast_absent_control_after_no_registered_guid"]),(1,1,1))
        with self.assertRaises(ValueError):transition(old,new,states,"p",{3})
    def test_pixel_subset_rejects_unclosed_material(self):
        source=SimpleNamespace(obj=lambda *a:SimpleNamespace(read_typetree=lambda **kw:dict(m_Width=4,m_Height=4)))
        refs={1:{"a"},2:{"b"},3:{"c"}}
        chosen,b,n=select_pixel_materials({1,2,3},refs,source,{"a":"png_importer","b":"no_registered_guid","c":"png_importer"},{1:2,2:9,3:8},{"a","b"})
        self.assertEqual(([(g,r["key"]) for g,r in chosen],b,n),([(0,1)],16,1))

if __name__=="__main__":raise SystemExit(main())
