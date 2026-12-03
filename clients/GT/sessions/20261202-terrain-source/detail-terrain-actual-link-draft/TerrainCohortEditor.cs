#if UNITY_EDITOR
// Draft for an exclusively disposable project, never a production import.
// Private input is withheld from Assets until the existing editor log guard.
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class TerrainCohortEditor
{
    const string Root="Assets/GTOriginal";
    const int Max=128*1024*1024;
    const ImportAssetOptions Sync=ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate;
    [Serializable] public class Blob { public string blob,sha256; public int bytes; }
    [Serializable] public class Sampler { public int filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w; }
    [Serializable] public class TextureRow {
        public int index,width,height,mips,format; public long file_id;
        public string guid,asset_path; public bool selected,srgb;
        public Blob png,meta,raw; public Sampler sampler;
    }
    [Serializable] public class TerrainRow {
        public int index,exact_type_tokens; public long file_id; public string guid,asset_path;
        public int[] prototype_indices,preload_indices; public Blob before,after,meta;
    }
    [Serializable] public class Input {
        public string run_id; public TextureRow[] textures; public TerrainRow[] terrains;
    }
    [Serializable] public class Snapshot {
        public int index,bytes; public string blob,sha256;
    }
    [Serializable] public class Receipt {
        public string status="INCONCLUSIVE",phase="start",run_id,input_sha256,backend,unity_version,failure_category="";
        public bool private_guard,public_setter_used=false,rollback_attempted,rollback_bytes_exact;
        public bool device=false,production_integration=false,XAPK=false,full_dependency_closure_proven=false;
        public int baseline_links,candidate_links,restored_links,native_storage_exact,restored_textures;
        public Snapshot[] A,B,A_prime;
    }
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
    static void Need(bool v){if(!v)throw new InvalidOperationException();}
    static bool GuidOk(string s)=>s!=null&&Regex.IsMatch(s,"^[0-9a-f]{32}$")&&s!=new string('0',32);
    static string Sha(byte[] b){using(var h=SHA256.Create())return String.Concat(h.ComputeHash(b).Select(x=>x.ToString("x2")));}
    static byte[] Read(string p,int max=Max){
        var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=max&&(f.Attributes&FileAttributes.ReparsePoint)==0);
        var b=File.ReadAllBytes(p);Need(b.Length>0&&b.Length<=max);return b;
    }
    static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static void Refresh(){AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);}
    static void Import(string p){AssetDatabase.ImportAsset(p,Sync);}
    static byte[] Bytes(string priv,Blob b,string expected){
        Need(b!=null&&b.blob==expected&&b.bytes>0&&b.bytes<=Max&&b.sha256!=null&&Regex.IsMatch(b.sha256,"^[0-9a-f]{64}$"));
        var raw=Read(Path.Combine(priv,b.blob));Need(raw.Length==b.bytes&&Sha(raw)==b.sha256);return raw;
    }
    static string T(TextureRow x)=>Root+"/Textures/t"+x.index.ToString("D2");
    static string D(TerrainRow x)=>Root+"/Terrain/d"+x.index.ToString("D2");
    static string Native(TextureRow x)=>T(x)+".asset";
    static string PathFor(TextureRow x,bool candidate)=>candidate&&x.selected?Native(x):x.asset_path;
    static string Label(string prefix,int i,string tail)=>prefix+i.ToString("D2")+tail+".bytes";
    static void Validate(Input cfg,string priv,string run){
        Need(cfg!=null&&cfg.run_id==run&&cfg.textures!=null&&cfg.textures.Length==13&&cfg.terrains!=null&&cfg.terrains.Length==33);
        var guids=new HashSet<string>();long total=0;int selected=0,lower=0,links=0,tokens=0,nonempty=0;
        var used=new HashSet<int>();
        for(int i=0;i<13;i++){
            var x=cfg.textures[i];Need(x!=null&&x.index==i&&x.asset_path==T(x)+".png"&&GuidOk(x.guid)&&guids.Add(x.guid)&&x.file_id==2800000);
            total+=Bytes(priv,x.png,Label("t",i,"_png")).Length;total+=Bytes(priv,x.meta,Label("t",i,"_meta")).Length;
            if(x.selected){
                selected++;Need(x.width>0&&x.width<=8192&&x.height>0&&x.height<=8192&&x.mips>1&&x.mips<=15&&x.format==12&&x.srgb&&x.sampler!=null);
                lower+=x.mips-1;total+=Bytes(priv,x.raw,Label("t",i,"_raw")).Length;
            }
        }
        for(int i=0;i<33;i++){
            var x=cfg.terrains[i];Need(x!=null&&x.index==i&&x.asset_path==D(x)+".asset"&&GuidOk(x.guid)&&guids.Add(x.guid)&&x.file_id!=0);
            Need(x.prototype_indices!=null&&x.preload_indices!=null&&x.prototype_indices.Length<=196&&
                x.prototype_indices.SequenceEqual(x.preload_indices)&&x.prototype_indices.All(k=>k>=0&&k<13));
            foreach(int k in x.prototype_indices)used.Add(k);
            links+=x.prototype_indices.Length;if(x.prototype_indices.Length>0)nonempty++;
            int n=2*x.prototype_indices.Count(k=>cfg.textures[k].selected);Need(n==x.exact_type_tokens);tokens+=n;
            var a=Bytes(priv,x.before,Label("d",i,"_before"));var b=Bytes(priv,x.after,Label("d",i,"_after"));
            Need(a.Length==b.Length);int diff=0;
            for(int j=0;j<a.Length;j++)if(a[j]!=b[j]){Need(a[j]==51&&b[j]==50);diff++;}
            Need(diff==n);total+=(long)a.Length+b.Length+Bytes(priv,x.meta,Label("d",i,"_meta")).Length;
        }
        Need(guids.Count==46&&selected==6&&lower==45&&links==196&&tokens==290&&nonempty==27&&used.Count==13&&total<=2L*1024*1024*1024);
    }
    static void Put(string p,byte[] b){Directory.CreateDirectory(Path.GetDirectoryName(p));File.WriteAllBytes(p,b);}
    static void RestoreFiles(Input cfg,string priv){
        foreach(var x in cfg.textures){
            if(x.selected){if(File.Exists(Native(x)))File.Delete(Native(x));if(File.Exists(Native(x)+".meta"))File.Delete(Native(x)+".meta");}
            Put(x.asset_path,Bytes(priv,x.png,Label("t",x.index,"_png")));
            Put(x.asset_path+".meta",Bytes(priv,x.meta,Label("t",x.index,"_meta")));
        }
        foreach(var x in cfg.terrains){
            Put(x.asset_path,Bytes(priv,x.before,Label("d",x.index,"_before")));
            Put(x.asset_path+".meta",Bytes(priv,x.meta,Label("d",x.index,"_meta")));
        }
        Refresh();foreach(var x in cfg.textures)Import(x.asset_path);foreach(var x in cfg.terrains)Import(x.asset_path);
    }
    static void Match(string p,Blob b){var raw=Read(p);Need(raw.Length==b.bytes&&Sha(raw)==b.sha256);}
    static Texture2D TextureIdentity(TextureRow x,bool candidate){
        string p=PathFor(x,candidate);var obj=AssetDatabase.LoadMainAssetAtPath(p) as Texture2D;
        Need(obj!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out string g,out long id)&&g==x.guid&&id==x.file_id&&
            AssetDatabase.GetAssetPath(obj)==p&&AssetDatabase.GUIDToAssetPath(g)==p&&
            AssetDatabase.AssetPathToGUID(p,AssetPathToGUIDOptions.OnlyExistingAssets)==g&&EditorUtility.IsPersistent(obj)&&AssetDatabase.IsMainAsset(obj));
        var imp=AssetImporter.GetAtPath(p);Need(imp!=null);
        if(candidate&&x.selected){
            Need(imp.GetType().FullName=="UnityEditor.NativeFormatImporter"||imp.GetType().FullName=="UnityEditor.AssetImporter");
            Need(AssetDatabase.GetMainAssetTypeAtPath(p)==typeof(Texture2D));
            string m=Utf8.GetString(Read(p+".meta",256*1024));
            Need(Regex.Matches(m,@"(?m)^guid: [0-9a-f]{32}\r?$").Count==1&&Regex.IsMatch(m,@"(?m)^guid: "+x.guid+@"\r?$")&&
                Regex.Matches(m,@"(?m)^NativeFormatImporter:[ \t]*\r?$").Count==1&&!Regex.IsMatch(m,@"(?m)^TextureImporter:")&&
                Regex.Matches(m,@"(?m)^  mainObjectFileID: 2800000\r?$").Count==1);
        }else Need(imp is TextureImporter);
        return obj;
    }
    static void VerifyRollback(Input cfg,Receipt r){
        int n=0;foreach(var x in cfg.textures){
            TextureIdentity(x,false);Match(x.asset_path,x.png);Match(x.asset_path+".meta",x.meta);
            if(x.selected)Need(!File.Exists(Native(x))&&!File.Exists(Native(x)+".meta")&&
                String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(Native(x),AssetPathToGUIDOptions.OnlyExistingAssets)));
            n++;
        }
        foreach(var x in cfg.terrains){Match(x.asset_path,x.before);Match(x.asset_path+".meta",x.meta);}
        r.restored_textures=n;r.rollback_bytes_exact=true;
    }
    static int Public(Input cfg,TerrainRow row,bool candidate){
        var obj=AssetDatabase.LoadMainAssetAtPath(row.asset_path) as TerrainData;
        Need(obj!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out string guid,out long id)&&guid==row.guid&&id==row.file_id&&
            EditorUtility.IsPersistent(obj)&&AssetDatabase.IsMainAsset(obj)&&AssetDatabase.GUIDToAssetPath(guid)==row.asset_path);
        try{
            var values=obj.detailPrototypes;Need(values.Length==row.prototype_indices.Length);
            var deps=new HashSet<string>(AssetDatabase.GetDependencies(row.asset_path,false));
            for(int i=0;i<values.Length;i++){
                var x=cfg.textures[row.prototype_indices[i]];
                Need(values[i].prototype==null&&values[i].prototypeTexture==TextureIdentity(x,candidate)&&deps.Contains(PathFor(x,candidate)));
                if(x.selected)Need(!deps.Contains(candidate?x.asset_path:Native(x)));
            }
            return values.Length;
        }finally{Resources.UnloadAsset(obj);}
    }
    static Snapshot[] Capture(Input cfg,string priv,string phase,bool candidate,out int count){
        count=0;var list=new List<Snapshot>();
        foreach(var row in cfg.terrains){
            int n=Public(cfg,row,candidate);
            // Persist a copy of the editor representation via Unity's serializer.
            // No setters or guessed preload field paths. Binary reader must
            // independently prove the exact ordered lists or reject this route.
            AssetDatabase.ForceReserializeAssets(new[]{row.asset_path},ForceReserializeAssetsOptions.ReserializeAssets);
            Import(row.asset_path);Need(Public(cfg,row,candidate)==n);
            var raw=Read(row.asset_path);string name=phase+"_d"+row.index.ToString("D2")+".terrain.bytes";
            using(var f=new FileStream(Path.Combine(priv,name),FileMode.CreateNew,FileAccess.Write))f.Write(raw,0,raw.Length);
            list.Add(new Snapshot{index=row.index,blob=name,bytes=raw.Length,sha256=Sha(raw)});count+=n;
            Match(row.asset_path+".meta",row.meta);
        }
        Need(count==196);return list.ToArray();
    }
    static void ApplySampler(Texture2D obj,Sampler s){
        Need(s.filter_mode>=0&&s.filter_mode<=2&&s.aniso>=0&&s.aniso<=16&&s.wrap_u>=0&&s.wrap_u<=3&&s.wrap_v>=0&&s.wrap_v<=3&&s.wrap_w>=0&&s.wrap_w<=3);
        float bias=BitConverter.ToSingle(BitConverter.GetBytes(s.mip_bias_bits),0);Need(!float.IsNaN(bias)&&!float.IsInfinity(bias));
        obj.filterMode=(FilterMode)s.filter_mode;obj.anisoLevel=s.aniso;obj.mipMapBias=bias;
        obj.wrapModeU=(TextureWrapMode)s.wrap_u;obj.wrapModeV=(TextureWrapMode)s.wrap_v;obj.wrapModeW=(TextureWrapMode)s.wrap_w;
    }
    static bool SamplerEqual(Texture2D obj,Sampler s)=> (int)obj.filterMode==s.filter_mode&&obj.anisoLevel==s.aniso&&
        BitConverter.ToInt32(BitConverter.GetBytes(obj.mipMapBias),0)==s.mip_bias_bits&&
        (int)obj.wrapModeU==s.wrap_u&&(int)obj.wrapModeV==s.wrap_v&&(int)obj.wrapModeW==s.wrap_w;
    static void Convert(TextureRow x,string priv){
        var raw=Bytes(priv,x.raw,Label("t",x.index,"_raw"));
        TextureIdentity(x,false);Need(AssetDatabase.DeleteAsset(x.asset_path));Refresh();
        Need(!File.Exists(x.asset_path)&&!File.Exists(x.asset_path+".meta")&&
            String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(x.asset_path,AssetPathToGUIDOptions.OnlyExistingAssets))&&
            AssetDatabase.LoadAssetAtPath<Texture2D>(x.asset_path)==null&&!File.Exists(Native(x)));
        var obj=new Texture2D(x.width,x.height,TextureFormat.DXT5,x.mips,false);obj.name="gt_detail";
        obj.LoadRawTextureData(raw);ApplySampler(obj,x.sampler);obj.Apply(false,false);
        Need(obj.GetRawTextureData<byte>().ToArray().SequenceEqual(raw));
        AssetDatabase.CreateAsset(obj,Native(x));AssetDatabase.SaveAssets();
        string old=AssetDatabase.AssetPathToGUID(Native(x));Resources.UnloadAsset(obj);
        Need(GuidOk(old)&&old!=x.guid);
        string meta=Utf8.GetString(Read(Native(x)+".meta",256*1024));
        Need(Regex.Matches(meta,@"(?m)^guid: [0-9a-f]{32}\r?$").Count==1&&
            Regex.IsMatch(meta,@"(?m)^guid: "+old+@"\r?$")&&Regex.Matches(meta,@"(?m)^NativeFormatImporter:[ \t]*\r?$").Count==1);
        // Only Unity-generated disposable native meta changes; original PNG
        // and TerrainData meta are always restored byte-for-byte.
        Put(Native(x)+".meta",Utf8.GetBytes(meta.Replace("guid: "+old,"guid: "+x.guid)));
        Refresh();Import(Native(x));var saved=TextureIdentity(x,true);
        Need(saved.width==x.width&&saved.height==x.height&&saved.mipmapCount==x.mips&&saved.format==TextureFormat.DXT5&&
            saved.isReadable&&GraphicsFormatUtility.IsSRGBFormat(saved.graphicsFormat)&&SamplerEqual(saved,x.sampler)&&
            saved.GetRawTextureData<byte>().ToArray().SequenceEqual(raw));
        Resources.UnloadAsset(saved);
    }
    static void Exercise(Input cfg,string priv,Receipt r){
        Need(!Directory.Exists(Root)&&!File.Exists(Root+".meta"));
        var previous=EditorSettings.serializationMode;
        try{
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            r.phase="baseline_import";RestoreFiles(cfg,priv);
            r.phase="baseline_capture";r.A=Capture(cfg,priv,"A",false,out r.baseline_links);
            r.phase="native_conversion";
            foreach(var x in cfg.textures.Where(t=>t.selected)){Convert(x,priv);r.native_storage_exact++;}
            Need(r.native_storage_exact==6);
            r.phase="candidate_import";
            foreach(var row in cfg.terrains){Put(row.asset_path,Bytes(priv,row.after,Label("d",row.index,"_after")));Match(row.asset_path+".meta",row.meta);}
            Refresh();foreach(var row in cfg.terrains)Import(row.asset_path);
            r.phase="candidate_capture";r.B=Capture(cfg,priv,"B",true,out r.candidate_links);
            foreach(var x in cfg.textures.Where(t=>!t.selected)){Match(x.asset_path,x.png);Match(x.asset_path+".meta",x.meta);}
            r.phase="restored_capture";RestoreFiles(cfg,priv);r.A_prime=Capture(cfg,priv,"A_prime",false,out r.restored_links);
        }finally{
            string phase=r.phase;r.phase="rollback";r.rollback_attempted=true;
            try{RestoreFiles(cfg,priv);VerifyRollback(cfg,r);r.phase=phase;}
            finally{EditorSettings.serializationMode=previous;}
        }
        Need(r.A!=null&&r.B!=null&&r.A_prime!=null&&r.rollback_bytes_exact&&r.restored_textures==13&&
            r.baseline_links==196&&r.candidate_links==196&&r.restored_links==196);
        r.status="OBSERVED_EDITOR_PUBLIC_COHORT_ABA";r.phase="complete";
    }
    public static void Run(){
        string priv=Arg("-gtMipPrivate"),run=Arg("-gtMipRunId");int exit=2;
        var r=new Receipt{run_id=run,backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion};
        // Nothing copied into Assets and no private receipt written until
        // the caller's existing guard has been verified.
        try{
            r.phase="environment";Need(Application.isBatchMode&&r.unity_version=="2021.3.45f2"&&
                SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan&&QualitySettings.activeColorSpace==ColorSpace.Linear);
            r.phase="guard";
            string p=Path.GetFullPath(priv),project=Path.GetFullPath(Directory.GetCurrentDirectory()).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar;
            Need(!p.StartsWith(project,StringComparison.Ordinal)&&Utf8.GetString(Read(Path.Combine(priv,"editor-output-private"),512)).Trim()==run);
            r.private_guard=true;r.phase="manifest";var raw=Read(Path.Combine(priv,"input.json"),256*1024);
            r.input_sha256=Sha(raw);var cfg=JsonUtility.FromJson<Input>(Utf8.GetString(raw));Validate(cfg,priv,run);
            Exercise(cfg,priv,r);exit=0;
        }catch(Exception e){r.failure_category=e.GetType().Name;}
        if(r.private_guard){
            try{using(var f=new FileStream(Path.Combine(priv,"editor-cohort-raw.json"),FileMode.CreateNew,FileAccess.Write)){
                var b=Utf8.GetBytes(JsonUtility.ToJson(r,true)+"\n");f.Write(b,0,b.Length);}}
            catch{exit=2;}
        }
        EditorApplication.Exit(exit);
    }
}
#endif
