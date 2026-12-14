#!/usr/bin/env python3
"""Rank17 original two-Material, 12 Texture slots closure.
Source-only: authenticate original pointer targets and bounded payload ranges.
Preserve nulls, sharing, unresolved and dynamic resources without invention.
"""
import argparse,contextlib,json
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_seventeenth_weighted_residual_property_join as prop
from scripts import gt_p05_eighteenth_texture_source_closure as closure
from scripts import gt_p05_eighteenth_texture_stream_payload_retry as stream

need=prop.need
src=prop.seventeenth
dep=src.dep
BASE=prop.BASE
PROOF=BASE/"p05-seventeenth-weighted-residual-property-join-actual-49203569357.json"
VERIFIED=("inline_original_bytes_verified","stream_original_bytes_verified")

def previous():
    prop.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49203569357 and r["job"]==151366484851 and r["head"]=="b146eccf09d841226fab72afb8f633a17643da87"
         and r["conclusion"]=="success" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"]
         and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    need(q["prior_native_run"]==49202455065 and q["exact_prior_candidate_replay"] and q["selected_source_materials"]==2
         and q["source_scene_slots"]==1 and q["source_all_owner_slots"]==18 and q["declared_families"]=={"float":5,"texture":6}
         and q["material_declared_partition"]["matched"]==22 and q["stage_records"]==74,"prior_scope")
    rows=sorted(q["anonymous_material_observations"],key=lambda x:x["all_owner_slots"])
    need([(x["all_owner_slots"],x["scene_slots"],x["declared_texture_saved_bound"],x["declared_texture_saved_null"],x["saved_family_counts"]["texture"]) for x in rows]==[(3,1,5,1,6),(15,0,2,4,6)],"prior_materials")
    v=json.loads((BASE/"p05-rank19-texture-source-closure-actual-49269270814.json").read_text());z=v["observed"]
    need(v["run"]==49269270814 and v["head"]=="08ceadb8965e55858083ccdaad390b2328474ee7" and v["conclusion"]=="success"
         and v["actual_observed"] and v["strict_pointer_gate_pass"] and v["independent_aggregate_pass"] and v["cleanup_pass"]
         and v["artifact_api_and_upload_log_digest_agree"] and z["verified_texture_pointer_slots"]==z["verified_payload_slots"]==16
         and z["distinct_verified_payloads"]==11 and z["one_payload_proof_per_target"],"prior_reference")
    need(dep is closure.dep,"shared_resolver")
    return q

def resource_counts(records,name):
    counts=[[0,0] for _ in range(4)]
    for row in records:
        for b in row["source_texture_sampler_bindings"]:
            if b["source_texture_name"]==name:
                need(b["kind"] in ("t","s") and row["pass"] in range(4),"stage_binding")
                counts[row["pass"]][int(b["kind"]=="s")]+=1
    return dict(texture_occurrences_by_pass=[x[0] for x in counts],sampler_occurrences_by_pass=[x[1] for x in counts])

