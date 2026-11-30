using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;

public static class Fire34NativeBindingValidation
{
    [Serializable] private sealed class Prop {
        public string name, textureDefault;
        public int type, textureDimension;
        public float[] values;
    }
    [Serializable] private sealed class Packet {
        public string runId, sha, keyword, textureSlot;
        public Prop[] properties;
    }
    [Serializable] private sealed class SavedProp { public string name; public int type; public float[] values; }
    [Serializable] private sealed class NativePacket {
        public string runId,candidateSha,rawSha,textureSlot;
        public int width,height,format,mips,filterMode,aniso,biasBits,wrapU,wrapV,wrapW,sourceSavedNumeric;
        public bool srgb,savedKeywordEnabled;
        public float[] uv;
        public SavedProp[] savedProperties;
    }
    [Serializable] private sealed class MipAlpha { public int level; public float[] alpha; }
    [Serializable] private sealed class NativeResult {
        public string runId,candidateSha,rawSha,phase="begin";
        public bool textureDescriptorMatched,samplerMatched,textureBound,uvMatched,savedKeywordMatched;
        public int savedNumericMatched;
        public MipAlpha[] levels;
    }
    private static void NativeProgress(string priv,NativeResult r,string phase) {
        r.phase=phase;
        string path=Path.Combine(priv,"native-result.json");
        string tmp=path+".tmp";
        File.WriteAllText(tmp,JsonUtility.ToJson(r,true));
        if(File.Exists(path)) File.Replace(tmp,path,null); else File.Move(tmp,path);
    }
    private static int Bits(float x) { return BitConverter.ToInt32(BitConverter.GetBytes(x),0); }
    private static float FloatBits(int x) { return BitConverter.ToSingle(BitConverter.GetBytes(x),0); }
    private static string ShaBytes(byte[] data) {
        using(var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(data)).Replace("-","").ToLowerInvariant();
    }
    private static bool Same(Vector4 a,float[] b) {
        return b.Length==4 && Bits(a.x)==Bits(b[0]) && Bits(a.y)==Bits(b[1]) &&
               Bits(a.z)==Bits(b[2]) && Bits(a.w)==Bits(b[3]);
    }
    private static void BindNative(string priv,Packet packet,Material mat,LocalKeyword keyword) {
        var r=new NativeResult {runId=packet.runId,candidateSha=packet.sha};
        NativeProgress(priv,r,"begin");
        var n=JsonUtility.FromJson<NativePacket>(File.ReadAllText(Path.Combine(priv,"native.json")));
        var bytes=File.ReadAllBytes(Path.Combine(priv,"native.raw"));
        Need(n!=null && n.runId==packet.runId && n.candidateSha==packet.sha &&
             n.textureSlot==packet.textureSlot && n.rawSha==ShaBytes(bytes) &&
             n.width==32 && n.height==32 && n.format==12 && n.mips==6 && bytes.Length==1392 &&
             n.uv!=null && n.uv.Length==4 && n.savedProperties!=null && n.savedProperties.Length==n.sourceSavedNumeric);
        Need(SystemInfo.SupportsTextureFormat(TextureFormat.DXT5) && SystemInfo.supportsComputeShaders &&
             QualitySettings.activeColorSpace==ColorSpace.Linear);
        Texture2D t=null;
        try {
            t=new Texture2D(n.width,n.height,TextureFormat.DXT5,n.mips,!n.srgb);
            t.LoadRawTextureData(bytes);t.Apply(false,false);
            r.rawSha=ShaBytes(t.GetRawTextureData<byte>().ToArray());
            r.textureDescriptorMatched=t.width==n.width && t.height==n.height && t.mipmapCount==n.mips &&
                t.format==TextureFormat.DXT5 && GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)==n.srgb && r.rawSha==n.rawSha;
            NativeProgress(priv,r,"texture");Need(r.textureDescriptorMatched);
            Need(n.filterMode>=0 && n.filterMode<=2 && n.aniso>=0 && n.aniso<=16 &&
                 n.wrapU>=0 && n.wrapU<=3 && n.wrapV>=0 && n.wrapV<=3 && n.wrapW>=0 && n.wrapW<=3);
            t.filterMode=(FilterMode)n.filterMode;t.anisoLevel=n.aniso;t.mipMapBias=FloatBits(n.biasBits);
            t.wrapModeU=(TextureWrapMode)n.wrapU;t.wrapModeV=(TextureWrapMode)n.wrapV;t.wrapModeW=(TextureWrapMode)n.wrapW;
            r.samplerMatched=(int)t.filterMode==n.filterMode && t.anisoLevel==n.aniso &&
                Bits(t.mipMapBias)==n.biasBits && (int)t.wrapModeU==n.wrapU &&
                (int)t.wrapModeV==n.wrapV && (int)t.wrapModeW==n.wrapW;
            NativeProgress(priv,r,"sampler");Need(r.samplerMatched);
            foreach(var p in n.savedProperties) {
                Need(p.values!=null && mat.HasProperty(p.name));
                if(p.type==0) {
                    Need(p.values.Length==4);
                    mat.SetColor(p.name,new Color(p.values[0],p.values[1],p.values[2],p.values[3]));
                    Need(Same((Vector4)mat.GetColor(p.name),p.values));
                } else if(p.type==1) {
                    Need(p.values.Length==4);
                    mat.SetVector(p.name,new Vector4(p.values[0],p.values[1],p.values[2],p.values[3]));
                    Need(Same(mat.GetVector(p.name),p.values));
                } else {
                    Need((p.type==2||p.type==3)&&p.values.Length==1);
                    mat.SetFloat(p.name,p.values[0]);Need(Bits(mat.GetFloat(p.name))==Bits(p.values[0]));
                }
                r.savedNumericMatched++;
            }
            mat.SetTexture(n.textureSlot,t);
            mat.SetTextureScale(n.textureSlot,new Vector2(n.uv[0],n.uv[1]));
            mat.SetTextureOffset(n.textureSlot,new Vector2(n.uv[2],n.uv[3]));
            mat.SetKeyword(keyword,n.savedKeywordEnabled);
            r.savedKeywordMatched=mat.IsKeywordEnabled(keyword)==n.savedKeywordEnabled;
            r.textureBound=mat.GetTexture(n.textureSlot)==t;
            Vector2 scale=mat.GetTextureScale(n.textureSlot),offset=mat.GetTextureOffset(n.textureSlot);
            r.uvMatched=Bits(scale.x)==Bits(n.uv[0]) && Bits(scale.y)==Bits(n.uv[1]) &&
                Bits(offset.x)==Bits(n.uv[2]) && Bits(offset.y)==Bits(n.uv[3]);
            NativeProgress(priv,r,"material");
            Need(r.textureBound && r.uvMatched && r.savedKeywordMatched && r.savedNumericMatched==n.sourceSavedNumeric);
            var probe=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/ReadFireAlpha.compute");
            Need(probe!=null);
            int kernel=probe.FindKernel("ReadAlpha");
            r.levels=new MipAlpha[n.mips];
            for(int i=0;i<n.mips;i++) {
                int w=Math.Max(1,n.width>>i),h=Math.Max(1,n.height>>i),count=w*h;
                var buffer=new ComputeBuffer(count,4);
                try {
                    buffer.SetData(Enumerable.Repeat(-10f,count).ToArray());
                    probe.SetTexture(kernel,"_Input",t);probe.SetBuffer(kernel,"_Output",buffer);
                    probe.SetInt("_Width",w);probe.SetInt("_Height",h);probe.SetInt("_Mip",i);
                    probe.Dispatch(kernel,(count+63)/64,1,1);
                    var alpha=new float[count];buffer.GetData(alpha);
                    r.levels[i]=new MipAlpha {level=i,alpha=alpha};
                } finally {buffer.Release();}
                NativeProgress(priv,r,"gpu");
            }
            Need(ShaBytes(t.GetRawTextureData<byte>().ToArray())==n.rawSha && mat.GetTexture(n.textureSlot)==t);
            NativeProgress(priv,r,"complete");
        } finally {
            mat.SetTexture(packet.textureSlot,null);
            if(t!=null) UnityEngine.Object.DestroyImmediate(t);
        }
    }
    [Serializable] private sealed class Result {
        public string runId, importedSha, phase = "guard";
        public bool unityVersionMatched, vulkan, shaderImported, shaderSupported, onePass,
            keywordValid, keywordOverridable, warmupObserved, warmupDeferred = true, shaderHasError, privateAssetRemoved;
        public int propertiesMatched, numericDefaultsMatched, textureDefaultsMatched,
            keywordVariantsRegistered, keywordReadbackCases, shaderErrorCount;
    }
    private static void Need(bool valid) { if (!valid) throw new InvalidOperationException("Fire34PrivateContract"); }
    private static string Sha(string path) {
        using(var sha=SHA256.Create()) using(var s=File.OpenRead(path))
            return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant();
    }
    private static void Checkpoint(string priv, Result result, int number, string phase) {
        result.phase=phase;
        string path=Path.Combine(priv,"checkpoint-"+number.ToString("D2")+".json");
        string tmp=path+".tmp";
        Need(!File.Exists(path) && !File.Exists(tmp));
        byte[] bytes=System.Text.Encoding.UTF8.GetBytes(JsonUtility.ToJson(result,true));
        using(var stream=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
            stream.Write(bytes,0,bytes.Length);stream.Flush(true);
        }
        File.Move(tmp,path);
    }
    public static void Run() {
        string root=Directory.GetParent(Application.dataPath).FullName;
        string priv=Path.Combine(Directory.GetParent(root).FullName,"gt-fire34-unity-private");
        string asset="Assets/Fire34Private.shader";
        string assetPath=Path.Combine(root,asset);
        var result=new Result(); int exit=2;
        Material mat=null; ShaderVariantCollection variants=null;
        bool ownAsset=false;
        try {
            var args=Environment.GetCommandLineArgs();
            int i=Array.IndexOf(args,"-gtFireRunId");
            Need(i>=0 && i+1<args.Length && Directory.Exists(priv));
            result.runId=args[i+1];
            Need(File.ReadAllText(Path.Combine(priv,"editor-output-private")).Trim()==result.runId);
            Checkpoint(priv,result,0,"entry");
            result.unityVersionMatched=Application.unityVersion=="2021.3.45f2";
            result.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            Need(result.unityVersionMatched && result.vulkan);
            Checkpoint(priv,result,1,"vulkan_ready");
            result.phase="candidate";
            var packet=JsonUtility.FromJson<Packet>(File.ReadAllText(Path.Combine(priv,"packet.json")));
            string source=Path.Combine(priv,"candidate.shader");
            Need(packet!=null && packet.runId==result.runId && packet.sha==Sha(source)
                 && packet.properties!=null && packet.properties.Length==3
                 && !File.Exists(assetPath) && !File.Exists(assetPath+".meta"));
            Checkpoint(priv,result,2,"source_verified");
            File.Copy(source,assetPath,false);ownAsset=true;
            result.importedSha=Sha(assetPath);Need(result.importedSha==packet.sha);
            Checkpoint(priv,result,3,"candidate_copied");
            Checkpoint(priv,result,4,"before_import");
            AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(asset);
            result.shaderImported=shader!=null;Need(result.shaderImported);
            result.shaderSupported=shader.isSupported;Need(result.shaderSupported);
            Checkpoint(priv,result,5,"imported");
            mat=new Material(shader);
            result.onePass=mat.passCount==1;Need(result.onePass);
            Checkpoint(priv,result,6,"material_ready");
            result.phase="properties";
            Need(shader.GetPropertyCount()==3 && packet.properties.Select(p=>p.name).Distinct().Count()==3);
            foreach(var p in packet.properties) {
                int at=shader.FindPropertyIndex(p.name);
                Need(at>=0 && (int)shader.GetPropertyType(at)==p.type && p.values!=null && p.values.Length==4);
                result.propertiesMatched++;
                if(p.type==4) {
                    Need(p.name==packet.textureSlot && (int)shader.GetPropertyTextureDimension(at)==p.textureDimension
                         && shader.GetPropertyTextureDefaultName(at)==p.textureDefault);
                    result.textureDefaultsMatched++;
                } else if(p.type==0 || p.type==1) {
                    var v=shader.GetPropertyDefaultVectorValue(at);
                    Need(v.x==p.values[0] && v.y==p.values[1] && v.z==p.values[2] && v.w==p.values[3]);
                    result.numericDefaultsMatched++;
                } else {
                    Need((p.type==2 || p.type==3) && shader.GetPropertyDefaultFloatValue(at)==p.values[0]);
                    if(p.type==3) { var v=shader.GetPropertyRangeLimits(at);Need(v.x==p.values[1] && v.y==p.values[2]); }
                    result.numericDefaultsMatched++;
                }
            }
            Need(result.propertiesMatched==3 && result.numericDefaultsMatched==2 && result.textureDefaultsMatched==1);
            Checkpoint(priv,result,7,"properties_checked");
            Checkpoint(priv,result,8,"before_keyword");
            var keyword=shader.keywordSpace.FindKeyword(packet.keyword);
            result.keywordValid=keyword.isValid;Need(result.keywordValid);
            result.keywordOverridable=keyword.isOverridable;
            variants=new ShaderVariantCollection();
            for(int bit=0;bit<2;bit++) {
                string[] names=bit==1 ? new[]{packet.keyword}:new string[0];
                var v=new ShaderVariantCollection.ShaderVariant(shader,PassType.Normal,names);
                Need(variants.Add(v) && variants.Contains(v));result.keywordVariantsRegistered++;
                mat.SetKeyword(keyword,bit==1);
                Need(mat.IsKeywordEnabled(keyword)==(bit==1));result.keywordReadbackCases++;
            }
            Need(variants.variantCount==2);
            Checkpoint(priv,result,9,"keywords_registered");
            BindNative(priv,packet,mat,keyword);
            // Import/registration is isolated from WarmUp after prior native exit 139.
            // Do not call WarmUp or infer shader execution in this gate.
            result.shaderErrorCount=ShaderUtil.GetShaderMessages(shader).Count(m=>m.severity.ToString()=="Error");
            result.shaderHasError=ShaderUtil.ShaderHasError(shader);
            Need(result.warmupDeferred && !result.warmupObserved && !result.shaderHasError && result.shaderErrorCount==0);
            Need(Sha(assetPath)==packet.sha);
            Checkpoint(priv,result,10,"before_cleanup");
            exit=0;
        } catch(Exception) { exit=2; }
        finally {
            try {
                if(mat!=null) UnityEngine.Object.DestroyImmediate(mat);
                if(variants!=null) UnityEngine.Object.DestroyImmediate(variants);
                if(ownAsset) {
                    AssetDatabase.DeleteAsset(asset);
                    result.privateAssetRemoved=!File.Exists(assetPath) && !File.Exists(assetPath+".meta");
                    if(!result.privateAssetRemoved) { result.phase="cleanup";exit=2; }
                }
            } catch(Exception) { result.phase="cleanup";exit=2; }
            try {
                if(exit==0) {
                    Checkpoint(priv,result,11,"cleanup_done");
                    Checkpoint(priv,result,12,"complete");
                }
            } catch(Exception) { result.phase="cleanup";exit=2; }
            File.WriteAllText(Path.Combine(priv,"editor-result.json"),JsonUtility.ToJson(result,true));
            EditorApplication.Exit(exit);
        }
    }
}
