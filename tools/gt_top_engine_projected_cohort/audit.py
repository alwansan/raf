"""Bounded same-export transaction for the tested 41-route candidate.

Census all 41 Materials and their saved texture edges, weighted by the 855
known exact renderer graphs. Do not infer full GPU payload parity from
serialized pointers; explicitly classify unknown or mismatched resources.
Only the disposable export is changed, then rolled back.
"""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
from tools.gt_top_engine_export_transaction import audit as tx
from tools.gt_top_engine_full_vertexlight_add_gate import audit as add_gate
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources,prestage,texture_observation
from tools.gt_top_resource_closure import selected_original_draw as draw
from scripts.gt_install_original_particle108 import traced_shader
from scripts.b45_install_original_blur import check_safe_ancestors
from scripts import gt_material_route_values as values
from scripts import gt_particle108_local_texture_document as native
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts import t3_audit_exported_material_programs as quality
from tools.gt_shader_fanout import audit as fanout

STATUS="OBSERVED_PROJECTED_COHORT_TRANSACTION_AND_RESOURCE_CENSUS"
need=tx.need

def slot(before,after,owner,export_guid,source,trace):
    ptr,uv=before
    if not resources.uv_equal(uv,after[1]):return "uv_drift",None
    if not ptr[1]:
        try:resources.check_texture_slot(before,after,owner,export_guid,source.resolve,{})
        except Exception:return "null_pointer_drift",None
        return "null_exact",None
    try:key=source.resolve(owner,{"m_FileID":ptr[0],"m_PathID":ptr[1]})
    except Exception:return "source_pointer_unresolved",None
    if key is None:return "source_pointer_unresolved",None
    # The actual source class must be observed; a trace-only match does not
    # promote an unstaged original owner to verified typed source.
    try:
        obj=source.file(key[0]).objects.get(key[1])
        cls=prestage.TYPES.get(obj.type.name) if obj is not None else None
    except Exception:return "source_provider_unavailable",None
    if cls is None:return "source_texture_class_unproved",None
    exact=trace.get((cls,*key))
    if exact is None:return "typed_trace_missing",None
    try:linked=resources.check_texture_slot(before,after,owner,export_guid,source.resolve,{(28,*key):exact})
    except Exception:return "pointer_drift",None
    if linked is None:return "pointer_drift",None
    src,exp,kind=linked
    need(src==key,"typed_source_edge")
    return "typed_exact",(key,exp,kind,cls)

def typed_material(body,lexical):
    # Graph traversal deliberately uses BaseLoader (all scalars are strings).
    # Reparse the SAME class21 body using the proven numeric YAML reader;
    # do not coerce arbitrary strings or weaken the existing pointer checks.
    need(fanout.document(body,21)==lexical,"cohort_lexical_document_drift")
    tree=native.strict_mapping(body)
    need(set(tree)=={"Material"} and type(tree["Material"]) is dict,"cohort_typed_document_root")
    return tree["Material"]

def material_row(source_mat,actual,owner,export_guid,source,trace):
    c=Counter()
    # Distinguish unreadable source/export schemas from a real value drift.
    source_ok=export_ok=False
    try:
        values.normalize(source_mat);source_ok=True
    except (values.Unproven,ValueError,TypeError,KeyError,OverflowError):
        c["source_values_schema_unproven"]+=1
    try:
        values.normalize(actual,exported=True);export_ok=True
    except (values.Unproven,ValueError,TypeError,KeyError,OverflowError):
        c["export_values_schema_unproven"]+=1
    value_status="unproven"
    if source_ok and export_ok:
        c["numeric_value_schema_pairs"]+=1
        try:
            counts=values.compare(source_mat,actual);value_status="exact"
            c.update({"value_"+k:v for k,v in counts.items()})
        except values.Mismatch:value_status="drift"
    before=after=None
    try:before=normalize_texenvs(source_mat["m_SavedProperties"]["m_TexEnvs"])
    except (ValueError,TypeError,KeyError,OverflowError):c["source_texenv_schema_unproven"]+=1
    try:after=normalize_texenvs(actual["m_SavedProperties"]["m_TexEnvs"],exported=True)
    except (ValueError,TypeError,KeyError,OverflowError):c["export_texenv_schema_unproven"]+=1
    if before is None or after is None:
        return dict(values=value_status,slots="schema_unproven",counts=dict(c)),[]
    c["numeric_texenv_schema_pairs"]+=1
    c["source_slots"]=len(before);c["export_slots"]=len(after)
    c["missing_slots"]=len(before.keys()-after.keys());c["extra_slots"]=len(after.keys()-before.keys())
    edges=[]
    for name in sorted(before.keys()&after.keys()):
        status,edge=slot(before[name],after[name],owner,export_guid,source,trace)
        c["slot_"+status]+=1
        if edge is not None:
            c["class_"+str(edge[3])+"_slots"]+=1;edges.append(edge)
    exact=(set(before)==set(after) and c["slot_null_exact"]+c["slot_typed_exact"]==len(before))
    return dict(values=value_status,slots="exact" if exact else "not_all_exact",counts=dict(c)),edges

