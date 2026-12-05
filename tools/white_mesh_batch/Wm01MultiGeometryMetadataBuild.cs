// Diagnostic copies only: restore exact source channel dimension and readability
// independently. No original assets or production material bindings are edited.
using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using RaftGT;
public static class Wm01MultiGeometryMetadataBuild {
 [Serializable] sealed class Input {public string run_id;public int normal_dimension;public bool source_readable;}
 [Serializable] sealed class Receipt {public string status="INCONCLUSIVE",phase="entry",run_id,unity_version,failure_category,bundle_sha256,solo_first_sha256,solo_last_sha256;public bool vulkan_only,staged_copies_unchanged;public int editor_rows_exact;}
 static void Need(bool ok){if(!ok)throw new InvalidOperationException("WM01 multi geometry metadata");}
 static string HashFile(string path){using(var h=SHA256.Create())using(var f=File.OpenRead(path))return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static string BuildSolo(string root,string folder,string asset){
   string output=Path.Combine(root,folder);Need(!Directory.Exists(output));Directory.CreateDirectory(output);
   const string name="wm01-multi-geometry-solo";
   var manifest=BuildPipeline.BuildAssetBundles(output,new[]{new AssetBundleBuild{assetBundleName=name,assetNames=new[]{asset},addressableNames=new[]{"wm01_multi_metadata3"}}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
   Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{name})&&manifest.GetAllDependencies(name).Length==0);
   return HashFile(Path.Combine(output,name));
 }
 static string ReplaceOne(string input,string pattern,string value){
   var re=new Regex(pattern,RegexOptions.Multiline);
   Need(re.Matches(input).Count==1);return re.Replace(input,m=>m.Groups[1].Value+value+m.Groups[2].Value,1);
 }
 public static void Build(){
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"-gtMipRunId");string run=i>=0&&i+1<args.Length?args[i+1]:"";
   string root=Path.GetFullPath(Path.Combine(Application.dataPath,"../../wm01-multi-layout-private"));
   var q=new Receipt{run_id=run,unity_version=Application.unityVersion};int code=2;
   try{
     Need(Application.isBatchMode&&q.unity_version=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&File.ReadAllText(Path.Combine(root,"editor-output-private")).Trim()==run);
     var input=JsonUtility.FromJson<Input>(File.ReadAllText(Path.Combine(root,"direct-mesh","metadata.json")));
     Need(input!=null&&input.run_id==run&&input.normal_dimension>15&&input.normal_dimension<=255&&input.normal_dimension%16==4&&!input.source_readable);
     PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
     q.vulkan_only=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});Need(q.vulkan_only);
     EditorSettings.serializationMode=SerializationMode.ForceText;q.phase="baseline";
     string candidate=File.ReadAllText(Path.Combine(root,"direct-mesh","candidate.sha256")).Trim();
     var paths0=DirectSourceMeshes.Stage(root,run,candidate);Need(paths0.Length==1);
     string original=File.ReadAllText(paths0[0]);Need(original.StartsWith("%YAML"));
     var paths=new[]{paths0[0],"Assets/WM01DirectMeshes/FlagOnly.asset","Assets/WM01DirectMeshes/UnreadableOnly.asset","Assets/WM01DirectMeshes/FlagUnreadable.asset"};
     const string normal=@"^([ \t]*- stream: 0\r?\n[ \t]+offset: 12\r?\n[ \t]+format: 1\r?\n[ \t]+dimension: )4(\r?)$";
     const string readable=@"^(  m_IsReadable: )1(\r?)$";
     q.phase="stage_copies";
     for(int j=1;j<4;j++){
       string x=original;
       if((j&1)!=0)x=ReplaceOne(x,normal,input.normal_dimension.ToString(System.Globalization.CultureInfo.InvariantCulture));
       if((j&2)!=0)x=ReplaceOne(x,readable,"0");
       Need(x!=original&&!File.Exists(paths[j]));File.WriteAllText(paths[j],x);
     }
     var hashes=paths.Select(HashFile).ToArray();Need(hashes.Distinct().Count()==4);
     q.phase="import";AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
     for(int j=0;j<4;j++){
       var m=AssetDatabase.LoadAssetAtPath<Mesh>(paths[j]);
       Need(m!=null&&m.isReadable==((j&2)==0)&&m.vertexCount==26310&&m.vertexBufferCount==1&&m.subMeshCount==3&&m.GetVertexBufferStride(0)==32&&m.GetVertexAttributeDimension(VertexAttribute.Normal)==4&&m.GetVertexAttributeOffset(VertexAttribute.Normal)==12&&!m.HasVertexAttribute(VertexAttribute.TexCoord1)&&m.GetIndexCount(0)==6234&&m.GetIndexCount(1)==96480&&m.GetIndexCount(2)==4032);
       Need(HashFile(paths[j])==hashes[j]);q.editor_rows_exact++;
     }
     q.phase="solo_first";q.solo_first_sha256=BuildSolo(root,"solo-first",paths[3]);
     Need(paths.Select(HashFile).SequenceEqual(hashes));
     q.phase="build";string output=Path.Combine(root,"bundle");Directory.CreateDirectory(output);
     var manifest=BuildPipeline.BuildAssetBundles(output,new[]{new AssetBundleBuild{assetBundleName="wm01-multi-geometry-metadata",assetNames=paths,addressableNames=Enumerable.Range(0,4).Select(j=>"wm01_multi_metadata"+j).ToArray()}},BuildAssetBundleOptions.StrictMode|BuildAssetBundleOptions.ForceRebuildAssetBundle,BuildTarget.Android);
     Need(manifest!=null&&manifest.GetAllAssetBundles().SequenceEqual(new[]{"wm01-multi-geometry-metadata"})&&manifest.GetAllDependencies("wm01-multi-geometry-metadata").Length==0);
     q.phase="solo_last";q.solo_last_sha256=BuildSolo(root,"solo-last",paths[3]);
     q.staged_copies_unchanged=paths.Select(HashFile).SequenceEqual(hashes);Need(q.staged_copies_unchanged);
     q.bundle_sha256=HashFile(Path.Combine(output,"wm01-multi-geometry-metadata"));q.phase="complete";q.status="BUILT";code=0;
   }catch(Exception e){q.failure_category=e.GetType().Name;}
   try{File.WriteAllText(Path.Combine(root,"build.json"),JsonUtility.ToJson(q)+"\n");}catch{code=2;}
   EditorApplication.Exit(code);
 }
}
