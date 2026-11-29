"""Join authenticated source-scene MonoBehaviour class links to typed IL callers.

Only aggregate counts are public. Type presence is not receiver or execution proof.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
from tools.gt_particle108_native_route import emitter, emitter_scene_context as ctx

STATUS="OBSERVED_PARTICLE108_CAMERA_CALLER_SCENE_TYPE_JOIN"
DEPTH={"constant_depth_on","constant_depth_off","typed_get_or_depth_bit","other_or_unproven"}
RECEIVERS={"duplicated_getter_receiver","camera_main_return","camera_current_return","getcomponent_camera_return","typed_camera_field_load","other_or_unproven"}
PARTITIONS={"camera_object","camera_ancestor","scene_other","not_observed","unjoinable"}
need=ctx.need

def partitions(rows, direct, ancestors, scene):
    need(type(rows) is list and len(rows)==17 and direct<=scene and ancestors<=scene,"caller_population")
    counts=Counter();categories=Counter();receivers=Counter();by_scope={}
    for row in rows:
        need(type(row) is dict and set(row)=={"ns","name","joinable","category","receiver"} and
             type(row["ns"]) is str and len(row["ns"])<=512 and type(row["name"]) is str and
             0<len(row["name"])<=256 and type(row["joinable"]) is bool and
             row["category"] in DEPTH and row["receiver"] in RECEIVERS,"caller_row")
        key=(row["ns"],row["name"])
        scope=("unjoinable" if not row["joinable"] else "camera_object" if key in direct else
               "camera_ancestor" if key in ancestors else "scene_other" if key in scene else "not_observed")
        counts[scope]+=1;categories[row["category"]]+=1;receivers[row["receiver"]]+=1
        by_scope.setdefault(scope,Counter())[row["category"]]+=1
    need(categories=={"constant_depth_on":4,"constant_depth_off":10,"typed_get_or_depth_bit":2,"other_or_unproven":1}
         and sum(counts.values())==17,"prior_depth_census")
    return dict(caller_scope_counts=dict(counts),depth_categories=dict(categories),receiver_producer_shapes=dict(receivers),
                depth_by_caller_scope={k:dict(v) for k,v in by_scope.items()})

ORIGINS={"unproven","same_this_getcomponent","same_this_camera_field"}
CALLBACKS={"awake","start","on_enable","on_disable","on_destroy","on_pre_cull","on_pre_render","on_post_render","update","late_update","fixed_update","other"}
WRITES={"same_this_getcomponent_store","other_store","address_taken"}
SERIAL={"not_a_field","not_serializable_candidate","component_ambiguous","custom_tree_unavailable","field_unavailable","field_null","field_same_camera","field_other_pointer","field_unproven"}

def pointer_category(value,camera_pid):
    if type(value) is not dict or set(value)!={"m_FileID","m_PathID"} or any(type(v) is not int for v in value.values()) or value["m_FileID"]<0:
        return "field_unproven"
    if value["m_PathID"]==0:return "field_null"
    if value["m_FileID"]==0 and value["m_PathID"]==camera_pid:return "field_same_camera"
    return "field_other_pointer"

def receiver_evidence(rows,direct,field_check):
    counts=Counter();callbacks=Counter();origins=Counter();serial=Counter();writes=Counter()
    for row in rows:
        detail=row["detail"]
        need(type(detail) is dict and set(detail)=={"origin","callback","field_name","field_serializable_candidate","field_write_shapes"} and
             detail["origin"] in ORIGINS and detail["callback"] in CALLBACKS and
             type(detail["field_serializable_candidate"]) is bool and
             type(detail["field_write_shapes"]) is dict and set(detail["field_write_shapes"])<=WRITES and
             all(type(v) is int and 0<=v<=100000 for v in detail["field_write_shapes"].values()),"receiver_detail")
        field=detail["field_name"]
        if detail["origin"]=="same_this_camera_field":
            need(type(field) is str and 0<len(field)<=256,"receiver_field")
        else:
            need(field is None and not detail["field_write_shapes"] and not detail["field_serializable_candidate"],"receiver_nonfield")
        key=(row["ns"],row["name"])
        if not row["joinable"] or key not in direct:continue
        counts[row["category"]]+=1;callbacks[detail["callback"]]+=1;origins[detail["origin"]]+=1
        # Count writer observations per setter (not unique writer sites globally).
        writes.update(detail["field_write_shapes"])
        category=("not_a_field" if field is None else "not_serializable_candidate" if not detail["field_serializable_candidate"]
                  else field_check(key,field))
        need(category in SERIAL,"serialized_receiver_category")
        serial[category]+=1
    need(counts=={"constant_depth_on":2,"constant_depth_off":2,"typed_get_or_depth_bit":1,"other_or_unproven":1}
         and sum(origins.values())==sum(callbacks.values())==sum(serial.values())==6,"camera_six_prior_scope")
    return dict(selected_camera_caller_value_categories=dict(counts),selected_camera_caller_callback_shapes=dict(callbacks),
                selected_camera_caller_receiver_origins=dict(origins),selected_camera_field_serialized_pointer_categories=dict(serial),
                selected_camera_field_writer_observations_per_setter=dict(writes))

def stage_sources(repo,original):
    from scripts.w1_stage_zip2_owners import ZIP2_SHA,stage
    from scripts.t2_foam_original_manifest_pptr import parse_original_manifest
    from scripts.t2_original_monoscript_managed_class_bridge import unique_original_source_rows
    from scripts.b21_scene_lightmap_links import PIN
    from scripts.a12_probe_original_blur_passes import SHADER_OWNERS
    from scripts.b04_restore_original_color_settings import ORIGINAL_SIZE,ORIGINAL_SHA256
    need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()==ZIP2_SHA,"provider_sha")
    manifest=parse_original_manifest(repo/"RAFT_FILE_MANIFEST.tsv")
    mono,dll=unique_original_source_rows(manifest)
    pins={"Raft_Data/"+name:value for name,value in PIN.items()}
    pins.update({"Raft_Data/"+name:SHADER_OWNERS[name] for name in (
        "resources.assets","sharedassets0.assets","sharedassets1.assets","sharedassets6.assets","globalgamemanagers.assets")})
    pins["Raft_Data/globalgamemanagers"]=(ORIGINAL_SIZE,ORIGINAL_SHA256)
    for item in (mono,dll):
        value=(item["bytes"],item["sha256"])
        need(item["path"] not in pins or pins[item["path"]]==value,"owner_pin_conflict")
        pins[item["path"]]=value
    source={row["path"]:row for row in manifest}
    need(set(pins)<=source.keys() and len(pins)<=14,"source_population")
    patterns=["/RAFT_FILE_MANIFEST.tsv"]+["/Raft/"+p+("/*" if source[p]["kind"]=="split" else "") for p in sorted(pins)]
    subprocess.run(["git","-C",str(repo),"sparse-checkout","set","--no-cone",*patterns],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=300)
    result=stage(repo,original,pins)
    need(result["lfs_used"] is False and len(result["owners"])==len(pins),"stage_population")
    print("GT_PARTICLE108_CAMERA_CALLER_SOURCE_STAGE_PASS")

def ancestors_of(gid,read,kind):
    seen=set();child=None
    while True:
        need(gid not in seen and len(seen)<256,"camera_hierarchy_cycle")
        seen.add(gid);go=read(gid,"GameObject")
        t=[x for x in ctx.members(go) if kind(x) in ("Transform","RectTransform")]
        need(len(t)==1,"camera_transform_population")
        tid=t[0];tf=read(tid,kind(tid))
        need(ctx.local(tf["m_GameObject"])==gid,"camera_transform_owner")
        if child is not None:
            ids=[ctx.local(x) for x in tf["m_Children"]]
            need(len(ids)==len(set(ids)) and child in ids,"camera_transform_parent")
        father=ctx.local(tf["m_Father"],allow_null=True)
        if father==0:return seen
        need(kind(father) in ("Transform","RectTransform"),"camera_parent_class")
        child=tid;gid=ctx.local(read(father,kind(father))["m_GameObject"])
        need(father in ctx.members(read(gid,"GameObject")),"camera_parent_member")

def inspect(original,manifest_path,private):
    import UnityPy
    from scripts.w1_stage_zip2_owners import fingerprint
    from scripts.b21_scene_lightmap_links import PIN,verify_source
    from scripts.t2_foam_original_manifest_pptr import parse_original_manifest
    from scripts.t2_original_monoscript_managed_class_bridge import unique_original_source_rows,normalized_script_record
    from scripts.t2_original_monoscript_target_join import match_private_external_to_original_manifest
    from scripts.t2_original_opaque_monoscript_head import script_header_ptr
    manifest=parse_original_manifest(manifest_path);mono,_=unique_original_source_rows(manifest)
    path=original/mono["path"]
    need(fingerprint(path)==(mono["bytes"],mono["sha256"]),"mono_owner_sha")
    script_file=UnityPy.load(str(path)).file
    targets={}
    for obj in script_file.objects.values():
        if obj.type.name=="MonoScript":
            try:targets[obj.path_id]=normalized_script_record(obj.read_typetree(check_read=False))
            except Exception:targets[obj.path_id]=None
    need(len(targets)>=473,"mono_target_population")
    old={};receipt=emitter.census(original,manifest_path,private_rows=old)
    need(receipt["status"]==emitter.STATUS and len(old)==12,"emitter_scope")
    owners={key[0] for key in old}
    need(len(owners)==1,"emitter_scene_population")
    owner=next(iter(owners));p=original/"Raft_Data"/owner
    verify_source(p,PIN[owner]);scene=UnityPy.load(str(p)).file;objs=scene.objects
    ext=[o.path for o in scene.externals];cache={}
    def kind(pid):
        v=objs.get(pid)
        return None if v is None else v.type.name
    def read(pid,cls):
        need(kind(pid)==cls,"source_component_class")
        if pid not in cache:cache[pid]=objs[pid].read_typetree(check_read=False)
        return cache[pid]
    cameras=[]
    for obj in objs.values():
        if obj.type.name!="Camera":continue
        cam=read(obj.path_id,"Camera");gid=ctx.local(cam["m_GameObject"])
        need(obj.path_id in ctx.members(read(gid,"GameObject")),"camera_reciprocal")
        active,_=ctx.hierarchy(gid,read,kind)
        eligible=sum(ctx.camera_candidate(cam,active,read(row["go_key"][1],"GameObject")["m_Layer"])[0]=="eligible_layer" for row in old.values())
        if eligible:cameras.append((gid,eligible,obj.path_id))
    need(len(cameras)==1 and cameras[0][1]==12,"eligible_camera_scope")
    camera=cameras[0][0];camera_pid=cameras[0][2];parent=ancestors_of(camera,read,kind)-{camera}
    counts=Counter();direct=set();anc=set();all_types=set()
    direct_members={i for i in ctx.members(read(camera,"GameObject")) if kind(i)=="MonoBehaviour"}
    ancestor_members={i for gid in parent for i in ctx.members(read(gid,"GameObject")) if kind(i)=="MonoBehaviour"}
    need(not direct_members.intersection(ancestor_members),"camera_mono_membership_duplicate")
    observed_direct=set();observed_ancestor=set();direct_components={}
    # Count unreadable or foreign script pointers separately. An absent join
    # never proves no indirect call or no runtime camera activation.
    for obj in objs.values():
        if obj.type.name!="MonoBehaviour":continue
        counts["scene_mono_components"]+=1
        try:
            h=obj.parse_monobehaviour_head()
            go=getattr(h,"m_GameObject",None)
            fid=getattr(go,"m_FileID",None);gid=getattr(go,"m_PathID",None)
            need(type(fid) is int and fid==0 and type(gid) is int and gid!=0,"mono_go_pointer")
            need(obj.path_id in ctx.members(read(gid,"GameObject")),"mono_go_backlink")
        except Exception:
            counts["owner_unreadable_or_invalid"]+=1;continue
        scope="camera_object" if gid==camera else "camera_ancestor" if gid in parent else "scene_other"
        counts[scope+"_components"]+=1
        if scope=="camera_object":observed_direct.add(obj.path_id)
        if scope=="camera_ancestor":observed_ancestor.add(obj.path_id)
        try:
            fid,pid=script_header_ptr(h)
            need(0<fid<=len(ext) and pid>0,"mono_external_pointer")
            category,row=match_private_external_to_original_manifest(ext[fid-1],manifest)
            need(category=="unique" and row["path"]==mono["path"],"mono_external_owner")
            m=targets.get(pid)
            need(m is not None,"mono_target_class")
        except Exception:
            counts[scope+"_script_unresolved"]+=1;continue
        if m[0] not in ("Assembly-CSharp","Assembly-CSharp.dll"):
            counts[scope+"_other_assembly"]+=1;continue
        key=(m[1],m[2]);all_types.add(key)
        counts[scope+"_assembly_csharp_exact_metadata"]+=1
        if scope=="camera_object":
            direct.add(key);direct_components.setdefault(key,[]).append((obj,h))
        elif scope=="camera_ancestor":anc.add(key)
    need(observed_direct==direct_members and observed_ancestor==ancestor_members,"camera_mono_reciprocal_population")
    need(counts["scene_mono_components"]>0 and counts["scene_mono_components"]==
         counts["owner_unreadable_or_invalid"]+sum(counts[k+"_components"] for k in ("camera_object","camera_ancestor","scene_other")),"mono_owner_conservation")
    for scope in ("camera_object","camera_ancestor","scene_other"):
        need(counts[scope+"_components"]==sum(counts[scope+s] for s in ("_script_unresolved","_other_assembly","_assembly_csharp_exact_metadata")),"mono_scope_conservation")
    need(private["status"]=="PRIVATE_EXACT_CAMERA_SETTER_CALLS" and private["source_methods_with_body"]==19118 and private["source_instructions"]==491490,"private_prior_scope")
    result=partitions([{k:v for k,v in row.items() if k!="detail"} for row in private["rows"]],direct,anc,all_types)
    def field_check(key,field):
        components=direct_components[key]
        if len(components)!=1:return "component_ambiguous"
        obj,h=components[0]
        try:
            # Require complete typetree and verify the same base-header links;
            # never infer custom field offsets from opaque MonoBehaviour bytes.
            tree=obj.read_typetree(check_read=True)
            fid,pid=script_header_ptr(h)
            need(tree["m_Script"]=={"m_FileID":fid,"m_PathID":pid} and ctx.local(tree["m_GameObject"])==camera,"full_tree_header")
        except Exception:return "custom_tree_unavailable"
        if field not in tree:return "field_unavailable"
        return pointer_category(tree[field],camera_pid)
    detail=receiver_evidence(private["rows"],direct,field_check)
    return dict(status="OBSERVED_PARTICLE108_CAMERA_RECEIVER_SOURCE_EVIDENCE",**detail,source_scene_camera_count=1,eligible_emitters=12,camera_ancestor_count=len(parent),source_mono_counts=dict(counts),
                **result,original_scene_camera_receiver_verified=False,original_runtime_depth_bound=False,
                runtime_keyword_selection_verified=False,black_fire_restored=False,private_payload_published=False,android_device=False,production=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","join"))
    for key in ("repo","original","manifest","private","out"):
        p.add_argument("--"+key,type=Path)
    a=p.parse_args()
    try:
        if a.mode=="stage":stage_sources(a.repo,a.original);return 0
        need(not a.out.exists() and not a.out.resolve().is_relative_to(a.original.resolve()),"safe_output")
        result=inspect(a.original,a.manifest,json.loads(a.private.read_text()))
    except Exception as e:
        print("GT_PARTICLE108_CAMERA_CALLER_FAILURE "+type(e).__name__);return 2
    a.out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_PARTICLE108_CAMERA_CALLER_JOIN "+json.dumps(result,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
