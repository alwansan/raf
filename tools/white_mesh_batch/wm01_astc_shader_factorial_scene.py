"""Same-run authenticated shader candidate + original ASTC scene factorial.
Seven ordered arms with exact original-byte rollback. All assets private.
The gate is Unity Editor and streamed Android bundle evidence, not player draw.
"""
import argparse,hashlib,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_astc_scene_import as base
from tools.white_mesh_batch import wm01_vertex_channel_semantic_contract as vertex
from tools.white_mesh_batch.wm01_vertex_channel_semantic_contract import Controls as VertexLayoutControls
from tools.white_mesh_batch import wm01_astc_shader_factorial_contract as factor
from tools.white_mesh_batch import wm01_scene_bundle_probe as catalog
from tools.white_mesh_batch import wm01_astc_scene_join as join
from tools.white_mesh_batch import wm01_astc_material_import as mat
from tools.white_mesh_batch import wm01_scene_shader_transaction as shader
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
from tools.white_mesh_batch.d_android_native_bundle import numeric_values,serialized_container
from tools.white_mesh_batch.bundle_material_refs import bundle_texenvs,uv_bits
from tools.gt_top_original_renderer import probe as graph
from scripts import gt_verify_original_mesh_export as geo

ROOT=base.ROOT
need=join.need;load=join.load;sha=join.sha
ARMS=factor.ARMS
CRITICAL={"vertex_count","vertex_channels","vertex_buffer","index_format","index_buffer","submesh_ranges"}
CANDIDATE=Path("tools/white_mesh_batch/Wm01IntegratedOriginalBuild.cs")

def history():
    base.history();vertex.history()
    a=load(Path("clients/WHITE_MESH/actual-47970074113.json"));q=a["observation"]
    need(a["run_id"]==47970074113 and a["job_id"]==147153627653 and a["head_sha"]=="d1e377694d6ff17307f9969bb17cfea0960ad08a" and a["conclusion"]=="success" and a["authored_controls"]==47)
    need(q["status"]=="OBSERVED_SAME_EXPORT_ASTC_SCENE_IMPORT_ANDROID_BUNDLE_ABA" and q["actual_scene_imports"]==q["scene_bundles"]==12 and q["actual_scene_bundle_slots_exact"]==108 and q["actual_scene_native_bump_bindings"]==4 and q["rollback_bytes_exact"] and q["binary_mesh_and_chain_aba_exact"] and q["unchanged_engine_shader_redirect"])
    need(q["source_export_geometry_field_matches"]==[10,10,10,9] and q["binary_exported_local_vector_matches"]==[21,27,30,30])
    b=load(Path("clients/WHITE_MESH/actual-47971267511.json"));z=b["observation"]
    need(b["run_id"]==47971267511 and b["job_id"]==147157688896 and b["head_sha"]=="94a7303e6233e24bfae89255f1fa94f8019f5888" and b["conclusion"]=="success" and b["authored_controls"]==4 and z["unique_arms"]==4 and z["ordered_arms"]==7 and z["exact_rollback"] and z["normal_and_shader_pointer_patches_commute"])
    need(q["game_runtime"] is q["original_shader_body_restored_here"] is False and z["game_runtime"] is False)

