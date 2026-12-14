#!/usr/bin/env python3
"""One original raw export: exact rank18/rank20 shader and Material identity.
Original texture trace and actual YAML pointer/UV equality are separate checks.
No changes to export, no runtime or production claim."""
import argparse,contextlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_same_export_material as same
from scripts import gt_p05_weighted_same_export_shader_priority as raw
from scripts import gt_p05_top_weighted_residual_translation as top
from scripts import gt_p05_historical_post23_weighted_residual as hist
from scripts import gt_external_original_texture_links as links
from scripts import b05_verify_material_texenv_bindings as tex
from scripts import b43_material_keyword_fidelity as b43
from scripts import gt_material_route_keyword_state as kw

need=raw.need
BASE=same.PROOF.parent
SPECS=(
    (18,1,1,[4,13],[4,0],24,4,3,8),
    (20,0,4,[4,5],[4,0],9,1,1,9),
)
def admission():
    a=json.loads((BASE/"p05-eighteenth-texture-stream-payload-actual-49223785047.json").read_text())
    b=json.loads((BASE/"p05-twentieth-weighted-residual-property-join-actual-49223785165.json").read_text())
    for r,run in ((a,49223785047),(b,49223785165)):
        need(r["run"]==run and r["head"]=="b57acb509f7ad0e4f90da31502b9d238bc8add43" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"prior_receipt")
    x=a["observed"];y=b["observed"]
    need(x["all_three_original_payloads_verified"] and x["verified_payload_slots"]==3 and x["verified_payload_bytes"]==11184864 and x["exact_prior_pointer_partition"],"rank18_payload")
    need(y["material_declared_partition"]["matched"]==9 and y["stage_records"]==22 and y["original_property_contract_replayed"] and y["exact_repaired_candidate_replay"],"rank20_property")
    return hist.admission()

def source_pointer(target,source,trace_textures,actual,paths,pins):
    ptr,uv=source
    actual_ptr,actual_uv=actual
    # UV fidelity is independent of a resolved pointer.
    uv_equal=uv is not None and uv==actual_uv
    if ptr[1]==0:
        return dict(pointer_state="source_null_exact" if actual_ptr[0]==0 else "source_null_changed",uv_equal=uv_equal)
    if target is None:
        return dict(pointer_state="source_target_unresolved",uv_equal=uv_equal)
    owner,pid=target
    path=paths.get(owner)
    if path is None:return dict(pointer_state="source_owner_unstaged",uv_equal=uv_equal)
    import UnityPy
    need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+owner][1:],"texture_owner_pin")
    env=UnityPy.load(str(path));obj=env.file.objects.get(pid)
    if obj is None or obj.type.name not in ("Texture2D","Texture2DArray","Texture3D","Cubemap","CubemapArray","RenderTexture"):
        return dict(pointer_state="source_texture_class_unproved",uv_equal=uv_equal)
    trace=trace_textures.get(raw.short(target))
    if trace is None:return dict(pointer_state="texture_trace_missing",uv_equal=uv_equal)
    # Exact original Texture2D class, not inferred from destination filename.
    classes={"Texture2D":28,"Texture2DArray":187,"Texture3D":117,"Cubemap":89,"CubemapArray":188,"RenderTexture":84}
    if trace[0]!=classes[obj.type.name]:return dict(pointer_state="texture_class_mismatch",uv_equal=uv_equal)
    e=tuple(trace[1]);p=tuple(actual_ptr)
    # Texture trace and B05 both use (fileID,guid,type), with integer type.
    equal=len(p)==len(e)==3 and p[:2]==e[:2] and str(p[2])==str(e[2])
    return dict(pointer_state="exact_texture_trace_yaml" if equal else "texture_pointer_mismatch",uv_equal=uv_equal)