def target_status(source,key,exp,kind,cls,targets):
    if exp[0] not in targets:return "physical_target_missing"
    path,meta=targets[exp[0]]
    if cls==187 and path.suffix.lower()==".png":
        try:
            original=texture_observation.array_source(source.obj(key,"Texture2DArray").read_typetree(check_read=False))
            r=texture_observation.array_png_observation(original,path,meta,exp[1],kind)
        except Exception:return "array_importer_unproven"
        # Serialized reference type 3 alone is not runtime admission.
        return "array_grid_match_pixels_unproven" if r["importer_grid_matches"] else "array_grid_incomplete"
    if cls==28 and kind==3 and path.suffix.lower()==".png":
        return "texture2d_importer_identity" if exp[1]==2800000 and fanout.registry.is_texture(path,meta,exp[1]) else "texture2d_importer_unproven"
    try:resources.document(path,exp[1],cls)
    except Exception:return "typed_target_unproven"
    return "native_document_identity"

def census(a,candidates,graphs,mats,b02):
    source=resources.Source(a)
    trace=graph.trace_map(b02,set(prestage.TYPES.values()))
    wanted=defaultdict(set)
    for g,f in mats.values():wanted[g].add(f)
    actual=graph.actual_docs(a.project,wanted)
    need(len(actual)==41 and set(actual)==set(mats.values()) and all(x[0]==21 for x in actual.values()),"cohort_material_docs")
    index=resources.file_index(a.project,set(wanted))
    need(set(index)==set(wanted),"cohort_material_index")
    selected=tuple(json.loads(a.plan.read_text())["material"])
    need(selected in mats,"cohort_selected_material")
    selected_control=False;typed_reads=0
    sources={}
    for matkey,rkey,keys,tree in candidates:
        if rkey not in graphs:continue
        need(graphs[rkey]==(matkey,tuple(keys)) and mats[matkey]==keys[2],"cohort_material_binding")
        if matkey not in sources:sources[matkey]=tree
        else:need(sources[matkey]==tree,"cohort_source_material_drift")
    need(set(sources)==set(mats),"cohort_source_population")
    counts=Counter();weighted=Counter();slot_counts=Counter();classes=Counter();edges=set()
    freq=Counter(v[0] for v in graphs.values())
    for key in sorted(mats):
        # Reauthenticate exact Material owner before comparing typed values.
        original=source.obj(key,"Material").read_typetree(check_read=False)
        need(original==sources[key],"cohort_material_source_drift")
        dest=mats[key]
        # Exact class21 anchor and GUID from the same graph, never a guessed path.
        body=resources.document(index[dest[0]][0],dest[1],21)
        typed=typed_material(body,actual[dest][1]);typed_reads+=1
        row,linked=material_row(original,typed,key[0],dest[0],source,trace)
        if key==selected:
            rc=row["counts"]
            selected_control=(row["values"]==row["slots"]=="exact" and
                rc.get("source_slots")==rc.get("export_slots")==6 and
                rc.get("slot_null_exact")==2 and rc.get("slot_typed_exact")==4 and
                rc.get("class_187_slots")==1 and rc.get("class_28_slots")==3)
            need(selected_control,"cohort_selected_numeric_control")
        for k in ("values","slots"):
            label=k+"_"+row[k];counts[label]+=1;weighted[label]+=freq[key]
        slot_counts.update(row["counts"]);edges.update(linked)
        classes.update(str(x[3]) for x in linked)
    need(sum(v for k,v in counts.items() if k.startswith("values_"))==41 and
         sum(v for k,v in counts.items() if k.startswith("slots_"))==41 and
         sum(v for k,v in weighted.items() if k.startswith("values_"))==855 and
         sum(v for k,v in weighted.items() if k.startswith("slots_"))==855,"cohort_count_conservation")
    targets=resources.file_index(a.project,{e[1][0] for e in edges})
    tc=Counter();resource_files=set();by_source=defaultdict(set)
    for key,exp,kind,cls in sorted(edges):
        by_source[(key,cls)].add((exp,kind))
        tc[target_status(source,key,exp,kind,cls,targets)]+=1
        if exp[0] in targets:
            p=targets[exp[0]][0];resource_files.update((p,p.with_name(p.name+".meta")))
    # Counts include aliases as observed edge identities; a single source
    # linked with different kind/target is explicitly reported, not merged.
    need(sum(tc.values())==len(edges),"resource_count_conservation")
    need(typed_reads==41 and selected_control and len(edges)>=4 and len(resource_files)>0,"cohort_numeric_read_coverage")
    safe=dict(material_classifications=dict(counts),renderer_weighted_classifications=dict(weighted),
        exact_typed_material_documents=typed_reads,selected_six_slot_numeric_positive_control=selected_control,
        numeric_value_schema_pairs=slot_counts["numeric_value_schema_pairs"],
        numeric_texenv_schema_pairs=slot_counts["numeric_texenv_schema_pairs"],
        previous_lexical_only_census_not_accepted_as_numeric=True,
        material_slot_counts=dict(slot_counts),linked_slot_class_counts=dict(classes),
        unique_typed_texture_edge_identities=len(edges),unique_original_texture_objects=len(by_source),
        source_texture_target_alias_conflicts=sum(len(v)>1 for v in by_source.values()),
        physical_target_classifications=dict(tc),physical_resource_files_and_metas=len(resource_files),
        all_cohort_material_values_exact=counts["values_exact"]==41,
        all_cohort_saved_texenv_edges_exact=counts["slots_exact"]==41,
        all_cohort_texture_payloads_verified=False)
    # No private keys, asset names, property names or resource payloads in
    # report. Hash all already-observed resource targets for transaction.
    return safe,{p:tx.sha_file(p) for p in sorted(resource_files)}

