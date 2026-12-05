// Private source-texture identity join; no payload or identity emitted.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private/native-join";
    const string Root="Assets/GTNativeJoin";
    [Serializable] sealed class Tex {public int index,width,height,depth,mips,format,rawBytes,filter,aniso,wrapU,wrapV,wrapW;public bool srgb,isArray;public int sourceUsage;public float bias;public string rawSha,guid,name;public long fileId;}
    [Serializable] sealed class Plan {public int schema,rawBytes,mipExtents;public Tex[] textures;}
    [Serializable] sealed class Report {public int textureCount,textureBytes,mipExtents,samplerExact;}
    [Serializable] sealed class SceneReceipt {
        public string runId,unityVersion,phase="guard",planSha;
        public bool guardVerified,vulkan;
        public int attempted,textureAssets,textureReadbacks,textureBytes,mipExtents,samplerReadbacks,textureIdentityReadbacks,nameReadbacks,createFailures,importFailures,readbackFailures;
        public int nameAfterCreate,nameRepairAttempted,nameAfterSave,loadedReadbacks,guidPathReadbacks,payloadReadbacks,payloadBytes,payloadMipExtents,independentSamplerReadbacks,usageSetAttempted,usageAfterSave,usageReadbacks;
        public bool formatSupported,enumExact;
    }
    static void Need(bool b){if(!b)throw new InvalidOperationException("GT_native_texture_join");}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);Need(i>=0&&i+1<a.Length&&a.Count(x=>x==k)==1);return a[i+1];}
    static string Hash(string p){var f=new FileInfo(p);Need(f.Exists&&f.Length<=256L*1024*1024);using(var sha=SHA256.Create())using(var s=File.OpenRead(p))return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
    static byte[] Input(string name,string pin,int size){var p=Path.Combine(Priv,name);Need(Regex.IsMatch(pin,@"^[0-9a-f]{64}$")&&Hash(p)==pin);var b=File.ReadAllBytes(p);Need(b.Length==size);return b;}
    static bool Equal(float a,float b){return !float.IsNaN(a)&&!float.IsInfinity(a)&&a==b;}
    static int Bytes(Tex a,int mip){int w=Math.Max(1,a.width>>mip),h=Math.Max(1,a.height>>mip);return checked(((w+3)/4)*((h+3)/4)*(a.format==10?8:16));}
    static string Full(string p){Need(p.StartsWith("Assets/"));return Path.Combine(Application.dataPath,p.Substring(7));}
    static string TexturePath(int i){return Root+"/texture-"+i.ToString("D2")+".asset";}
    static string MaterialPath(int i){return Root+"/material-"+i.ToString("D2")+".mat";}
    static bool Identity(UnityEngine.Object o,string guid,long fid){string g;long id;return o!=null&&AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out g,out id)&&g==guid&&id==fid;}
    static void Save(SceneReceipt r){File.WriteAllText(Path.Combine(Priv,"../expanded-native-result.json"),JsonUtility.ToJson(r,true));}
    static string RejoinMeta(string text,string guid,long fid){
        var rx=new Regex(@"(?m)^guid: [0-9a-f]{32}\r?$");Need(rx.Matches(text).Count==1&&Regex.IsMatch(guid,@"^[0-9a-f]{32}$"));
        Need(Regex.IsMatch(text,@"(?m)^NativeFormatImporter:\s*$"));
        var m=Regex.Matches(text,@"(?m)^  mainObjectFileID: ([0-9]+)\r?$");
        Need(m.Count==1&&long.Parse(m[0].Groups[1].Value)==fid);
        return rx.Replace(text,x=>"guid: "+guid+(x.Value.EndsWith("\r")?"\r":""),1);
    }
    static int Usage(Texture2D t){
        if(t==null)return -1;var p=new SerializedObject(t).FindProperty("m_LightmapFormat");
        return p!=null&&(p.propertyType==SerializedPropertyType.Integer||p.propertyType==SerializedPropertyType.Enum)?p.intValue:-1;
    }
    static void SetUsage(Texture2D t,int n){
        var so=new SerializedObject(t);var p=so.FindProperty("m_LightmapFormat");
        Need(p!=null&&(p.propertyType==SerializedPropertyType.Integer||p.propertyType==SerializedPropertyType.Enum));
        p.intValue=n;so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(t);
    }
    static Texture MakeTex(Tex a,Report r){
        var raw=Input("texture-"+a.index.ToString("D2")+".raw",a.rawSha,a.rawBytes);Texture tex=null;int cursor=0,ext=0;
        try{
            if(a.isArray){
                var fmt=a.srgb?GraphicsFormat.RGBA_DXT5_SRGB:GraphicsFormat.RGBA_DXT5_UNorm;Need((int)fmt==a.format);
                var t=new Texture2DArray(a.width,a.height,a.depth,fmt,TextureCreationFlags.MipChain,a.mips);tex=t;
                Need(t.graphicsFormat==fmt&&t.depth==a.depth&&t.mipmapCount==a.mips);
                for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){int n=Bytes(a,m);Need(cursor+n<=raw.Length);t.SetPixelData(raw,m,l,cursor);cursor+=n;}
                Need(cursor==raw.Length);t.Apply(false,false);cursor=0;
                for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){int n=Bytes(a,m);var z=t.GetPixelData<byte>(m,l);Need(z.Length==n);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}
            }else{
                Need(a.depth==1&&a.format==25&&a.sourceUsage==3);var fmt=TextureFormat.BC7;
                var t=new Texture2D(a.width,a.height,fmt,a.mips,!a.srgb);tex=t;Need(t.format==fmt&&t.mipmapCount==a.mips&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==a.srgb);
                t.LoadRawTextureData(raw);t.Apply(false,false);
                for(int m=0;m<a.mips;m++){int n=Bytes(a,m);var z=t.GetPixelData<byte>(m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}
            }
            Need(cursor==raw.Length&&tex.width==a.width&&tex.height==a.height);
            tex.name=a.name;tex.filterMode=(FilterMode)a.filter;tex.anisoLevel=a.aniso;tex.wrapModeU=(TextureWrapMode)a.wrapU;tex.wrapModeV=(TextureWrapMode)a.wrapV;tex.wrapModeW=(TextureWrapMode)a.wrapW;tex.mipMapBias=a.bias;
            Need((int)tex.filterMode==a.filter&&tex.anisoLevel==a.aniso&&(int)tex.wrapModeU==a.wrapU&&(int)tex.wrapModeV==a.wrapV&&(int)tex.wrapModeW==a.wrapW&&Equal(tex.mipMapBias,a.bias));
            r.textureCount++;r.textureBytes+=raw.Length;r.mipExtents+=ext;r.samplerExact++;return tex;
        }catch{if(tex!=null)UnityEngine.Object.DestroyImmediate(tex);throw;}
    }
    static bool SamplerExact(Texture tex,Tex a){return tex!=null&&tex.width==a.width&&tex.height==a.height&&(int)tex.filterMode==a.filter&&tex.anisoLevel==a.aniso&&(int)tex.wrapModeU==a.wrapU&&(int)tex.wrapModeV==a.wrapV&&(int)tex.wrapModeW==a.wrapW&&Equal(tex.mipMapBias,a.bias);}
    static void VerifyTexture(Texture tex,Tex a,SceneReceipt r){
        Need(tex!=null&&tex.width==a.width&&tex.height==a.height);
        var raw=Input("texture-"+a.index.ToString("D2")+".raw",a.rawSha,a.rawBytes);int cursor=0,ext=0;
        if(a.isArray){var t=tex as Texture2DArray;Need(t!=null&&t.depth==a.depth&&t.mipmapCount==a.mips&&(int)t.graphicsFormat==a.format);for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m,l);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        else{var t=tex as Texture2D;Need(t!=null&&(int)t.format==a.format&&t.mipmapCount==a.mips&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==a.srgb);for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        Need(cursor==raw.Length);r.textureReadbacks++;r.textureBytes+=cursor;r.mipExtents+=ext;r.samplerReadbacks++;
    }



    public static void Run(){
        var r=new SceneReceipt{unityVersion=Application.unityVersion};int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")=="/github/workspace/gt-mip-import-private"&&r.unityVersion=="2021.3.45f2");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"../editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1);
            string pp=Path.Combine(Priv,"texture-join-plan.json");r.planSha=Hash(pp);var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(pp));
            Need(plan!=null&&plan.schema==1&&plan.textures!=null&&plan.textures.Length==1&&plan.textures.Sum(x=>(long)x.rawBytes)==plan.rawBytes&&plan.rawBytes==1398128&&plan.textures.Sum(x=>x.mips)==plan.mipExtents&&plan.mipExtents==11);
            Need(plan.textures.Select((x,i)=>x.index==i&&!x.isArray&&x.depth==1&&x.width==1024&&x.height==1024&&x.format==25&&!x.srgb&&x.mips==11&&x.sourceUsage==3&&x.fileId==2800000&&Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$")).All(x=>x)&&plan.textures.Select(x=>x.guid).Distinct().Count()==plan.textures.Length);
            Need(!AssetDatabase.IsValidFolder(Root)&&!AssetDatabase.IsValidFolder("Assets/GTNativeStaging"));
            Need(!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeJoin"))&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeStaging")));
            r.enumExact=(int)TextureFormat.BC7==25;r.formatSupported=SystemInfo.SupportsTextureFormat(TextureFormat.BC7);Need(r.enumExact&&r.formatSupported);
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            string saved=Path.Combine(Priv,"native-saved");Directory.CreateDirectory(saved);
            r.phase="sequential_native_admission";Save(r);
            foreach(var t in plan.textures){
                string temp="Assets/GTNativeStaging/texture-"+t.index.ToString("D2")+".asset";
                string final=TexturePath(t.index);
                string staged=Path.Combine(saved,"texture-"+t.index.ToString("D2")+".asset");
                int phase=0;Texture tex=null;bool ok=false;
                r.attempted++;
                try{
                    Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(t.guid)));
                    tex=MakeTex(t,new Report());AssetDatabase.CreateAsset(tex,temp);
                    if(tex.name==t.name)r.nameAfterCreate++;
                    else{r.nameRepairAttempted++;tex.name=t.name;EditorUtility.SetDirty(tex);}
                    r.usageSetAttempted++;SetUsage((Texture2D)tex,t.sourceUsage);
                    AssetDatabase.SaveAssets();if(tex.name==t.name)r.nameAfterSave++;
                    if(Usage((Texture2D)tex)==t.sourceUsage)r.usageAfterSave++;
                    string generated;long local;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out generated,out local)&&local==t.fileId);
                    File.Copy(Full(temp),staged,false);File.WriteAllText(staged+".meta",RejoinMeta(File.ReadAllText(Full(temp)+".meta"),t.guid,t.fileId));
                    Need(AssetDatabase.DeleteAsset(temp));tex=null;r.textureAssets++;phase=1;
                    File.Copy(staged,Full(final),false);File.Copy(staged+".meta",Full(final)+".meta",false);
                    AssetDatabase.ImportAsset(final,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                    phase=2;tex=AssetDatabase.LoadAssetAtPath<Texture2D>(final);
                    bool loaded=tex!=null, pathExact=false, identity=false, name=false, sampler=false, payload=false;
                    if(loaded)r.loadedReadbacks++;
                    // Separate checks: name mismatch must never suppress identity, sampler or full raw mip readback.
                    try{pathExact=AssetDatabase.GUIDToAssetPath(t.guid)==final;}catch(Exception){}
                    try{identity=Identity(tex,t.guid,t.fileId);}catch(Exception){}
                    try{name=loaded&&tex.name==t.name;}catch(Exception){}
                    try{sampler=SamplerExact(tex,t);}catch(Exception){}
                    var one=new SceneReceipt();try{VerifyTexture(tex,t,one);payload=true;}catch(Exception){}
                    if(pathExact)r.guidPathReadbacks++;
                    if(identity)r.textureIdentityReadbacks++;
                    if(name)r.nameReadbacks++;
                    if(sampler)r.independentSamplerReadbacks++;
                    if(payload){r.payloadReadbacks++;r.payloadBytes+=one.textureBytes;r.payloadMipExtents+=one.mipExtents;}
                    bool usage=false;try{usage=Usage(tex as Texture2D)==t.sourceUsage;}catch(Exception){}
                    if(usage)r.usageReadbacks++;
                    Need(loaded&&pathExact&&identity&&name&&sampler&&payload&&usage);
                    r.textureReadbacks++;r.samplerReadbacks++;
                    r.textureBytes+=one.textureBytes;r.mipExtents+=one.mipExtents;ok=true;
                }catch(Exception){
                    if(phase==0)r.createFailures++;else if(phase==1)r.importFailures++;else r.readbackFailures++;
                }finally{
                    if(tex!=null){if(EditorUtility.IsPersistent(tex))Resources.UnloadAsset(tex);else UnityEngine.Object.DestroyImmediate(tex);}
                    if(!ok){if(File.Exists(Full(temp)))AssetDatabase.DeleteAsset(temp);if(File.Exists(Full(final)))AssetDatabase.DeleteAsset(final);}
                    if(File.Exists(staged))File.Delete(staged);
                    if(File.Exists(staged+".meta"))File.Delete(staged+".meta");
                    Save(r);
                    if(r.attempted%16==0){EditorUtility.UnloadUnusedAssetsImmediate();GC.Collect();}
                }
            }
            Need(r.attempted==plan.textures.Length&&r.attempted==r.textureReadbacks+r.createFailures+r.importFailures+r.readbackFailures);
            Need(Hash(pp)==r.planSha&&plan.textures.All(t=>Hash(Path.Combine(Priv,"texture-"+t.index.ToString("D2")+".raw"))==t.rawSha));
            r.phase="complete";rc=0;
        }catch(Exception){r.phase="blocked";}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
