
 [Serializable] sealed class AbaPlan {
   public string run_id,input_sha256,candidate_name,candidate_path,candidate_guid,candidate_sha256,meta_sha256,a_sha256,b_sha256;
   public Wm02IntegratedOriginalFilter.Lane[] lanes;
 }
 [Serializable] sealed class AbaArm {public string name,sha256;}
 [Serializable] sealed class AbaImportChecks {
   public bool input_hash_exact,meta_hash_exact,import_returned,shader_loaded,asset_guid_exact,local_id_exact,shader_name_exact,property_count_exact,editor_supported;
   public int editor_pass_count=-1,editor_shader_errors=-1;
 }
 [Serializable] sealed class AbaSceneChecks {
   public string arm,check="scene_open";
   public bool scene_loaded,renderer_filter_exact,material_shader_exact,material_id_exact,mesh_id_exact,geometry_counts_exact,hierarchy_layer_exact,world_within_tolerance,saved_slots_exact;
   public int expected_slots,saved_slot_count=-1,saved_slot_matches,exposed_slot_count;
 }
 [Serializable] sealed class AbaReceipt {
   public string run_id,input_sha256,phase="entry",failure_category;
   public bool complete,restored;
   public AbaArm[] arms;public Wm02IntegratedOriginalFilter.Entry[] compiler_rows;
   public AbaImportChecks import_checks=new AbaImportChecks();public AbaSceneChecks[] scene_checks;
 }
 static void CheckOriginalFiles(string project,Packet p,string matHash){
   foreach(var f in p.files)Need(Hash(AssetPath(project,f.path))==(f.path==p.material?matHash:f.sha256));
 }
 static void OpenAndCheck(Packet p,Shader sh,AbaSceneChecks row){
   row.expected_slots=p.slots.Length;
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
   var scene=EditorSceneManager.OpenScene(p.scene,OpenSceneMode.Single);
   var roots=scene.GetRootGameObjects();var rr=roots.SelectMany(x=>x.GetComponentsInChildren<MeshRenderer>(true)).ToArray();
   var ff=roots.SelectMany(x=>x.GetComponentsInChildren<MeshFilter>(true)).ToArray();
   row.scene_loaded=scene.IsValid()&&scene.isLoaded;
   row.renderer_filter_exact=roots.Length==1&&rr.Length==1&&ff.Length==1&&rr[0].gameObject==ff[0].gameObject&&rr[0].enabled&&rr[0].gameObject.activeInHierarchy;
   Need(row.scene_loaded&&row.renderer_filter_exact);
   row.check="material_mesh_identity";
   var mr=rr[0];var mf=ff[0];var m=mr.sharedMaterial;
   row.material_shader_exact=mr.sharedMaterials.Length==1&&m!=null&&m.shader==sh;
   row.material_id_exact=Id(m,p.material_guid,p.material_id);row.mesh_id_exact=Id(mf.sharedMesh,p.mesh_guid,p.mesh_id);
   Need(row.material_shader_exact&&row.material_id_exact&&row.mesh_id_exact);
   row.check="geometry_counts";
   row.geometry_counts_exact=mf.sharedMesh.vertexCount==p.vertex_count&&mf.sharedMesh.subMeshCount==1&&mf.sharedMesh.GetIndexCount(0)==(uint)p.index_count;
   Need(row.geometry_counts_exact);
   row.check="hierarchy_world";
   int depth=0;for(var t=mr.transform;t!=null;t=t.parent){depth++;Need(depth<=256);}
   row.hierarchy_layer_exact=depth==p.depth&&mr.gameObject.layer==p.layer;
   var world=mr.localToWorldMatrix;row.world_within_tolerance=true;
   for(int y=0;y<4;y++)for(int x=0;x<4;x++)if(!Close(world[y,x],p.world[4*y+x]))row.world_within_tolerance=false;
   Need(row.hierarchy_layer_exact&&row.world_within_tolerance);
   row.check="saved_material_slots";
   row.exposed_slot_count=p.slots.Count(s=>m.HasProperty(s.name));
   var slots=new SerializedObject(m).FindProperty("m_SavedProperties.m_TexEnvs");
   if(slots!=null&&slots.isArray&&slots.arraySize<=4096){
     row.saved_slot_count=slots.arraySize;var seen=new HashSet<int>();
     foreach(var s in p.slots){
       var hits=new List<int>();for(int n=0;n<slots.arraySize;n++)if(SlotMatch(slots.GetArrayElementAtIndex(n),s))hits.Add(n);
       if(hits.Count==1&&seen.Add(hits[0]))row.saved_slot_matches++;
     }
   }
   row.saved_slots_exact=row.saved_slot_count==row.expected_slots&&row.saved_slot_matches==row.expected_slots;
   Need(row.saved_slots_exact);row.check="complete";
 }
 static string BuildArm(string root,string dir,Packet p,Shader sh){
   var folder=Path.Combine(root,dir);Directory.CreateDirectory(folder);
   const string name="wm02-active";
   var manifest=BuildPipeline.BuildAssetBundles(folder,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=new[]{p.scene}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
   Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0&&ShaderUtil.GetShaderMessages(sh).All(m=>m.severity.ToString()!="Error"));
   return Hash(Path.Combine(folder,name));
 }
 static void RunAba(string root,string project,Packet p,string run){
   var q=new AbaReceipt{run_id=run};var arms=new List<AbaArm>();var checks=new List<AbaSceneChecks>();
   string planPath=Path.Combine(root,"aba-input.json"),matPath=AssetPath(project,p.material),originalPath=AssetPath(Path.Combine(root,"payload"),p.material);
   string candidatePath=null,candidateRel=null;bool touched=false;
   try{
     q.input_sha256=Hash(planPath);var plan=JsonUtility.FromJson<AbaPlan>(File.ReadAllText(planPath));
     Need(plan!=null&&plan.run_id==run&&plan.input_sha256==Hash(Path.Combine(root,"input.json"))&&plan.candidate_path=="Assets/Wm02Candidate.shader");
     Need(plan.lanes!=null&&plan.lanes.Length==4&&plan.lanes.Select(x=>x.variants.Length).SequenceEqual(new[]{8,13,8,2}));
     Need(Hash(originalPath)==plan.a_sha256&&Hash(Path.Combine(root,"arm-b.mat"))==plan.b_sha256&&plan.a_sha256!=plan.b_sha256);
     q.phase="baseline_project_files";CheckOriginalFiles(project,p,plan.a_sha256);
     arms.Add(new AbaArm{name="A",sha256=Hash(Path.Combine(root,"bundle","wm02-active"))});
     candidateRel=plan.candidate_path;candidatePath=AssetPath(project,candidateRel);
     Need(!File.Exists(candidatePath)&&!File.Exists(candidatePath+".meta"));
     q.phase="candidate_shader_import";
     var ic=q.import_checks;
     ic.input_hash_exact=Hash(Path.Combine(root,"candidate.shader"))==plan.candidate_sha256;
     ic.meta_hash_exact=Hash(Path.Combine(root,"candidate.shader.meta"))==plan.meta_sha256;
     Need(ic.input_hash_exact&&ic.meta_hash_exact);
     File.Copy(Path.Combine(root,"candidate.shader"),candidatePath);File.Copy(Path.Combine(root,"candidate.shader.meta"),candidatePath+".meta");
     AssetDatabase.ImportAsset(candidateRel,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     ic.import_returned=true;
     var candidate=AssetDatabase.LoadAssetAtPath<Shader>(candidateRel);
     ic.shader_loaded=candidate!=null;ic.asset_guid_exact=AssetDatabase.AssetPathToGUID(candidateRel)==plan.candidate_guid;
     ic.local_id_exact=Id(candidate,plan.candidate_guid,4800000);
     if(candidate!=null){
       ic.shader_name_exact=candidate.name==plan.candidate_name;
       ic.property_count_exact=candidate.GetPropertyCount()==16;
       ic.editor_pass_count=candidate.passCount;ic.editor_supported=candidate.isSupported;
       ic.editor_shader_errors=ShaderUtil.GetShaderMessages(candidate).Count(x=>x.severity.ToString()=="Error");
     }
     // The isolated actual Android import proved editor passCount=6
     // before/after build, while serialized Vulkan topology remained four.
     // Keep identity and support strict. Binary verification must admit
     // exactly four actual passes and all 31 original projected pairs.
     Need(ic.import_returned&&ic.shader_loaded&&ic.asset_guid_exact&&ic.local_id_exact&&ic.shader_name_exact&&ic.property_count_exact&&ic.editor_supported&&ic.editor_shader_errors==0&&(ic.editor_pass_count==4||ic.editor_pass_count==6));
     q.phase="material_pointer_only_import";
     touched=true;File.Copy(Path.Combine(root,"arm-b.mat"),matPath,true);
     AssetDatabase.ImportAsset(p.material,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     var bc=new AbaSceneChecks{arm="B"};checks.Add(bc);OpenAndCheck(p,candidate,bc);CheckOriginalFiles(project,p,plan.b_sha256);
     q.phase="candidate_scene_bundle";
     Wm02IntegratedOriginalFilter.Begin(candidate,plan.lanes);
     try{arms.Add(new AbaArm{name="B",sha256=BuildArm(root,"bundle-b",p,candidate)});}
     finally{q.compiler_rows=Wm02IntegratedOriginalFilter.End();}
     CheckOriginalFiles(project,p,plan.b_sha256);
     q.phase="exact_rollback";
     EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
     File.Copy(originalPath,matPath,true);
     AssetDatabase.ImportAsset(p.material,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
     Need(AssetDatabase.DeleteAsset(candidateRel));Need(!File.Exists(candidatePath)&&!File.Exists(candidatePath+".meta"));
     var original=AssetDatabase.LoadAssetAtPath<Shader>(p.shader);Need(Id(original,p.shader_guid,p.shader_id)&&original.passCount==1);
     var ac=new AbaSceneChecks{arm="A_rollback"};checks.Add(ac);OpenAndCheck(p,original,ac);CheckOriginalFiles(project,p,plan.a_sha256);q.restored=true;
     q.phase="rollback_scene_bundle";
     arms.Add(new AbaArm{name="A_rollback",sha256=BuildArm(root,"bundle-rollback",p,original)});
     CheckOriginalFiles(project,p,plan.a_sha256);Need(Hash(planPath)==q.input_sha256);
     q.complete=true;q.phase="complete";
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   finally{
     if(!q.complete){
       try{
         EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
         if(touched){File.Copy(originalPath,matPath,true);AssetDatabase.ImportAsset(p.material,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);}
         if(candidatePath!=null&&(File.Exists(candidatePath)||File.Exists(candidatePath+".meta"))){
           AssetDatabase.DeleteAsset(candidateRel);if(File.Exists(candidatePath))File.Delete(candidatePath);if(File.Exists(candidatePath+".meta"))File.Delete(candidatePath+".meta");
         }
         CheckOriginalFiles(project,p,Hash(originalPath));q.restored=true;
       }catch{q.restored=false;}
     }
     q.arms=arms.ToArray();q.scene_checks=checks.ToArray();File.WriteAllText(Path.Combine(root,"aba-build.json"),JsonUtility.ToJson(q)+"\n");
   }
 }
