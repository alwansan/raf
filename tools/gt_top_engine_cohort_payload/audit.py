"""Source-bound top-mip payload census for the same rank-one 855-graph cohort.
Acquire only exact stream providers referenced by the 125 observed resources,
BEFORE one disposable export. No editor/player or shader installation.
Keep raw, source-declared normal transforms and unresolved results distinct.
"""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
from tools.gt_top_engine_projected_cohort import audit as cohort
from tools.gt_top_engine_export_transaction import audit as tx
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources,prestage,selected_array,texture_observation
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.b45_install_original_blur import _atomic_replace_bytes
from scripts import gt_particle108_local_texture_document as native

STATUS="OBSERVED_COHORT_TEXTURE_TOP_MIP_AND_ARRAY_GRID"
need=tx.need

def history():
    h=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46238495173.json").read_text())
    c=h["resource_census"]
    need(h["run"]==46238495173 and h["head"]=="9ef1c8f1e59e5dfbeaaf4cbec181329c3c13d0aa" and
         h["exact_graphs_during"]==855 and h["exact_materials_during"]==41 and h["original_dummy_restored_after_transaction"] is True and
         c["all_cohort_material_values_exact"] is True and c["all_cohort_saved_texenv_edges_exact"] is True and
         c["unique_typed_texture_edge_identities"]==125 and c["all_cohort_texture_payloads_verified"] is False and
         c["physical_target_classifications"]=={"array_grid_incomplete":1,"texture2d_importer_identity":124},"prior_census")
    return h

class FrozenSource(resources.Source):
    def stream(self,name):
        # No checkout or new providers after export. exact_payload verifies
        # the whole pinned provider and captures its byte range in one read.
        rel=prestage.exact_rel(name)
        need(rel in self.records and (self.a.original/rel).is_file(),"stream_not_prepared")
        return self.a.original/"Raft_Data"

def source_population(a,shader):
    choices,counts=graph.source_candidates(a.original,shader,source_only=True)
    need(len(choices)==855 and counts["original_mesh_renderer_slots_to_top_shader"]==914,"source_graph_population")
    mats={};freq=Counter()
    for key,_,_,mat in choices:
        need(mats.setdefault(key,mat)==mat,"source_material_drift")
        freq[key]+=1
    need(len(mats)==41 and sum(freq.values())==855,"source_material_population")
    source=FrozenSource(a);objects={};weights=defaultdict(set);slot_counts=Counter()
    for mat,tree in sorted(mats.items()):
        need(source.obj(mat,"Material").read_typetree(check_read=False)==tree,"source_material_reauthentication")
        for ptr,uv in normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"]).values():
            if not ptr[1]:
                slot_counts["null"]+=1
                continue
            key=source.resolve(mat[0],{"m_FileID":ptr[0],"m_PathID":ptr[1]})
            need(key is not None,"source_texture_pointer")
            obj=source.file(key[0]).objects.get(key[1])
            cls=prestage.TYPES.get(obj.type.name) if obj is not None else None
            need(cls in (28,187),"source_texture_class")
            need(objects.setdefault(key,cls)==cls,"source_texture_class_drift")
            weights[(key,cls)].add(mat);slot_counts[str(cls)]+=1
    need(slot_counts=={"null":108,"28":124,"187":14} and len(objects)==125 and
         Counter(objects.values())=={28:124,187:1},"source_texture_population")
    return source,objects,weights,freq

def stage(a,out):
    history()
    plan=json.loads(a.plan.read_text());shader=tuple(plan["shader"])
    source,objects,weights,freq=source_population(a,shader)
    acquisition=prestage.Source(a);providers={};private=[];counts=Counter()
    for key,cls in sorted(objects.items()):
        obj=source.obj(key,"Texture2D" if cls==28 else "Texture2DArray")
        tree=obj.read_typetree(check_read=False)
        name=None;status="inline_or_nonstream"
        try:
            name=prestage.stream_extent(tree)
            if name:
                rec=acquisition.records.get(prestage.exact_rel(name));raw=tree["m_StreamData"]
                need(rec is not None and raw["offset"]+raw["size"]<=rec[1],"stream_range")
                if name not in providers:
                    try:
                        acquisition.acquire(name);providers[name]="prepared"
                    except Exception:providers[name]="provider_unavailable"
                status=providers[name]
        except Exception:status="descriptor_unproven"
        counts[status]+=1
        private.append(dict(key=list(key),cls=cls,stream=name,prestage=status))
    need(len(private)==sum(counts.values())==125,"prestage_population")
    out.update(status="PREPARED_ONLY",source_materials=41,source_graphs=855,source_resources=125,
        resource_preparation=dict(counts),unique_stream_providers=len(providers),
        stream_provider_preparation=dict(Counter(providers.values())),
        additional_provider_count=len(acquisition.staged),additional_provider_bytes=acquisition.total,
        all_stream_dependencies_prepared=not(counts["provider_unavailable"] or counts["descriptor_unproven"]))
    with a.resource_plan.open("x") as f:json.dump(dict(schema=1,shader=list(shader),items=private),f)