def stage(a,out):
    history=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46235506238.json").read_text())
    need(history["run"]==46235506238 and history["head"]=="b742ea440c0b686ecc1f745bb238254b8267d001" and
         history["status"]==add_gate.STATUS and history["forwardadd_stage_identity_verified"] is True and
         history["isolated_full_projected_vertexlight_verified"] is False,"prior_projected_add_receipt")
    previous=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46236972825.json").read_text())
    need(previous["run"]==46236972825 and previous["head"]=="ebfbe24f48905a4a0729ddf7342f2e30540a0b26" and
        previous["exact_graphs_during"]==855 and previous["original_dummy_restored_after_transaction"] is True and
        previous["resource_census"]["material_classifications"]=={"slots_schema_unproven":41,"values_unproven":41} and
        previous["resource_census"]["unique_typed_texture_edge_identities"]==0,"prior_lexical_census_receipt")
    add_gate.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="same_export_graph_preflight")
    p=check_safe_ancestors(a.draw_private);project=check_safe_ancestors(a.project)
    need(not p.is_relative_to(project) and not project.is_relative_to(p) and
         project.name=="ExportedProject" and project.parent.name=="b21-private-export","disposable_export_scope")
    plan=json.loads(a.plan.read_text());shader=tuple(plan["shader"])
    cfg=json.loads((p/"expected.json").read_text());fc=json.loads((p/"full-candidate-config.json").read_text())
    raw=(p/fc["shader_blob"]).read_bytes()
    need(cfg["run_id"]==fc["run_id"]==a.run_id and draw.sha(raw)==fc["sha"] and fc["route_counts"]==[16,13,8,4],"candidate_binding")
    w1,b02,rt=[json.loads(f.read_text()) for f in (a.w1,a.b02,a.renderer_trace)]
    need(all(t["schema_version"]==1 for t in (w1,b02,rt)) and graph.GUID.fullmatch(w1["export_instance"]) and
         w1["export_instance"]==b02["export_instance"]==rt["export_instance"],"same_export_instance")
    mt=graph.trace_map(w1,{21,48});rr=graph.trace_map(rt,{23,33,43});sg=cfg["shader_guid"]
    need(mt[(48,*shader)]==(4800000,sg,"3"),"shader_pointer")
    target,meta=traced_shader(project/"Assets",w1,shader)
    candidates,source_counts=graph.source_candidates(a.original,shader,mt,rr)
    before,mats,reject=tx.exact_graphs(project,candidates,sg)
    out.update(exact_graphs_before=len(before),exact_materials_before=len(mats),rejected_categories_before=reject,
               original_renderer_slots=source_counts["original_mesh_renderer_slots_to_top_shader"])
    safe,resource_hashes=census(a,candidates,before,mats,b02)
    out.update(resource_census=safe)
    hashes=tx.file_snapshot(project,before)
    need(target not in resource_hashes and meta not in resource_hashes,"resource_shader_alias")
    need(target not in hashes and meta not in hashes,"candidate_cohort_alias")
    # A wider material census includes any extra references outside the exact
    # single-slot graph sample. Compare the complete reference multiset.
    entries=sorted((project/"Assets").rglob("*"))
    refs=Counter(quality._material_refs(entries));n=sum(v for k,v in refs.items() if k[0]==4800000 and k[1]==sg)
    need(n>=41,"complete_material_reference_census")
    out.update(cohort_files_and_metas_hashed=len(hashes),all_export_shader_reference_materials=n,
               all_export_material_documents=sum(refs.values()),phase="same_export_atomic_candidate_transaction")
    def observe():
        again,again_mats,again_reject=tx.exact_graphs(project,candidates,sg)
        need((again,again_mats,again_reject)==(before,mats,reject),"renderer_graph_changed")
        need(tx.file_snapshot(project,again)==hashes,"cohort_bytes_changed")
        need({p:tx.sha_file(p) for p in resource_hashes}==resource_hashes,"resource_bytes_changed")
        need(Counter(quality._material_refs(entries))==refs,"material_reference_census_changed")
        profiles=quality._shader_profiles([target]);need(set(profiles)=={sg},"candidate_profile_guid")
        profile=profiles[sg]
        need(profile["dummy"] is False and profile["programmed"]==profile["pass_count"]==4 and not profile["unbalanced"],"actual_export_candidate_profile")
        return dict(exact_graphs_during=len(again),exact_materials_during=len(again_mats),cohort_files_and_metas_unchanged=len(hashes),
                    full_reference_census_unchanged=True,actual_export_shader_guid_preserved=True,
                    actual_export_shader_dummy_replaced_in_transaction=True,actual_export_programmed_passes=4,
                    resource_files_and_metas_unchanged=len(resource_hashes))
    result=tx.transact(target,meta,raw,p/"export-transaction-backup",observe)
    need(tx.file_snapshot(project,before)==hashes and {p:tx.sha_file(p) for p in resource_hashes}==resource_hashes,"cohort_rollback_drift")
    out.update(result)
    out.update(status="PREPARED_ONLY",phase="same_export_transaction_complete",
               original_dummy_restored_after_transaction=True,production_installation_performed=False,
               projected_vertex_only_routes=8,original_stage_sharing_verified=False,production_admission_blocked=True)
    private=dict(run_id=a.run_id,candidate_sha=draw.sha(raw),safe={k:out[k] for k in
        ("exact_graphs_before","exact_materials_before","cohort_files_and_metas_hashed","all_export_shader_reference_materials",
         "all_export_material_documents","exact_graphs_during","exact_materials_during","cohort_files_and_metas_unchanged",
         "full_reference_census_unchanged","actual_export_shader_guid_preserved","actual_export_shader_dummy_replaced_in_transaction",
         "actual_export_programmed_passes","original_dummy_restored_after_transaction","production_installation_performed",
         "projected_vertex_only_routes","production_admission_blocked","resource_census","resource_files_and_metas_unchanged","original_stage_sharing_verified")})
    draw.write_json(p/"export-transaction-private.json",private)