def actual(a):
    import UnityPy
    prior=previous();cap={};weight=src.source_weights;select=src.select_target
    wanted=src.previous()["anonymous_priority"][16]
    def weights(renderers,tables,materials,extra,shader_of,rows):
        q=weight(renderers,tables,materials,extra,shader_of,rows)
        cap.update(renderers=renderers,tables=tables,materials=materials,extra=extra,shader_of=shader_of)
        return q
    def target(*args):
        k=select(*args)
        if args[0]==wanted:
            if "target" in cap:need(k==cap["target"],"target_replay")
            cap["target"]=k
        return k
    with patch.object(src,"source_weights",side_effect=weights),patch.object(src,"select_target",side_effect=target):
        q=prop.actual(a)
    need(q==prior,"property_replay")
    selected={k:0 for k,v in cap["shader_of"].items() if v==cap["target"]}
    need(len(selected)==2,"material_scope")
    for key,(_,slots,_) in cap["renderers"].items():
        if slots is None:continue
        for ptr in slots:
            k,state=src.fan.material_target(key[0],ptr,cap["tables"],cap["materials"],cap["extra"])
            if state=="original_material" and k in selected:selected[k]+=1
    need(sorted(selected.values())==[3,15],"material_weights")
    pins=dep.zip2.manifest(a.checkout);root=a.work/"owners/Raft/Raft_Data"
    records=json.loads((a.work/"private-translation/original-private-parameter-records.json").read_text())["stage_records"]
    need(len(records)==74 and [sum(r["pass"]==p for r in records) for p in range(4)]==[24,26,16,8],"stage_scope")
    staged=set();spent=[0];cache={};envs={};checked={};materials=[]
    def owner(name):
        path=root/name;rel="Raft_Data/"+name
        if rel not in pins or not path.is_file():return None
        if name not in envs:
            pin=pins[rel][1:];need(dep.zip2.fingerprint(path)==pin,"owner_pin")
            envs[name]=UnityPy.load(str(path));checked[name]=pin
        return envs[name]
    def payload_for(t):
        # Only one payload proof per distinct exact provider/object.
        if t in cache:return cache[t]
        e=owner(t[0])
        if e is None:return None
        tex=e.file.objects.get(t[1])
        if tex is None or tex.type.name not in closure.KINDS:return None
        kind=tex.type.name
        if kind=="RenderTexture":result=dict(payload_state="render_target_no_static_payload_claim",payload_bytes=0)
        else:
            try:tree=tex.read_typetree(check_read=False)
            except Exception:result=dict(payload_state="typetree_unreadable",payload_bytes=0)
            else:result=stream.payload(tree,a,pins,staged,spent)
        cache[t]=dict(texture_class=kind,**result)
        return cache[t]
    for k,w in sorted(selected.items(),key=lambda row:row[1]):
        e=owner(k[0]);need(e is not None,"material_owner")
        obj=e.file.objects.get(k[1]);need(obj is not None and obj.type.name=="Material","material_class")
        mat=obj.read_typetree(check_read=False)
        slots=prop.normalize_texenvs(mat["m_SavedProperties"]["m_TexEnvs"])
        old=next(x for x in prior["anonymous_material_observations"] if x["all_owner_slots"]==w)
        bound,null=old["declared_texture_saved_bound"],old["declared_texture_saved_null"]
        need(slots==cap["materials"][k][1] and len(slots)==6 and bound+null==6 and sum(ptr[1]!=0 for ptr,uv in slots.values())==bound,"slot_replay")
        out=[]
        for name,(ptr,uv) in slots.items():
            row=resource_counts(records,name)
            t,how=dep.resolve(k[0],ptr,cap["tables"])
            if t is None:
                need((ptr[1]==0)==(how=="null"),"null_resolution")
                row.update(pointer_state=how,texture_class=None,payload_state="not_bound" if ptr[1]==0 else "pointer_unresolved",payload_bytes=0)
            else:
                v=payload_for(t)
                if v is None:row.update(pointer_state="provider_or_class_unproved",texture_class=None,payload_state="pointer_unresolved",payload_bytes=0)
                else:row.update(pointer_state="verified_"+how,**v)
            out.append(row)
        need(len(out)==6 and sum(x["pointer_state"]=="null" for x in out)==null,"null_population")
        for p in range(4):
            x=old["pass_resource_partitions"][p]
            need(sum(r["texture_occurrences_by_pass"][p] for r in out)==x["texture_resource_occurrences"].get("declared_matching_saved_family",0) and sum(r["sampler_occurrences_by_pass"][p] for r in out)==x["sampler_resource_occurrences"].get("declared_matching_saved_family",0),"resource_replay")
        materials.append(dict(all_owner_slots=w,scene_slots=old["scene_slots"],source_bound_slots=bound,source_null_slots=null,slots=sorted(out,key=lambda x:json.dumps(x,sort_keys=True))))
    for name,pin in checked.items():need(dep.zip2.fingerprint(root/name)==pin,"owner_changed")
    rows=[x for m in materials for x in m["slots"]];values=list(cache.values())
    verified=sum(r["pointer_state"].startswith("verified_") for r in rows)
    payloads=sum(r["payload_state"] in VERIFIED for r in rows)
    distinct_payloads=sum(v["payload_state"] in VERIFIED for v in values)
    need(0<=distinct_payloads<=len(values)<=verified<=7 and distinct_payloads<=payloads<=verified and spent[0]<=stream.MAX_STREAM_TOTAL,"payload_partition")
    return dict(status="OBSERVED_P05_RANK17_TEXTURE_SOURCE_CLOSURE",prior_property_run=49203569357,prior_native_run=49202455065,exact_property_replay=True,source_materials=2,source_scene_slots=1,source_all_owner_slots=18,declared_texture_slots=12,source_bound_slots=7,source_null_slots=5,verified_texture_pointer_slots=verified,distinct_verified_textures=len(values),verified_payload_slots=payloads,distinct_verified_payloads=distinct_payloads,verified_payload_slot_bytes=sum(r["payload_bytes"] for r in rows),distinct_verified_payload_bytes=sum(v["payload_bytes"] for v in values),pointer_state_counts=dict(Counter(r["pointer_state"] for r in rows)),distinct_target_payload_states=dict(Counter(v["payload_state"] for v in values)),distinct_target_classes=dict(Counter(v["texture_class"] for v in values)),source_stream_files=len(staged),source_stream_bytes_verified=spent[0],stream_read_chunk_bytes=stream.CHUNK,stream_provider_budget=stream.MAX_STREAM_TOTAL,payload_budget_per_slot=stream.MAX_PAYLOAD,stream_reassembly_created=False,one_payload_proof_per_target=True,all_bound_pointer_slots_verified=verified==7,all_static_bound_payload_slots_verified=payloads==7,anonymous_materials=materials,source_only=True,source_identifiers_published=False,source_payloads_published=False,same_export_guid_verified=False,postrestorer_dummy_status_verified=False,android_import_or_runtime_binding_verified=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();prop.selftest();stream.selftest()
    x=resource_counts([{"pass":1,"source_texture_sampler_bindings":[dict(kind="t",source_texture_name="fixture"),dict(kind="s",source_texture_name="fixture"),dict(kind="t",source_texture_name="other")]}],"fixture")
    need(x=={"texture_occurrences_by_pass":[0,1,0,0],"sampler_occurrences_by_pass":[0,1,0,0]},"resource_fixture")
    print("GT_P05_RANK17_TEXTURE_SOURCE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank17-texture-source-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK17_TEXTURE_SOURCE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"prior_receipt","prior_scope","prior_materials","prior_reference","shared_resolver","target_replay","property_replay","material_scope","material_weights","stage_scope","stage_binding","owner_pin","material_owner","material_class","slot_replay","null_resolution","null_population","resource_replay","owner_changed","payload_partition","paths"}
        print("GT_P05_RANK17_TEXTURE_SOURCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
