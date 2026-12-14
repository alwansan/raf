#!/usr/bin/env python3
"""Authenticate rank20's exact original bound texture and bounded source payload.
Retain prior rank18 and raw export proofs; no full export or Unity execution."""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_twentieth_weighted_residual_property_join_retry as prop
from scripts import gt_p05_eighteenth_texture_source_closure as closure
from scripts import gt_p05_eighteenth_texture_stream_payload_retry as stream

need=prop.need
src=prop.twentieth
dep=src.dep
KINDS=closure.KINDS
BASE=prop.BASE
def receipt(name,run,head):
    r=json.loads((BASE/name).read_text())
    need(r["run"]==run and r["head"]==head and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"receipt_identity")
    return r["observed"]

def previous():
    prop.previous()
    q=receipt("p05-twentieth-weighted-residual-property-join-actual-49223785165.json",49223785165,"b57acb509f7ad0e4f90da31502b9d238bc8add43")
    need(q["exact_repaired_candidate_replay"] and q["selected_source_materials"]==1 and q["source_scene_slots"]==0 and q["source_all_owner_slots"]==4 and q["declared_families"]=={"color":1,"float":7,"texture":1} and q["stage_records"]==22 and q["material_declared_partition"]["matched"]==9,"property_scope")
    m=q["anonymous_material_observations"][0]
    need(m["declared_texture_saved_bound"]==1 and m["declared_texture_saved_null"]==0 and m["saved_family_counts"]["texture"]==1,"texture_scope")
    raw=receipt("p05-rank18-rank20-same-export-identity-actual-49225136474.json",49225136474,"75caea6c1c64bec654fa3536777377dc840c196b")
    need(raw["exact_full_raw_weighted_replay"] and raw["all_export_assets_unchanged"] and raw["distinct_original_shader_guid_count"]==2 and [r["rank"] for r in raw["rows"]]==[18,20],"raw_scope")
    a,b=raw["rows"]
    need(a["all_texture_pointers_exact"] and a["uv_slots_equal"]==4 and b["exact_same_export_shader48_guid"] and b["exact_raw_material_trace_yaml"] and b["serialized_keyword_lanes_equal"] and b["source_texture_slots"]==b["source_bound_slots"]==b["uv_slots_equal"]==1 and b["texture_pointer_states"]=={"exact_texture_trace_yaml":1} and b["all_texture_pointers_exact"] and b["exported_extra_texture_slots"]==0,"raw_pointer_scope")
    prior=receipt("p05-eighteenth-texture-stream-payload-actual-49223785047.json",49223785047,"b57acb509f7ad0e4f90da31502b9d238bc8add43")
    need(prior["all_three_original_payloads_verified"] and prior["verified_payload_slots"]==3 and prior["verified_payload_bytes"]==11184864,"rank18_payload")
    need(src.dep is closure.dep,"shared_owner_resolver")
    return q