def verify(a,out):
    add_gate.verify(a,out)
    need(out["status"]==add_gate.STATUS,"same_candidate_editor_gate")
    p=a.draw_private;receipt=json.loads((p/"export-transaction-private.json").read_text())
    fc=json.loads((p/"full-candidate-config.json").read_text())
    need(receipt["run_id"]==fc["run_id"]==a.run_id and receipt["candidate_sha"]==fc["sha"]==draw.sha((p/fc["shader_blob"]).read_bytes()),"transaction_candidate_binding")
    x=receipt["safe"]
    need(x["exact_graphs_before"]==x["exact_graphs_during"]==855 and x["exact_materials_before"]==x["exact_materials_during"]==41 and
         x["cohort_files_and_metas_hashed"]==x["cohort_files_and_metas_unchanged"]>0 and x["all_export_shader_reference_materials"]>=41 and
         x["actual_export_programmed_passes"]==4 and x["projected_vertex_only_routes"]==8 and
         x["production_installation_performed"] is False and all(x[k] is True for k in
         ("full_reference_census_unchanged","actual_export_shader_guid_preserved","actual_export_shader_dummy_replaced_in_transaction",
          "original_dummy_restored_after_transaction","production_admission_blocked")),"transaction_receipt")
    rc=x["resource_census"]
    need(x["resource_files_and_metas_unchanged"]==rc["physical_resource_files_and_metas"]>0 and
         rc["exact_typed_material_documents"]==41 and rc["selected_six_slot_numeric_positive_control"] is True and
         rc["previous_lexical_only_census_not_accepted_as_numeric"] is True and
         1<=rc["numeric_value_schema_pairs"]<=41 and 1<=rc["numeric_texenv_schema_pairs"]<=41 and
         rc["numeric_value_schema_pairs"]==41-rc["material_classifications"].get("values_unproven",0) and
         rc["numeric_texenv_schema_pairs"]==41-rc["material_classifications"].get("slots_schema_unproven",0) and
         sum(rc["physical_target_classifications"].values())==rc["unique_typed_texture_edge_identities"]>=4 and
         rc["all_cohort_texture_payloads_verified"] is False and x["original_stage_sharing_verified"] is False,"resource_census_receipt")
    out.update(x,status=STATUS,same_candidate_isolated_Unity_import_verified=True,production=False,
               original_game_runtime_verified=False,white_mesh_repair_verified=False,android_device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+n,type=Path,required=n in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",production=False,original_game_runtime_verified=False,
                             white_mesh_repair_verified=False,android_device=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("graph_collision","exact_graph_population","cohort_file_missing","cohort_asset_index","cohort_asset_alias",
                      "cohort_asset_meta_alias","candidate_identity","dummy_identity","candidate_four_passes","diagnostic_candidate_contract",
                      "transaction_paths","pre_transaction_drift","transaction_identity","transaction_rollback","disposable_export_scope",
                      "candidate_binding","same_export_instance","shader_pointer","candidate_cohort_alias","complete_material_reference_census",
                      "renderer_graph_changed","cohort_bytes_changed","material_reference_census_changed","candidate_profile_guid",
                      "actual_export_candidate_profile","cohort_rollback_drift","same_candidate_editor_gate","transaction_candidate_binding","transaction_receipt",
                      "prior_projected_add_receipt","typed_source_edge","cohort_material_docs","cohort_material_binding","cohort_source_material_drift",
                      "cohort_source_population","cohort_material_source_drift","cohort_count_conservation","resource_count_conservation",
                      "resource_shader_alias","resource_bytes_changed","resource_census_receipt",
                      "cohort_lexical_document_drift","cohort_typed_document_root","cohort_material_index",
                      "cohort_selected_material","cohort_selected_numeric_control","cohort_numeric_read_coverage","prior_lexical_census_receipt"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_PROJECTED_COHORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
