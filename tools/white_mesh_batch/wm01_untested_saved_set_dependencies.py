"""Read-only planning census of 89 source materials outside two tested saved sets.
Keep global keyword projection axes identical to the prior 450-material audit.
Reidentify old 1027 texture identities without reading their payloads; classify
only the new cohort's source references/physical export/storage. No additional
providers, pixel decode, shader build, runtime, or production admission.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_cohort_keyword_domain as domain
from tools.white_mesh_batch import wm01_cohort_material_texture_preflight as pre
from tools.white_mesh_batch import wm01_missing_texture_storage_audit as audit

census=domain.census;tx=domain.tx;need=domain.need;load=domain.load
CATS=("all_passes_original_compatible","all_passes_with_diagnostic_only","at_least_one_pass_no_candidate")
STATUS="OBSERVED_WM01_UNTESTED_SAVED_SET_DEPENDENCY_CENSUS"
MAX_NEW_TEXTURES=2048

def history():
    domain.history()
    p=load(Path("clients/WHITE_MESH/actual-48130999642.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48130999642,147706825264,"3e0b33108577075d3a49f7841e248c5453d21741","success",49,15))
    need(q["status"]=="OBSERVED_BOUNDED_COHORT_KEYWORD_DOMAIN_PROJECTION" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["known_five_saved_set_materials"],q["known_five_saved_set_exact_export_materials"],q["known_five_saved_set_slots"],q["new_saved_set_materials"],q["new_saved_set_slots"])==(361,361,32338,89,2247))
    need(q["actual_engine_selected_route_verified"] is False)
    p=load(Path("clients/WHITE_MESH/actual-48201022030.json"));q=p["observation"]
    need(p["run_id"]==48201022030 and p["conclusion"]=="success" and q["status"]=="OBSERVED_WM01_COMBINED_PROVIDER_EXPORT_CONTRAST" and q["source_rehash_gate_passed"] and q["contrast_both_export_inventories_unchanged"])
    need((q["contrast_material_physical_closure"],q["contrast_material_edges_exact"],q["contrast_selected_after_png_importer"],q["contrast_present_control_after_png_importer"],q["contrast_material_closed_source_slots"])==(356,356,886,141,31991))
    need(q["contrast_material_installation_admitted"] is q["game_runtime"] is False)

def categories(matches,names,passes):
    idx={n:i for i,n in enumerate(names)}
    union={idx[n] for s in matches.values() if s is not None for n in s if n in idx}
    result={}
    for k,s in matches.items():
        need(s is not None and len(set(s))==len(s))
        want={idx[n] for n in s if n in idx}
        counts=[domain.classify(want,a,b,union&used,"saved_union_pass_used") for a,b,used in passes]
        cat=CATS[2] if any(not(a+b) for a,b in counts) else CATS[1] if any(not a for a,b in counts) else CATS[0]
        result[k]=cat
    return result

def source_refs(source,mk):
    tree=source.obj(mk,"Material").read_typetree(check_read=False)
    env=pre.scope.normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
    refs={source.resolve(mk[0],dict(m_FileID=f,m_PathID=p)) for (f,p),_ in env.values() if p}
    need(None not in refs and len(refs)<=24)
    return tree,env,refs

def partition(refs,prior):
    keys=set().union(*refs.values()) if refs else set()
    shared=keys&prior;novel=keys-prior
    need(not shared&novel and shared|novel==keys)
    return keys,shared,novel

def material_gate(m,env):
    cc=m["slot_counts"]
    complete=(cc.get("missing_slots",0)==cc.get("extra_slots",0)==0 and cc.get("uv_exact",0)==len(env) and sum(cc.get(k,0) for k in ("null_exact","nonnull_pointer_uv_physical_exact","nonnull_pointer_uv_target_missing"))==len(env))
    numeric=all(v=="MATCH" for v in m["numeric_container_status"].values()) and m["saved_keywords_exact"]
    return bool(complete and numeric),bool(complete and numeric and cc.get("nonnull_pointer_uv_target_missing",0)==0)

def inspect(source,project,w,t,key,matches,hits,details,names,flags,passes,projection,progress,*,planning_hook=None):
    known=details["known_ordered"];exact=details["exact"];sets={tuple(r[2]) for r in known};known_keys={r[0] for r in known}
    old={k for k,s in matches.items() if s in sets};new=set(matches)-old;old_novel=old-known_keys
    slots=Counter(k for _,row in hits.values() for _,k in row)
    need((len(old),len(old_novel),len(new),len(new&set(exact)),sum(slots[k] for k in new))==(361,356,89,88,2247))
    need(old<=set(exact) and sum(slots[k] for k in old_novel)==31991)
    cats=categories(matches,names,passes);out=Counter()
    for cat in CATS:
        members={k for k in matches if cats[k]==cat}
        for suffix,n in (("materials",len(members)),("slots",sum(slots[k] for k in members)),("exact_export_materials",len(members&set(exact)))):
            need(n==projection["saved_union_pass_used_"+cat+"_"+suffix])
        q=members&new
        out["new_"+cat+"_materials"]=len(q)
        out["new_"+cat+"_slots"]=sum(slots[k] for k in q)
        out["new_"+cat+"_exact_export_materials"]=len(q&set(exact))
    need(sum(out["new_"+c+"_materials"] for c in CATS)==89)
    need(sum(out["new_"+c+"_slots"] for c in CATS)==2247)
    progress["phase"]="untested_saved_set_prior_identity_rejoin"
    prior=set()
    for mk in sorted(old_novel):prior.update(source_refs(source,mk)[2])
    need(len(prior)==1027)
    progress["phase"]="untested_saved_set_source_texture_references"
    mats={};refs={}
    for mk in sorted(new):
        try:
            tree,env,ts=source_refs(source,mk);mats[mk]=(tree,env);refs[mk]=ts
        except Exception:
            out["new_source_material_refs_unproved"]+=1
            out["new_source_material_ref_unproved_slots"]+=slots[mk]
    need(len(mats)+out["new_source_material_refs_unproved"]==89)
    keys,shared,novel=partition(refs,prior);need(len(keys)<=MAX_NEW_TEXTURES)
    for mk,ts in refs.items():
        prefix="new_"+cats[mk]
        label="no_nonnull_texture" if not ts else "shared_only" if ts<=prior else "novel_only" if not ts&prior else "mixed"
        out[prefix+"_"+label+"_materials"]+=1
        out[prefix+"_"+label+"_slots"]+=slots[mk]
    progress["phase"]="untested_saved_set_same_instance_texture_trace"
    folder=source.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    b=load(tx.ROOT/"b02.json");need(w["export_instance"]==b["export_instance"]==t["export_instance"])
    by_ptr,by_guid,_=tx.traces.trace_indexes(w,b)
    targets=pre.inspect_texture_targets(w,keys)
    rev=defaultdict(set)
    for r in w["objects"]:
        if r["class_id"]==28 and r["exportable"]:
            p=tx.traces.row_pointer(r);rev[(p[1],p[0])].add(tx.traces.row_source(r))
    trace={};trace_states={}
    for k in sorted(keys):
        state,p=pre.texture_trace_state(k,targets,rev,by_ptr,staged)
        trace_states[k]=state
        if p is not None:trace[(28,*k)]=p
    snap=tx.transfer.inventory(project);idx=tx.transfer.meta_index(project,*snap)
    ix=tx.resources.file_index(project,{exact[k][1] for k in mats if k in exact}|{p[1] for p in trace.values()})
    physical={};storage={};cache={}
    def provider(name,pin):
        if name not in cache:cache[name]=audit.provider_state(folder,name,pin)
        return cache[name]
    progress["phase"]="untested_saved_set_physical_and_storage_descriptors"
    for k in sorted(keys):
        part="shared" if k in shared else "novel"
        out["new_"+part+"_trace_"+trace_states[k]]+=1
        p=trace.get((28,*k))
        physical[k]="trace_unproved"
        if p is not None:
            state=audit.physical_state(p[1],p,idx,ix,tx.transfer.reg)
            if state=="no_registered_guid" and (p[0]!=2800000 or p[2]!="3" or any(r["class_id"]!=28 or tx.traces.row_source(r)!=k for r in by_guid[p[1]])):state="ambiguous_missing_target"
            physical[k]=state
        out["new_"+part+"_physical_"+physical[k]]+=1
        if k[0] not in staged:row=("source_owner_outside_staged",None,0)
        else:
            try:row=audit.payload_state(source.obj(k,"Texture2D").read(),source.records,provider)
            except Exception:row=("source_object_unproved",None,0)
        storage[k]=row
        out["new_"+part+"_storage_"+row[0]]+=1
    for name,state in cache.items():need(audit.provider_state(folder,name,source.records["Raft_Data/"+name])==state)
    absent={s[1] for s in storage.values() if s[0]=="stream_not_in_export_input"}
    novel_absent={storage[k][1] for k in novel if storage[k][0]=="stream_not_in_export_input"}
    progress["phase"]="untested_saved_set_exact_material_pointer_reconciliation"
    planning=set()
    for mk in sorted(mats):
        prefix="new_"+cats[mk];tree,env=mats[mk];ts=refs[mk]
        if mk not in exact:
            out[prefix+"_material_export_unproved"]+=1;continue
        fid,g,_=exact[mk]
        try:
            body=tx.resources.document(ix[g][0],fid,21)
            exp=pre.scope.scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
            m=tx.join.material_measure(tree,exp,typed,mk[0],g,source.resolve,trace,ix)
            edge,closed=material_gate(m,env)
        except Exception:
            out[prefix+"_material_measurement_unproved"]+=1;continue
        # A pointer that has no registered GUID is not a usable texture.
        if edge:
            out[prefix+"_material_saved_values_and_traced_edges_exact"]+=1
            out[prefix+"_material_saved_values_and_traced_edges_exact_slots"]+=slots[mk]
        if closed and all(physical[k]=="png_importer" for k in ts):
            out[prefix+"_material_physical_closure_exact"]+=1
            out[prefix+"_material_physical_closure_exact_slots"]+=slots[mk]
        if edge and ts and all(physical[k] in ("png_importer","no_registered_guid") and storage[k][0] in audit.READY|{"stream_not_in_export_input"} for k in ts):
            out[prefix+"_descriptor_planning_materials"]+=1
            out[prefix+"_descriptor_planning_slots"]+=slots[mk];planning.add(mk)
    if planning_hook is not None:planning_hook(source,project,w,b,prior,refs,cats,slots,physical,storage,planning,progress)
    need(tx.transfer.inventory(project)==snap)
    for part,n in (("shared",len(shared)),("novel",len(novel))):
        for metric in ("trace","physical","storage"):
            need(sum(v for k,v in out.items() if k.startswith("new_"+part+"_"+metric+"_"))==n)
    return dict(out,new_saved_set_scope_materials=89,new_saved_set_scope_slots=2247,new_saved_set_exact_export_materials=88,new_source_material_refs_readable=len(mats),prior_texture_identities_reidentified=len(prior),new_distinct_texture_identities=len(keys),new_shared_prior_texture_identities=len(shared),new_novel_texture_identities=len(novel),new_absent_descriptor_providers=len(absent),new_novel_absent_descriptor_providers=len(novel_absent),new_absent_descriptor_provider_pinned_bytes=sum(source.records["Raft_Data/"+p][1] for p in absent),new_descriptor_only=True,new_provider_history_overlap_verified=False,new_source_pixels_decoded=False,new_providers_acquired=False,new_production_admitted=False)

def main(*,planning_hook=None,extra_history=None,status=STATUS):
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={};extra={};planned={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def measure(*args):
            return domain.inspect(*args,projection_hook=lambda *p:extra.update(inspect(*p,planning_hook=None if planning_hook is None else lambda *q:planned.update(planning_hook(*q)))))
        captured.update(census.observe(src,chosen,o,measure));o["phase"]="inherited_source_rehash";return base
    try:
        history()
        if extra_history is not None:extra_history()
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and extra["new_saved_set_scope_materials"]==89)
        need(not set(extra)&set(captured))
        need(not set(planned)&(set(extra)|set(captured)))
        o.update(captured);o.update(extra);o.update(planned);o.update(status=status,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(extra);o.update(planned);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_UNTESTED_SAVED_SET_DEPENDENCIES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==status else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_global_axes_and_diagnostic_partition(self):
        m={1:("A",),2:("B",),3:("C",)}
        q=categories(m,["A","B","C"],[({frozenset({0})},{frozenset({1})},{0,1,2})])
        self.assertEqual(q,{1:CATS[0],2:CATS[1],3:CATS[2]})
    def test_texture_identity_partition_not_membership_count(self):
        self.assertEqual(partition({1:{"old","new"},2:{"new"}},{"old","other"}),({"old","new"},{"old"},{"new"}))
    def test_missing_physical_texture_not_admitted(self):
        m=dict(slot_counts=dict(uv_exact=1,nonnull_pointer_uv_target_missing=1),numeric_container_status={"float":"MATCH"},saved_keywords_exact=True)
        self.assertEqual(material_gate(m,{"slot":None}),(True,False))
        m["slot_counts"]["uv_exact"]=0
        self.assertEqual(material_gate(m,{"slot":None}),(False,False))

if __name__=="__main__":raise SystemExit(main())
