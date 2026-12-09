
 [Serializable] sealed class ImportPlan {public string run_id,guid,meta_sha256,shader_sha256;}
 [Serializable] sealed class ImportProbe {
   public string run_id,unity_version,plan_sha256,failure_category;
   public bool control_bundle_built,input_hash_exact,meta_hash_exact,shader_loaded,asset_path_guid_exact,local_id_exact,shader_name_exact,property_count_exact,editor_supported,reference_built,after_bundle_supported;
   public int editor_pass_count=-1,editor_shader_errors=-1,after_bundle_pass_count=-1;
 }
 static void ProbeBefore(string root,string run,ImportProbe p,string asset,string expectedHash){
   string planPath=Path.Combine(root,"import-probe-input.json");p.plan_sha256=HashFile(planPath);
   var plan=JsonUtility.FromJson<ImportPlan>(File.ReadAllText(planPath));Need(plan!=null&&plan.run_id==run&&plan.shader_sha256==expectedHash);
   Need(System.Text.RegularExpressions.Regex.IsMatch(plan.guid,@"^[a-f][a-f0-9]{31}$")&&asset=="Assets/Wm02Candidate.shader");
   // Deliberately authored shader, never presented as an original material.
   const string control="Assets/Wm02BeforeImportControl.shader";
   File.WriteAllText(control,"Shader \"Hidden/WM02/BeforeImportControl\" { SubShader { Pass { CGPROGRAM\n#pragma vertex vert\n#pragma fragment frag\n#include \"UnityCG.cginc\"\nfloat4 vert(float4 v:POSITION):SV_POSITION { return UnityObjectToClipPos(v); }\nfloat4 frag():SV_Target { return float4(1,1,1,1); }\nENDCG\n} } }\n");
   AssetDatabase.ImportAsset(control,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
   var sh=AssetDatabase.LoadAssetAtPath<Shader>(control);Need(sh!=null&&sh.passCount==1);
   string dir=Path.Combine(root,"probe-control-bundle");Directory.CreateDirectory(dir);
   const string name="wm02-before-import";
   var m=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=new[]{control}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
   p.control_bundle_built=m!=null&&m.GetAllAssetBundles().SequenceEqual(new[]{name})&&m.GetAllDependencies(name).Length==0&&ShaderUtil.GetShaderMessages(sh).All(x=>x.severity.ToString()!="Error");
   Need(p.control_bundle_built);
   Need(!File.Exists(asset)&&!File.Exists(asset+".meta"));
   p.input_hash_exact=HashFile(Path.Combine(root,"candidate.shader"))==plan.shader_sha256;
   p.meta_hash_exact=HashFile(Path.Combine(root,"candidate.shader.meta"))==plan.meta_sha256;
   Need(p.input_hash_exact&&p.meta_hash_exact);
   File.Copy(Path.Combine(root,"candidate.shader"),asset);File.Copy(Path.Combine(root,"candidate.shader.meta"),asset+".meta");
   Need(HashFile(asset)==expectedHash&&HashFile(asset+".meta")==plan.meta_sha256);
 }
 static void ObserveImport(string root,ImportProbe p,Shader sh,string asset,string expectedName,string expectedHash){
   var plan=JsonUtility.FromJson<ImportPlan>(File.ReadAllText(Path.Combine(root,"import-probe-input.json")));
   p.input_hash_exact=p.input_hash_exact&&HashFile(asset)==expectedHash;
   p.asset_path_guid_exact=AssetDatabase.AssetPathToGUID(asset)==plan.guid;
   p.shader_loaded=sh!=null;
   if(sh==null)return;
   string g;long id;
   p.local_id_exact=AssetDatabase.TryGetGUIDAndLocalFileIdentifier(sh,out g,out id)&&g==plan.guid&&id==4800000;
   p.shader_name_exact=sh.name==expectedName;p.property_count_exact=sh.GetPropertyCount()==16;
   p.editor_pass_count=sh.passCount;p.editor_supported=sh.isSupported;
   p.editor_shader_errors=ShaderUtil.GetShaderMessages(sh).Count(x=>x.severity.ToString()=="Error");
 }
