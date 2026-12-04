"""Compile actual five source materials and twelve authenticated native
Texture2Ds together with the recovered Android Vulkan shader. Never publish
bundle, private identities, texture bytes or original assets. Same-job
transfer must have passed before this stage; no device/game claim.
"""
import argparse,contextlib,json
from pathlib import Path
from tools.white_mesh_batch import d_native_transfer as transfer
from tools.white_mesh_batch import active_scene_distinct_shader as distinct
from tools.white_mesh_batch import d_native_binding as binding
from tools.white_mesh_batch.bundle_material_refs import bundle_texenvs,signed_pptr
d=transfer.d;old=d.old;bundle=d.bundle;need=d.need
PRE="PREPARED_WM01_D_ANDROID_NATIVE_BUNDLE"
PASS="OBSERVED_WM01_D_ANDROID_NATIVE_BUNDLE"
# The source-free A/B on Unity 2021.3.45f2 proved that this single
# built-in module is needed to serialize Class142 and address rows.
INTEGRATED_MANIFEST='{"dependencies":{"com.unity.modules.assetbundle":"1.0.0"}}\n'
SAFE=set(transfer.SAFE)|set(distinct.SAFE)|{"bundle_pointer_shape","bundle_pointer_component","bundle_uv_schema","bundle_texture_slots_schema","bundle_texture_slot_shape","bundle_texture_slot_identity","android_pack_actual_transfer_history","android_pack_last_draw_history","android_pack_transfer_gate","android_pack_population","android_pack_input","android_pack_bundle_container","android_pack_texture_geometry","android_pack_texture_payload","android_pack_texture_sampler","android_pack_material_pointer","android_pack_material_slots","android_pack_material_uv","android_pack_shader_identity","android_pack_material_values","android_pack_material_checks"}

def module_layout_history():
    r=old.load(Path("clients/WHITE_MESH/actual-47274262064.json"))
    need(r["run"]==47274262064 and r["head"]=="3c2d4d11f6441541e64715277cd0d54d44c14266" and r["conclusion"]=="success" and set(r["cases"])=={"empty","assetbundle"},"android_pack_input")
    base={"21":1,"28":2,"48":1,"200":1}
    for mode,job,artifact,n in (("empty",144844089965,15812474064,0),("assetbundle",144844090385,15812013323,1)):
        c=r["cases"][mode];o=c["observation"];classes=base|({"142":1} if n else {})
        need(c["job"]==job and c["artifact"]["id"]==artifact and o["module_mode"]==mode and o["unity_version"]=="2021.3.45f2"
             and o["manifest_preserved"] is True and o["source_assets_authored"] is True and o["original_payload_exported"] is False and o["game_runtime"] is False
             and o["direct_class_ids"]==o["environment_class_ids"]==classes and o["direct_assetbundle_count"]==o["environment_assetbundle_count"]==n
             and o["container_rows"]==o["address_matches"]==o["local_typed_addresses"]==5*n and o["exact_address_table_verified"] is bool(n)
             and o["bundle_files"]==o["serialized_files"]==1 and o["unityfs_header"] is True,"android_pack_input")

def exact_module_manifest(project):
    need((project/"Packages/manifest.json").read_bytes()==INTEGRATED_MANIFEST.encode("utf-8"),"android_pack_input")