def stage(a,o):
    history()
    o["phase"]="candidate_identity"
    s=load(join.ROOT/"scene-plan.json")
    raw=factor.candidate_source(s,a.candidate,a.candidate_verify,a.run_id)
    packet=load(a.candidate/"input.json")
    need(len(packet["lanes"])==7 and sum(len(x["variants"]) for x in packet["lanes"])==524)
    guid=sha(("wm01-factorial-shader-v1:"+s["shader_source_sha256"]+":"+sha(raw)).encode())[:32]
    tx=join.tx;files,dirs=tx.transfer.inventory(tx.PROJECT)
    snap=(files,dirs);plan=load(tx.ROOT/"plan.json")
    need(plan["inventory_sha"]==sha(json.dumps([files,sorted(dirs)],sort_keys=True,separators=(",",":")).encode()))
    occupied=set(tx.transfer.meta_index(tx.PROJECT,files,dirs))
    need(guid not in occupied|set(factor.RESERVED_META_GUIDS))
    tx.transfer.absence(tx.PROJECT,files,{guid})
    need(tx.transfer.inventory(tx.PROJECT)==snap)
    o["phase"]="factorial_packet"
    base.packet(a);p=load(ROOT/"input.json");payload=ROOT/"payload"
    existing={x["guid"] for x in p["textures"]+p["materials"]+[m["normal"] for m in p["materials"]]+[q["mesh"] for q in p["scenes"]]}|{q["scene_guid"] for q in p["scenes"]}
    need(len(existing)==29 and guid not in existing)
    path="Assets/Wm01FactorialOriginal.shader"
    need(not any(x.casefold() in {path.casefold(),(path+".meta").casefold()} for x in (*files,*dirs)))
    for rel,data in ((path,raw),(path+".meta",shader.meta(guid))):
        f=payload/rel;need(not f.exists());f.write_bytes(data);p["files"].append(dict(path=rel,sha256=sha(data)))
    p.update(candidate=dict(path=path,guid=guid,file_id=4800000,address="wm01_factorial_shader"),candidate_name=packet["name"],candidate_lanes=packet["lanes"])
    for i,m in enumerate(p["materials"]):
        need(m["case_index"]==i)
        original=(ROOT/f"case{i}-a.mat").read_bytes();need(sha(original)==m["a_sha256"])
        png=next(x["guid"] for x in m["a_slots"] if x["name"]=="_BumpMap")
        variants=factor.compose(original,m["guid"],png,m["normal"]["guid"],guid,tuple(s["shader_redirect"]),occupied)
        need(variants[1]["sha256"]==m["b_sha256"] and variants[1]["bytes"]==(ROOT/f"case{i}-b.mat").read_bytes())
        for k,v in enumerate(variants):
            dest=ROOT/f"case{i}-arm{k}.mat";need(not dest.exists());dest.write_bytes(v["bytes"])
        m["arm_sha256"]=[v["sha256"] for v in variants]
    need(len(p["files"])==60 and len({f["path"] for f in p["files"]})==60 and tx.transfer.inventory(tx.PROJECT)==snap)
    (ROOT/"input.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    need(a.editor.parent.is_dir() and not a.editor.exists());a.editor.write_text(editor_source())
    f=CANDIDATE.read_bytes()
    need(hashlib.sha1(b"blob "+str(len(f)).encode()+b"\0"+f).hexdigest()=="08b763fec5bc341e920fd2ad48c363e0f20e5bf2")
    (a.editor.parent/CANDIDATE.name).write_bytes(f)
    o.update(status="PREPARED_SAME_SOURCE_FACTORIAL_SCENES",phase="complete",source_shader_identity_exact=True,candidate_routes_admitted=524,original_materials=4,unique_material_variants=16,ordered_material_variants=28,private_files=60,whole_export_namespace_screen=True,export_inventory_unchanged=True)

def editor_source():
    s=base.editor_source()
    def replace(a,b):
        nonlocal s
        need(s.count(a)==1);s=s.replace(a,b)
    def cut(a,b,value):
        nonlocal s
        need(s.count(a)==1 and s.count(b)==1);i=s.index(a);j=s.index(b,i);s=s[:i]+value+s[j:]
    replace("public static class Wm01AstcSceneImport","public static class Wm01AstcFactorialScene")
    replace("public Slot[] a_slots,b_slots;","public Slot[] a_slots,b_slots;public string[] arm_sha256;")
    replace("public SceneRow[] scenes;}","public SceneRow[] scenes;public AssetRow candidate;public string candidate_name;public Wm01IntegratedOriginalFilter.Lane[] candidate_lanes;}")
    replace("p.files.Length==58&&p.files.Select(x=>x.path).Distinct().Count()==58","p.files.Length==60&&p.files.Select(x=>x.path).Distinct().Count()==60")
    replace("p.materials[k].b_slots.Length==9);","p.materials[k].b_slots.Length==9&&p.materials[k].arm_sha256.Length==7);")
    cut(" static bool Tracked(Input p,"," static void Observe(Input p,",''' static readonly string[] ArmNames={"A","N","A_normal_rollback","S","SN","S_normal_rollback","A_final_rollback"};
 static readonly bool[] NormalOn={false,true,false,false,true,false,false};
 static readonly bool[] ShaderOn={false,false,false,true,true,true,false};
 static bool Tracked(Input p,string project,int k){
   foreach(var x in p.files){var m=p.materials.SingleOrDefault(z=>z.path==x.path);string expected=m==null?x.sha256:m.arm_sha256[k];string f=Join(project,x.path);if(!File.Exists(f)||Sha(f)!=expected)return false;}return true;
 }
 static void SetArm(Input p,string root,string project,int k){
   foreach(var m in p.materials){string src=Path.Combine(root,"case"+m.case_index+"-arm"+k+".mat");Need(Sha(src)==m.arm_sha256[k]);File.Copy(src,Join(project,m.path),true);}
   AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
   foreach(var m in p.materials)AssetDatabase.ImportAsset(m.path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
 }
 static Shader Candidate(Input p){
   var s=AssetDatabase.LoadAssetAtPath<Shader>(p.candidate.path);
   Need(s!=null&&Identity(s,p.candidate.guid,p.candidate.file_id)&&s.name==p.candidate_name&&s.GetPropertyCount()==27&&!ShaderUtil.ShaderHasError(s));
   return s;
 }
 static bool ShaderExact(Input p,Material m,MaterialRow x,bool c){
   var s=Candidate(p);
   return c?m.shader==s&&Identity(m.shader,p.candidate.guid,p.candidate.file_id):m.shader!=s&&Identity(m.shader,x.shader_guid,x.shader_file_id);
 }
 static AssetBundleManifest BuildFiltered(Input p,string dir,AssetBundleBuild[] assets,bool c){
   var s=Candidate(p);AssetBundleManifest result;
   if(c)Wm01IntegratedOriginalFilter.Begin(s,p.candidate_lanes);
   try{result=BuildPipeline.BuildAssetBundles(dir,assets,BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android);}
   finally{if(c)Wm01IntegratedOriginalFilter.End();}
   Need(!ShaderUtil.ShaderHasError(s)&&ShaderUtil.GetShaderMessages(s).Count(x=>x.severity.ToString()=="Error")==0);
   return result;
 }
''')
    replace("static void Observe(Input p,string root,string project,Arm r,bool b){","static void Observe(Input p,string root,string project,Arm r,int k){bool b=NormalOn[k],c=ShaderOn[k];")
    replace("Need(Tracked(p,project,b));r.tracked_before=true;","Need(Tracked(p,project,k));r.tracked_before=true;")
    replace("Identity(m.shader,x.shader_guid,x.shader_file_id));r.shader_exact++;","ShaderExact(p,m,x,c));r.shader_exact++;")
    replace("ObserveScene(p,q,root,project,r,b);","ObserveScene(p,q,root,project,r,k);")
    replace("Need(assets.Length==21&&assets.Select(x=>x.address).Distinct().Count()==21);","if(c)assets=assets.Concat(new[]{p.candidate}).ToArray();Need(assets.Length==(c?22:21)&&assets.Select(x=>x.address).Distinct().Count()==assets.Length);")
    replace("BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=bundle,assetNames=assets.Select(x=>x.path).ToArray(),addressableNames=assets.Select(x=>x.address).ToArray()}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android)","BuildFiltered(p,dir,new[]{new AssetBundleBuild{assetBundleName=bundle,assetNames=assets.Select(x=>x.path).ToArray(),addressableNames=assets.Select(x=>x.address).ToArray()}},c)")
    replace("Need(Tracked(p,project,b));r.tracked_after=true;","Need(Tracked(p,project,k));r.tracked_after=true;")
    replace("static void ObserveScene(Input p,SceneRow q,string root,string project,Arm arm,bool b){","static void ObserveScene(Input p,SceneRow q,string root,string project,Arm arm,int k){bool b=NormalOn[k],c=ShaderOn[k];")
    # Existing loop variable k must not shadow the arm ordinal.
    replace("int k=z.hierarchy_depth++;Need(k<q.chain.Length);var a=q.chain[k];","int h=z.hierarchy_depth++;Need(h<q.chain.Length);var a=q.chain[h];")
    replace("for(int k=0;k<16;k++){double x=world[k/4,k%4],y=q.world[k];","for(int h=0;h<16;h++){double x=world[h/4,h%4],y=q.world[h];")
    replace("Identity(m.shader,row.shader_guid,row.shader_file_id)&&Keywords(so)","ShaderExact(p,m,row,c)&&Keywords(so)")
    replace("var deps=AssetDatabase.GetDependencies(q.scene,true);","if(c)known.Add(p.candidate.path);var deps=AssetDatabase.GetDependencies(q.scene,true);")
    replace("BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=bundle,assetNames=new[]{q.scene}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.Android)","BuildFiltered(p,dir,new[]{new AssetBundleBuild{assetBundleName=bundle,assetNames=new[]{q.scene}}},c)")
    replace('Need(Tracked(p,project,b));z.phase="complete";','Need(Tracked(p,project,k));z.phase="complete";')
    replace('foreach(var name in new[]{"A","B","A_rollback"}){\n       bool b=name=="B";r.phase=name;SetArm(p,root,project,b);var arm=new Arm{name=name};r.arms.Add(arm);Observe(p,root,project,arm,b);','Need(p.candidate_lanes.Length==7&&p.candidate_lanes.Sum(x=>x.variants.Length)==524);Candidate(p);\n     for(int k=0;k<7;k++){\n       string name=ArmNames[k];r.phase=name;SetArm(p,root,project,k);var arm=new Arm{name=name};r.arms.Add(arm);Observe(p,root,project,arm,k);')
    replace("Need(r.arms.Count==3);","Need(r.arms.Count==7);")
    replace("SetArm(p,root,project,false);r.rollback_bytes_exact=Tracked(p,project,false);","SetArm(p,root,project,0);r.rollback_bytes_exact=Tracked(p,project,0);")
    return vertex.extend_editor(s)

def reference(a):
    import UnityPy
    packet=load(a.candidate/"input.json");r=load(a.candidate/"build.json")
    data=(a.candidate/"bundle"/"wm01-integrated-original").read_bytes();need(sha(data)==r["bundle_sha256"] and packet["run_id"]==a.run_id)
    env=UnityPy.load(data);owners=[x for x in env.objects if x.type.name=="AssetBundle"];need(len(owners)==1)
    assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_integrated_shader":"Shader","wm01_integrated_material":"Material"},{})
    ref=catalog.catalog(assets["wm01_integrated_shader"].read_typetree(),packet,a.decoder)
    need(len(ref)==524 and all(x is not None for x in ref.values()))
    return packet,ref

def open_bundle(path,z):
    import UnityPy
    raw=path.read_bytes();need(0<len(raw)==z["bundle_bytes"]<=256*1024**2 and sha(raw)==z["bundle_sha256"])
    objects=list(UnityPy.load(raw).objects);need(0<len(objects)<=5000)
    return objects,binary.Resolver(objects)

def check_shader(sh,objects,expected,c,packet,ref,decoder):
    need(sh is not None)
    selected=[o for o in objects if o.type.name=="Shader" and binary.shader_name(o)==packet["name"]]
    if c:
        need(not isinstance(sh,tuple) and len(selected)==1 and binary.objkey(sh)==binary.objkey(selected[0]))
        actual=catalog.catalog(sh.read_typetree(),packet,decoder);need(actual==ref)
        return ("candidate",packet["name"])
    need(not selected)
    if isinstance(sh,tuple):need(sh[2]==expected["shader_file_id"]);return sh
    return ("packaged_shader",binary.shader_name(sh))

def check_material(r,obj,m,i,n,c,texture_oracle,by_guid=None):
    tree=obj.read_typetree()
    _,doc=mat.selective.material_body((ROOT/f"case{i}-a.mat").read_bytes())
    need(numeric_values(tree,exported=False)==numeric_values(doc,exported=True) and sorted(graph.keywords(tree))==m["keywords"])
    slots=bundle_texenvs(tree["m_SavedProperties"]["m_TexEnvs"]);wanted={x["name"]:x for x in m["b_slots" if n else "a_slots"]}
    need(set(slots)==set(wanted) and len(slots)==9)
    seen={};native=False
    for k,(pp,uv) in slots.items():
        x=wanted[k];need(uv_bits(uv)==uv_bits(x["scale"]+x["offset"]))
        tex=r.ptr(obj,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
        if not x["file_id"]:need(tex is None);continue
        need(tex is not None);key=binary.objkey(tex);g=x["guid"];need(key not in seen or seen[key]==g);seen[key]=g
        if by_guid is not None:need(key==binary.objkey(by_guid[g]))
        need(binary.texture_sig(tex)==texture_oracle[g])
        if g==m["normal"]["guid"]:
            t=tex.read_typetree(check_read=False);need(t["m_ColorSpace"]==0 and join.tx.native.base.source_sampler(t)==m["normal"]["sampler"]);native=True
    need(len(seen)==sum(x["file_id"]!=0 for x in wanted.values()) and native==n)
    return r.ptr(obj,tree["m_Shader"],"Shader",engine=True)

def control_bundle(p,arm,n,c,packet,ref,decoder):
    objects,r=open_bundle(ROOT/"bundles"/arm["name"]/"wm01-materials",arm)
    expected={x["address"]:(x,"Material") for x in p["materials"]};expected.update({x["address"]:(x,"Texture2D") for x in p["textures"]+[m["normal"] for m in p["materials"]]})
    if c:expected[p["candidate"]["address"]]=(p["candidate"],"Shader")
    owners=[x for x in objects if x.type.name=="AssetBundle"];need(len(owners)==1);targets={}
    for e in owners[0].read_typetree()["m_Container"]:
        k,v=e if isinstance(e,(list,tuple)) else (e["first"],e["second"])
        need(k in expected and k not in targets);targets[k]=r.ptr(owners[0],v["asset"],expected[k][1])
    need(set(targets)==set(expected) and len({binary.objkey(o) for o in targets.values()})==21+int(c))
    by_guid={x["guid"]:targets[k] for k,(x,t) in expected.items() if t=="Texture2D"};need(len(by_guid)==17)
    sig={g:binary.texture_sig(t) for g,t in by_guid.items()};keys=[]
    for i,m in enumerate(p["materials"]):
        x=m["normal"];t=by_guid[x["guid"]];tree=t.read_typetree(check_read=False)
        need(sig[x["guid"]]==(x["width"],x["height"],x["mips"],48,x["bytes"],x["sha256"]) and tree["m_ColorSpace"]==0 and join.tx.native.base.source_sampler(tree)==x["sampler"])
        sh=check_material(r,targets[m["address"]],m,i,n,c,sig,by_guid)
        if c:need(not isinstance(sh,tuple) and binary.objkey(sh)==binary.objkey(targets[p["candidate"]["address"]]))
        if i==0 or not c:key=check_shader(sh,objects,m,c,packet,ref,decoder)
        else:key=("candidate",packet["name"])
        if not isinstance(sh,tuple):need(binary.shader_name(sh)==arm["shader_names"][i])
        keys.append(key)
    return sig,keys

def geometry_delta(expected,actual):
    diff,zeros=geo.compare_geometry(expected,actual)
    need(set(diff)<=set(expected)==set(actual) and len(expected)==10)
    return sorted(diff),zeros

def scene_bundle(q,m,z,arm,n,c,sig,shader_key,packet,ref,decoder,o):
    i=q["case_index"];objects,r=open_bundle(ROOT/"scene-bundles"/f"case{i}"/arm["name"]/"wm01-astc-scene",z)
    names=[]
    for owner in (x for x in objects if x.type.name=="AssetBundle"):
        for e in owner.read_typetree().get("m_Container",[]):names.append(e[0] if isinstance(e,(list,tuple)) else e.get("first",e.get("m_First")))
    need(any(isinstance(x,str) and x.casefold()==q["scene"].casefold() for x in names))
    rr=[x for x in objects if x.type.name=="MeshRenderer"];ff=[x for x in objects if x.type.name=="MeshFilter"];need(len(rr)==len(ff)==1)
    mr,mf=rr[0],ff[0];rd,fd=mr.read_typetree(),mf.read_typetree()
    need(rd["m_Enabled"] in (1,True) and binary.objkey(r.ptr(mr,rd["m_GameObject"],"GameObject"))==binary.objkey(r.ptr(mf,fd["m_GameObject"],"GameObject")))
    chain,same=binary.hierarchy_check(r,mr,rd,q);need(same==3*len(q["chain"]))
    mesh=r.ptr(mf,fd["m_Mesh"],"Mesh");g=binary.mesh_geometry(mesh)
    expected=geo.export_geometry(ROOT/"payload"/q["mesh"]["path"],q["mesh"]["file_id"]);diff,zeros=geometry_delta(expected,g)
    o["last_geometry_observation"]=dict(case_index=i,arm=arm["name"],different_fields=diff,signed_zero_bind_pose_only_count=zeros)
    layout=vertex.observe(expected,g,z["vertex_api"],i)
    o["last_geometry_observation"].update(layout)
    need(len(rd["m_Materials"])==1);obj=r.ptr(mr,rd["m_Materials"][0],"Material")
    sh=check_material(r,obj,m,i,n,c,sig)
    need(check_shader(sh,objects,m,c,packet,ref,decoder)==shader_key)
    return dict(mesh=g,chain=chain,shader=shader_key,diff=diff,layout=layout,normal_native=n,shader_candidate=c)

def verify(a,o):
    history()
    st=load(a.stage);need(st["status"]=="PREPARED_SAME_SOURCE_FACTORIAL_SCENES" and st["source_shader_identity_exact"] and st["private_files"]==60)
    s=load(join.ROOT/"scene-plan.json");raw=factor.candidate_source(s,a.candidate,a.candidate_verify,a.run_id)
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json");o.update(phase="editor_receipt",editor_status=r["status"],editor_phase=r["phase"],editor_arm_count=len(r["arms"]),editor_failure_category=r.get("failure_category",""),editor_scene_rows=[len(x.get("scenes",[])) for x in r["arms"]])
    last=[z for x in r["arms"] for z in x.get("scenes",[])]
    if last:o.update(editor_last_case=last[-1]["case_index"],editor_scene_phase=last[-1]["phase"])
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["android_target"] is r["private_guard"] is r["rollback_bytes_exact"] is True and r["status"]=="OBSERVED" and r["phase"]=="complete" and int((ROOT/"editor-exit-code").read_text().strip())==0)
    need([x["name"] for x in r["arms"]]==[x[0] for x in ARMS] and len(p["files"])==60)
    for f in p["files"]:need(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    need((ROOT/"payload"/p["candidate"]["path"]).read_bytes()==raw)
    for i,m in enumerate(p["materials"]):
        for k,h in enumerate(m["arm_sha256"]):need(sha((ROOT/f"case{i}-arm{k}.mat").read_bytes())==h)
    packet,ref=reference(a);need(p["candidate_name"]==packet["name"] and p["candidate_lanes"]==packet["lanes"])
    rows=[];oracles=[];o["completed_scene_bundles"]=0;o["geometry_cases"]=[]
    for k,(arm,(name,n,c)) in enumerate(zip(r["arms"],ARMS,strict=True)):
        o["phase"]="control_"+name
        need(arm["name"]==name and arm["runtime_bump_exact"]==arm["runtime_bump_exposed"]==4 and arm["materials_exact"]==arm["native_exact"]==arm["shader_exact"]==arm["keywords_exact"]==4 and arm["slots_exact"]==36 and arm["texture_identities_exact"]==13 and arm["tracked_before"] and arm["tracked_after"] and arm["bundle_built"])
        sig,keys=control_bundle(p,arm,n,c,packet,ref,a.decoder);oracles.append((sig,keys));need(len(arm["scenes"])==4)
        for i,(q,m,z) in enumerate(zip(p["scenes"],p["materials"],arm["scenes"],strict=True)):
            o.update(phase="scene_"+name,case_index=i)
            need(q["case_index"]==m["case_index"]==z["case_index"]==i and z["hierarchy_depth"]==len(q["chain"]) and z["slots_exact"]==9 and z["unexpected_dependencies"]==0 and z["phase"]=="complete")
            need(all(z[f] is True for f in ("scene_loaded","anchors_exact","mesh_exact","geometry_counts_exact","world_exact","active_layer_exact","material_exact","bump_exact","built")))
            rows.append(scene_bundle(q,m,z,arm,n,c,sig,keys[i],packet,ref,a.decoder,o));o["completed_scene_bundles"]+=1
            if k==0:o["geometry_cases"].append(rows[-1]["layout"])
    need(len(rows)==28 and all(s==oracles[0][0] for s,_ in oracles));vertex.receipt_rows(o["geometry_cases"])
    for i in range(4):
        z=rows[i::4];need(all(x["mesh"]==z[0]["mesh"] and x["chain"]==z[0]["chain"] and x["diff"]==z[0]["diff"] and x["layout"]==z[0]["layout"] for x in z))
        need(z[0]==z[2]==z[6] and z[3]==z[5] and z[0]["shader"]==z[1]["shader"] and z[3]["shader"]==z[4]["shader"] and z[0]["shader"]!=z[3]["shader"])
    o.update(status="OBSERVED_SAME_SOURCE_FACTORIAL_SCENE_ANDROID_BUNDLES",phase="complete",actual_scene_imports=28,scene_bundles=28,control_bundles=7,scene_slots_exact=252,candidate_scene_bundles=12,candidate_scene_pairs_exact=12*524,normal_native_scene_bindings=8,all_texture_control_payloads_invariant=True,critical_geometry_exact=False,critical_geometry_layout_exact=True,vertex_api_layout_observations=28,raw_geometry_fields_exact_per_case=[10,10,10,9],observed_case3_normal_encoding_only=True,upper_bits_semantics_verified=False,mesh_hierarchy_invariant=True,exact_rollback=True,source_shader_identity_exact=True)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_editor_source(self):
        s=editor_source()
        for x in ("Wm01AstcFactorialScene","ArmNames","p.files.Length==60","Wm01IntegratedOriginalFilter.Begin","BuildFiltered(p,dir","m.arm_sha256[k]","ShaderExact(p,m,row,c)","SetArm(p,root,project,0)","GlobalObjectId.GetGlobalObjectIdSlow"):
            self.assertIn(x,s)
        self.assertNotIn("Tracked(p,project,b)",s);self.assertNotIn("ObserveScene(p,q,root,project,r,b)",s)
        self.assertEqual(s.count("BuildPipeline.BuildAssetBundles("),1)
    def test_geometry_critical_classification(self):
        a={k:0 for k in CRITICAL|{"compressed_attributes","bind_pose_matrices","bone_name_hashes","variable_bone_weights"}}
        b=dict(a,vertex_buffer=1);self.assertEqual(geometry_delta(a,b)[0],["vertex_buffer"]);self.assertTrue(CRITICAL&set(geometry_delta(a,b)[0]))
        b=dict(a,compressed_attributes=1);self.assertFalse(CRITICAL&set(geometry_delta(a,b)[0]))

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("join","stage","editor","candidate","candidate-verify","decoder","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_full_scene_import=False,physical_phone=False,production_modified=False,full_game_fanout_verified=False,original_payload_exported=False,XAPK=False)
    try:
        if a.mode=="stage":stage(a,o)
        else:verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ASTC_SHADER_FACTORIAL "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
