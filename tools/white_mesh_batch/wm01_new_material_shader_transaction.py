"""New pixel-exact material, three original-derived reduced scenes; shader-only A/B/A.
No production changes or runtime claim. Private payload only on runner.
"""
import argparse,copy,json,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_preserved_consumer_scene_import as baseline
from tools.white_mesh_batch import wm01_preserved_consumer_full_unity as full
from tools.white_mesh_batch import wm01_fifth_route_evidence as route
from tools.white_mesh_batch import wm01_scene_shader_transaction as shader
from tools.white_mesh_batch import wm01_astc_shader_factorial_contract as factor
from tools.white_mesh_batch import wm01_scene_bundle_probe as catalog
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
from tools.white_mesh_batch.d_android_native_bundle import serialized_container
from scripts import gt_verify_original_mesh_export as geo

tx=baseline.tx;ROOT=baseline.ROOT;P=full.P;need=full.need;load=full.load;sha=full.sha
NAMES=("A","B","A_rollback")

def history():
    from tools.white_mesh_batch import wm01_pixel_exact_cohort_scene_readiness as ready
    ready.history();baseline.history();route.history();full.history()
    p=load(Path("clients/WHITE_MESH/actual-48138937473.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48138937473,147734915926,"f79bc06bad34c4123f2e480067fa15cf997801e2","success",59))
    need(q["status"]=="OBSERVED_BOUNDED_PIXEL_EXACT_COHORT_SCENE_READINESS" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["new_scene_packet_ready_candidates"],q["new_scene_materials_with_ready_candidate"],q["new_scene_sample3_ready_candidates"],q["new_scene_hierarchy_nonzero_difference"])==(5,3,3,0))
    need(not q["new_scene_packet_materialized"] and not q["new_scene_runtime_verified"])

def packet_capture(cfg,source,chosen,project,w,t,key,matches,hits,stats,details,progress,out,*,capture_only=False):
    from tools.white_mesh_batch import wm01_pixel_exact_cohort_scene_readiness as ready
    from tools.white_mesh_batch import wm01_preserved_consumer_scene_scope as scope
    from tools.white_mesh_batch import wm01_preserved_consumer_hierarchy_gap as gap
    plan=load(tx.ROOT/"plan.json");snap=tx.transfer.inventory(project)
    need(plan["run_id"]==cfg.run_id and not ROOT.exists())
    need(plan["inventory_sha"]==sha(json.dumps([snap[0],sorted(snap[1])],sort_keys=True,separators=(",",":")).encode()))
    idx=tx.transfer.meta_index(project,*snap);occupied=set(idx);fresh=set()
    ROOT.mkdir(mode=0o700);payload=ROOT/"payload";payload.mkdir(mode=0o700)
    files={};rows=[];materials=[];textures={}
    def add(rel,raw):
        dst=payload/rel;need(not dst.exists() and rel not in files)
        dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw);files[rel]=sha(raw)
    def packet(i,group,mk,material,q,orig,h,c,raw,ego,rr,ff,mm,ix,matptr,project):
        if i!=3:return
        need(group==0 and len(rows)<3 and baseline.zero_only(gap.classify(orig,h,c)))
        need(ready.packet_ready(q,"signed_zero_only"))
        need(len(matptr)==1 and mk in matptr and matptr[mk]==details["exact"][mk])
        fid,g,k=matptr[mk];need(fid==2100000 and g in ix)
        if not materials:
            path=ix[g][0];rel=scope.scene.stage.copy_asset(project,payload,path,g,files)
            raw_mat=path.read_bytes();n,typed=tx.selective.material_body(raw_mat);need(n==fid)
            slots=scope.scene.stage.slot_packet(typed,g);need(len(slots)==9)
            nonnull=[x for x in slots if x["file_id"]]
            need(1<=len(nonnull)<=24 and len({x["guid"] for x in nonnull})==len(nonnull)==material["distinct_nonnull_textures"])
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
            materials.append(dict(path=rel,guid=g,file_id=fid,address="wm01_fifth_material",sha256=sha(raw_mat),shader_file_id=sp[0],shader_guid=sp[1],shader_type=sp[2],source_shader=list(src),source_shader_sha256=sha(source.obj(src,"Shader").get_raw_data()),keywords=kw,slots=slots))
        else:need((materials[0]["file_id"],materials[0]["guid"])==(fid,g))
        j=len(rows);mesh=scope.scene.stage.copy_asset(project,payload,ix[mm[0]][0],mm[0],files)
        geometry=geo.export_geometry(payload/mesh,mm[1]);need(len(geometry)==10 and geometry["vertex_count"]==q["source_vertices"] and len(geometry["submesh_ranges"])==1)
        sg=sha(("wm01-new-material-scene:"+cfg.run_id+":"+str(j)+":"+rr[0]+":"+str(rr[1])).encode())[:32]
        need(sg not in occupied|fresh|set(baseline.RESERVED_META_GUIDS));fresh.add(sg)
        rel=f"Assets/Wm01NewMaterialScene{j}.unity";need(rel not in snap[0] and rel+".meta" not in snap[0])
        add(rel,raw);add(rel+".meta",("fileFormatVersion: 2\nguid: "+sg+"\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())
        world=scope.hier.draw.world([(True,"",v) for v in orig["chain"]])
        rows.append(dict(case_index=j,scene=rel,scene_guid=sg,renderer_id=rr[1],filter_id=ff[1],go_id=ego[1],layer=orig["layer"],chain=baseline.prior.chain_spec([(True,v) for v in orig["chain"]]),world=world,mesh=dict(path=mesh,guid=mm[0],file_id=mm[1]),vertex_count=geometry["vertex_count"],index_count=geometry["submesh_ranges"][0][1],retained_documents=q["reduced_document_count"]))
    result=ready.inspect(project,w,t,key,matches,hits,stats,details,progress,ready_packet_hook=packet)
    need(len(rows)==3 and len(materials)==1 and len(fresh)==3 and result["new_scene_sample3_ready_candidates"]==3)
    need(1<=len(textures)<=24 and len(files)<=64 and sum((payload/p).stat().st_size for p in files)<=512*1024**2)
    need(tx.transfer.inventory(project)==snap)
    data=dict(run_id=cfg.run_id,export_instance=plan["export_instance"],files=[dict(path=k,sha256=h) for k,h in sorted(files.items())],material=materials[0],textures=list(textures.values()),scenes=rows)
    (ROOT/"input.json").write_text(json.dumps(data,sort_keys=True)+"\n")
    if capture_only:
        need(not P.exists())
        return dict(result,new_transaction_sample_index=3,new_transaction_scenes=3,new_transaction_textures=len(textures),new_transaction_files=len(files),new_transaction_source_shader_bound=True,new_transaction_capture_only=True)
    # Rebuild the already proven 564-key candidate from the exact same Shader48.
    progress["phase"]="source_bound_new_material_candidate_reconstruction"
    need(not P.exists())
    known=details["known_ordered"];need(len(known)==5 and all(r[1]==key and r[0] in details["exact"] for r in known))
    rr=[(k,s,kw,True) for k,s,kw in known]
    need(sha(source.obj(key,"Shader").get_raw_data())==materials[0]["source_shader_sha256"])
    full.routes.route_measure(source,rr,program_hook=lambda *args:full.prepare(*args,out))
    need(out.get("full_candidate_keys")==564 and tx.transfer.inventory(project)==snap)
    raw=(P/"candidate.shader").read_bytes();candidate=load(P/"input.json");need(sha(raw)==candidate["sha256"]);route.route_specs(candidate)
    guid=sha(("wm01-new-material-aba-v1:"+materials[0]["source_shader_sha256"]+":"+sha(raw)).encode())[:32];rel="Assets/Wm01NewMaterialRecovered.shader"
    paths={k.casefold() for k in (*snap[0],*snap[1])}
    need(guid not in occupied|fresh|set(baseline.RESERVED_META_GUIDS) and rel.casefold() not in paths and (rel+".meta").casefold() not in paths)
    need(guid.encode() not in (payload/materials[0]["path"]).read_bytes().lower())
    binding=dict(run_id=cfg.run_id,source=dict(owner=key[0],path_id=key[1],raw_sha256=materials[0]["source_shader_sha256"]),candidate_sha256=sha(raw),scene_input_sha256=sha((ROOT/"input.json").read_bytes()),guid=guid,path=rel,namespace_screened=True)
    (ROOT/"candidate-binding-private.json").write_text(json.dumps(binding,sort_keys=True)+"\n")
    return dict(result,new_transaction_sample_index=3,new_transaction_scenes=3,new_transaction_textures=len(textures),new_transaction_files=len(files),new_transaction_source_shader_bound=True)

def stage(a,o):
    from tools.white_mesh_batch import wm01_exact_source_shader_consumers as census
    history();old=tx.identity_plan;captured={};full_stage={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def inspect(*args):return packet_capture(cfg,src,chosen,*args,full_stage)
        captured.update(census.observe(src,chosen,o,inspect));o["phase"]="inherited_source_rehash";return base
    try:
        need(not ROOT.exists() and not P.exists());tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["new_transaction_scenes"]==3 and captured["new_transaction_source_shader_bound"])
        packet=load(P/"input.json");packet["run_id"]=a.run_id;(P/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
        full_stage.update(status="PREPARED_FIFTH_FULL_UNITY_IMPORT",phase="complete",source_rehash_gate_passed=True,run_id=a.run_id)
        a.out.write_text(json.dumps(full_stage,sort_keys=True)+"\n")
        o.update(status="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_SOURCE",phase="complete",same_instance_source_shader_bound=True,candidate_keys=564,namespace_screened=True,source_rehash_gate_passed=True,scenes=3,textures=captured["new_transaction_textures"],private_files=captured["new_transaction_files"],sample_index=3)
    finally:tx.identity_plan=old

def editor_source(text):
    # Keep the proven C# editor and guards; only parameterize the cardinality
    # of original texture assets and payload files for this distinct material.
    for a,b in (
        ("p.textures.Length==4&&p.scenes.Length==3&&p.files.Length==24&&p.files.Select(x=>x.path).Distinct().Count()==24","p.textures.Length>0&&p.textures.Length<=24&&p.scenes.Length==3&&p.files.Length>0&&p.files.Length<=66&&p.files.Select(x=>x.path).Distinct().Count()==p.files.Length"),
        ("assets.Length==5+(candidateArm?1:0)","assets.Length==1+p.textures.Length+(candidateArm?1:0)"),
    ):
        need(text.count(a)==1);text=text.replace(a,b)
    return text

def candidate_contract(expanded=False):
    if not expanded:return "Hidden/WM01/FifthFullDiagnostic",route.COUNTS,route.ADDED
    from tools.white_mesh_batch import wm01_expanded_692_unity as x
    return "Hidden/WM01/Expanded692Diagnostic",tuple(x.COUNTS),tuple(x.ADDED)

def prepare(a,o,*,expected_cases=3,expanded=False):
    need(type(expected_cases) is int and expected_cases in (1,3))
    history();s=load(a.source);v=load(a.candidate_verify)
    need(s["status"]=="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_SOURCE" and s["same_instance_source_shader_bound"] and s["source_rehash_gate_passed"])
    name,counts,added=candidate_contract(expanded);total=sum(counts)
    need(v["status"]==("OBSERVED_WM01_EXPANDED_692_UNITY_IMPORT" if expanded else "OBSERVED_FIFTH_FULL_UNITY_IMPORT") and v["decoded_pairs"]==v["source_compatible_pairs"]==v["source_named_graph_exact_pairs"]==total and v["diagnostic_exact_io_pairs"]==sum(added) and v["original_exact_io_pairs"]==484 and v["candidate_bundle_verified"])
    p=load(ROOT/"input.json");b=load(ROOT/"candidate-binding-private.json");candidate=load(P/"input.json");build=load(P/"build.json");raw=(P/"candidate.shader").read_bytes()
    need(p["run_id"]==b["run_id"]==candidate["run_id"]==build["run_id"]==a.run_id and b["namespace_screened"] and b["scene_input_sha256"]==sha((ROOT/"input.json").read_bytes()))
    need(s["scenes"]==expected_cases and len(p["scenes"])==expected_cases and [q["case_index"] for q in p["scenes"]]==list(range(expected_cases)))
    if expected_cases==1:
        need(p["breadth_sample_index"]==s["sample_index"])
        if p["breadth_sample_index"]==1:
            need(p.get("high_use_restored_scene") is True and s.get("high_use_restored_scene") is True and p.get("high_use_source_slots")==s.get("high_use_source_slots")==5695 and p.get("high_use_history_run")==s.get("high_use_history_run")==48202610021)
        elif p["breadth_sample_index"]==4:
            need(p.get("high_use_restored_scene") is True and s.get("high_use_restored_scene") is True and p.get("high_use_mesh_resource_restored") is True and s.get("high_use_mesh_resource_restored") is True and p.get("high_use_source_slots")==s.get("high_use_source_slots")==5994 and p.get("high_use_history_run")==s.get("high_use_history_run")==48216467913)
        else:need(p["breadth_sample_index"] in (0,2) and "high_use_restored_scene" not in p and "high_use_mesh_resource_restored" not in p)
    else:need("breadth_sample_index" not in p)
    m=p["material"];need(b["source"]==dict(owner=m["source_shader"][0],path_id=m["source_shader"][1],raw_sha256=m["source_shader_sha256"]))
    need(sha(raw)==b["candidate_sha256"]==candidate["sha256"] and build["input_sha256"]==sha((P/"input.json").read_bytes()) and (P/"editor-output-private").read_text().strip()==a.run_id and (P/"editor-exit-code").read_text().strip()=="0")
    need(candidate["name"]==name and (p.get("expanded_692_trial") is True)==expanded and s["candidate_keys"]==total)
    route.route_specs(candidate,counts,added)
    payload=ROOT/"payload";need(len(p["files"])==s["private_files"]<=64 and len(p["textures"])==s["textures"])
    for f in p["files"]:need(sha((payload/f["path"]).read_bytes())==f["sha256"])
    original=(payload/m["path"]).read_bytes();need(sha(original)==m["sha256"])
    redirect=(m["shader_file_id"],m["shader_guid"],m["shader_type"])
    changed=shader.patch(original,m["file_id"],redirect,b["guid"],m["guid"])
    need(changed!=original and factor.exact_shader_reverse(changed,original)==original)
    for name,data in (("material-a.mat",original),("material-b.mat",changed)):
        dst=ROOT/name;need(not dst.exists());dst.write_bytes(data)
    for rel,data in ((b["path"],raw),(b["path"]+".meta",shader.meta(b["guid"]))):
        dst=payload/rel;need(not dst.exists());dst.write_bytes(data);p["files"].append(dict(path=rel,sha256=sha(data)))
    m["b_sha256"]=sha(changed)
    p.update(candidate=dict(path=b["path"],guid=b["guid"],file_id=4800000,address="wm01_fifth_candidate"),candidate_name=candidate["name"],candidate_lanes=candidate["lanes"])
    need(len(p["files"])==s["private_files"]+2 and len({x["path"] for x in p["files"]})==len(p["files"]))
    (ROOT/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    o.update(status="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_ABA",phase="complete",private_files=len(p["files"]),source_shader_identity_exact=True,material_nonshader_bytes_exact=True,byte_exact_inverse=True,ordered_arms=3,scene_cases=expected_cases,candidate_keys=total)

def reference(a,*,expanded=False):
    import UnityPy
    packet=load(P/"input.json");r=load(P/"build.json")
    raw=(P/"bundle"/"wm01-integrated-original").read_bytes();need(sha(raw)==r["bundle_sha256"] and packet["run_id"]==a.run_id)
    env=UnityPy.load(raw);owners=[x for x in env.objects if x.type.name=="AssetBundle"];need(len(owners)==1)
    assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_integrated_shader":"Shader","wm01_integrated_material":"Material"},{})
    name,counts,added=candidate_contract(expanded);need(packet["name"]==name)
    ref=route.actual_catalog(assets["wm01_integrated_shader"].read_typetree(),packet,a.decoder,counts,added);need(len(ref)==sum(counts))
    return packet,ref

def material(res,obj,objects,p,arm,packet,ref,decoder,control=None):
    b=arm["name"]=="B";sig,k,seen=baseline.material_check(res,obj,p,control=control,shader_name=arm["shader_name"],expected_texture_count=len(p["textures"]))
    sh=res.ptr(obj,obj.read_typetree()["m_Shader"],"Shader",engine=True)
    selected=[x for x in objects if x.type.name=="Shader" and binary.shader_name(x)==packet["name"]]
    if b:
        need(not isinstance(sh,tuple) and len(selected)==1 and binary.objkey(sh)==binary.objkey(selected[0]))
        name,counts,added=candidate_contract(p.get("expanded_692_trial") is True);need(packet["name"]==name)
        actual=route.actual_catalog(sh.read_typetree(),packet,decoder,counts,added);route.compare_catalogs(packet,ref,actual,counts,added)
    else:need(not selected and arm["shader_name"]!=packet["name"])
    return sig,k,seen,sh

def control(p,arm,packet,ref,decoder):
    b=arm["name"]=="B";objects,res=baseline.open_bundle(ROOT/"arms"/arm["name"]/"control"/"wm01-fifth-control",arm["control"])
    own=[x for x in objects if x.type.name=="AssetBundle"];need(len(own)==1)
    want={x["address"]:(x,"Texture2D") for x in p["textures"]};want[p["material"]["address"]]=(p["material"],"Material")
    if b:want[p["candidate"]["address"]]=(p["candidate"],"Shader")
    targets={}
    for e in own[0].read_typetree()["m_Container"]:
        k,v=e if isinstance(e,(list,tuple)) else (e["first"],e["second"]);need(k in want and k not in targets)
        targets[k]=res.ptr(own[0],v["asset"],want[k][1])
    need(set(targets)==set(want) and len(set(map(binary.objkey,targets.values())))==1+len(p["textures"])+int(b))
    sig,k,seen,sh=material(res,targets[p["material"]["address"]],objects,p,arm,packet,ref,decoder)
    if b:need(binary.objkey(sh)==binary.objkey(targets[p["candidate"]["address"]]))
    for x in p["textures"]:need(seen[binary.objkey(targets[x["address"]])]==x["guid"] and sig[x["guid"]]==binary.texture_sig(targets[x["address"]]))
    return sig,k

def channel_gap(expected,actual):
    """Aggregate descriptor-only differences. Never normalize or admit them."""
    fields=geo.CHANNEL_FIELDS
    need(fields==("stream","offset","format","dimension"))
    for rows in (expected,actual):
        need(type(rows) is tuple and 1<=len(rows)<=32)
        need(all(type(row) is tuple and len(row)==4 and all(type(v) is int and 0<=v<=255 for v in row) for row in rows))
    changes={k:0 for k in fields};same=inactive=active=0
    for a,b in zip(expected,actual):
        if a==b:
            same+=1;continue
        for k,x,y in zip(fields,a,b,strict=True):changes[k]+=int(x!=y)
        if a[3]==b[3]==0:inactive+=1
        else:active+=1
    length_match=len(expected)==len(actual)
    kind=("LENGTH_MISMATCH" if not length_match else "ACTIVE_DESCRIPTOR_DIFFERENCE" if active else "INACTIVE_DESCRIPTOR_METADATA_ONLY" if inactive else "EXACT")
    return dict(classification=kind,expected_rows=len(expected),actual_rows=len(actual),expected_active_rows=sum(r[3]!=0 for r in expected),actual_active_rows=sum(r[3]!=0 for r in actual),same_rows=same,inactive_differing_rows=inactive,active_differing_rows=active,length_match=length_match,changed_fields=changes)

def scene(p,q,z,arm,packet,ref,decoder,oracle,*,progress=None):
    progress={} if progress is None else progress
    progress["check"]="editor_scene_receipt"
    i=q["case_index"];need(i==z["case_index"] and z["phase"]=="complete" and z["world_exact"] and z["local_vectors_numeric_exact"]==len(q["chain"])*3 and z["slots_exact"]==9 and z["unexpected_dependencies"]==0)
    need(all(z[k] is True for k in ("scene_loaded","anchors_exact","mesh_exact","geometry_counts_exact","active_layer_exact","material_exact","built")))
    progress["check"]="scene_bundle_hash_and_owner_index"
    objects,res=baseline.open_bundle(ROOT/"arms"/arm["name"]/"scenes"/f"case{i}"/"wm01-fifth-scene",z)
    progress["check"]="scene_container_path"
    containers=[e[0] if isinstance(e,(list,tuple)) else e.get("first",e.get("m_First")) for x in objects if x.type.name=="AssetBundle" for e in x.read_typetree().get("m_Container",[])]
    need(any(isinstance(x,str) and x.casefold()==q["scene"].casefold() for x in containers))
    progress["check"]="renderer_filter_population"
    rr=[x for x in objects if x.type.name=="MeshRenderer"];ff=[x for x in objects if x.type.name=="MeshFilter"]
    progress.update(renderer_objects=len(rr),filter_objects=len(ff));need(len(rr)==len(ff)==1)
    mr,mf=rr[0],ff[0];rd,fd=mr.read_typetree(),mf.read_typetree()
    progress["check"]="renderer_filter_reciprocal_owner"
    need(rd["m_Enabled"] in (True,1) and binary.objkey(res.ptr(mr,rd["m_GameObject"],"GameObject"))==binary.objkey(res.ptr(mf,fd["m_GameObject"],"GameObject")))
    progress["check"]="binary_hierarchy"
    chain,n=binary.hierarchy_check(res,mr,rd,q);progress.update(local_vectors_exact=n,local_vectors_expected=len(q["chain"])*3);need(n==len(q["chain"])*3)
    progress["check"]="binary_mesh_pointer_and_geometry_read"
    mesh=res.ptr(mf,fd["m_Mesh"],"Mesh");actual=binary.mesh_geometry(mesh);expected=geo.export_geometry(ROOT/"payload"/q["mesh"]["path"],q["mesh"]["file_id"])
    progress["check"]="binary_mesh_geometry_exact"
    diff,zeros=geo.compare_geometry(expected,actual)
    fields={"vertex_count","vertex_channels","vertex_buffer","index_format","index_buffer","submesh_ranges","compressed_attributes","bind_pose_matrices","bone_name_hashes","variable_bone_weights"}
    need(set(expected)==set(actual)==fields and set(diff)<=fields)
    progress.update(geometry_fields_exact=10-len(diff),geometry_differing_fields=sorted(diff),bind_pose_signed_zero_components=zeros)
    progress["channel_descriptor_gap"]=channel_gap(expected["vertex_channels"],actual["vertex_channels"])
    geometry_exact=not diff
    # Continue diagnostics only when the sole known difference is channel
    # descriptors. This cannot satisfy exact original geometry admission.
    need(geometry_exact or diff==["vertex_channels"])
    progress["check"]="binary_material_pointer"
    need(len(rd["m_Materials"])==1)
    obj=res.ptr(mr,rd["m_Materials"][0],"Material")
    progress["check"]="binary_material_values_slots_and_shader_catalog"
    sig,k,_,_=material(res,obj,objects,p,arm,packet,ref,decoder)
    progress["check"]="binary_texture_and_shader_control_equality"
    need(set(sig)==set(oracle[0]))
    progress.update(texture_payload_signatures_exact=sum(sig[g]==oracle[0][g] for g in sig),texture_payload_signatures_expected=len(oracle[0]),shader_control_exact=k==oracle[1]);need((sig,k)==oracle)
    progress["other_binary_checks_complete"]=True
    progress["check"]="complete" if geometry_exact else "geometry_channel_difference_unresolved"
    return dict(mesh=actual,chain=chain,texture_signatures=sig,shader=k,local_vectors=n,geometry_exact=geometry_exact)

def invariant_case(arms):
    need(len(arms)==3)
    if any(x is None for x in arms):return False
    a,b,c=arms
    return a==c and all(a[k]==b[k] for k in ("mesh","chain","texture_signatures","local_vectors")) and a["shader"]!=b["shader"]

def exact_case(arms):
    need(len(arms)==3)
    return all(x is not None and x.get("geometry_exact") is True for x in arms) and invariant_case(arms)

def verify(a,o,*,scene_hook=None):
    history();s=load(a.prepare);need(s["status"]=="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_ABA" and s["byte_exact_inverse"])
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    o.update(editor_status=r["status"],editor_phase=r["phase"],editor_failure_category=r.get("failure_category"),editor_arms=[dict(name=x.get("name"),tracked_exact=x.get("tracked_exact"),scene_count=len(x.get("scenes",[])),last_scene_phase=x["scenes"][-1]["phase"] if x.get("scenes") else None) for x in r.get("arms",[])])
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["private_guard"] and r["vulkan_only"] and r["tracked_exact"] and r["rollback_bytes_exact"] and r["status"]=="OBSERVED" and r["phase"]=="complete" and int((ROOT/"editor-exit-code").read_text())==0)
    for f in p["files"]:need(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    packet,ref=reference(a);need(p["candidate_lanes"]==packet["lanes"])
    specs,reverse=route.index_catalog(packet,ref)
    need([x["name"] for x in r["arms"]]==list(NAMES))
    controls=[];rows=[];o["verified_arms"]=[];o["scene_checks"]=[];o["control_checks"]=[];o["case_checks"]=[]
    # Authenticate all arm controls before admitting ANY individual scene.
    for arm in r["arms"]:
        name=arm["name"];o["phase"]="verify_control_"+name
        need(arm["tracked_exact"] and len(arm["scenes"])==3)
        oracle=control(p,arm,packet,ref,a.decoder);controls.append(oracle)
        o["control_checks"].append(dict(arm=name,texture_count=len(oracle[0]),complete=True))
    need(controls[0]==controls[2] and controls[0][0]==controls[1][0] and controls[0][1]!=controls[1][1])
    o["all_material_control_bundles_invariant"]=True
    for arm,oracle in zip(r["arms"],controls,strict=True):
        name=arm["name"];rr=[]
        for q,z in zip(p["scenes"],arm["scenes"],strict=True):
            o.update(phase="verify_scene_"+name,case_index=q["case_index"])
            progress=dict(arm=name,case_index=q["case_index"],check="entry",complete=False)
            o["scene_checks"].append(progress)
            try:
                row=(scene if scene_hook is None else scene_hook)(p,q,z,arm,packet,ref,a.decoder,oracle,progress=progress)
                progress["complete"]=row["geometry_exact"]
            except Exception as e:
                progress["failure_type"]=type(e).__name__;row=None
            rr.append(row)
        rows.append(rr);count=sum(x is not None and x["geometry_exact"] for x in rr)
        o["verified_arms"].append(dict(name=name,scenes=count,slots=9*count,candidate_catalog_exact_pairs=count*564 if name=="B" else 0,diagnostic_scenes=sum(x is not None for x in rr)))
    need(len(rows)==3 and all(len(x)==3 for x in rows))
    admitted=[]
    for i in range(3):
        arms=[x[i] for x in rows]
        diagnostic=sum(x is not None for x in arms)
        complete=sum(x is not None and x["geometry_exact"] for x in arms);ready=exact_case(arms)
        o["case_checks"].append(dict(case_index=i,complete_arms=complete,exact_aba=ready,diagnostic_arms=diagnostic,binary_mesh_identical_across_arms=diagnostic==3 and all(x["mesh"]==arms[0]["mesh"] for x in arms),diagnostic_shader_only_invariance=invariant_case(arms)))
        if ready:admitted.append(i)
    o["diagnostically_read_scene_bundles"]=sum(x.get("other_binary_checks_complete") is True for x in o["scene_checks"])
    o.update(phase="casewise_aba_admission",independently_verified_scene_bundles=sum(x["complete"] for x in o["scene_checks"]),independently_exact_aba_cases=len(admitted),admitted_case_indices=admitted,complete_aba_suite_verified=len(admitted)==3)
    # Report a bounded independently verified subset separately. Never let
    # a partial result pass the original all-nine-bundle runtime admission.
    if len(admitted)<3:
        o.update(status="OBSERVED_PARTIAL_NEW_MATERIAL_SHADER_TRANSACTION_ABA" if admitted else "INCONCLUSIVE",phase="complete" if admitted else "casewise_aba_admission",actual_draw_capture_observed=False,actual_engine_selected_route_verified=False,private_payload_unchanged=True)
        return
    o.update(status="OBSERVED_NEW_MATERIAL_SHADER_TRANSACTION_ABA",phase="complete",actual_unity_scene_imports=9,android_scene_bundles=9,material_control_bundles=3,candidate_scene_bundles=3,candidate_scene_module_pairs_exact=3*564,candidate_control_module_pairs_exact=564,local_vectors_numeric_exact=sum(v["local_vectors"] for arm in rows for v in arm),mesh_geometry_fields_exact=90,material_slots_exact=81,texture_payload_matches=9*len(p["textures"]),all_texture_signatures_invariant=True,mesh_hierarchy_invariant=True,exact_rollback=True,candidate_source_identity_exact=True,catalog_distinct_module_pairs=len(reverse),catalog_ambiguous_module_pairs=sum(len(v)>1 for v in reverse.values()),actual_draw_capture_observed=False,actual_engine_selected_route_verified=False,private_payload_unchanged=True)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_editor_source_cardinality(self):
        old=Path("tools/white_mesh_batch/Wm01FifthShaderTransaction.cs").read_text();new=editor_source(old)
        self.assertIn("assets.Length==1+p.textures.Length+(candidateArm?1:0)",new);self.assertIn("p.scenes.Length==3",new);self.assertIn("r.arms.Count==3",new)
        with self.assertRaises(ValueError):editor_source(new)
    def test_casewise_admission_requires_all_exact_arms(self):
        a=dict(mesh=(1,),chain=(2,),texture_signatures={"x":3},shader="engine",local_vectors=3,geometry_exact=True)
        b=dict(a,shader="candidate")
        self.assertTrue(exact_case([a,b,dict(a)]));self.assertFalse(exact_case([a,None,a]));self.assertFalse(exact_case([a,dict(b,mesh=(9,)),a]));self.assertFalse(exact_case([a,b,dict(a,shader="wrong")]))
    def test_channel_gap_distinguishes_inactive_metadata_from_active_or_length_change(self):
        a=((0,0,0,3),(0,12,0,0))
        self.assertEqual(channel_gap(a,a)["classification"],"EXACT")
        q=channel_gap(a,(a[0],(1,0,1,0)))
        self.assertEqual(q["classification"],"INACTIVE_DESCRIPTOR_METADATA_ONLY")
        self.assertEqual(q["changed_fields"],dict(stream=1,offset=1,format=1,dimension=0))
        self.assertEqual(channel_gap(a,((0,4,0,3),a[1]))["classification"],"ACTIVE_DESCRIPTOR_DIFFERENCE")
        self.assertEqual(channel_gap(a,(a[0],(0,12,0,2)))["classification"],"ACTIVE_DESCRIPTOR_DIFFERENCE")
        self.assertEqual(channel_gap(a,(a[0],))["classification"],"LENGTH_MISMATCH")
        with self.assertRaises(ValueError):channel_gap(a,((False,0,0,3),a[1]))
    def test_diagnostic_invariance_never_admits_unproved_original_geometry(self):
        a=dict(mesh=(1,),chain=(2,),texture_signatures={"x":3},shader="engine",local_vectors=3,geometry_exact=False)
        b=dict(a,shader="candidate")
        self.assertTrue(invariant_case([a,b,dict(a)]))
        self.assertFalse(exact_case([a,b,dict(a)]))
        self.assertFalse(invariant_case([a,dict(b,mesh=(2,)),a]))
        self.assertFalse(invariant_case([a,None,a]))
    def test_shader_only_inverse(self):
        raw,m,g,h,s,redirect,occupied=factor.Controls().fixture()
        fid,_=tx.selective.material_body(raw);changed=shader.patch(raw,fid,redirect,s,m)
        self.assertNotEqual(raw,changed);self.assertEqual(factor.exact_shader_reverse(changed,raw),raw)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","prepare","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--source",type=Path);p.add_argument("--prepare",type=Path);p.add_argument("--candidate-verify",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    # full.stage writes the original full-stage receipt to its own output.
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,preserved_consumer_admitted_for_repair=False)
    try:
        if a.mode=="stage":
            target=a.out;a.out=target.with_name("full-stage.json")
            try:stage(a,o)
            finally:a.out=target
        elif a.mode=="prepare":prepare(a,o)
        else:verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_NEW_MATERIAL_SHADER_ABA_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