def history():
    module_layout_history()
    r=old.load(Path("clients/WHITE_MESH/actual-47281892631.json"));o=r["observation"]
    need(r["run"]==47281892631 and r["head"]=="5cfdc3e613e26175f54e1474350d16f390e84e49" and r["conclusion"]=="success" and r["authored_controls"]==3 and o["material_signed_parser_exact"] and o["authored_uv_exact"] and o["negative_container_object_path_ids"]==3 and o["material_shader_edges"]==o["material_texture_edges"]==1 and o["game_runtime"] is False,"android_pack_input")
    transfer.history()
    t=old.load(Path("clients/WHITE_MESH/actual-47258322532.json"));v=t["verify"];s=t["stage"];o=v["transfer_observation"];b=v["binding_observation"]
    need(t["run"]==47258322532 and t["job"]==144791202944 and t["head"]=="ad780bf12ef3e7ffd17dfb5bed2422d230a3b649" and t["conclusion"]=="success"
         and s["status"]==transfer.PRE and s["source_mip_levels"]==134 and s["source_raw_bytes"]==17476520 and s["protected_original_files"]==29932
         and v["status"]==transfer.PASS and v["actual_private_export_install_observed"] and v["full_export_fanout_rollback_exact"] and v["actual_native_serialized_assets"]==12 and v["actual_material_pointer_changes"]==29
         and v["protected_original_files"]==29932 and v["original_pngs_preserved"]
         and o["selected_materials"]==5 and o["native_targets"]==12 and o["selected_native_slots"]==29 and o["preserved_null_slots"]==16 and o["added_native_and_folder_files"]==25 and o["changed_original_files"]==6
         and o["exact_rollback"] and o["original_png_files_unchanged"] and o["outside_selected_files_unchanged"] and o["missing_material_identity_multiset_unchanged"]
         and o["observer_result"]["exact_shader_marker_delta"]=={"material_documents":5,"other_slots":0,"prefab_slots":0,"renderer_objects":1187,"renderer_slots":1187,"scene_slots":1187} and o["observer_result"]["unrelated_dummy_shader_groups_unchanged"]
         and b["status"]==binding.PASS and b["native_gpu_points"]==6524 and b["native_gpu_mismatch_channels"]==0 and b["same_run_D_Android_shader_gate"]
         and v["original_game_runtime_verified"] is False and t["D_verify"]["same_run_distinct_android_bundle_admission_verified"],"android_pack_actual_transfer_history")
    h=old.load(Path("clients/WHITE_MESH/actual-47255783266.json"));s=h["stage"];r=h["verify"]
    need(h["run"]==47255783266 and h["job"]==144782603422 and h["head"]=="ae2c3bae5c572038dd17f48387dbe4c17ffce3b1" and h["conclusion"]=="success"
         and s["exact_ordered_material_edges"]==s["source_submeshes"]==3 and s["engine_database_keys_exact"]==2 and s["saved_slots"]==27 and s["nonnull_slots"]==10
         and r["status"]=="OBSERVED_WM01_D_LAST_MULTI_DRAW" and r["actual_capture_count"]==72 and r["visible_views"]==r["changed_views"]==8 and r["chromatic_increase_views"]==4 and r["original_ordered_three_materials_runtime_verified"] and r["engine_shader_runtime_name_and_property_layout_verified"]==2
         and sum(x["shader_changed_pixels"] for x in r["views"])==1832 and all(x["exact_repeat"] and x["exact_pixel_rollback"] and x["clear_exact"] and x["B"]["error_magenta_like"]==0 for x in r["views"])
         and r["original_asset_bytes_exact_after"] and h["D_verify"]["same_run_distinct_android_bundle_admission_verified"],"android_pack_last_draw_history")

def stage(a,out):
    history();r=old.load(a.transfer_receipt);cfg=old.load(a.private/"input.json");capture=old.load(a.private/"receipt.json");snap=old.load(a.private/"transfer.json")
    need(r["status"]==transfer.PASS and r["actual_private_export_install_observed"] and r["full_export_fanout_rollback_exact"] and r["actual_native_serialized_assets"]==12 and r["actual_material_pointer_changes"]==29
         and cfg["run_id"]==capture["run_id"]==snap["run_id"]==a.run_id and snap["input_sha"]==d.imp.digest(a.private/"input.json"),"android_pack_transfer_gate")
    prior=old.load(a.bundle_private/"wm01-stage.json");need(prior["run_id"]==a.run_id and prior["shader_sha"]==cfg["shader"]["sha256"],"android_pack_input")
    natives,_,_=transfer.payloads(a,cfg,capture)
    q=a.bundle_private/"integrated";need(not q.exists() and not a.bundle_project.exists(),"android_pack_input");q.mkdir(mode=0o700)
    rows=[]
    def add(path,address,raw,meta,sha,msha,guid,fid):
        need(bundle.digest(raw)==sha and bundle.digest(meta)==msha,"android_pack_input")
        i=len(rows);f=f"input{i}.bytes";m=f"input{i}.meta.bytes";(q/f).write_bytes(raw);(q/m).write_bytes(meta)
        rows.append(dict(path=path,address=address,file=f,metaFile=m,sha256=sha,metaSha256=msha,guid=guid,fileId=fid))
    sh=cfg["shader"]
    add("Assets/GTRank2Bundle.shader","wm01_shader",transfer.read(a.private/sh["blob"],8*1024**2),transfer.read(a.private/sh["meta_blob"],4*1024**2),sh["sha256"],sh["meta_sha256"],sh["guid"],sh["file_id"])
    for i,(m,f) in enumerate(zip(cfg["materials"],cfg["fixed_files"],strict=True)):
        b=m["material"]
        add(f"Assets/WM01Pack/Material{i}.mat",f"wm01_material{i}",transfer.read(a.private/f,8*1024**2),transfer.read(a.private/b["meta_blob"],4*1024**2),m["fixed_sha256"],b["meta_sha256"],b["guid"],b["file_id"])
    for i,n in enumerate(natives):
        add(f"Assets/WM01Pack/Native{i}.asset",f"wm01_native{i}",n.asset,n.meta,n.asset_sha,n.meta_sha,n.guid,2800000)
    need(len(rows)==len({x["guid"] for x in rows})==18,"android_pack_population")
    (q/"input.json").write_bytes(bundle.packed(dict(runId=a.run_id,candidateSha=sh["sha256"],files=rows)))
    ed=a.bundle_project/"Assets/Editor";ed.mkdir(parents=True)
    (ed/"Rank2BundleShaderValidation.cs").write_bytes(Path(__file__).with_name("Wm01DAndroidNativeBundle.cs").read_bytes())
    (ed/"Rank2BundleCompilerFilter.cs").write_bytes((bundle.HERE/"Rank2BundleCompilerFilter.cs").read_bytes())
    for rel,data in {"Packages/manifest.json":INTEGRATED_MANIFEST,"ProjectSettings/ProjectVersion.txt":"m_EditorVersion: 2021.3.45f2\n"}.items():
        p=a.bundle_project/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data)
    exact_module_manifest(a.bundle_project)
    out["assetbundle_module_manifest_exact"]=True
    # The already verified shader-only editor receipt must not admit this run.
    for name in ("editor-output-private","editor-exit-code","editor.log","editor-stdout.log"):
        p=a.bundle_private/name
        if p.exists():p.unlink()
    out.update(status=PRE,phase="complete",native_targets=12,material_targets=5,shader_targets=1,original_assets_exported=False)