def classify_texture(result):
    if result.get("status")=="MATCH" and result.get("dimensions_match") is True and result.get("pixel_coordinates_compared",0)>0:
        return "raw_rgba_exact"
    semantic=result.get("source_declared_export_semantics",{})
    if (result.get("dimensions_match") is True and result.get("pixel_coordinates_compared",0)>0 and
        semantic.get("source_declared_transform_tested") is True and semantic.get("source_declared_transform_match") is True):
        return "declared_dxt5nm_exact"
    return "mismatch" if result.get("status")=="MISMATCH" else "unproven"

def array_transaction(source,key,exp,kind,path,meta):
    obj=source.obj(key,"Texture2DArray")
    metapath=path.with_name(path.name+".meta")
    old=metapath.read_bytes();png_sha=tx.sha_file(path)
    # Preserve the original exported material pointers; validate only the
    # known two-digit flipbook grid repair and restore the exact bytes.
    try:
        result=selected_array.run(obj,path,meta,exp[0],exp[1],kind,repair=True)
        need(result["private_grid_repair_applied"] and result["only_two_grid_digits_changed"] and
            result["GUID_preserved"] and result["png_bytes_unchanged"] and tx.sha_file(path)==png_sha,"array_grid_repair")
        parity=result["pixel_comparison"]
        need(parity["layers"]==parity["top_mip_layers_exact"]==parity["pillow_independent_top_mip_layers_exact"]==2 and
            parity["all_mip_byte_extents_verified"]==22 and parity["layer_order_distinguished"] and
            parity["orientation_distinguished"] and result["after_grid"]["importer_grid_matches"],"array_pixel_control")
    finally:
        if metapath.read_bytes()!=old:_atomic_replace_bytes(metapath,old,".gt-array-grid-rollback-")
        need(metapath.read_bytes()==old and tx.sha_file(path)==png_sha,"array_grid_rollback")
    return dict(top_mip_layers_exact=2,mip_byte_extents_verified=22,private_grid_repair_observed=True,
        original_meta_restored=True,raw_lower_mip_pixel_equivalence_verified=False,unity_import_verified=False)

