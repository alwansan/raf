 // Added only to the private case5 experiment, never to a game project.
 [Serializable] sealed class RetentionArm {
   public string label,bundle_sha256,setting;public bool original_files_exact,material_instancing;
   public Wm02IntegratedOriginalFilter.Entry[] compiler_rows;
 }
 [Serializable] sealed class RetentionReceipt {
   public string run_id,input_sha256,phase="entry",failure_category,before_setting,keep_setting,after_setting;
   public bool original_material_instancing,settings_restored,graphics_file_bytes_restored,complete;
   public RetentionArm[] arms;
 }
 static string RetentionName(string x){return new string(x.Where(Char.IsLetterOrDigit).ToArray()).ToLowerInvariant();}
 static SerializedObject RetentionSettings(){
   var g=GraphicsSettings.GetGraphicsSettings();Need(g!=null);
   return new SerializedObject(g);
 }
 static SerializedProperty RetentionProperty(SerializedObject so){
   so.Update();var p=so.FindProperty("m_InstancingStripping");
   Need(p!=null&&p.propertyType==SerializedPropertyType.Enum);
   Need(p.enumNames.Length==3&&p.enumNames.Select(RetentionName).OrderBy(x=>x,StringComparer.Ordinal)
       .SequenceEqual(new[]{"keepall","stripall","stripunused"}));
   return p;
 }
 static string RetentionRead(){
   var so=RetentionSettings();var p=RetentionProperty(so);
   Need(p.enumValueIndex>=0&&p.enumValueIndex<p.enumNames.Length);
   return RetentionName(p.enumNames[p.enumValueIndex]);
 }
 static void RetentionWrite(string value){
   var so=RetentionSettings();var p=RetentionProperty(so);
   int i=Array.FindIndex(p.enumNames,x=>RetentionName(x)==value);Need(i>=0);
   p.enumValueIndex=i;so.ApplyModifiedPropertiesWithoutUndo();AssetDatabase.SaveAssets();
   Need(RetentionRead()==value);
 }
 static RetentionArm RetentionBuild(string root,string project,Packet p,AbaPlan plan,Shader candidate,string label,string folder,string setting,bool originalInstancing){
   var m=AssetDatabase.LoadAssetAtPath<Material>(p.material);
   Need(m!=null&&m.shader==candidate&&m.enableInstancing==originalInstancing&&RetentionRead()==setting);
   CheckOriginalFiles(project,p,plan.b_sha256);
   var a=new RetentionArm{label=label,setting=setting,material_instancing=m.enableInstancing};
   Wm02IntegratedOriginalFilter.Begin(candidate,plan.lanes);
   try{a.bundle_sha256=BuildArm(root,folder,p,candidate);}
   finally{a.compiler_rows=Wm02IntegratedOriginalFilter.End();}
   CheckOriginalFiles(project,p,plan.b_sha256);
   Need(RetentionRead()==setting&&m.enableInstancing==originalInstancing);
   a.original_files_exact=true;return a;
 }
 static string RetentionContrast(string root,string project,Packet p,AbaPlan plan,Shader candidate,AbaReceipt q,string run){
   var z=new RetentionReceipt{run_id=run,input_sha256=Hash(Path.Combine(root,"aba-input.json"))};
   var rows=new List<RetentionArm>();string before=null;
   string graphics=Path.Combine(project,"ProjectSettings","GraphicsSettings.asset"),graphicsHash=null;
   try{
     var m=AssetDatabase.LoadAssetAtPath<Material>(p.material);Need(m!=null&&m.shader==candidate);
     z.original_material_instancing=m.enableInstancing;
     z.before_setting=before=RetentionRead();Need(before=="stripunused");
     Need(File.Exists(graphics));graphicsHash=Hash(graphics);z.phase="default";
     rows.Add(RetentionBuild(root,project,p,plan,candidate,"default","bundle-b-default",before,z.original_material_instancing));
     z.phase="keep_all";RetentionWrite("keepall");z.keep_setting=RetentionRead();
     var kept=RetentionBuild(root,project,p,plan,candidate,"keep_all","bundle-b","keepall",z.original_material_instancing);
     rows.Add(kept);q.compiler_rows=kept.compiler_rows;
     z.phase="restored";RetentionWrite(before);z.after_setting=RetentionRead();
     rows.Add(RetentionBuild(root,project,p,plan,candidate,"restored","bundle-b-default-rollback",before,z.original_material_instancing));
     z.settings_restored=RetentionRead()==before;
     z.graphics_file_bytes_restored=Hash(graphics)==graphicsHash;
     CheckOriginalFiles(project,p,plan.b_sha256);
     Need(z.settings_restored&&z.graphics_file_bytes_restored);z.complete=true;z.phase="complete";
     return kept.bundle_sha256;
   }catch(Exception ex){z.failure_category=ex.GetType().Name;throw;}
   finally{
     if(before!=null){
       try{if(RetentionRead()!=before)RetentionWrite(before);
         z.settings_restored=RetentionRead()==before;
         z.graphics_file_bytes_restored=graphicsHash!=null&&File.Exists(graphics)&&Hash(graphics)==graphicsHash;
       }catch{z.settings_restored=false;z.graphics_file_bytes_restored=false;}
     }
     z.arms=rows.ToArray();File.WriteAllText(Path.Combine(root,"case5-retention-build.json"),JsonUtility.ToJson(z)+"\n");
   }
 }