def container_reader(entry):
    """UnityPy container entries may be ObjectReader or a PPtr wrapper.
    Admit only the actual canonical reader in its serialized file table."""
    from UnityPy.files.ObjectReader import ObjectReader
    from UnityPy.classes.PPtr import PPtr
    if isinstance(entry,PPtr):
        entry=entry.deref()
    need(isinstance(entry,ObjectReader) and entry.assets_file.objects.get(entry.path_id) is entry,"android_pack_bundle_container")
    return entry

def serialized_container(owner,tree,expected,out):
    """Use the compiled AssetBundle table itself, not UnityPy's aggregate
    convenience container. Every expected address must map to one exact
    local PPtr and object of the admitted class. No basename/name matching."""
    rows=tree["m_Container"];need(type(rows) is list,"android_pack_bundle_container")
    addresses={};classes={};external=0
    for row in rows:
        if isinstance(row,(tuple,list)) and len(row)==2:k,info=row
        elif type(row) is dict and set(row)=={"first","second"}:k,info=row["first"],row["second"]
        elif type(row) is dict and set(row)=={"m_First","m_Second"}:k,info=row["m_First"],row["m_Second"]
        else:raise ValueError("android_pack_bundle_container")
        need(type(k) is str and bool(k) and k.casefold() not in addresses and type(info) is dict,"android_pack_bundle_container")
        pp=info["asset"];fid,pid=pp["m_FileID"],pp["m_PathID"]
        need(type(fid) is int and type(pid) is int,"android_pack_bundle_container")
        obj=owner.assets_file.objects.get(pid) if fid==0 and pid else None
        addresses[k.casefold()]=obj
        if obj is None:external+=1
        else:classes[obj.type.name]=classes.get(obj.type.name,0)+1
    out.update(container_entries=len(addresses),container_local_classes=classes,container_external_or_null=external,
               container_expected_addresses=len(expected),container_exact_address_matches=len(set(expected)&set(addresses)))
    need(set(expected)<=set(addresses),"android_pack_bundle_container")
    result={}
    for k,typ in expected.items():
        x=addresses[k];need(x is not None and x.type.name==typ and x.assets_file is owner.assets_file and owner.assets_file.objects.get(x.path_id) is x,"android_pack_bundle_container")
        result[k]=x
    need(len({x.path_id for x in result.values()})==len(expected),"android_pack_population")
    return result