def actual(a):
    import UnityPy
    prior,prior_raw,groups=admission();cap={};joins={}
    classify=raw.classify;weighted=raw.weighted
    def classify_wrap(k,sh,mats,shaders,actual,profiles,names,mc,sc):
        res=classify(k,sh,mats,shaders,actual,profiles,names,mc,sc);joins[k]=res
        cap.update(names=names,shaders=shaders,actual=actual,shader_counts=sc)
        return res
    def weighted_wrap(renderers,tables,materials,extra,shader_of,rows_state,rows):
        result=weighted(renderers,tables,materials,extra,shader_of,rows_state,rows)
        cap.update(shader_of=shader_of,tables=tables,materials=materials,source=hist.source_weights(renderers,tables,materials,extra,shader_of,rows))
        return result
    with patch.object(raw,"classify",side_effect=classify_wrap),patch.object(raw,"weighted",side_effect=weighted_wrap):
        replay=raw.actual(a)
    need(replay==prior_raw,"full_raw_replay")
    before=raw.full.inventory(a.project)
    pins=raw.dep.zip2.manifest(a.checkout)
    paths={o:a.source/o for o in raw.dep.OWNERS};paths.update({o:a.supplemental/o for o in raw.dep.SUPPLEMENTAL})
    def load(k,kind):
        path=paths[k[0]];pin=pins["Raft_Data/"+k[0]][1:]
        need(raw.dep.zip2.fingerprint(path)==pin,"owner_pin")
        e=UnityPy.load(str(path));obj=e.file.objects.get(k[1])
        need(obj is not None and obj.type.name==kind,"source_class")
        t=obj.read_typetree(check_read=False)
        need(raw.dep.zip2.fingerprint(path)==pin,"owner_mutation")
        return t
    exported=b43.exported_materials(a.project)
    exported_tex=tex.exported_texenvs(a.project)
    trace=json.loads(raw.pixels.bounded_snapshot(a.trace,64*1024**2))
    mat_trace,texture_trace=links.trace_targets(trace)
    need(len(exported)==1536 and len(exported_tex)==1536,"material_population")
    results=[];used=set();guids=set()
    for rank,scene,owners,counts,orphans,programs,slots,bound,properties in SPECS:
        p=top.previous()["anonymous_priority"][rank-1]
        need(p["scene_slots"]==scene and p["all_owner_slots"]==owners and p["source_material_documents"]==1,"rank_scope")
        target=top.select_target(p,groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
        need(target not in used,"distinct_target");used.add(target)
        selected=[k for k,v in cap["shader_of"].items() if v==target]
        need(len(selected)==1,"source_material")
        k=selected[0];state,dst=joins[k]
        need(state==raw.DUMMY and dst is not None and dst in exported and dst in exported_tex,"raw_material_join")
        pointer=cap["shaders"][raw.short(target)]
        need(pointer[0]==4800000 and pointer[2]=="3" and cap["shader_counts"][pointer]==1 and cap["actual"][dst]==pointer and sum(x==pointer for x in cap["actual"].values())==1,"shader_guid_identity")
        need(pointer[1] not in guids,"distinct_guid");guids.add(pointer[1])
        need(tuple(mat_trace[raw.short(k)][:2])==dst,"material_texture_trace_identity")
        m=load(k,"Material")
        v,i,d=kw.normalize(m)
        observed=same.material_from_fields(exported[dst])
        lane=kw.compare(m,observed)
        need(kw.normalize(observed)==(v,i,d),"keyword_lane_parity")
        tree=load(target,"Shader");parsed=tree["m_ParsedForm"]
        need(len(parsed["m_PropInfo"]["m_Props"])==properties,"source_property_count")
        ts=[top.pc.records(parts) for platform,parts in top.pc.decoded_platforms(tree) if platform==4]
        need(len(ts)==1,"source_table")
        pairs,unmatched,passes,distinct=same.av.enumerate_all(parsed,ts[0],variants=top.pc.stage_variants,permutation=same.variant_key,linker=top.pc.linked_program,topology=(2,sum(counts),sum(orphans),programs))
        packet,routing=same.kr.keyword_routes(parsed,pairs,unmatched,passes)
        need(routing["source_exact_keyword_routes_by_pass"]==counts and routing["source_unmatched_vertex_keyword_sets_by_pass"]==orphans and [same.candidate.mode_of(p["original_state"]) for p in passes]==["ForwardBase","ForwardAdd"],"route_topology")
        original=tex.normalize_texenvs(m["m_SavedProperties"]["m_TexEnvs"])
        need(original==cap["materials"][k][1] and len(original)==slots and sum(x[0][1]!=0 for x in original.values())==bound,"source_texture_scope")
        actual=exported_tex[dst];slot_rows=[]
        for name,value in original.items():
            if name not in actual:
                slot_rows.append(dict(pointer_state="exported_slot_missing",uv_equal=False));continue
            target_tex,_=raw.dep.resolve(k[0],value[0],cap["tables"])
            slot_rows.append(source_pointer(target_tex,value,texture_trace,actual[name],paths,pins))
        states=dict(Counter(x["pointer_state"] for x in slot_rows))
        results.append(dict(rank=rank,source_scene_slots=scene,source_all_owner_slots=owners,source_materials=1,exact_same_export_shader48_guid=True,exact_raw_material_trace_yaml=True,serialized_keyword_lanes_equal=True,keyword_lane_totals=lane,source_properties=properties,source_exact_pairs_by_pass=counts,source_orphans_by_pass=orphans,source_unique_programs=len(distinct),source_texture_slots=slots,source_bound_slots=bound,exported_extra_texture_slots=len(set(actual)-set(original)),texture_pointer_states=states,uv_slots_equal=sum(x["uv_equal"] for x in slot_rows),all_texture_pointers_exact=states.get("exact_texture_trace_yaml",0)==bound and states.get("source_null_exact",0)==slots-bound))
    need(len(used)==len(guids)==2 and raw.full.inventory(a.project)==before,"export_mutation")
    return dict(status="OBSERVED_P05_RANK18_RANK20_SAME_EXPORT_IDENTITY",exact_full_raw_weighted_replay=True,distinct_original_shader_guid_count=2,source_material_documents=2,raw_export_only=True,rows=results,all_export_assets_unchanged=True,postrestorer_dummy_status_verified=False,original_runtime_keyword_mapping_verified=False,original_texture_pixels_or_runtime_binding_verified=False,original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    admission();same.selftest()
    need(source_pointer(None,((0,0),(1,1,0,0)),{},((0,"0"*32,0),(1,1,0,0)),{}, {})==dict(pointer_state="source_null_exact",uv_equal=True),"null_control")
    need(source_pointer(None,((0,0),(1,1,0,0)),{},((2800000,"a"*32,3),(1,1,0,0)),{}, {})["pointer_state"]=="source_null_changed","null_control")
    print("GT_P05_RANK18_RANK20_SAME_EXPORT_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.project),"paths")
        for x in (a.source,a.supplemental,a.checkout,a.project,a.trace,a.source_report,a.shape_report,a.out):raw.dep.zip2.safe(x)
        with (a.out.parent/"gt-p05-rank18-rank20-same-export-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK18_RANK20_SAME_EXPORT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"prior_receipt","rank18_payload","rank20_property","full_raw_replay","owner_pin","source_class","owner_mutation","material_population","rank_scope","distinct_target","distinct_guid","source_material","raw_material_join","shader_guid_identity","material_texture_trace_identity","keyword_lane_parity","source_property_count","source_table","route_topology","source_texture_scope","texture_owner_pin","export_mutation","paths"}
        print("GT_P05_RANK18_RANK20_SAME_EXPORT_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
