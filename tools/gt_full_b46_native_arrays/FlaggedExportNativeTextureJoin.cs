// Private source-texture identity join; no payload or identity emitted.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class MipImportValidation {
    const string Priv="/github/workspace/gt-mip-import-private/native-join";
    const string Root="Assets/GTNativeJoin";
    [Serializable] sealed class Tex {public int index,width,height,depth,mips,format,rawBytes,filter,aniso,wrapU,wrapV,wrapW;public bool srgb,isArray;public float bias;public string rawSha,guid,name;public long fileId;}
    [Serializable] sealed class ShaderItem {public string asset,guid,sha256,metaSha256;public long fileId;}
    [Serializable] sealed class Slot {public string name;public int textureIndex;public float[] uv;}
    [Serializable] sealed class Mat {public int index;public long fileId;public string guid,sha256,metaSha256;public Slot[] slots;}
    [Serializable] sealed class Plan {public int schema;public ShaderItem shader;public Tex[] textures;public Mat[] materials;}
    [Serializable] sealed class Report {public int textureCount,textureBytes,mipExtents,samplerExact;}
    [Serializable] sealed class SceneReceipt {
        public string runId,unityVersion,phase="guard",planSha;
        public bool guardVerified,vulkan,shaderIdentity,sourcePacketUnchanged;
        public int textureAssets,textureReadbacks,textureBytes,mipExtents,samplerReadbacks,textureIdentityReadbacks,materialAssets,materialIdentityReadbacks,materialShaderMatches,materialNonnullMatches,materialNullMatches,materialUvMatches,materialSerializedUnchanged,materialMetaUnchanged;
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
    static void Save(SceneReceipt r){File.WriteAllText(Path.Combine(Priv,"../native-texture-join-result.json"),JsonUtility.ToJson(r,true));}
    static string RejoinMeta(string text,string guid,long fid){
        var rx=new Regex(@"(?m)^guid: [0-9a-f]{32}\r?$");Need(rx.Matches(text).Count==1&&Regex.IsMatch(guid,@"^[0-9a-f]{32}$"));
        Need(Regex.IsMatch(text,@"(?m)^NativeFormatImporter:\s*$"));
        var m=Regex.Matches(text,@"(?m)^  mainObjectFileID: ([0-9]+)\r?$");
        Need(m.Count==1&&long.Parse(m[0].Groups[1].Value)==fid);
        return rx.Replace(text,x=>"guid: "+guid+(x.Value.EndsWith("\r")?"\r":""),1);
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
                Need(a.depth==1&&(a.format==10||a.format==12));var fmt=a.format==10?TextureFormat.DXT1:TextureFormat.DXT5;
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
    static void VerifyTexture(Texture tex,Tex a,SceneReceipt r){
        Need(tex!=null&&tex.width==a.width&&tex.height==a.height&&(int)tex.filterMode==a.filter&&tex.anisoLevel==a.aniso&&(int)tex.wrapModeU==a.wrapU&&(int)tex.wrapModeV==a.wrapV&&(int)tex.wrapModeW==a.wrapW&&Equal(tex.mipMapBias,a.bias));
        var raw=Input("texture-"+a.index.ToString("D2")+".raw",a.rawSha,a.rawBytes);int cursor=0,ext=0;
        if(a.isArray){var t=tex as Texture2DArray;Need(t!=null&&t.depth==a.depth&&t.mipmapCount==a.mips&&(int)t.graphicsFormat==a.format);for(int l=0;l<a.depth;l++)for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m,l);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        else{var t=tex as Texture2D;Need(t!=null&&(int)t.format==a.format&&t.mipmapCount==a.mips&&GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==a.srgb);for(int m=0;m<a.mips;m++){var z=t.GetPixelData<byte>(m);int n=Bytes(a,m);Need(z.Length==n&&cursor+n<=raw.Length);for(int j=0;j<n;j++)Need(z[j]==raw[cursor+j]);cursor+=n;ext++;}}
        Need(cursor==raw.Length);r.textureReadbacks++;r.textureBytes+=cursor;r.mipExtents+=ext;r.samplerReadbacks++;
    }

    public static void Run(){
        var r=new SceneReceipt{unityVersion=Application.unityVersion};Plan plan=null;int rc=1;
        try{
            r.runId=Arg("-gtMipRunId");Need(Arg("-gtMipPrivate")=="/github/workspace/gt-mip-import-private"&&r.unityVersion=="2021.3.45f2");
            Need(Regex.IsMatch(r.runId,@"^[0-9]+-[0-9]+-[0-9a-f]{40}$")&&File.ReadAllText(Path.Combine(Priv,"../editor-output-private")).Trim()==r.runId);
            r.guardVerified=true;r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&(int)PlayerSettings.colorSpace==1&&(int)QualitySettings.activeColorSpace==1);
            string pp=Path.Combine(Priv,"texture-join-plan.json");r.planSha=Hash(pp);plan=JsonUtility.FromJson<Plan>(File.ReadAllText(pp));
            Need(plan!=null&&plan.schema==1&&plan.textures.Length==49&&plan.materials.Length==16&&plan.textures.Count(x=>x.isArray)==1&&plan.textures.Sum(x=>(long)x.rawBytes)==128102208&&plan.textures.Sum(x=>x.mips*x.depth)==566&&plan.materials.Sum(x=>x.slots.Length)==96);
            Need(plan.textures.Select((x,i)=>x.index==i&&Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$")&&x.fileId==(x.isArray?18700000:2800000)).All(x=>x)&&plan.materials.Select((x,i)=>x.index==i&&Regex.IsMatch(x.guid,@"^[0-9a-f]{32}$")&&x.fileId==2100000).All(x=>x));
            Need(plan.textures.Select(x=>x.guid).Concat(plan.materials.Select(x=>x.guid)).Append(plan.shader.guid).Distinct().Count()==66);
            r.phase="shader";Save(r);
            var sh=AssetDatabase.LoadAssetAtPath<Shader>(plan.shader.asset);
            r.shaderIdentity=Identity(sh,plan.shader.guid,plan.shader.fileId)&&Hash(Full(plan.shader.asset))==plan.shader.sha256&&Hash(Full(plan.shader.asset)+".meta")==plan.shader.metaSha256&&!ShaderUtil.ShaderHasError(sh);
            Need(r.shaderIdentity);
            Need(!AssetDatabase.IsValidFolder(Root)&&!AssetDatabase.IsValidFolder("Assets/GTNativeStaging"));
            Need(!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeJoin"))&&!string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets","GTNativeStaging")));
            string saved=Path.Combine(Priv,"native-saved");Need(!Directory.Exists(saved));Directory.CreateDirectory(saved);
            EditorSettings.serializationMode=SerializationMode.ForceBinary;
            r.phase="create_native";Save(r);
            var upload=new Report();
            foreach(var t in plan.textures){
                Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(t.guid)));
                string temp="Assets/GTNativeStaging/texture-"+t.index.ToString("D2")+".asset";var tex=MakeTex(t,upload);
                AssetDatabase.CreateAsset(tex,temp);AssetDatabase.SaveAssets();
                string generated;long local;Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out generated,out local)&&local==t.fileId);
                string target=Path.Combine(saved,"texture-"+t.index.ToString("D2")+".asset");
                File.Copy(Full(temp),target,false);
                File.WriteAllText(target+".meta",RejoinMeta(File.ReadAllText(Full(temp)+".meta"),t.guid,t.fileId));
                Need(AssetDatabase.DeleteAsset(temp));r.textureAssets++;Save(r);
            }
            Need(AssetDatabase.DeleteAsset("Assets/GTNativeStaging"));
            r.phase="rejoin_identity";Save(r);
            AssetDatabase.StartAssetEditing();
            try{
                foreach(var t in plan.textures){
                    string final=Full(TexturePath(t.index)),source=Path.Combine(saved,"texture-"+t.index.ToString("D2")+".asset");
                    File.Copy(source,final,false);File.Copy(source+".meta",final+".meta",false);
                }
            }finally{AssetDatabase.StopAssetEditing();}
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            r.phase="readback";Save(r);var textures=new Texture[49];
            foreach(var t in plan.textures){
                var tex=AssetDatabase.LoadAssetAtPath<Texture>(TexturePath(t.index));
                Need(Identity(tex,t.guid,t.fileId));r.textureIdentityReadbacks++;
                VerifyTexture(tex,t,r);textures[t.index]=tex;Save(r);
            }
            Need(r.textureReadbacks==49&&r.textureBytes==128102208&&r.mipExtents==566&&r.samplerReadbacks==49);
            r.phase="material_import";Save(r);
            AssetDatabase.StartAssetEditing();
            try{
                foreach(var m in plan.materials){
                    Need(string.IsNullOrEmpty(AssetDatabase.GUIDToAssetPath(m.guid)));
                    string source=Path.Combine(Priv,"material-"+m.index.ToString("D2")+".mat");
                    Need(Hash(source)==m.sha256&&Hash(source+".meta")==m.metaSha256);
                    File.Copy(source,Full(MaterialPath(m.index)),false);File.Copy(source+".meta",Full(MaterialPath(m.index))+".meta",false);
                }
            }finally{AssetDatabase.StopAssetEditing();}
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            r.phase="material_links";Save(r);
            foreach(var m in plan.materials){
                string path=MaterialPath(m.index);var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
                if(mat==null)continue;
                r.materialAssets++;
                if(Identity(mat,m.guid,m.fileId))r.materialIdentityReadbacks++;
                if(mat.shader==sh)r.materialShaderMatches++;
                if(Hash(Full(path))==m.sha256)r.materialSerializedUnchanged++;
                if(Hash(Full(path)+".meta")==m.metaSha256)r.materialMetaUnchanged++;
                foreach(var s in m.slots){
                    Need(s.textureIndex>=-1&&s.textureIndex<49&&s.uv.Length==4);
                    if(!mat.HasProperty(s.name))continue;
                    var actual=mat.GetTexture(s.name);
                    if(s.textureIndex<0){if(actual==null)r.materialNullMatches++;}
                    else if(actual==textures[s.textureIndex])r.materialNonnullMatches++;
                    var scale=mat.GetTextureScale(s.name);var offset=mat.GetTextureOffset(s.name);
                    if(Equal(scale.x,s.uv[0])&&Equal(scale.y,s.uv[1])&&Equal(offset.x,s.uv[2])&&Equal(offset.y,s.uv[3]))r.materialUvMatches++;
                }
                Save(r);
            }
            r.sourcePacketUnchanged=Hash(pp)==r.planSha&&plan.textures.All(t=>Hash(Path.Combine(Priv,"texture-"+t.index.ToString("D2")+".raw"))==t.rawSha)&&plan.materials.All(m=>Hash(Path.Combine(Priv,"material-"+m.index.ToString("D2")+".mat"))==m.sha256&&Hash(Path.Combine(Priv,"material-"+m.index.ToString("D2")+".mat.meta"))==m.metaSha256);
            Need(r.sourcePacketUnchanged&&Hash(Full(plan.shader.asset))==plan.shader.sha256&&Hash(Full(plan.shader.asset)+".meta")==plan.shader.metaSha256);
            r.phase="complete";rc=0;
        }catch(Exception){}finally{try{Save(r);}finally{EditorApplication.Exit(rc);}}
    }
}
