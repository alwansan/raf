#!/usr/bin/env python3
"""Census serialized-active original scene slots, ranks 2..17.
Select a bounded inline static Mesh candidate by authenticated source weight.
Never equate serialized activity with game visibility or a visual repair.
"""
import argparse,contextlib,gc,json,struct
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank17_scene_geometry_source as ref
BASE,need,src,dep=ref.BASE,ref.need,ref.src,ref.dep
PROP=ref.prop
PROOF=BASE/"p05-rank17-scene-geometry-source-actual-49426754068.json"
RANKS=tuple(range(2,18))
SCENE_WEIGHTS=(1772,919,107,75,66,59,27,21,18,13,6,6,6,3,2,1)
ALL_WEIGHTS=(1772,923,107,76,80,60,32,22,20,16,7,6,6,3,2,18)
STATES=("other_renderer_class","renderer_identity_unresolved","renderer_disabled","renderer_enabled_unknown",
        "gameobject_membership_unresolved","hierarchy_inactive","hierarchy_unresolved","multiple_material_slots",
        "meshfilter_unresolved","mesh_pointer_unresolved","eligible_static_mesh_pointer")
ATTEMPT_STATES=("streamed_deferred","mesh_object_unresolved","unsupported_geometry","inline_geometry_not_single_triangle",
                "index_range_invalid","inline_geometry_verified")
ATTEMPTS=12

def previous():
    expected=ref.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49426754068 and r["head"]=="12d5369be404f90acfb1b57be77a9b46f55ad580" and r["conclusion"]=="success"
         and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"rank17_receipt")
    a=q["source_renderer_row"]["ancestry"]
    need(q["original_source_geometry_verified"] and not q["serialized_active_static_mesh_candidate"] and q["source_scene_material_slots"]==1 and a["ancestry_state"]=="root_reached"
         and a["inactive_count"]==1 and a["active_count"]==7 and a["serialized_hierarchy_active"] is False,"rank17_scope")
    priority=src.previous()["anonymous_priority"]
    need(tuple(priority[i-1]["scene_slots"] for i in RANKS)==SCENE_WEIGHTS and tuple(priority[i-1]["all_owner_slots"] for i in RANKS)==ALL_WEIGHTS,"rank_weight_scope")
    return expected,priority

def scene_state(owner,key,kind,slot,total,mat,cap,objs):
    if kind!="MeshRenderer":return "other_renderer_class",None
    ro=objs.get(key[1])
    if ro is None or ro.type.name!=kind:return "renderer_identity_unresolved",None
    r=ro.read_typetree(check_read=False)
    need(len(r["m_Materials"])==total and src.fan.material_target(owner,r["m_Materials"][slot],cap["tables"],cap["materials"],cap["extra"])==(mat,"original_material"),"renderer_slot_replay")
    enabled=ref.flag(r.get("m_Enabled"))
    if enabled is False:return "renderer_disabled",None
    if enabled is not True:return "renderer_enabled_unknown",None
    go=ref.local_pointer(r,"m_GameObject",objs,"GameObject")
    if go is None:return "gameobject_membership_unresolved",None
    g=objs[go].read_typetree(check_read=False);refs=ref.component_refs(g,objs)
    if refs is None or refs.count(key[1])!=1:return "gameobject_membership_unresolved",None
    if go not in cap["ancestry_cache"]:cap["ancestry_cache"][go]=ref.ancestry(go,objs)
    a=cap["ancestry_cache"][go]
    if a["serialized_hierarchy_active"] is False:return "hierarchy_inactive",None
    if a["serialized_hierarchy_active"] is not True:return "hierarchy_unresolved",None
    if total!=1 or slot!=0:return "multiple_material_slots",None
    fs=[p for p in refs if objs[p].type.name=="MeshFilter"]
    if len(fs)!=1:return "meshfilter_unresolved",None
    t=objs[fs[0]].read_typetree(check_read=False)
    if ref.local_pointer(t,"m_GameObject",objs,"GameObject")!=go:return "meshfilter_unresolved",None
    try:mk,_=dep.resolve(owner,dep.typed_pointer(t["m_Mesh"]),cap["tables"])
    except (ValueError,TypeError,KeyError):mk=None
    if mk is None or mk[0] not in cap["tables"]:return "mesh_pointer_unresolved",None
    return "eligible_static_mesh_pointer",mk

def ordered_candidates(groups):
    # A private identity is a deterministic tie-breaker, never a published key.
    return sorted(groups,key=lambda k:(k[0],-groups[k],k[1],k[2]))

