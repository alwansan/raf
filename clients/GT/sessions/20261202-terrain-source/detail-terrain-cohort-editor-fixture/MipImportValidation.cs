#if UNITY_EDITOR
// Fixture-only bridge: preserve the exact executeMethod intercepted by the
// existing private editor wrapper. Never use this to admit original assets.
using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
public static class MipImportValidation
{
    const string Scratch="Assets/GTFixtureAuthor";
    const string Marker="AUTHORED_TERRAIN_COHORT_ONLY_V1";
    [Serializable] public class FixtureInput:TerrainCohortEditor.Input {
        public bool synthetic_only;public string fixture_marker;
    }
    [Serializable] public class Result {
        public string run_id,phase="compiled",failure_category="",unity_version,backend;
        public bool synthetic_only=true,compiled=true;
        public int texture_metas,terrain_metas;
    }
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
    static void Need(bool v){if(!v)throw new InvalidOperationException();}
    static string Arg(string n){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,n);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static string Sha(byte[] b){using(var h=SHA256.Create())return String.Concat(h.ComputeHash(b).Select(x=>x.ToString("x2")));}
    static byte[] Read(string p,int limit){var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=limit&&(f.Attributes&FileAttributes.ReparsePoint)==0);return File.ReadAllBytes(p);}
    static void WriteResult(string priv,Result r){File.WriteAllText(Path.Combine(priv,"fixture-bridge.json"),JsonUtility.ToJson(r,true)+"\n",Utf8);}
    static string Expected(string label)=>Sha(Utf8.GetBytes("GT_AUTHORED_ONLY:"+label)).Substring(0,32);
    static void Update(string priv,TerrainCohortEditor.Blob desc,string name,byte[] raw){
        Need(desc!=null&&desc.blob==name&&raw.Length>0&&raw.Length<=256*1024);
        File.WriteAllBytes(Path.Combine(priv,name),raw);desc.bytes=raw.Length;desc.sha256=Sha(raw);
    }
    static void Canonicalize(FixtureInput cfg,string priv,Result r){
        Need(cfg!=null&&cfg.synthetic_only&&cfg.fixture_marker==Marker&&cfg.run_id==r.run_id&&
            cfg.textures!=null&&cfg.textures.Length==13&&cfg.terrains!=null&&cfg.terrains.Length==33&&
            !Directory.Exists(Scratch)&&!Directory.Exists("Assets/GTOriginal"));
        Directory.CreateDirectory(Scratch);
        try{
            r.phase="texture_metas";
            for(int i=0;i<13;i++){
                var x=cfg.textures[i];string label="t"+i.ToString("D2"),p=Scratch+"/"+label+".png";
                Need(x.index==i&&x.guid==Expected("texture:"+i)&&x.png.blob==label+"_png.bytes"&&x.meta.blob==label+"_meta.bytes");
                byte[] png=Read(Path.Combine(priv,x.png.blob),128*1024*1024),meta=Read(Path.Combine(priv,x.meta.blob),256*1024);
                Need(Sha(png)==x.png.sha256&&Sha(meta)==x.meta.sha256);
                File.WriteAllBytes(p,png);File.WriteAllBytes(p+".meta",meta);
                AssetDatabase.ImportAsset(p,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                var importer=AssetImporter.GetAtPath(p) as TextureImporter;Need(importer!=null);
                importer.textureType=TextureImporterType.Default;importer.mipmapEnabled=true;importer.isReadable=true;
                importer.sRGBTexture=true;importer.textureCompression=TextureImporterCompression.Uncompressed;importer.SaveAndReimport();
                var obj=AssetDatabase.LoadMainAssetAtPath(p) as Texture2D;
                Need(obj!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out string g,out long id)&&g==x.guid&&id==2800000);
                Need(Sha(Read(p,128*1024*1024))==x.png.sha256);
                Update(priv,x.meta,label+"_meta.bytes",Read(p+".meta",256*1024));
                Need(AssetDatabase.DeleteAsset(p));r.texture_metas++;
            }
            r.phase="terrain_metas";
            string template=Scratch+"/template.asset";
            var t=new TerrainData();t.heightmapResolution=33;t.size=new Vector3(32,10,32);t.SetDetailResolution(16,8);
            AssetDatabase.CreateAsset(t,template);AssetDatabase.SaveAssets();
            Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(t,out string old,out long tid)&&tid==15600000);
            string m=Utf8.GetString(Read(template+".meta",256*1024));
            Need(Regex.Matches(m,@"(?m)^guid: [0-9a-f]{32}\r?$").Count==1&&
                Regex.IsMatch(m,@"(?m)^guid: "+old+@"\r?$")&&Regex.IsMatch(m,@"(?m)^  mainObjectFileID: 15600000\r?$"));
            for(int i=0;i<33;i++){
                var row=cfg.terrains[i];string label="d"+i.ToString("D2");
                Need(row.index==i&&row.guid==Expected("terrain:"+i)&&row.file_id==tid&&row.guid!=old);
                Update(priv,row.meta,label+"_meta.bytes",Utf8.GetBytes(m.Replace("guid: "+old,"guid: "+row.guid)));r.terrain_metas++;
            }
            Resources.UnloadAsset(t);Need(AssetDatabase.DeleteAsset(template));
        }finally{
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            if(AssetDatabase.IsValidFolder(Scratch))Need(AssetDatabase.DeleteAsset(Scratch));
            else if(Directory.Exists(Scratch))Directory.Delete(Scratch,true);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        }
        Need(!Directory.Exists(Scratch)&&!File.Exists(Scratch+".meta")&&r.texture_metas==13&&r.terrain_metas==33);
        File.WriteAllText(Path.Combine(priv,"input.json"),JsonUtility.ToJson(cfg)+"\n",Utf8);
    }
    public static void Run(){
        string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");
        var r=new Result{run_id=run,unity_version=Application.unityVersion,backend=SystemInfo.graphicsDeviceType.ToString()};
        bool guarded=false;
        try{
            Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            Need(Utf8.GetString(Read(Path.Combine(priv,"editor-output-private"),512)).Trim()==run);
            guarded=true;
            // This reference requires the complete actual editor draft to compile.
            Need(typeof(TerrainCohortEditor).GetMethod("Run")!=null);
            WriteResult(priv,r);
            var cfg=JsonUtility.FromJson<FixtureInput>(Utf8.GetString(Read(Path.Combine(priv,"input.json"),256*1024)));
            Canonicalize(cfg,priv,r);r.phase="ready";WriteResult(priv,r);
        }catch(Exception e){r.failure_category=e.GetType().Name;if(guarded)WriteResult(priv,r);EditorApplication.Exit(2);return;}
        TerrainCohortEditor.Run();
    }
}
#endif
