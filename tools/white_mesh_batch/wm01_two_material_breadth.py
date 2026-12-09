"""One authenticated export and one candidate; two distinct material packets.

Only sample0 and sample2, one ready scene each, isolated private editor projects.
Never alter original source, previously proven sample3, or production assets.
"""
import argparse,json,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_new_material_shader_transaction as aba
from tools.white_mesh_batch import wm01_new_material_normal_layout_gate as normal
from tools.white_mesh_batch import wm01_pixel_exact_cohort_scene_readiness as ready
from tools.white_mesh_batch import wm01_vertex_dimension_baseline as dimension
from tools.white_mesh_batch import wm01_vertex_layout_contract as layout
from tools.white_mesh_batch import wm01_vertex_layout_observation as observer
from scripts import gt_verify_original_mesh_export as geo

tx=aba.tx;full=aba.full;baseline=aba.baseline;need=aba.need;load=aba.load;sha=aba.sha
ROOT=Path("wm01-breadth-private")
SAMPLES=(0,2)
STATUS="OBSERVED_WM01_DISTINCT_MATERIAL_LAYOUT_ABA"

def history():
    aba.history();normal.history()
    a=load(Path("clients/WHITE_MESH/actual-48138937473.json"));q=a["observation"]
    need([q[f"new_scene_sample{i}_ready_candidates"] for i in range(4)]==[1,0,1,3])
    p=load(Path("clients/WHITE_MESH/actual-48166512587-attempt2.json"));z=p["observation"]
    need((p["run_id"],p["attempt"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48166512587,2,147843317448,"6882fd019d4bbd8323ac150f536eabf8808e88df","success",115))
    need(p["stage"]["sample_index"]==3 and p["stage"]["source_rehash_gate_passed"] and p["bundle_verify"]["same_run_semantic_layout_bundles"]==9)
    need(z["status"]=="OBSERVED_THREE_NEW_MATERIAL_CASE_SELECTED_ROUTE_CENSUS" and z["conservative_white_to_chromatic_positions"]==243 and z["android_layout_observations"]==36 and z["catalog_matched_candidate_views"]==6)
    need(z["white_mesh_repair_verified"] is z["game_runtime"] is z["XAPK"] is False)

def target(i):
    need(type(i) is int and i in SAMPLES)
    return ROOT/f"sample{i}"

def packet_shape(p,i,prepared=False):
    need(type(i) is int and (i in SAMPLES or (i in (1,4) and p.get("high_use_restored_scene") is True)) and type(p["breadth_sample_index"]) is int and p["breadth_sample_index"]==i)
    if i==1:need(p.get("high_use_source_slots")==5695 and p.get("high_use_history_run")==48202610021)
    elif i==4:need(p.get("high_use_source_slots")==5994 and p.get("high_use_history_run")==48216467913 and p.get("high_use_mesh_resource_restored") is True)
    else:need("high_use_restored_scene" not in p and "high_use_mesh_resource_restored" not in p)
    need(len(p["scenes"])==1 and p["scenes"][0]["case_index"]==0 and len(p["material"]["slots"])==9)
    ts=p["textures"];need(1<=len(ts)<=8 and len({x["guid"] for x in ts})==len(ts))
    need(len({x["address"] for x in ts})==len(ts) and all(x["file_id"]==2800000 for x in ts))
    non=[x for x in p["material"]["slots"] if x["file_id"]]
    need(len(non)==len(ts) and {x["guid"] for x in non}=={x["guid"] for x in ts})
    need(all(x["file_id"]==2800000 for x in non))
    need(len(p["files"])==6+2*len(ts)+2*int(prepared) and len({x["path"] for x in p["files"]})==len(p["files"]))
    need(("candidate" in p)==prepared)
    return len(ts)

def pair_packets(packets):
    need(set(packets)==set(SAMPLES))
    a,b=[packets[i] for i in SAMPLES]
    for i in SAMPLES:packet_shape(packets[i],i)
    need(a["run_id"]==b["run_id"] and a["export_instance"]==b["export_instance"])
    need(a["material"]["guid"]!=b["material"]["guid"] and a["material"]["path"]!=b["material"]["path"])
    need(a["material"]["source_shader"]==b["material"]["source_shader"] and a["material"]["source_shader_sha256"]==b["material"]["source_shader_sha256"])
    need(a["scenes"][0]["scene_guid"]!=b["scenes"][0]["scene_guid"])

def capture(cfg,source,chosen,project,w,t,key,matches,hits,stats,details,progress,full_stage):
    scope=ready.scope;gap=ready.hierarchy
    plan=load(tx.ROOT/"plan.json");snap=tx.transfer.inventory(project)
    need(plan["run_id"]==cfg.run_id and not ROOT.exists() and not aba.ROOT.exists() and not aba.P.exists())
    need(plan["inventory_sha"]==sha(json.dumps([snap[0],sorted(snap[1])],sort_keys=True,separators=(",",":")).encode()))
    idx=tx.transfer.meta_index(project,*snap);occupied=set(idx);fresh=set();packets={};source_materials=set()
    ROOT.mkdir(mode=0o700)
    def packet(i,group,mk,material,q,orig,h,c,raw,ego,rr,ff,mm,ix,matptr,project):
        if i not in SAMPLES:return
        progress.update(phase="capture_distinct_material",breadth_sample_index=i)
        need(i not in packets and mk not in source_materials and group==0 and baseline.zero_only(gap.classify(orig,h,c)) and ready.packet_ready(q,"signed_zero_only"))
        need(len(matptr)==1 and matptr.get(mk)==details["exact"][mk])
        fid,g,k=matptr[mk];need(fid==2100000 and g in ix)
        root=target(i);root.mkdir(mode=0o700);payload=root/"payload";payload.mkdir(mode=0o700)
        files={};textures={}
        path=ix[g][0];rel=scope.scene.stage.copy_asset(project,payload,path,g,files)
        raw_mat=path.read_bytes();n,typed=tx.selective.material_body(raw_mat);need(n==fid)
        slots=scope.scene.stage.slot_packet(typed,g);need(len(slots)==9)
        nonnull=[x for x in slots if x["file_id"]]
        need(1<=len(nonnull)<=8 and len({x["guid"] for x in nonnull})==len(nonnull)==material["distinct_nonnull_textures"])
        shader=typed["m_Shader"];sp=(shader["fileID"],shader["guid"],str(shader["type"]))
        src=source.resolve(mk[0],source.obj(mk,"Material").read_typetree(check_read=False)["m_Shader"]);need(src==key)
        tr=tx.join.inspect_targets(w,{(48,*src)})[(48,*src)]
        need(tr[0]["classification"]=="engine_redirect" and tuple(tr[1])==sp)
        for x in nonnull:
            tg=x["guid"];need(x["file_id"]==2800000 and tg in idx and not idx[tg][1] and tg not in textures)
            pp=tx.transfer.path(project,idx[tg][0]);need(pp.suffix.lower()==".png")
            tp=scope.scene.stage.copy_asset(project,payload,pp,tg,files)
            textures[tg]=dict(path=tp,guid=tg,file_id=2800000,address=f"wm01_fifth_tex_{len(textures)}")
        kw=sorted(scope.graph.keywords(typed));need(tuple(kw)==matches[mk]==details["known_ordered"][0][2])
        m=dict(path=rel,guid=g,file_id=fid,address="wm01_fifth_material",sha256=sha(raw_mat),shader_file_id=sp[0],shader_guid=sp[1],shader_type=sp[2],source_shader=list(src),source_shader_sha256=sha(source.obj(src,"Shader").get_raw_data()),keywords=kw,slots=slots)
        mesh=scope.scene.stage.copy_asset(project,payload,ix[mm[0]][0],mm[0],files)
        geometry=geo.export_geometry(payload/mesh,mm[1]);need(len(geometry)==10 and geometry["vertex_count"]==q["source_vertices"] and len(geometry["submesh_ranges"])==1)
        sg=sha(("wm01-breadth-scene:"+cfg.run_id+":"+str(i)+":"+rr[0]+":"+str(rr[1])).encode())[:32]
        need(sg not in occupied|fresh|set(baseline.RESERVED_META_GUIDS));fresh.add(sg)
        scene=f"Assets/Wm01BreadthSample{i}.unity";need(scene not in snap[0] and scene+".meta" not in snap[0])
        for name,data in ((scene,raw),(scene+".meta",("fileFormatVersion: 2\nguid: "+sg+"\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())):
            dst=payload/name;need(not dst.exists() and name not in files);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data);files[name]=sha(data)
        world=scope.hier.draw.world([(True,"",v) for v in orig["chain"]])
        row=dict(case_index=0,scene=scene,scene_guid=sg,renderer_id=rr[1],filter_id=ff[1],go_id=ego[1],layer=orig["layer"],chain=baseline.prior.chain_spec([(True,v) for v in orig["chain"]]),world=world,mesh=dict(path=mesh,guid=mm[0],file_id=mm[1]),vertex_count=geometry["vertex_count"],index_count=geometry["submesh_ranges"][0][1],retained_documents=q["reduced_document_count"])
        data=dict(run_id=cfg.run_id,export_instance=plan["export_instance"],breadth_sample_index=i,files=[dict(path=k,sha256=v) for k,v in sorted(files.items())],material=m,textures=list(textures.values()),scenes=[row])
        packet_shape(data,i);need(sum((payload/f["path"]).stat().st_size for f in data["files"])<=512*1024**2)
        (root/"input.json").write_text(json.dumps(data,sort_keys=True)+"\n")
        packets[i]=data;source_materials.add(mk)
    result=ready.inspect(project,w,t,key,matches,hits,stats,details,progress,ready_packet_hook=packet)
    need([result[f"new_scene_sample{i}_ready_candidates"] for i in range(4)]==[1,0,1,3])
    pair_packets(packets);need(len(source_materials)==len(fresh)==2 and tx.transfer.inventory(project)==snap)
    progress["phase"]="shared_source_shader_reconstruction"
    known=details["known_ordered"];need(len(known)==5 and all(r[1]==key and r[0] in details["exact"] for r in known))
    digest=sha(source.obj(key,"Shader").get_raw_data())
    need(all(p["material"]["source_shader"]==list(key) and p["material"]["source_shader_sha256"]==digest for p in packets.values()))
    full.routes.route_measure(source,[(k,s,kw,True) for k,s,kw in known],program_hook=lambda *args:full.prepare(*args,full_stage))
    need(full_stage.get("full_candidate_keys")==564 and tx.transfer.inventory(project)==snap)
    raw=(aba.P/"candidate.shader").read_bytes();candidate=load(aba.P/"input.json");need(sha(raw)==candidate["sha256"]);aba.route.route_specs(candidate)
    guid=sha(("wm01-new-material-aba-v1:"+digest+":"+sha(raw)).encode())[:32];rel="Assets/Wm01NewMaterialRecovered.shader"
    paths={k.casefold() for k in (*snap[0],*snap[1])}
    need(guid not in occupied|fresh|set(baseline.RESERVED_META_GUIDS) and rel.casefold() not in paths and (rel+".meta").casefold() not in paths)
    for i,p in packets.items():
        root=target(i);need(guid.encode() not in (root/"payload"/p["material"]["path"]).read_bytes().lower())
        b=dict(run_id=cfg.run_id,source=dict(owner=key[0],path_id=key[1],raw_sha256=digest),candidate_sha256=sha(raw),scene_input_sha256=sha((root/"input.json").read_bytes()),guid=guid,path=rel,namespace_screened=True)
        (root/"candidate-binding-private.json").write_text(json.dumps(b,sort_keys=True)+"\n")
    return dict(result,breadth_packets=2,breadth_sample_indices=list(SAMPLES),breadth_source_materials_distinct=True,breadth_shared_shader_identity_exact=True,breadth_candidate_reconstructions=1,breadth_rows=[dict(sample_index=i,scenes=1,textures=len(packets[i]["textures"]),private_files=len(packets[i]["files"]),bump_nonnull=next(x["file_id"] for x in packets[i]["material"]["slots"] if x["name"]=="_BumpMap")!=0) for i in SAMPLES])

def split_breadth_metadata(result):
    # The inherited census intentionally merges only scalar counts/metadata.
    # Keep these two bounded lists separate until source observation succeeds.
    need(type(result) is dict and result.get("breadth_packets")==2)
    indices=result["breadth_sample_indices"];rows=result["breadth_rows"]
    need(type(indices) is list and all(type(i) is int for i in indices) and indices==list(SAMPLES))
    need(type(rows) is list and len(rows)==2)
    for i,row in zip(SAMPLES,rows,strict=True):
        need(type(row) is dict and set(row)=={"sample_index","scenes","textures","private_files","bump_nonnull"})
        need(type(row["sample_index"]) is int and row["sample_index"]==i and type(row["scenes"]) is int and row["scenes"]==1)
        n=row["textures"];need(type(n) is int and 1<=n<=8 and type(row["private_files"]) is int and row["private_files"]==6+2*n)
        need(type(row["bump_nonnull"]) is bool)
    private=dict(breadth_sample_indices=list(indices),breadth_rows=[dict(row) for row in rows])
    scalars={k:v for k,v in result.items() if k not in private}
    need(all(type(k) is str and type(v) in (int,bool,str) for k,v in scalars.items()))
    return scalars,private

def stage(a,o):
    history();old=tx.identity_plan;captured={};full_stage={};metadata={}
    def hook(cfg,source,chosen):
        base=old(cfg,source,chosen)
        def inspect(*args):
            need(not metadata)
            scalars,side=split_breadth_metadata(capture(cfg,source,chosen,*args,full_stage))
            metadata.update(side)
            return scalars
        observed=ready.census.observe(source,chosen,o,inspect)
        need(set(metadata)=={"breadth_sample_indices","breadth_rows"} and not set(observed)&set(metadata))
        captured.update(observed,**metadata);o["phase"]="inherited_source_rehash";return base
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["breadth_packets"]==2 and captured["breadth_shared_shader_identity_exact"] and captured["breadth_candidate_reconstructions"]==1)
        p=load(aba.P/"input.json");p["run_id"]=a.run_id;(aba.P/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
        full_stage.update(status="PREPARED_FIFTH_FULL_UNITY_IMPORT",phase="complete",source_rehash_gate_passed=True,run_id=a.run_id)
        a.out.with_name("full-stage.json").write_text(json.dumps(full_stage,sort_keys=True)+"\n")
        for row in captured["breadth_rows"]:
            s=dict(row,status="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_SOURCE",phase="complete",run_id=a.run_id,source_rehash_gate_passed=True,same_instance_source_shader_bound=True,candidate_keys=564,namespace_screened=True)
            a.out.with_name(f'sample{row["sample_index"]}-source.json').write_text(json.dumps(s,sort_keys=True)+"\n")
        o.update(captured,status="PREPARED_WM01_TWO_DISTINCT_MATERIALS",phase="complete",source_rehash_gate_passed=True)
    finally:tx.identity_plan=old

def editor_source(s):
    s=normal.editor_source(s)
    for a,b in (("p.scenes.Length==3","p.scenes.Length==1"),("Need(arm.scenes.Count==3)","Need(arm.scenes.Count==1)")):
        need(s.count(a)==1);s=s.replace(a,b)
    return s

def extend_player(s):
    # Null normal slot is a legitimate source state. Preserve every other
    # material/texture check; never bind a fabricated default normal texture.
    s=normal.extend_player(s)
    start='   var bump=input.materials[0].slots.Single(s=>s.name=="_BumpMap");'
    end='   Need(arm.shader_names_exact==1&&arm.shader_supported_rows==1);'
    need(s.count(start)==s.count(end)==1 and "bump_null_exact" not in s)
    a=s.index(start);b=s.index(end,a)
    old=s[a:b]
    need('Need(bump.texture>=0&&bump.texture<input.textures.Length);' in old and 'arm.bump_exposed=m0.HasProperty("_BumpMap");Need(arm.bump_exposed);' in old)
    # Keep the entire proven nonnull branch byte-for-byte except indentation.
    new='   var bumpSlot=input.materials[0].slots.Single(s=>s.name=="_BumpMap");\n   if(bumpSlot.texture<0){\n     Need(bumpSlot.texture==-1&&!input.normal_native);arm.bump_exposed=mats[0].HasProperty("_BumpMap");Need(arm.bump_exposed);arm.bump_null_exact=mats[0].GetTexture("_BumpMap")==null;Need(arm.bump_null_exact);\n   }else{\n'+old+'   }\n'
    s=s[:a]+new+s[b:]
    a='public LayoutObs layout_before,layout_after;'
    need(s.count(a)==1);return s.replace(a,a+'public bool bump_null_exact;')

def guest_arm(x,p,depth):
    from tools.white_mesh_batch import wm01_astc_shader_factorial_runtime as factor
    bump=next(s for s in p["materials"][0]["slots"] if s["name"]=="_BumpMap")
    need(p["normal_native"] is False)
    if bump["texture"]>=0:
        need(x["bump_null_exact"] is False);factor.guest_arm(x,p,depth);return
    need(bump["texture"]==-1 and x["bump_null_exact"] is True and x["bump_texture_shape_exact"] is False and x["bump_exposed"] is True)
    need(x["name"]==p["name"] and factor.prior_scene.admit_scene_state(x) and all(x[k] is True for k in factor.runtime.ARM_FLAGS))
    need(x["hierarchy_depth"]==depth and x["shader_names_exact"]==x["shader_supported_rows"]==x["keyword_rows_exact"]==1)
    slots=p["materials"][0]["slots"];nonnull=sum(s["texture"]>=0 for s in slots)
    need(len(slots)==x["exposed_slot_rows"]==x["uv_exact"]==9 and x["nonnull_exact"]==x["texture_partition"]==x["texture_shapes_exact"]==nonnull==len(p["textures"]) and x["null_exact"]==9-nonnull)
    need(x["bump_native_expected"] is x["native_bump_exact"] is x["bump_sampler_exact"] is False)

def prepare(a,o):
    history();p=load(aba.ROOT/"input.json");packet_shape(p,a.sample_index)
    s=load(a.source);need(s["run_id"]==p["run_id"]==a.run_id and s["sample_index"]==a.sample_index)
    aba.prepare(a,o,expected_cases=1)
    packet_shape(load(aba.ROOT/"input.json"),a.sample_index,True)

def private_layout(p,q,z,arm):
    path=aba.ROOT/"arms"/arm["name"]/"scenes"/f'case{q["case_index"]}'/"wm01-fifth-scene"
    need(q["case_index"]==z["case_index"] and q["case_index"] in range(3) and z["mesh_exact"] and z["anchors_exact"] and z["geometry_counts_exact"] and z["built"] and z["phase"]=="complete")
    objects,res=baseline.open_bundle(path,z)
    ff=[x for x in objects if x.type.name=="MeshFilter"];need(len(ff)==1)
    mf=ff[0];mesh=res.ptr(mf,mf.read_typetree()["m_Mesh"],"Mesh")
    src=aba.ROOT/"payload"/q["mesh"]["path"];fid=q["mesh"]["file_id"]
    expected=geo.export_geometry(src,fid);actual=aba.binary.mesh_geometry(mesh)
    raw,other=dimension.vertex_buffers(src,fid,mesh,expected,actual)
    diff,zeros=geo.compare_geometry(expected,actual);need(zeros==0 and set(expected)==set(actual)==normal.FIELDS)
    report=z["vertex_layout"]
    if diff:
        projection,proof=normal.geometry(expected,actual,raw,other,report)
        return projection,dict(mode="OBSERVED_NORMAL_ENCODING_ONLY",raw_fields_exact=9,raw_descriptor_exact=False,editor_meshdata_exact=True,vertex_index_buffers_exact=True)
    projection=layout.projection(expected["vertex_count"],expected["vertex_channels"],raw)
    need(expected["vertex_channels"]==actual["vertex_channels"] and raw==other and report["acquisition"]=="editor_mesh_utility")
    need(observer.compare_private_report(projection,report)["reported_mesh_layout_exact"])
    return projection,dict(mode="RAW_GEOMETRY_EXACT",raw_fields_exact=10,raw_descriptor_exact=True,editor_meshdata_exact=True,vertex_index_buffers_exact=True)

def gate(q,run,p):
    i=p["breadth_sample_index"];n=packet_shape(p,i,True)
    need(q["status"]==STATUS and q["phase"]=="complete" and q["run_id"]==p["run_id"]==run and q["sample_index"]==i)
    need(q["actual_unity_scene_imports"]==q["android_scene_bundles"]==q["material_control_bundles"]==3 and q["candidate_scene_module_pairs_exact"]==q["candidate_control_module_pairs_exact"]==564 and q["material_slots_exact"]==27 and q["texture_payload_matches"]==3*n)
    need(q["local_vectors_numeric_exact"]==9*len(p["scenes"][0]["chain"]))
    need(all(q[k] is True for k in ("exact_rollback","all_texture_signatures_invariant","mesh_hierarchy_invariant","candidate_source_identity_exact","private_payload_unchanged","all_editor_meshdata_exact")))
    need(all(q[k] is False for k in ("actual_draw_capture_observed","actual_engine_selected_route_verified","game_runtime","physical_phone","production_modified","original_payload_exported","preserved_consumer_admitted_for_repair","XAPK")))
    need([x["arm"] for x in q["scene_checks"]]==list(aba.NAMES) and [x["arm"] for x in q["control_checks"]]==list(aba.NAMES))
    strict=q["strict_original_geometry_admitted"];need(type(strict) is bool)
    mode="RAW_GEOMETRY_EXACT" if strict else "OBSERVED_NORMAL_ENCODING_ONLY";fields=10 if strict else 9
    proof=dict(mode=mode,raw_fields_exact=fields,raw_descriptor_exact=strict,editor_meshdata_exact=True,vertex_index_buffers_exact=True)
    need(q["mesh_geometry_fields_exact"]==3*fields)
    for row in q["scene_checks"]:
        need(row["case_index"]==0 and row["geometry_fields_exact"]==fields and row["geometry_differing_fields"]==([] if strict else ["vertex_channels"]) and row["bind_pose_signed_zero_components"]==0 and row["layout_proof"]==proof)
        need(row["other_binary_checks_complete"] is row["shader_control_exact"] is True and row["texture_payload_signatures_exact"]==row["texture_payload_signatures_expected"]==n and row["local_vectors_exact"]==row["local_vectors_expected"]==3*len(p["scenes"][0]["chain"]))
    need(all(x["complete"] is True and x["texture_count"]==n for x in q["control_checks"]))

def verify(a,o):
    history();s=load(a.prepare);p=load(aba.ROOT/"input.json");r=load(aba.ROOT/"receipt.json")
    n=packet_shape(p,a.sample_index,True)
    need(s["status"]=="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_ABA" and s["run_id"]==p["run_id"]==r["run_id"]==a.run_id and s["sample_index"]==a.sample_index and s["scene_cases"]==1 and s["byte_exact_inverse"])
    o.update(editor_status=r["status"],editor_phase=r["phase"],editor_failure_category=r.get("failure_category"),phase="editor_receipt")
    need(r["input_sha256"]==sha((aba.ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["private_guard"] and r["vulkan_only"] and r["tracked_exact"] and r["rollback_bytes_exact"] and r["status"]=="OBSERVED" and r["phase"]=="complete" and int((aba.ROOT/"editor-exit-code").read_text())==0)
    for f in p["files"]:need(sha((aba.ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    packet,ref=aba.reference(a);need(p["candidate_lanes"]==packet["lanes"] and len(ref)==564)
    need([x["name"] for x in r["arms"]]==list(aba.NAMES))
    o.update(control_checks=[],scene_checks=[],phase="controls")
    controls=[];rows=[];proofs=[];projections=[]
    for arm in r["arms"]:
        name=arm["name"];need(arm["tracked_exact"] and len(arm["scenes"])==1)
        oracle=aba.control(p,arm,packet,ref,a.decoder);controls.append(oracle)
        o["control_checks"].append(dict(arm=name,complete=True,texture_count=len(oracle[0])))
    need(controls[0]==controls[2] and controls[0][0]==controls[1][0] and controls[0][1]!=controls[1][1])
    q=p["scenes"][0]
    for arm,oracle in zip(r["arms"],controls,strict=True):
        o["phase"]="scene_"+arm["name"]
        z=arm["scenes"][0];progress=dict(arm=arm["name"],case_index=0);o["scene_checks"].append(progress)
        row=aba.scene(p,q,z,arm,packet,ref,a.decoder,oracle,progress=progress)
        projection,proof=private_layout(p,q,z,arm);need(row["geometry_exact"] is proof["raw_descriptor_exact"])
        progress["layout_proof"]=proof;rows.append(row);proofs.append(proof);projections.append(projection)
    need(aba.invariant_case(rows) and proofs[0]==proofs[1]==proofs[2] and projections[0]==projections[1]==projections[2])
    strict=aba.exact_case(rows);need(strict is proofs[0]["raw_descriptor_exact"])
    o.update(status=STATUS,phase="complete",actual_unity_scene_imports=3,android_scene_bundles=3,material_control_bundles=3,candidate_scene_module_pairs_exact=564,candidate_control_module_pairs_exact=564,material_slots_exact=27,texture_payload_matches=3*n,local_vectors_numeric_exact=sum(x["local_vectors"] for x in rows),mesh_geometry_fields_exact=3*proofs[0]["raw_fields_exact"],strict_original_geometry_admitted=strict,all_editor_meshdata_exact=True,exact_rollback=True,all_texture_signatures_invariant=True,mesh_hierarchy_invariant=True,candidate_source_identity_exact=True,private_payload_unchanged=True,actual_draw_capture_observed=False,actual_engine_selected_route_verified=False)
    try:gate(o,a.run_id,p)
    except Exception:o.update(status="INCONCLUSIVE",phase="final_gate");raise

def summarize(cases):
    need(type(cases) is list and len(cases)<=2 and len({x["sample_index"] for x in cases})==len(cases) and all(x["sample_index"] in SAMPLES and len(x["views"])==2 for x in cases))
    views=[v for x in cases for v in x["views"]]
    good=[v for v in views if v["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION"]
    c=[v["coverage"] for v in views]
    return dict(verified_distinct_materials=len(cases),view_count=len(views),private_frames=48*len(cases),actual_scene_loads=3*len(cases),actual_exposed_slots_exact=27*len(cases),android_layout_observations=6*len(cases),strict_original_geometry_materials=sum(x["strict_original_geometry_admitted"] for x in cases),stable_contribution_mask_views=sum(z["dual_background_union_mask_equal"] for z in c),baseline_visible_views=sum(z["baseline_union"]>0 for z in c),candidate_visible_views=sum(z["candidate_union"]>0 for z in c),white_to_chromatic_positions=sum(z["baseline_white_to_candidate_chromatic_same_pixel"] for z in c),conservative_color_evidence_views=len(good),conservative_white_to_chromatic_positions=sum(v["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"] for v in good),white_to_black_positions=sum(z["baseline_white_to_candidate_black_same_pixel"] for z in c),white_to_unobserved_positions=sum(z["baseline_white_to_candidate_unobserved"] for z in c),candidate_magenta_like_positions=sum(v["candidate"]["magenta_like"] for v in views),actual_engine_selected_module_pairs_verified=False,white_mesh_repair_verified=False)

def aggregate(a,o):
    from tools.white_mesh_batch import wm01_new_material_shader_raster as raster
    history();s=load(a.safe/"breadth-source.json");f=load(a.safe/"full-verify.json")
    need(s["run_id"]==a.run_id and s["status"]=="PREPARED_WM01_TWO_DISTINCT_MATERIALS" and s["source_rehash_gate_passed"] and s["breadth_packets"]==2 and s["breadth_sample_indices"]==list(SAMPLES) and s["breadth_source_materials_distinct"] and s["breadth_shared_shader_identity_exact"] and s["breadth_candidate_reconstructions"]==1)
    need(f["status"]=="OBSERVED_FIFTH_FULL_UNITY_IMPORT" and f["candidate_bundle_verified"] and f["decoded_pairs"]==f["source_compatible_pairs"]==f["source_named_graph_exact_pairs"]==564)
    build=raster.runtime.build_gate(a.private/"build-diagnostic-safe.json",a.private/"threading-build-safe.json",a.run_id,Path("wm01-runtime-project/ProbeResults/diagnostic.apk"))
    cases=[];checks=[]
    for i in SAMPLES:
        row=dict(sample_index=i,complete=False,phase="bundle_receipt");checks.append(row)
        try:
            b=load(a.safe/f"sample{i}-verify.json");q=load(a.safe/f"sample{i}-raster.json")
            need(b["run_id"]==a.run_id and b["sample_index"]==q["sample_index"]==i and b["status"]==STATUS and b["phase"]=="complete" and b["all_editor_meshdata_exact"] and b["private_payload_unchanged"])
            need(q["status"]=="OBSERVED_NEW_MATERIAL_SHADER_ANDROID_RASTER_ABA" and q["phase"]=="complete" and q["case_index"]==0 and q["strict_original_geometry_admitted"] is b["strict_original_geometry_admitted"])
            need(q["backend"]=="Vulkan" and q["guest_api"]==30 and q["device_family"]=="lavapipe" and q["actual_scene_loads"]==3 and q["actual_exposed_slots_exact"]==27 and q["private_frames"]==48 and q["android_layout_observations"]==6 and q["android_mesh_api_layout_exact"] and q["android_raw_vertex_buffer_observed"] is False)
            need(all(q[k] is True for k in ("exact_repeat_rollback","all_bindings_stable","transport_clean_exit","transport_four_input_byte_comparisons","transport_raster_pulled")))
            need(all(q[k] is False for k in ("actual_engine_selected_module_pairs_verified","game_runtime","physical_phone","production_modified","original_payload_exported","white_mesh_repair_verified","XAPK")))
            row["phase"]="guest_receipt"
            root=a.private/f"breadth-sample{i}";p=load(root/"input.json");r=load(root/"receipt.json");g=load(root/"guest-safe.json");d=load(root/"boot-diagnostic-safe.json")
            need(p["breadth_sample_index"]==i and p["scene"]==f"Assets/Wm01BreadthSample{i}.unity" and p["run_id"]==r["run_id"]==g["run_id"]==a.run_id and r["case_index"]==p["case_index"]==0 and r["input_sha256"]==sha((root/"input.json").read_bytes()) and r["status"]=="OBSERVED" and r["phase"]=="complete")
            need(g["apk_sha256"]==d["apk_sha256"]==build["apk_sha256"] and d["exit"]==0 and g["clean_exit"] is g["process_exit_observed"] is g["four_input_byte_comparisons"] is g["layer_disabled_exact"] is g["raster_pulled"] is True)
            need(r["backend"]=="Vulkan" and r["guest_api"]==30 and r["device_family"]=="lavapipe" and r["android_player"] is r["linear"] is r["all_bundles_unloaded"] is True and r["graphics_multi_threaded"] is False)
            need([x["name"] for x in p["arms"]]==list(aba.NAMES) and [x["file"] for x in p["arms"]]==list(raster.FILES) and len(r["arms"])==3)
            for x,z in zip(r["arms"],p["arms"],strict=True):
                need(sha((root/z["file"]).read_bytes())==z["sha256"]);guest_arm(x,z,p["depth"]);normal.check_guest(z["vertex_layout"],x["layout_before"]);normal.check_guest(z["vertex_layout"],x["layout_after"])
            need(p["arms"][0]["vertex_layout"]==p["arms"][1]["vertex_layout"]==p["arms"][2]["vertex_layout"])
            row["phase"]="private_raster"
            views=raster.measure(r["arms"],(root/"traced-raster.rgba").read_bytes());need(views==q["views"] and len(views)==2)
            need(q["android_runtime_draw_verified"]==all(v["coverage"]["candidate_union"]>0 for v in views) and q["candidate_no_magenta"]==all(v["candidate"]["magenta_like"]==0 for v in views))
            cases.append(dict(sample_index=i,strict_original_geometry_admitted=b["strict_original_geometry_admitted"],views=views,bump_null_arms=q["bump_null_arms"]))
            row.update(complete=True,phase="complete")
        except Exception as e:row["failure_type"]=type(e).__name__
    o.update(summarize(cases),cases=cases,checks=checks,shared_candidate_reconstructions=1,authenticated_export_instances=1,phase="complete",status="OBSERVED_WM01_TWO_DISTINCT_MATERIALS_VULKAN_RASTER" if len(cases)==2 else "INCONCLUSIVE")

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self,i,prepared=False):
        t=[dict(guid=str(i+1)*32,file_id=2800000,address="t")]
        slots=[dict(name="_BumpMap" if j==0 else str(j),guid=t[0]["guid"] if j==0 else "0"*32,file_id=2800000 if j==0 else 0) for j in range(9)]
        p=dict(run_id="fixture",export_instance="same",breadth_sample_index=i,material=dict(guid=str(i)*32,path=f"Assets/{i}.mat",source_shader=["same",1],source_shader_sha256="a"*64,slots=slots),textures=t,files=[dict(path=str(j)) for j in range(8+2*int(prepared))],scenes=[dict(case_index=0,scene_guid=str(i+4)*32,chain=[{}]*3)])
        if prepared:p["candidate"]={}
        return p
    def test_breadth_metadata_preserves_scalar_census_contract(self):
        r=dict(breadth_packets=2,breadth_sample_indices=[0,2],breadth_rows=[dict(sample_index=i,scenes=1,textures=3,private_files=12,bump_nonnull=(i==0)) for i in SAMPLES],breadth_candidate_reconstructions=1)
        with self.assertRaises(ValueError):ready.census.merge_inspection({"materials_scanned":1173},r)
        scalar,side=split_breadth_metadata(r)
        merged=ready.census.merge_inspection({"materials_scanned":1173},scalar)
        self.assertEqual(dict(merged,**side),dict(r,materials_scanned=1173))
        with self.assertRaises(ValueError):ready.census.merge_inspection({"breadth_packets":2},scalar)
        for bad in (dict(r,breadth_sample_indices=[2,0]),dict(r,breadth_rows=r["breadth_rows"][:1]),dict(r,breadth_rows=[dict(r["breadth_rows"][0],private_files=11),r["breadth_rows"][1]]),dict(r,unexpected_list=[])):
            with self.assertRaises(ValueError):split_breadth_metadata(bad)
    def test_distinct_material_pair(self):
        a,b=[self.fixture(i) for i in SAMPLES];pair_packets({0:a,2:b})
        for bad in (dict(b,export_instance="other"),dict(b,material=dict(b["material"],guid=a["material"]["guid"])),dict(b,material=dict(b["material"],source_shader=["other",1])),dict(b,breadth_sample_index=3)):
            with self.assertRaises(ValueError):pair_packets({0:a,2:bad})
        with self.assertRaises(ValueError):pair_packets({0:a})
    def test_explicit_single_scene_editor(self):
        src=Path("tools/white_mesh_batch/Wm01FifthShaderTransaction.cs").read_text();out=editor_source(src)
        self.assertIn("p.scenes.Length==1",out);self.assertIn("Need(arm.scenes.Count==1)",out);self.assertIn("r.arms.Count==3",out);self.assertIn("z.vertex_layout=Wm01VertexLayoutReadOnly.Read(mesh)",out)
        with self.assertRaises(ValueError):editor_source(out)
    def test_gate_distinguishes_strict_and_diagnostic(self):
        p=self.fixture(0,True)
        for strict in (True,False):
            fields=10 if strict else 9
            proof=dict(mode="RAW_GEOMETRY_EXACT" if strict else "OBSERVED_NORMAL_ENCODING_ONLY",raw_fields_exact=fields,raw_descriptor_exact=strict,editor_meshdata_exact=True,vertex_index_buffers_exact=True)
            q=dict(status=STATUS,phase="complete",run_id="fixture",sample_index=0,actual_unity_scene_imports=3,android_scene_bundles=3,material_control_bundles=3,candidate_scene_module_pairs_exact=564,candidate_control_module_pairs_exact=564,material_slots_exact=27,texture_payload_matches=3,local_vectors_numeric_exact=27,mesh_geometry_fields_exact=3*fields,strict_original_geometry_admitted=strict)
            q.update({k:True for k in ("exact_rollback","all_texture_signatures_invariant","mesh_hierarchy_invariant","candidate_source_identity_exact","private_payload_unchanged","all_editor_meshdata_exact")});q.update({k:False for k in ("actual_draw_capture_observed","actual_engine_selected_route_verified","game_runtime","physical_phone","production_modified","original_payload_exported","preserved_consumer_admitted_for_repair","XAPK")})
            q["scene_checks"]=[dict(arm=n,case_index=0,geometry_fields_exact=fields,geometry_differing_fields=[] if strict else ["vertex_channels"],bind_pose_signed_zero_components=0,layout_proof=proof,other_binary_checks_complete=True,shader_control_exact=True,texture_payload_signatures_exact=1,texture_payload_signatures_expected=1,local_vectors_exact=9,local_vectors_expected=9) for n in aba.NAMES]
            q["control_checks"]=[dict(arm=n,complete=True,texture_count=1) for n in aba.NAMES];gate(q,"fixture",p)
            for bad in (dict(q,strict_original_geometry_admitted=not strict),dict(q,sample_index=2),dict(q,game_runtime=True),dict(q,scene_checks=q["scene_checks"][:-1])):
                with self.assertRaises(ValueError):gate(bad,"fixture",p)
    def test_player_preserves_nonnull_normal_and_exact_null_branch(self):
        from tools.white_mesh_batch import wm01_new_material_shader_raster as raster
        src=raster.player_source();out=extend_player(src)
        a=src.index('   var bump=input.materials[0].slots.Single(s=>s.name=="_BumpMap");');b=src.index('   Need(arm.shader_names_exact==1&&arm.shader_supported_rows==1);',a)
        self.assertIn(src[a:b],out);self.assertIn('arm.bump_null_exact=mats[0].GetTexture("_BumpMap")==null',out)
        self.assertIn("ObserveLayout(mesh)",out);self.assertIn("48L*Size*Size*4",out)
        with self.assertRaises(ValueError):extend_player(out)
    def test_null_bump_preserves_all_other_guest_gates(self):
        from tools.white_mesh_batch import wm01_astc_shader_factorial_runtime as factor
        from tools.white_mesh_batch import wm01_new_material_shader_raster as raster
        keys=["a"*32,"b"*32];m=dict(slots=[dict(name="_BumpMap" if i==0 else str(i),guid=keys[i-1] if i in (1,2) else "0"*32,file_id=2800000 if i in (1,2) else 0,scale=[1,1],offset=[0,0]) for i in range(9)])
        signatures={k:(4,4,1,34,8,"a"*64) for k in keys}
        with self.assertRaises(ValueError):raster.texture_slots(m,signatures)
        tex,slots=raster.texture_slots(m,signatures,allow_null_bump=True)
        self.assertEqual(slots[0]["texture"],-1)
        p=dict(name="A",normal_native=False,materials=[dict(slots=slots)],textures=tex)
        x=dict(name="A",hierarchy_depth=3,shader_names_exact=1,shader_supported_rows=1,keyword_rows_exact=1,exposed_slot_rows=9,uv_exact=9,nonnull_exact=2,texture_partition=2,texture_shapes_exact=2,null_exact=7,scene_valid_before=True,scene_loaded_before=True,scene_active_exact=True,scene_already_active=True,scene_activation_attempted=False,scene_activation_returned_true=False,bump_null_exact=True,bump_exposed=True,bump_texture_shape_exact=False,bump_native_expected=False,native_bump_exact=False,bump_sampler_exact=False)
        x.update({k:True for k in factor.runtime.ARM_FLAGS});guest_arm(x,p,3)
        for bad in (dict(x,bump_null_exact=False),dict(x,bump_texture_shape_exact=True),dict(x,null_exact=6),dict(x,bindings_stable=False),dict(x,scene_active_exact=False)):
            with self.assertRaises(ValueError):guest_arm(bad,p,3)
    def test_partial_summary_and_no_false_color_admission(self):
        from tools.white_mesh_batch import wm01_new_material_shader_raster as raster
        arms,raw=raster.Controls().fixture();views=raster.measure(arms,raw)
        q=summarize([dict(sample_index=0,strict_original_geometry_admitted=False,views=views)])
        self.assertEqual(q["verified_distinct_materials"],1);self.assertEqual(q["private_frames"],48);self.assertEqual(q["conservative_white_to_chromatic_positions"],2);self.assertFalse(q["white_mesh_repair_verified"])
        arms,raw=raster.Controls().fixture(black=True);views=raster.measure(arms,raw)
        q=summarize([dict(sample_index=2,strict_original_geometry_admitted=True,views=views)])
        self.assertEqual(q["conservative_white_to_chromatic_positions"],0);self.assertEqual(q["white_to_black_positions"],2)
        with self.assertRaises(ValueError):summarize([dict(sample_index=0,strict_original_geometry_admitted=True,views=views)]*2)
    def test_packet_scope_rejects_third_sample_and_wrong_cardinality(self):
        p=self.fixture(2);packet_shape(p,2)
        with self.assertRaises(ValueError):packet_shape(p,3)
        with self.assertRaises(ValueError):packet_shape(dict(p,scenes=p["scenes"]*2),2)
        with self.assertRaises(ValueError):packet_shape(dict(p,files=p["files"][:-1]),2)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify","aggregate"))
    for k in ("manifest","tool","out","source","prepare","candidate-verify","decoder","safe","private"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--sample-index",type=int);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,sample_index=a.sample_index,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,preserved_consumer_admitted_for_repair=False)
    try:
        if a.mode=="stage":stage(a,o)
        elif a.mode=="prepare":prepare(a,o)
        elif a.mode=="aggregate":aggregate(a,o)
        else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_TWO_MATERIAL_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
