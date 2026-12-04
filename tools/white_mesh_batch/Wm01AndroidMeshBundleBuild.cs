// Standalone Android Mesh-only bundle; exact private original exports.
// No generated geometry, material replacement, scene, or draw.
#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
public static class Wm01AndroidMeshBundleBuild {
    [Serializable] public sealed class Blob {
        public string asset_path,blob,meta_blob,sha256,meta_sha256,guid;
        public long file_id;
    }
    [Serializable] public sealed class Item {
        public int material_ordinal;
        public Blob mesh;
    }
    [Serializable] public sealed class Input {
        public string run_id,D_report_sha,candidate_sha;
        public Item[] rows;
    }
    [Serializable] public sealed class ImportObservation {public int material_ordinal,vertex_streams;public bool readable;}
    [Serializable] public sealed class Receipt {
        public string status="INCONCLUSIVE",phase="entry",run_id,unity_version,input_sha256,bundle_sha256,failure_category;
        public int imported_meshes,addresses,manifest_bundles,external_bundle_dependencies;
        public long bundle_bytes;
        public bool android_vulkan,original_mesh_files_exact;
        public List<ImportObservation> import_observations=new List<ImportObservation>();
    }
    static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 mesh bundle gate");}
    static string Sha(string file){
        using(var f=File.OpenRead(file))using(var h=SHA256.Create())
            return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();
    }
    static void Exact(string root,string priv,Blob b,bool imported){
        string p=Path.Combine(root,b.asset_path);
        Need(Sha(Path.Combine(priv,b.blob))==b.sha256&&Sha(Path.Combine(priv,b.meta_blob))==b.meta_sha256);
        if(imported)Need(Sha(p)==b.sha256&&Sha(p+".meta")==b.meta_sha256);
    }
    public static void Build(){
        var args=Environment.GetCommandLineArgs();int j=Array.IndexOf(args,"-gtMipRunId");
        string run=j>=0&&j+1<args.Length?args[j+1]:"";
        string root=Directory.GetParent(Application.dataPath).FullName;
        const string priv="/github/workspace/wm01-mesh-private";
        string output=Path.Combine(root,"ProbeResults");
        var r=new Receipt{run_id=run,unity_version=Application.unityVersion};
        int rc=2;
        try{
            Need(!Directory.Exists(output)&&!String.IsNullOrEmpty(run)&&r.unity_version=="2021.3.45f2"&&
                EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android&&
                File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==run);
            Directory.CreateDirectory(output);
            string input=Path.Combine(priv,"meshes.json");
            r.input_sha256=Sha(input);
            var p=JsonUtility.FromJson<Input>(File.ReadAllText(input));
            Need(p!=null&&p.run_id==run&&p.rows!=null&&p.rows.Length==4&&
                p.rows.Select(x=>x.material_ordinal).Distinct().Count()==4&&p.rows.All(x=>x.material_ordinal>=0&&x.material_ordinal<5));
            Need(p.rows.Select(x=>x.mesh.guid).Distinct().Count()==4);
            r.phase="stage";
            foreach(var x in p.rows){
                var b=x.mesh;string label="mesh"+x.material_ordinal;
                Need(b.asset_path=="Assets/WM01Mesh/"+label+".asset"&&b.blob==label+".bytes"&&b.meta_blob==label+".meta.bytes"&&b.file_id!=0);
                Exact(root,priv,b,false);
                string target=Path.Combine(root,b.asset_path);
                Need(!File.Exists(target)&&!File.Exists(target+".meta"));
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                File.Copy(Path.Combine(priv,b.blob),target,false);
                File.Copy(Path.Combine(priv,b.meta_blob),target+".meta",false);
            }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            foreach(var x in p.rows){
                var b=x.mesh;var mesh=AssetDatabase.LoadMainAssetAtPath(b.asset_path) as Mesh;
                Need(mesh!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(mesh,out string guid,out long id)&&guid==b.guid&&id==b.file_id);
                Exact(root,priv,b,true);r.imported_meshes++;
                r.import_observations.Add(new ImportObservation{material_ordinal=x.material_ordinal,vertex_streams=mesh.vertexBufferCount,readable=mesh.isReadable});
            }
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            r.android_vulkan=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan});
            Need(r.android_vulkan);
            r.phase="build";
            var paths=p.rows.Select(x=>x.mesh.asset_path).ToArray();
            var names=p.rows.Select(x=>"wm01_mesh"+x.material_ordinal).ToArray();
            r.addresses=names.Length;
            string dir=Path.Combine(output,"Private");Directory.CreateDirectory(dir);
            var manifest=BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{
                assetBundleName="wm01-meshes",assetNames=paths,addressableNames=names
            }},BuildAssetBundleOptions.ForceRebuildAssetBundle|BuildAssetBundleOptions.StrictMode,BuildTarget.Android);
            Need(manifest!=null);
            r.manifest_bundles=manifest.GetAllAssetBundles().Length;
            r.external_bundle_dependencies=manifest.GetAllDependencies("wm01-meshes").Length;
            Need(r.manifest_bundles==1&&r.external_bundle_dependencies==0);
            var file=Path.Combine(dir,"wm01-meshes");
            r.bundle_bytes=new FileInfo(file).Length;Need(r.bundle_bytes>0&&r.bundle_bytes<=512L*1024*1024);
            r.bundle_sha256=Sha(file);
            foreach(var x in p.rows)Exact(root,priv,x.mesh,true);
            Need(Sha(input)==r.input_sha256);
            r.original_mesh_files_exact=true;r.phase="complete";r.status="OBSERVED_ANDROID_MESH_BUNDLE_BUILD";rc=0;
        }catch(Exception e){r.failure_category=e.GetType().Name;}
        Directory.CreateDirectory(output);
        File.WriteAllText(Path.Combine(output,"build-safe.json"),JsonUtility.ToJson(r,true)+"\n");
        EditorApplication.Exit(rc);
    }
}
#endif
