using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class Fire34UnityValidation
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