def geometry_attempt(a,root,pins,mk):
    env=ref.checked_env(root,pins,mk[0]);obj=env.file.objects.get(mk[1]);g=None
    state="mesh_object_unresolved"
    if obj is not None and obj.type.name=="Mesh":
        try:
            t=obj.read_typetree(check_read=False)
            _,_,size=ref.geo.source_stream_descriptor(t["m_StreamData"])
            if size:state="streamed_deferred"
            else:
                g=ref.source_mesh(a,root,pins,t)
                if not (g["submesh_count"]==1 and g["submeshes"][0]["topology"]==0 and g["vertex_count"]>0 and g["vertex_payload_bytes"]>0 and g["populated_vertex_channel_count"]>0 and g["bind_pose_count"]==0):
                    state="inline_geometry_not_single_triangle"
                else:
                    sub=t["m_SubMeshes"][0];raw=ref.geo.source_byte_array(t["m_IndexBuffer"])
                    width=g["index_width_bytes"];off=sub["firstByte"];count=sub["indexCount"];base=sub["baseVertex"]
                    data=raw[off:off+count*width]
                    if not (count>0 and count%3==0 and len(data)==count*width and all(0<=base+x[0]<g["vertex_count"] for x in struct.iter_unpack("<H" if width==2 else "<I",data))):
                        state="index_range_invalid"
                    else:state="inline_geometry_verified"
        except (ValueError,KeyError,TypeError,IndexError,OverflowError,struct.error):state="unsupported_geometry"
    need(dep.zip2.fingerprint(root/mk[0])==pins["Raft_Data/"+mk[0]][1:],"mesh_owner_changed")
    return state,g if state=="inline_geometry_verified" else None

def material_summary(root,pins,mat,shader):
    env=ref.checked_env(root,pins,mat[0]);obj=env.file.objects.get(mat[1])
    need(obj is not None and obj.type.name=="Material","material_class")
    t=obj.read_typetree(check_read=False)
    actual,_=dep.resolve(mat[0],dep.typed_pointer(t["m_Shader"]),{mat[0]:[x.path for x in env.file.externals]})
    need(actual==shader,"material_shader_rejoin")
    saved=t["m_SavedProperties"];_,counts,_=PROP.families.normalize_private_saved_properties(saved)
    need(dep.zip2.fingerprint(root/mat[0])==pins["Raft_Data/"+mat[0]][1:],"material_owner_changed")
    return dict(saved_float_entries=counts["float"],saved_color_entries=counts["color"],saved_int_entries=counts["int"],
                saved_texture_slots=counts["texture"],saved_bound_texture_slots=counts["texture_bound"])