def actual(a):
    import UnityPy
    expected=previous();cap={};orig_weight=src.source_weights;orig_select=src.select_target
    wanted=src.previous()["anonymous_priority"][19]
    def weights(renderers,tables,materials,extra,shader_of,rows):
        q=orig_weight(renderers,tables,materials,extra,shader_of,rows)
        cap.update(tables=tables,materials=materials,shader_of=shader_of)
        return q
    def select(*args):
        k=orig_select(*args)
        if args[0]==wanted:
            if "target" in cap:need(k==cap["target"],"target_replay")
            cap["target"]=k
        return k
    with patch.object(src,"source_weights",side_effect=weights),patch.object(src,"select_target",side_effect=select):
        q=prop.actual(a)
    need(q==expected,"property_replay")
    selected=[k for k,v in cap["shader_of"].items() if v==cap["target"]]
    need(len(selected)==1,"material_scope");k=selected[0]
    pins=dep.zip2.manifest(a.checkout);root=a.work/"owners/Raft/Raft_Data"
    mpath=root/k[0];mpin=pins["Raft_Data/"+k[0]][1:]
    need(dep.zip2.fingerprint(mpath)==mpin,"material_pin")
    env=UnityPy.load(str(mpath));obj=env.file.objects[k[1]]
    need(obj.type.name=="Material","material_class")
    mat=obj.read_typetree(check_read=False);slots=prop.normalize_texenvs(mat["m_SavedProperties"]["m_TexEnvs"])
    need(slots==cap["materials"][k][1] and len(slots)==1 and sum(ptr[1]!=0 for ptr,uv in slots.values())==1,"slot_replay")
    records=json.loads((a.work/"private-translation/original-private-parameter-records.json").read_text())["stage_records"]
    need(len(records)==22 and [sum(r["pass"]==p for r in records) for p in (0,1)]==[12,10],"stage_scope")
    rows=[];targets=set();staged=set();spent=[0]
    for name,(ptr,uv) in slots.items():
        counts=[[0,0] for _ in range(2)]
        for row in records:
            for b in row["source_texture_sampler_bindings"]:
                if b["source_texture_name"]==name:
                    need(b["kind"] in ("t","s") and row["pass"] in (0,1),"stage_binding")
                    counts[row["pass"]][int(b["kind"]=="s")]+=1
        base=dict(texture_occurrences_by_pass=[c[0] for c in counts],sampler_occurrences_by_pass=[c[1] for c in counts])
        t,how=dep.resolve(k[0],ptr,cap["tables"])
        if t is None:
            rows.append(dict(base,pointer_state=how,texture_class=None,payload_state="not_bound" if ptr[1]==0 else "pointer_unresolved",payload_bytes=0));continue
        rel="Raft_Data/"+t[0];path=root/t[0]
        if rel not in pins or not path.is_file():
            rows.append(dict(base,pointer_state="provider_unstaged",texture_class=None,payload_state="pointer_unresolved",payload_bytes=0));continue
        pin=pins[rel][1:];need(dep.zip2.fingerprint(path)==pin,"provider_pin")
        provider=UnityPy.load(str(path));texture=provider.file.objects.get(t[1])
        if texture is None or texture.type.name not in KINDS:
            rows.append(dict(base,pointer_state="target_class_unproved",texture_class=None,payload_state="pointer_unresolved",payload_bytes=0));continue
        targets.add(t)
        row=dict(base,pointer_state="verified_"+how,texture_class=texture.type.name)
        if texture.type.name=="RenderTexture":row.update(payload_state="render_target_no_static_payload_claim",payload_bytes=0)
        else:
            try:tree=texture.read_typetree(check_read=False)
            except Exception:row.update(payload_state="typetree_unreadable",payload_bytes=0)
            else:row.update(stream.payload(tree,a,pins,staged,spent))
        need(dep.zip2.fingerprint(path)==pin,"provider_changed")
        rows.append(row)
    need(dep.zip2.fingerprint(mpath)==mpin,"material_changed")
    need(len(rows)==1 and all(r["pointer_state"]!="null" for r in rows),"slot_partition")
    for p in (0,1):
        prior=expected["anonymous_material_observations"][0]["pass_resource_partitions"][p]
        need(sum(r["texture_occurrences_by_pass"][p] for r in rows)==prior["texture_resource_occurrences"].get("declared_matching_saved_family",0) and sum(r["sampler_occurrences_by_pass"][p] for r in rows)==prior["sampler_resource_occurrences"].get("declared_matching_saved_family",0),"resource_replay")
    verified=sum(r["pointer_state"].startswith("verified_") for r in rows)
    payloads=sum(r["payload_state"] in ("inline_original_bytes_verified","stream_original_bytes_verified") for r in rows)
    need(verified==len(targets) and verified in (0,1) and payloads<=verified and spent[0]<=stream.MAX_STREAM_TOTAL,"payload_partition")
    return dict(status="OBSERVED_P05_TWENTIETH_TEXTURE_STREAM_PAYLOAD",prior_property_run=49223785165,prior_same_export_run=49225136474,prior_rank18_payload_run=49223785047,exact_property_replay=True,prior_same_export_pointer_identity=True,source_materials=1,source_scene_slots=0,source_all_owner_slots=4,declared_texture_slots=1,source_bound_slots=1,source_null_slots=0,verified_texture_pointer_slots=verified,distinct_verified_textures=len(targets),verified_payload_slots=payloads,verified_payload_bytes=sum(r["payload_bytes"] for r in rows),source_stream_files=len(staged),source_stream_bytes_verified=spent[0],anonymous_slot_rows=rows,stream_read_chunk_bytes=stream.CHUNK,stream_provider_budget=stream.MAX_STREAM_TOTAL,payload_budget_per_slot=stream.MAX_PAYLOAD,stream_reassembly_created=False,whole_manifest_and_independent_range_required=True,all_original_payloads_verified=payloads==1,source_only=True,source_identifiers_published=False,source_payloads_published=False,postrestorer_dummy_status_verified=False,android_import_or_runtime_binding_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous()
    prop.selftest()
    stream.selftest()
    print("GT_P05_RANK20_TEXTURE_STREAM_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        selftest()
        return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank20-texture-stream-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=actual(a)
        with a.out.open("x") as f:
            json.dump(q,f,sort_keys=True,indent=2)
            f.write("\n")
        print("GT_P05_RANK20_TEXTURE_STREAM_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"receipt_identity","property_scope","texture_scope","raw_scope","raw_pointer_scope","rank18_payload","shared_owner_resolver","target_replay","property_replay","material_scope","material_pin","material_class","slot_replay","stage_scope","stage_binding","provider_pin","provider_changed","material_changed","slot_partition","resource_replay","payload_partition","range_bounds","stream_manifest_digest","range_short_read","range_digest_replay","inline_digest","stream_checkout_disk","stream_checkout_authentication","stream_checkout_arguments","stream_checkout_missing_blob","stream_checkout_other","sparse_manifest_scope","owner_scope","manifest_after_checkout","paths"}
        print("GT_P05_RANK20_TEXTURE_STREAM_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":
    main()