def numeric_values(tree,*,exported):
    """Preserve exact signed float32, integer and RGBA bits, with duplicate
    rejection. Normalize original YAML and built binary material independently."""
    saved=tree.get("m_SavedProperties")
    need(type(saved) is dict and {"m_Colors","m_Floats","m_Ints"}<=set(saved),"android_pack_material_values")
    p=d.candidate.prior
    return dict(color={k:tuple(p.f32(v) for v in values) for k,values in d.candidate.normalize_colors(saved["m_Colors"],exported=exported).items()},
                float=p.scalar_map(saved["m_Floats"],exported,False),int=p.scalar_map(saved["m_Ints"],exported,True))

def local_pointer(owner,pp,target):
    fid,pid=pp
    return fid==0 and pid==target.path_id and owner.assets_file is target.assets_file and owner.assets_file.objects.get(pid) is target

def observe_material(i,obj,m,sh,labels,original_loader):
    """Collect independent bounded checks; aggregate failures never admit a row."""
    row=dict(ordinal=i,accepted=False,errors={},nonnull=0,null=0,uv_exact=0)
    def check(key,fn):
        try:return True,fn()
        except Exception as e:
            row["errors"][key]={"type":type(e).__name__ if type(e).__name__ in {"ValueError","KeyError","TypeError","AssertionError","OverflowError","AttributeError","OSError","FileNotFoundError"} else "OtherError",
                "reason":str(e) if str(e) in SAFE else "private_failure"}
            return False,None
    ok,t=check("typetree",obj.read_typetree)
    if not ok:return row
    def shader():
        need(local_pointer(obj,signed_pptr(t["m_Shader"]),sh),"android_pack_shader_identity")
    row["shader_pointer_exact"]=check("shader_pointer",shader)[0]
    def keywords():
        need(sorted(d.graph.keywords(t))==m["saved_keywords"],"android_pack_material_slots")
    row["keywords_exact"]=check("keywords",keywords)[0]
    ok_pre,pre=check("original_yaml_numeric_parse",lambda:numeric_values(original_loader(),exported=True))
    ok_post,post=check("bundle_numeric_parse",lambda:numeric_values(t,exported=False))
    if ok_pre and ok_post:
        def numeric():
            values={k:d.candidate.prior.compare_map(pre[k],post[k]) for k in pre}
            row["numeric_containers"]=values
            need(all(not(v["missing"] or v["unexpected"] or v["changed"]) for v in values.values()),"android_pack_material_values")
        row["numeric_exact"]=check("numeric_compare",numeric)[0]
    else:row["numeric_exact"]=False
    ok_saved,saved=check("texture_slot_parse",lambda:bundle_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
    def expected_slots():
        slots={s["name"]:s for s in m["slots"]}
        need(len(slots)==len(m["slots"]),"android_pack_material_slots")
        return slots
    ok_slots,slots=check("expected_slots",expected_slots)
    if ok_saved and ok_slots:
        row.update(saved_slots=len(saved),negative_local_texture_path_ids=sum(ptr[0]==0 and ptr[1]<0 for ptr,uv in saved.values()),
            missing_slots=len(set(slots)-set(saved)),unexpected_slots=len(set(saved)-set(slots)))
        row["slot_keys_exact"]=check("texture_slot_keys",lambda:need(set(saved)==set(slots),"android_pack_material_slots"))[0]
        row.update(uv_mismatches=0,pointer_mismatches=0)
        for name in sorted(set(saved)&set(slots)):
            ptr,uv=saved[name];s=slots[name]
            try:match_uv=binding.adm.uv_bits(uv)==s["uv_bits"]
            except Exception:match_uv=False
            if match_uv:row["uv_exact"]+=1
            else:row["uv_mismatches"]+=1
            try:match_ptr=ptr==(0,0) if s["is_null"] else local_pointer(obj,ptr,labels[s["label"]])
            except Exception:match_ptr=False
            if match_ptr:row["null" if s["is_null"] else "nonnull"]+=1
            else:row["pointer_mismatches"]+=1
        row["accepted"]=not row["errors"] and row["uv_exact"]==row["nonnull"]+row["null"]==len(slots)==len(saved)
    return row

def verify(a,out):
    history();cfg=old.load(a.private/"input.json");q=a.bundle_private/"integrated";p=old.load(q/"input.json")
    need(p["runId"]==cfg["run_id"]==a.run_id and len(p["files"])==18 and p["candidateSha"]==cfg["shader"]["sha256"],"android_pack_input")
    for x in p["files"]:
        need(d.imp.digest(q/x["file"])==d.imp.digest(a.bundle_project/x["path"])==x["sha256"] and d.imp.digest(q/x["metaFile"])==d.imp.digest(Path(str(a.bundle_project/x["path"])+".meta"))==x["metaSha256"],"android_pack_input")
    exact_module_manifest(a.bundle_project)
    out["assetbundle_module_manifest_exact"]=True
    out["phase"]="android_pack_shader_routes";shader={}
    distinct.verify(a,shader);out["shader_observation"]=shader
    need(shader["status"]==distinct.PASS and shader["exact_compiled_serialized_route_sets_verified"],"android_pack_shader_identity")
    import UnityPy
    data=transfer.read(a.bundle_project/"ProbeResults/Private/gt-rank2-bundle",512*1024**2)
    env=UnityPy.load(data)
    out["phase"]="android_pack_serialized_container"
    owners=[o for o in env.objects if o.type.name=="AssetBundle"]
    out["serialized_assetbundle_objects"]=len(owners);need(len(owners)==1,"android_pack_bundle_container")
    expected={"wm01_shader":"Shader","wm01_routes":"ShaderVariantCollection"}|{f"wm01_native{i}":"Texture2D" for i in range(12)}|{f"wm01_material{i}":"Material" for i in range(5)}
    need(set(expected)=={x["address"] for x in p["files"]}|{"wm01_routes"},"android_pack_input")
    assets=serialized_container(owners[0],owners[0].read_typetree(),expected,out)
    sh=assets["wm01_shader"];natives=[assets[f"wm01_native{i}"] for i in range(12)];materials=[assets[f"wm01_material{i}"] for i in range(5)]
    need(len({(id(x.assets_file),x.path_id) for x in [sh,*natives,*materials]})==18,"android_pack_population")
    need(sh.read_typetree()["m_ParsedForm"]["m_Name"]==distinct.exported_shader_identity((a.bundle_private/"candidate.shader").read_text()),"android_pack_shader_identity")
    out["phase"]="android_pack_texture_payload";checks=[];labels={}
    for i,(obj,item) in enumerate(zip(natives,cfg["native_items"],strict=True)):
        t=obj.read_typetree(check_read=False);labels[item["label"]]=obj
        geom=(t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"],t["m_ColorSpace"])==(item["width"],item["height"],item["mips"],item["format"],int(item["srgb"]))
        sampler=binding.native.base.source_sampler(t)==item["source_sampler"]
        raw=bytes(obj.read().get_image_data());expected=transfer.read(a.private/item["raw_file"],32*1024**2)
        exact=len(raw)==len(expected) and bundle.digest(raw)==item["raw_sha256"]==bundle.digest(expected)
        checks.append(dict(ordinal=i,geometry_exact=geom,sampler_exact=sampler,all_compressed_mips_exact=exact,mip_count=t["m_MipCount"],raw_bytes=len(raw)))
    out["texture_observations"]=checks
    need(all(x["geometry_exact"] for x in checks),"android_pack_texture_geometry")
    need(all(x["sampler_exact"] for x in checks),"android_pack_texture_sampler")
    need(all(x["all_compressed_mips_exact"] for x in checks),"android_pack_texture_payload")
    out["phase"]="android_pack_material_refs"
    rows=[]
    out["material_observations"]=rows
    for i,(obj,m) in enumerate(zip(materials,cfg["materials"],strict=True)):
        rows.append(observe_material(i,obj,m,sh,labels,
            lambda m=m:binding.clones.material_body(transfer.read(a.private/m["material"]["blob"],8*1024**2))[1]))
    nonnull=sum(r["nonnull"] for r in rows);null=sum(r["null"] for r in rows)
    out.update(native_slots_exact=nonnull,null_slots_exact=null,
        material_rows_examined=len(rows),material_rows_exact=sum(r["accepted"] for r in rows),
        material_uv_slots_exact=sum(r["uv_exact"] for r in rows))
    need(len(rows)==5 and all(r["accepted"] for r in rows),"android_pack_material_checks")
    need((nonnull,null)==(29,16) and sum(x["mip_count"] for x in checks)==134 and sum(x["raw_bytes"] for x in checks)==17476520,"android_pack_material_slots")
    out.update(status=PASS,phase="complete",run_id=a.run_id,bundle_sha256=bundle.digest(data),android_bundle_original_materials=5,android_bundle_native_textures=12,compressed_mip_levels=sum(x["mip_count"] for x in checks),serialized_shader_and_texture_pointers_exact=True,material_numeric_value_equivalence_verified=True,device_runtime_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("private","bundle-private","bundle-project","transfer-receipt","decoder","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_game_runtime_verified=False,android_device=False,production=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.out.parent/("wm01-D-android-pack-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_D_ANDROID_PACK_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