def verify(a,out):
    history()
    plan=json.loads(a.plan.read_text());rp=json.loads(a.resource_plan.read_text());shader=tuple(plan["shader"])
    need(rp["schema"]==1 and tuple(rp["shader"])==shader and len(rp["items"])==125,"prestage_identity")
    source,objects,weights,freq=source_population(a,shader)
    prepared={(tuple(r["key"]),r["cls"]):r for r in rp["items"]}
    need(set(prepared)=={(k,c) for k,c in objects.items()},"prepared_resource_identity")
    w,b,r=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    need(w["schema_version"]==b["schema_version"]==r["schema_version"]==1 and graph.GUID.fullmatch(w["export_instance"]) and
         w["export_instance"]==b["export_instance"]==r["export_instance"],"same_export_instance")
    mt=graph.trace_map(w,{21,48});rr=graph.trace_map(r,{23,33,43});trace=graph.trace_map(b,set(prestage.TYPES.values()))
    sg=graph.native_key(mt[(48,*shader)])
    need(sg[1]==4800000 and mt[(48,*shader)][2]=="3","shader_trace_identity")
    candidates,_=graph.source_candidates(a.original,shader,mt,rr)
    graphs,mats,_=tx.exact_graphs(a.project,candidates,sg[0])
    safe,resource_hashes=cohort.census(a,candidates,graphs,mats,b)
    out.update(resource_census=safe,exact_graphs=855,exact_materials=41,phase="compare_payloads")
    need(safe["all_cohort_material_values_exact"] and safe["all_cohort_saved_texenv_edges_exact"] and
         safe["unique_typed_texture_edge_identities"]==125 and safe["source_texture_target_alias_conflicts"]==0 and
         safe["physical_target_classifications"]=={"array_grid_incomplete":1,"texture2d_importer_identity":124},"same_cohort_census")
    # Rejoin every private source identity using the same B02 trace and
    # exact material edges (census checked all 246). Trace type is retained.
    edges=[]
    for key,cls in sorted(objects.items()):
        ptr=trace[(cls,*key)];exp=graph.native_key(ptr);kind=int(ptr[2])
        need(kind==3 and exp[1]==(2800000 if cls==28 else 18700000),"texture_importer_identity")
        edges.append((key,cls,exp,kind))
    need(len({e[2] for e in edges})==125,"texture_target_alias")
    targets=resources.file_index(a.project,{e[2][0] for e in edges})
    need(len(targets)==125,"physical_texture_targets")
    mat_hashes=tx.file_snapshot(a.project,graphs)
    counts=Counter();metrics=Counter();exposure=defaultdict(set);failures=Counter();array=None;formats=Counter()
    for key,cls,exp,kind in edges:
        path,meta=targets[exp[0]]
        if cls==187:
            array=array_transaction(source,key,exp,kind,path,meta)
            array["shared_materials"]=len(weights[(key,cls)])
            array["renderer_graphs_using_array"]=sum(freq[m] for m in weights[(key,cls)])
            continue
        row=prepared[(key,cls)]
        status="unproven"
        if row["prestage"] in ("provider_unavailable","descriptor_unproven"):
            failures["prestage_"+row["prestage"]]+=1
        else:
            try:
                result=resources.texture_check(source,key,path,meta,exp[1],kind,semantic_observation=True)
                status=classify_texture(result)
                for field in ("pixel_coordinates_compared","rgb_mismatch_pixels","alpha_mismatch_pixels"):
                    metrics[field]+=result.get(field,0)
                sem=result.get("source_declared_export_semantics",{})
                fmt=sem.get("source_format")
                if type(fmt) is int:formats[str(fmt)+"_"+status]+=1
            except Exception as exc:
                # Do not leak raw private file names, property names or IDs.
                failures[type(exc).__name__]+=1
        counts[status]+=1;exposure[status].update(weights[(key,cls)])
    need(sum(counts.values())==124 and array is not None and array["shared_materials"]==14,"payload_population")
    need({p:tx.sha_file(p) for p in resource_hashes}==resource_hashes and tx.file_snapshot(a.project,graphs)==mat_hashes,
         "payload_transaction_rollback")
    exact=counts["raw_rgba_exact"]+counts["declared_dxt5nm_exact"]
    out.update(status=STATUS if exact>0 else "INCONCLUSIVE_NO_TEXTURE_PIXELS",phase="complete",
        texture2d_top_mip_classifications=dict(counts),texture2d_pixel_counts=dict(metrics),
        format_classifications=dict(formats),unproven_categories=dict(failures),
        material_exposure_by_status={k:len(v) for k,v in exposure.items()},
        renderer_exposure_by_status={k:sum(freq[m] for m in v) for k,v in exposure.items()},
        exposure_groups_may_overlap=True,shared_array=array,
        all_texture2d_top_mips_semantically_exact=exact==124,
        all_resource_files_and_metas_unchanged=len(resource_hashes),
        all_cohort_files_and_metas_unchanged=len(mat_hashes),
        all_cohort_texture_payloads_verified=False,all_lower_mip_pixels_verified=False,
        unity_gpu_verified=False,original_game_runtime_verified=False,white_mesh_repair_verified=False,
        production=False,android_device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","plan","resource-plan","out","project","w1","b02","renderer-trace"):
        p.add_argument("--"+n,type=Path,required=n in ("original","manifest","plan","resource-plan","out"))
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",production=False,android_device=False,XAPK=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as exc:
        out.update(status="INCONCLUSIVE",failure_type=type(exc).__name__)
        if str(exc) in ("prior_census","source_graph_population","source_material_population","source_material_drift",
            "source_material_reauthentication","source_texture_pointer","source_texture_class","source_texture_class_drift",
            "source_texture_population","prestage_population","prestage_identity","prepared_resource_identity","same_export_instance",
            "shader_trace_identity","same_cohort_census","texture_importer_identity","texture_target_alias","physical_texture_targets",
            "array_grid_repair","array_pixel_control","array_grid_rollback","payload_population","payload_transaction_rollback"):
            out["failure_reason"]=str(exc)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_COHORT_PAYLOAD "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2

if __name__=="__main__":raise SystemExit(main())
