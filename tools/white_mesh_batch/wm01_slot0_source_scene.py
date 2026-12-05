"""Source-bound slot0-only shader body transaction on the traced Android scene.

A is the prior admitted two-slot recovered configuration, B additionally restores
the distinct slot0 Shader48, A_rollback restores its exact exported text. Only
one tracked shader body changes across arms; its original GUID and all material
files, geometry, texture assets, and candidate for slots1/2 remain fixed.
"""
import argparse,contextlib,hashlib,json,shutil,tempfile,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_traced_scene_slot_mask as mask
from tools.white_mesh_batch import wm01_traced_scene_runtime as runtime
from tools.white_mesh_batch import wm01_scene_import_stage as stage
from tools.white_mesh_batch import wm01_scene_import_verify as importer
from tools.white_mesh_batch import wm01_scene_bundle_probe as bundles
from tools.white_mesh_batch import wm01_scene_shader_transaction as tx
from tools.white_mesh_batch import active_scene_distinct_shader as distinct
from scripts.gt_zip2_payloads import fingerprint
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.w1_recover_graphics_programs import decoded_platforms,records
need=tx.need;sha=tx.sha;load=tx.load;ROOT=stage.ROOT;NAMES=runtime.NAMES
STATUS="OBSERVED_TRACED_SLOT0_SOURCE_SCENE_BUNDLES_ABA"
def history():
    mask.history();tx.domain.direct.android_shader_history()
    a=load(Path("clients/WHITE_MESH/actual-47532783724.json"));q=a["observation"]
    need(a["run_id"]==47532783724 and a["job_id"]==145713464643 and a["head_sha"]=="a19a4bf26e910dcdf06cfc4e128b2b5f9f349c9a" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_TRACED_SCENE_ANDROID_SLOT_COUNTERFACTUALS" and q["private_raster_frames_exact"]==108 and q["all_masks_repeat_and_rollback_exact"] is True and q["all_material_bindings_exact"] is True and q["clean_exit"] is True)
    for i,(white,removed,total) in enumerate(((230,215,216),(233,217,219))):
        r=q["views"][i]["arms"][1];x=r["masks"][1];c=r["slot_counterfactuals"][0]
        need(x["exact_white"]==x["contribution"]==white and x["chromatic"]==0 and c["full_white_removed_without_slot"]==removed and c["full_exact_white"]==total)
    need(q["white_mesh_repair_verified"] is False)
def recover(a,project,root,paths,rows,materials,shader,material_keys,ix,traced,shaders,report,records_map):
    import UnityPy
    stage.prepare(a,project,root,paths,rows,materials,shader,material_keys,ix,traced,shaders,report)
    # Re-establish exact original slot0 key through the actual source material
    # graph in the same export instance; never select by shader name alone.
    need(shaders[0]==shader and shaders[1]==shaders[2]!=shader)
    key=tuple(shaders[0]);p=paths[key[0]];rec=records_map["Raft_Data/"+key[0]]
    need(fingerprint(p)==tuple(rec[1:]))
    env=UnityPy.load(str(p));obj=env.file.objects.get(key[1]);need(obj is not None and obj.type.name=="Shader")
    tree=obj.read_typetree();source_hash=sha(obj.get_raw_data())
    d={};raw,source,engine,count=distinct.recover_source_candidate(tree,key,rec,root/"recovered-slot0",d)
    tx.domain.direct.shader_recovery_gate(d)
    need(count==16 and source["owner"]==key[0] and source["path_id"]==key[1] and source["owner_sha256"]==rec[2] and fingerprint(p)==tuple(rec[1:]))
    physical=traced((48,*key));need(physical[2]=="3" and physical[1] in ix)
    path=ix[physical[1]][0].relative_to(project).as_posix()
    q=load(ROOT/"input.json");files={x["path"]:x["sha256"] for x in q["files"]}
    baseline=(ROOT/"payload"/path).read_bytes();name=exported_shader_identity(baseline.decode("utf-8-sig"))
    need(name==exported_shader_identity(raw.decode("utf8"))==tree["m_ParsedForm"]["m_Name"] and baseline!=raw and b"DummyShaderTextExporter" in baseline and b"DummyShaderTextExporter" not in raw)
    need(files[path]==sha(baseline) and files[path+".meta"]==sha((ROOT/"payload"/(path+".meta")).read_bytes()))
    need(q["materials"][0]["shader_a_guid"]==physical[1] and q["materials"][0]["shader_a_file_id"]==physical[0]==4800000)
    # Freeze the previous two-slot repaired configuration in all three arms.
    # Keep original exported material documents privately for comparison.
    for i,m in enumerate(q["materials"]):
        aa=(ROOT/f"a{i}.mat").read_bytes();bb=(ROOT/f"b{i}.mat").read_bytes()
        need(sha(aa)==m["a_sha256"] and sha(bb)==m["b_sha256"] and sha(aa)==files[m["path"]])
        if i:
            (ROOT/f"original-a{i}.mat").write_bytes(aa)
            (ROOT/f"a{i}.mat").write_bytes(bb);(ROOT/"payload"/m["path"]).write_bytes(bb)
            m.update(a_sha256=sha(bb),shader_a_guid=q["candidate"]["guid"],shader_a_file_id=q["candidate"]["file_id"])
            files[m["path"]]=sha(bb)
        else:need(aa==bb)
    for n,b in (("slot0-A.shader",baseline),("slot0-B.shader",raw),("slot0-source.json",distinct.bundle.packed(source)),("slot0-engine.json",distinct.bundle.packed(engine))):
        (ROOT/n).write_bytes(b)
    q["files"]=[dict(path=k,sha256=v) for k,v in sorted(files.items())]
    q["slot0"]=dict(path=path,guid=physical[1],file_id=physical[0],name=name,a_sha256=sha(baseline),b_sha256=sha(raw),raw_source_sha256=source_hash,engine_sha256=sha((ROOT/"slot0-engine.json").read_bytes()))
    (ROOT/"input.json").write_text(json.dumps(q,sort_keys=True)+"\n")
    report.update(slot0_source_key_exact=True,slot0_source_owner_rehashed=True,slot0_original_dummy_marker_observed=True,slot0_recovered_source_passes=4,slot0_recovered_source_pairs=33,slot0_recovered_source_programs=58,slot0_offline_entrypoints=66,slot0_property_count=16,slot0_source_binding_prepared=True,slot12_materials_frozen_to_prior_B=True,slot0_shader_body_only_transaction_planned=True)
def stage_subset(a):
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,full_original_scene_import_verified=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        history();cfg=tx.config(a.manifest,a.out,a.run_id,tool=a.tool)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            private={}
            def capture(*args):
                # join.capture takes the original direct callback's args.
                # Its hook omits the records map; bind the exact callback map.
                join_records=args[3]
                stage.join.capture(*args[:-1],o,transaction_hook=lambda *x:recover(a,*x,join_records))
            tx.domain.direct.run(cfg,private,multi_geometry_hook=capture)
            need(private["source_owners_rehashed"] is True and o["final_export_input_rehashed"] is True and o["slot0_source_binding_prepared"] is True)
        o.update(status="PREPARED_TRACED_EXPORTED_RENDERER_SUBSET",phase="complete",source_owners_rehashed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in distinct.SAFE|{"scene_shader_transaction_contract","source_shader_recovery_gate"} else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SLOT0_SCENE_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_TRACED_EXPORTED_RENDERER_SUBSET" else 2
def stage_editor(project):
    history();bundles.stage_editor(project)
    ed=project/"Assets/Editor";p=ed/"Wm01SceneImportProbe.cs";s=p.read_text()
    def rep(a,b):
        nonlocal s
        need(s.count(a)==1);s=s.replace(a,b)
    rep(' [Serializable] public class Packet {',' [Serializable] public class Slot0 : AssetRef {public string name,a_sha256,b_sha256,raw_source_sha256,engine_sha256;}\n [Serializable] public class Packet {public Slot0 slot0;')
    rep('string expected=x.sha256;var m=q.materials.FirstOrDefault(z=>z.path==x.path);if(m!=null)expected=b?m.b_sha256:m.a_sha256;', 'string expected=x.sha256;if(x.path==q.slot0.path)expected=b?q.slot0.b_sha256:q.slot0.a_sha256;')
    start=s.index(" static void SetArm(");end=s.index(" static void Observe(",start)
    s=s[:start]+''' static void SetArm(Packet q,string project,string root,bool b){
   string src=Path.Combine(root,b?"slot0-B.shader":"slot0-A.shader");Need(Sha(src)==(b?q.slot0.b_sha256:q.slot0.a_sha256));
   File.Copy(src,Join(project,q.slot0.path),true);
   AssetDatabase.ImportAsset(q.slot0.path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
 }
'''+s[end:]
    rep('var expectedGuid=b&&i>0?q.candidate.guid:row.shader_a_guid;long expectedId=b&&i>0?q.candidate.file_id:row.shader_a_file_id;','var expectedGuid=row.shader_a_guid;long expectedId=row.shader_a_file_id;')
    rep('(b&&i>0?m.shader==candidate:m.shader!=candidate);','(i>0?m.shader==candidate:m.shader!=candidate);')
    rep('   r.tracked_asset_bytes_exact=Tracked(q,project,b);','''   var slot0=AssetDatabase.LoadAssetAtPath<Shader>(q.slot0.path);
   Need(slot0!=null&&mats[0].shader==slot0&&Identity(slot0,q.slot0.guid,q.slot0.file_id)&&slot0.name==q.slot0.name&&slot0.GetPropertyCount()==16&&!ShaderUtil.ShaderHasError(slot0));
   r.tracked_asset_bytes_exact=Tracked(q,project,b);''')
    p.write_text(s)
    p=ed/"Wm01SceneBundleProbe.cs";s=p.read_text()
    rep(' [Serializable] public class FilterPacket',' [Serializable] public class Slot0Packet {public int schema_version;public string candidate_sha256;public RaftGT.Rank2BundleCompilerFilter.FilterPass[] filter_passes;}\n [Serializable] public class FilterPacket')
    rep('   public Wm01IntegratedOriginalFilter.Entry[] compiler_rows;','   public Wm01IntegratedOriginalFilter.Entry[] compiler_rows;public RaftGT.Rank2BundleCompilerFilter.SafeRow[] slot0_compiler_rows;')
    rep('&&(mats[1].shader==candidate)==b);','&&mats[1].shader==candidate);')
    rep('Need(dep.Contains(q.candidate.path)==b);','Need(dep.Contains(q.candidate.path)&&dep.Contains(q.slot0.path));')
    rep('     if(b)Wm01IntegratedOriginalFilter.Begin(candidate,packet.lanes);','''     var slot0=AssetDatabase.LoadAssetAtPath<Shader>(q.slot0.path);
     Need(slot0!=null&&mats[0].shader==slot0&&slot0.GetPropertyCount()==16&&slot0.name==q.slot0.name);
     string slot0Path=Path.Combine(root,"slot0-engine.json");
     Need(Hash(slot0Path)==q.slot0.engine_sha256);
     var slot0Packet=JsonUtility.FromJson<Slot0Packet>(File.ReadAllText(slot0Path));
     Need(slot0Packet.schema_version==2&&slot0Packet.candidate_sha256==q.slot0.b_sha256&&slot0Packet.filter_passes.Length==4);
     Wm01IntegratedOriginalFilter.Begin(candidate,packet.lanes);
     if(b)RaftGT.Rank2BundleCompilerFilter.Begin(slot0,slot0Packet.filter_passes);''')
    rep('}finally{a.compiler_rows=b?Wm01IntegratedOriginalFilter.End():new Wm01IntegratedOriginalFilter.Entry[0];}','}finally{a.compiler_rows=Wm01IntegratedOriginalFilter.End();a.slot0_compiler_rows=b?RaftGT.Rank2BundleCompilerFilter.End():new RaftGT.Rank2BundleCompilerFilter.SafeRow[0];}')
    p.write_text(s)
    filterpath=Path("tools/gt_distinct_rank_android_bundle/Rank2BundleCompilerFilter.cs")
    raw=filterpath.read_bytes();need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="99915fd3d5272b27d95e595f7d2c6b2d9d677f6d")
    (ed/filterpath.name).write_bytes(raw)
def slot0_tree(path):
    import UnityPy
    objects=list(UnityPy.load(str(path)).objects);need(0<len(objects)<=5000);r=bundles.Resolver(objects)
    mr,=[x for x in objects if x.type.name=="MeshRenderer"]
    mats=[r.ptr(mr,p,"Material") for p in mr.read_typetree()["m_Materials"]];need(len(mats)==3)
    sh=r.ptr(mats[0],mats[0].read_typetree()["m_Shader"],"Shader");need(sh is not None)
    return sh.read_typetree()
def tree_sig(t):
    # Compare compiled program bytes and parsed topology; no bundle PathID guess.
    return t["m_ParsedForm"],[(p,records(s)) for p,s in decoded_platforms(t)]
def verify_slot0(t,q,decoder,o):
    raw=(ROOT/"slot0-B.shader").read_bytes();source=load(ROOT/"slot0-source.json");engine=load(ROOT/"slot0-engine.json")
    need(sha(raw)==q["slot0"]["b_sha256"]==engine["candidate_sha256"] and sha((ROOT/"slot0-engine.json").read_bytes())==q["slot0"]["engine_sha256"])
    need(engine==distinct.bundle.bind(source,raw,engine["passes"]))
    z=t["m_ParsedForm"];need(z["m_Name"]==q["slot0"]["name"] and len(z["m_PropInfo"]["m_Props"])==16 and list(t["platforms"])==[18])
    (platform,segments),=list(decoded_platforms(t));need(platform==18);entries=records(segments)
    keys=distinct.bundle.route_sets(engine["passes"])
    o.update(distinct.serialized_census.observe(z,entries,source,engine["filter_passes"],decoder));distinct.checked_census(o)
    expected=distinct.serialized_admission.exact_serialized_keys(source,keys,engine["filter_passes"])
    o.update(distinct.bundle.bundlecheck.verify_routes(z,entries,expected,decoder,distinct.COUNTS,strict_engine=True))
    need(o["vertex_routes_by_pass"]==o["fragment_routes_by_pass"]==[8,13,8,4])
    original=dict(zip(source["keyword_names"],source["keyword_flags"],strict=True));actual=dict(zip(z["m_KeywordNames"],z["m_KeywordFlags"],strict=True))
    used=set().union(*(set().union(*k) for k in expected));need(used<=original.keys() and used<=actual.keys() and all(original[n]==actual[n] for n in used))
    o.update(slot0_all33_routes_verified=True,slot0_used_keyword_flags_exact=True,slot0_source_bound_binary=True)
def verify_bundles(a):
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False,android_runtime_draw_verified=False)
    try:
        history();s=load(a.import_receipt);st=load(a.stage_receipt)
        need(s["status"]=="OBSERVED_TRACED_RENDERER_SUBSET_EDITOR_IMPORT_ABA" and s["rollback_bytes_exact"] is True and st["slot0_source_binding_prepared"] is True and st["source_owners_rehashed"] is True and st["slot0_original_dummy_marker_observed"] is True)
        q=load(ROOT/"input.json");b=load(ROOT/"scene-bundle-build.json")
        need(q["run_id"]==b["run_id"]==a.run_id and b["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and b["complete"] is True and [x["name"] for x in b["arms"]]==list(NAMES))
        need(all(x["built"] and x["manifest_no_external_bundles"] and x["tracked_before"] and x["tracked_after"] and x["compiler_errors"]==x["unexpected_dependencies"]==0 for x in b["arms"]))
        need(all(x["shader_names"]==b["arms"][0]["shader_names"] for x in b["arms"]) and b["arms"][0]["shader_names"]==[q["slot0"]["name"],"Hidden/WM01/IntegratedOriginalRoutes","Hidden/WM01/IntegratedOriginalRoutes"])
        need(all(m["a_sha256"]==m["b_sha256"] for m in q["materials"]))
        o["editor_scene_bundles_built"]=3;o["arms"]=[];measured=[];trees=[];catalogs=[]
        packet=load(tx.P/"input.json");import UnityPy
        p=tx.P;data=(p/"bundle"/"wm01-integrated-original").read_bytes();need(sha(data)==load(p/"build.json")["bundle_sha256"] and packet["run_id"]==a.run_id)
        env=UnityPy.load(data);owner,=[x for x in env.objects if x.type.name=="AssetBundle"]
        refs=bundles.serialized_container(owner,owner.read_typetree(),{"wm01_integrated_shader":"Shader","wm01_integrated_material":"Material"},{})
        ref=bundles.catalog(refs["wm01_integrated_shader"].read_typetree(),packet,a.decoder);need(len(ref)==524 and all(x is not None for x in ref.values()))
        for i,n in enumerate(NAMES):
            o["phase"]="binary_arm_"+n;row={"name":n};o["arms"].append(row)
            path=ROOT/"scene-bundles"/n/"wm01-traced-scene"
            # All arms retain the previously restored slots1/2. Ordinal 1
            # selects the established candidate check rather than engine case.
            z,sh=bundles.read_arm(path,q,b["arms"][i],1,row);measured.append(z)
            need(sh is not None and row["binary_slot_gate"] is True)
            cat=bundles.catalog(sh,packet,a.decoder);catalogs.append(cat)
            row["slot12_pair_hashes_exact"]=sum(ref[k]==cat[k] for k in set(ref)&set(cat));need(cat==ref)
            t=slot0_tree(path);trees.append(t);need(t["m_ParsedForm"]["m_Name"]==q["slot0"]["name"])
        o["phase"]="binary_ABA_comparison";o["rollback_binary_graph_exact"]=measured[0]==measured[2]
        o.update(mesh_geometry_fields_exact_across_arms=all(x["mesh"]==measured[0]["mesh"] for x in measured),texture_payloads_exact_across_arms=all(x["textures"]==measured[0]["textures"] for x in measured),numeric_materials_exact_across_arms=all(x["numeric"]==measured[0]["numeric"] for x in measured),hierarchy_exact_across_arms=all(x["chain"]==measured[0]["chain"] for x in measured))
        need(all(o[k] for k in ("rollback_binary_graph_exact","mesh_geometry_fields_exact_across_arms","texture_payloads_exact_across_arms","numeric_materials_exact_across_arms","hierarchy_exact_across_arms")))
        o.update(slot12_candidate_catalog_all_arms_exact=True,candidate_scene_pair_hashes_exact=524,slot0_compiled_rollback_exact=tree_sig(trees[0])==tree_sig(trees[2]),slot0_compiled_body_changed=tree_sig(trees[0])!=tree_sig(trees[1]))
        need(o["slot0_compiled_rollback_exact"] and o["slot0_compiled_body_changed"])
        o["phase"]="slot0_distinct_source_routes";verify_slot0(trees[1],q,a.decoder,o)
        o.update(status=STATUS,phase="complete",slot0_shader_body_only_transaction_verified=True,slot0_original_meta_and_material_identity_preserved=True,android_scene_bundle_binary_verified=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in distinct.SAFE else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SLOT0_SCENE_BUNDLE_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2
def prepare(a):
    history();q=load(ROOT/"input.json");b=load(ROOT/"scene-bundle-build.json");v=load(a.bundle_verify)
    need(v["status"]==STATUS and v["slot0_all33_routes_verified"] is True and v["slot12_candidate_catalog_all_arms_exact"] is True and v["slot0_shader_body_only_transaction_verified"] is True)
    need(q["run_id"]==b["run_id"]==a.run_id and b["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and b["complete"] is True)
    runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
    z,_=bundles.read_arm(ROOT/"scene-bundles/A/wm01-traced-scene",q,b["arms"][0],1,{})
    texkeys=[(x["guid"],x["file_id"]) for x in q["textures"]];need(len(set(texkeys))==10 and set(texkeys)==set(z["textures"]))
    tex=[dict(width=w,height=h,mips=m,format=f) for w,h,m,f,_,_ in (z["textures"][k] for k in texkeys)]
    mats=[dict(ordinal=x["ordinal"],keywords=x["keywords"],slots=[dict(name=s["name"],texture=texkeys.index((s["guid"],s["file_id"])) if s["file_id"] else -1,scale=s["scale"],offset=s["offset"]) for s in x["slots"]]) for x in q["materials"]]
    need(sum(len(x["slots"]) for x in mats)==27 and not a.guest.exists());a.guest.mkdir(mode=0o700)
    arms=[]
    for n,f,info in zip(NAMES,runtime.FILES,b["arms"],strict=True):
        src=ROOT/"scene-bundles"/n/"wm01-traced-scene";p=a.guest/f
        need(info["name"]==n and sha(src.read_bytes())==info["sha256"]);shutil.copyfile(src,p);need(sha(p.read_bytes())==info["sha256"])
        arms.append(dict(name=n,file=f,sha256=info["sha256"],shaders=info["shader_names"]))
    need(all(x["shaders"]==arms[0]["shaders"] for x in arms))
    (a.guest/"input.json").write_text(json.dumps(dict(run_id=a.run_id,scene=q["scene"],layer=q["layer"],world=q["world"],arms=arms,materials=mats,textures=tex),sort_keys=True)+"\n")
    print("WM01_SLOT0_GUEST_STAGE=PASS bundles=3 slot12_frozen=true slot0_body_only=true")
def verify_runtime(a):
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,full_original_scene_import_verified=False,original_payload_exported=False,original_lighting_verified=False,XAPK=False,android_runtime_draw_verified=False)
    try:
        history();build=runtime.build_gate(a.build,a.thread,a.run_id,a.apk)
        v=load(a.bundle_verify);need(v["status"]==STATUS and v["slot0_all33_routes_verified"] is True and v["slot12_candidate_catalog_all_arms_exact"] is True)
        q=load(a.guest/"input.json");r=load(a.guest/"receipt.json");o["phase"]="actual_guest_receipt"
        o.update(actual_receipt_status=r.get("status") if r.get("status") in ("OBSERVED","INCONCLUSIVE") else "unknown",guest_failure_category=r.get("failure_category") if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException") else None,arms=[mask.safe_arm(x) for x in r.get("arms",[])[:3]])
        g=load(a.guest/"guest-safe.json");d=load(a.guest/"boot-diagnostic-safe.json")
        o.update(clean_exit=g["clean_exit"] is True,four_input_byte_comparisons=g["four_input_byte_comparisons"] is True,layer_disabled_exact=g["layer_disabled_exact"] is True)
        need(g["run_id"]==q["run_id"]==r["run_id"]==a.run_id and g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["requested_gpu"]=="lavapipe" and g["android_api"]==30 and g["process_exit_observed"] is True and g["clean_exit"] is True and g["four_input_byte_comparisons"] is True and g["layer_disabled_exact"] is True)
        need(r["input_sha256"]==sha((a.guest/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["unity_version"]=="2021.3.45f2" and r["guest_api"]==30 and r["backend"]=="Vulkan" and r["device_family"]=="lavapipe" and r["graphics_multi_threaded"] is False and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True)
        need(r["width"]==r["height"]==mask.SIZE and [x["name"] for x in r["arms"]]==list(NAMES))
        for x in r["arms"]:need(all(x[k] is True for k in mask.FLAGS) and x["shader_names_exact"]==x["shader_supported_rows"]==x["keyword_rows_exact"]==3 and x["hierarchy_depth"]==5 and x["exposed_slot_rows"]==x["uv_exact"]==27 and x["nonnull_exact"]==x["texture_partition"]==x["texture_shapes_exact"]==10 and x["null_exact"]==17)
        need(g["raster_pulled"] is True)
        o["phase"]="private_mask_raster";rows=mask.masks_measure(r["arms"],(a.guest/"traced-raster.rgba").read_bytes())
        o["views"]=rows
        o["slot12_isolated_frames_unchanged"]=all(all(x["mask_candidate_changes"][m]["changed_pixels"]==0 for m in (2,4,6)) for x in rows)
        o["slot0_visible_views"]=sum(x["arms"][1]["masks"][1]["contribution"]>0 for x in rows)
        o["slot0_chromatic_views"]=sum(x["arms"][1]["masks"][1]["chromatic"]>0 for x in rows)
        o["slot0_exact_white_reduction_by_view"]=[x["arms"][0]["masks"][1]["exact_white"]-x["arms"][1]["masks"][1]["exact_white"] for x in rows]
        o["full_exact_white_reduction_by_view"]=[x["arms"][0]["masks"][7]["exact_white"]-x["arms"][1]["masks"][7]["exact_white"] for x in rows]
        o.update(status="OBSERVED_TRACED_SLOT0_SOURCE_ANDROID_RASTER_ABA",phase="complete",actual_backend="Vulkan",guest_api=30,private_raster_frames_exact=mask.COUNT,all_masks_repeat_and_rollback_exact=True,zero_mask_clear_exact=True,all_material_bindings_exact=True,android_runtime_draw_verified=all(x["arms"][1]["masks"][7]["contribution"]>0 for x in rows),actual_engine_selected_module_pairs_verified=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SLOT0_SCENE_RUNTIME_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_TRACED_SLOT0_SOURCE_ANDROID_RASTER_ABA" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_editor_stage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"Assets/Editor").mkdir(parents=True);stage_editor(p)
            s=(p/"Assets/Editor/Wm01SceneImportProbe.cs").read_text()
            self.assertIn('b?"slot0-B.shader":"slot0-A.shader"',s)
            self.assertNotIn('File.Copy(src,Join(project,m.path),true)',s)
            b=(p/"Assets/Editor/Wm01SceneBundleProbe.cs").read_text()
            self.assertIn('if(b)RaftGT.Rank2BundleCompilerFilter.Begin',b)
            self.assertIn('Wm01IntegratedOriginalFilter.Begin(candidate,packet.lanes);',b)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage-subset","stage-editor","verify-bundles","prepare","verify-runtime"))
    for n in ("manifest","out","tool","candidate","verify","project","stage-receipt","import-receipt","decoder","bundle-verify","build","thread","apk","guest"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="stage-subset":return stage_subset(a)
    if a.mode=="stage-editor":stage_editor(a.project);return 0
    if a.mode=="verify-bundles":return verify_bundles(a)
    if a.mode=="prepare":prepare(a);return 0
    return verify_runtime(a)
if __name__=="__main__":raise SystemExit(main())