def actual(a):
    expected,priority=previous();cap={};targets={};weight,select=src.source_weights,src.select_target
    def weights(renderers,tables,materials,extra,shader_of,rows):
        q=weight(renderers,tables,materials,extra,shader_of,rows)
        cap.update(renderers=renderers,tables=tables,materials=materials,extra=extra,shader_of=shader_of)
        return q
    def target(*args):
        k=select(*args)
        matches=[i for i in range(1,18) if args[0]==priority[i-1]]
        need(len(matches)==1,"rank_identity")
        i=matches[0]
        need(i not in targets or targets[i]==k,"target_replay")
        targets[i]=k;return k
    # Rank17's previous exact native/property replay already resolves all
    # preceding distinct original rank targets. Capture these identities.
    with patch.object(src,"source_weights",side_effect=weights),patch.object(src,"select_target",side_effect=target):
        q=PROP.actual(a)
    need(q==expected and set(targets)==set(range(1,18)) and len(set(targets.values()))==17,"exact_rank_replay")
    inv={targets[i]:i for i in RANKS};alls=Counter();scenes=defaultdict(list);mats=defaultdict(set)
    for mat,sh in cap["shader_of"].items():
        if sh in inv:mats[inv[sh]].add(mat)
    for key,(kind,slots,_) in cap["renderers"].items():
        if slots is None:continue
        for i,ptr in enumerate(slots):
            mat,state=src.fan.material_target(key[0],ptr,cap["tables"],cap["materials"],cap["extra"])
            rank=inv.get(cap["shader_of"].get(mat)) if state=="original_material" else None
            if rank is None:continue
            alls[rank]+=1
            if key[0] in src.SCENES:scenes[key[0]].append((rank,key,kind,i,len(slots),mat))
    need(tuple(alls[i] for i in RANKS)==ALL_WEIGHTS and all(len(mats[i])==priority[i-1]["source_material_documents"] for i in RANKS),"all_owner_replay")
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    states={i:Counter() for i in RANKS};classes={i:Counter() for i in RANKS};groups=Counter()
    for owner,slots in sorted(scenes.items()):
        env=ref.checked_env(root,pins,owner);objs=env.file.objects;cap["ancestry_cache"]={}
        for rank,key,kind,slot,total,mat in slots:
            classes[rank][kind]+=1
            state,mk=scene_state(owner,key,kind,slot,total,mat,cap,objs)
            need(state in STATES and (mk is not None)==(state=="eligible_static_mesh_pointer"),"state_partition")
            states[rank][state]+=1
            if mk is not None:groups[rank,mat,mk]+=1
        need(dep.zip2.fingerprint(root/owner)==pins["Raft_Data/"+owner][1:],"scene_owner_changed")
        del objs,env;gc.collect()
    rows=[]
    for i,weight in zip(RANKS,SCENE_WEIGHTS,strict=True):
        n=states[i]["eligible_static_mesh_pointer"]
        k=sum(1 for key in groups if key[0]==i)
        need(sum(states[i].values())==sum(classes[i].values())==weight and sum(w for key,w in groups.items() if key[0]==i)==n,"scene_weight_replay")
        rows.append(dict(rank=i,scene_slots=weight,all_owner_slots=alls[i],source_materials=len(mats[i]),
                         renderer_classes=dict(sorted(classes[i].items())),slot_state_counts={s:states[i][s] for s in STATES},eligible_mesh_material_groups=k))
    need(states[17]["hierarchy_inactive"]==1,"rank17_inactive_replay")
    # Up to 12 distinct groups, highest rank first then most active slots.
    # Deliberately defer streamed meshes, to avoid a concurrent full export.
    attempts=[];winner=None
    for key in ordered_candidates(groups)[:ATTEMPTS]:
        rank,mat,mk=key;state,g=geometry_attempt(a,root,pins,mk)
        need(state in ATTEMPT_STATES,"attempt_state")
        attempts.append(dict(attempt_ordinal=len(attempts),rank=rank,eligible_scene_slots_sharing_pair=groups[key],geometry_state=state,geometry=g))
        if state=="inline_geometry_verified":
            winner=dict(attempt_ordinal=len(attempts)-1,rank=rank,eligible_scene_slots_sharing_pair=groups[key],geometry=g,
                        material_saved_families=material_summary(root,pins,mat,targets[rank]))
            break
        gc.collect()
    return dict(status="OBSERVED_P05_RANK2_TO17_ACTIVE_STATIC_CENSUS",prior_rank17_geometry_run=49426754068,prior_priority_run=49078007504,
                exact_priority_and_property_replay=True,source_scene_slots=sum(SCENE_WEIGHTS),source_all_owner_slots=sum(ALL_WEIGHTS),rank_rows=rows,
                eligible_static_pointer_slots=sum(groups.values()),eligible_mesh_material_groups=len(groups),
                attempt_budget=ATTEMPTS,attempts=attempts,selected_candidate=winner,selected_inline_geometry_verified=winner is not None,
                selection_policy="rank_then_shared_active_slots_then_private_identity",streamed_geometry_deferred=True,rank1_excluded=True,
                serialized_activity_only=True,source_only=True,original_runtime_visibility_verified=False,source_world_transform_verified=False,
                original_export_guid_verified=False,original_variant_execution_verified=False,source_object_identifiers_published=False,
                source_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();ref.selftest()
    q={(3,("A",1),("B",1)):999,(2,("A",1),("B",1)):1,(2,("A",2),("B",2)):5}
    need([q[k] for k in ordered_candidates(q)]==[5,1,999],"priority_fixture")
    need(sum(SCENE_WEIGHTS)==3101 and len(RANKS)==len(SCENE_WEIGHTS)==len(ALL_WEIGHTS),"population_fixture")
    print("GT_P05_ACTIVE_STATIC_CENSUS_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x is not None and x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not any(x.exists() for x in (a.work,a.project,a.out)),"paths")
        with (a.out.parent/"gt-p05-active-static-census-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_ACTIVE_STATIC_CENSUS_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"rank17_receipt","rank17_scope","rank_weight_scope","renderer_slot_replay","mesh_owner_changed","material_class","material_shader_rejoin","material_owner_changed","rank_identity","target_replay","exact_rank_replay","all_owner_replay","state_partition","scene_owner_changed","scene_weight_replay","rank17_inactive_replay","attempt_state","paths"}
        print("GT_P05_ACTIVE_STATIC_CENSUS_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
