#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;
using UnityEngine.Rendering;
using RaftGT;

namespace RaftAndroid.Editor
{
    // Source-staged, SHA-pinned contract. No fallback and no other shader filter.
    public sealed class Rank2ProductionScope : IDisposable
    {
        const string CandidateSha="4a4484da1000a79a220e40d0f851b5f8a05c9af7a3fa678eb57a1b489bcdca2b";
        const string VariantPath="Assets/GTRank2ProductionVariants.shadervariants";
        static readonly int[] Counts={8,13,8,4};
        static readonly PassType[] Modes={PassType.ForwardBase,PassType.ForwardAdd,PassType.Deferred,PassType.ShadowCaster};
        [Serializable] sealed class Config {
            public int schema;
            public long admission_run;
            public string shader_guid,candidate_sha256,engine_manifest_sha256,source_manifest_sha256;
        }
        [Serializable] sealed class Variant { public string[] keywords; }
        [Serializable] sealed class Pass { public string passType; public Variant[] variants; }
        [Serializable] sealed class Contract {
            public int schema_version;
            public string candidate_sha256,source_manifest_sha256;
            public Pass[] passes;
            public Rank2BundleCompilerFilter.FilterPass[] filter_passes;
        }
        Shader target;
        ShaderVariantCollection collection;
        UnityEngine.Object[] prior;
        string shaderPath,enginePath,engineSha,configPath,configSha;
        bool active,created,preloadChanged;
        static void Need(bool ok,string reason) { if(!ok)throw new BuildFailedException(reason); }
        static string Hash(string path) {
            using(var f=File.OpenRead(path))
            using(var h=SHA256.Create()) return String.Concat(h.ComputeHash(f).Select(b=>b.ToString("x2")));
        }
        static bool Hex(string s,int n) {return s!=null&&s.Length==n&&s.All(c=>(c>='0'&&c<='9')||(c>='a'&&c<='f'));}
        static string[] Key(string[] s) {
            Need(s!=null&&s.All(k=>!String.IsNullOrEmpty(k)&&!k.StartsWith("GT_ORIGINAL_921_"))&&s.Distinct().Count()==s.Length,"Rank2ProductionKeywordShape");
            return s.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
        }
        public static Rank2ProductionScope Begin() {
            var scope=new Rank2ProductionScope();
            try {scope.Prepare();return scope;}
            catch {scope.Dispose();throw;}
        }
        void Prepare() {
            Need(Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android,
                "Rank2ProductionEditorTarget");
            Need(PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan}),
                "Rank2ProductionVulkanOnly");
            string root=Directory.GetParent(Application.dataPath).FullName;
            configPath=Path.Combine(root,"GTPrivateRank2/config.json");
            enginePath=Path.Combine(root,"GTPrivateRank2/engine.json");
            Need(File.Exists(configPath)&&File.Exists(enginePath),"Rank2ProductionContractMissing");
            configSha=Hash(configPath);
            var c=JsonUtility.FromJson<Config>(File.ReadAllText(configPath));
            Need(c!=null&&c.schema==1&&c.admission_run==46615723314L&&c.candidate_sha256==CandidateSha&&
                Hex(c.shader_guid,32)&&Hex(c.source_manifest_sha256,64)&&Hex(c.engine_manifest_sha256,64),"Rank2ProductionConfig");
            engineSha=Hash(enginePath);
            Need(engineSha==c.engine_manifest_sha256,"Rank2ProductionEngineHash");
            var e=JsonUtility.FromJson<Contract>(File.ReadAllText(enginePath));
            Need(e!=null&&e.schema_version==2&&e.candidate_sha256==CandidateSha&&e.source_manifest_sha256==c.source_manifest_sha256&&
                e.passes!=null&&e.passes.Length==4&&e.filter_passes!=null&&e.filter_passes.Length==4,"Rank2ProductionRouteContract");
            string assetPath=AssetDatabase.GUIDToAssetPath(c.shader_guid);
            Need(!String.IsNullOrEmpty(assetPath)&&assetPath.StartsWith("Assets/")&&assetPath.EndsWith(".shader")&&
                AssetDatabase.AssetPathToGUID(assetPath)==c.shader_guid,"Rank2ProductionShaderIdentity");
            shaderPath=Path.Combine(root,assetPath);
            Need(Hash(shaderPath)==CandidateSha,"Rank2ProductionShaderIdentity");
            target=AssetDatabase.LoadAssetAtPath<Shader>(assetPath);
            Need(target!=null&&target.passCount==4&&!ShaderUtil.ShaderHasError(target),"Rank2ProductionShaderImport");
            string variantFile=Path.Combine(root,VariantPath);
            Need(!File.Exists(variantFile)&&!File.Exists(variantFile+".meta")&&AssetDatabase.LoadMainAssetAtPath(VariantPath)==null,
                "Rank2ProductionVariantCollision");
            collection=new ShaderVariantCollection();
            for(int i=0;i<4;i++) {
                var p=e.passes[i];var f=e.filter_passes[i];
                Need(p!=null&&f!=null&&p.passType==Modes[i].ToString()&&f.passType==p.passType&&
                    p.variants!=null&&f.variants!=null&&p.variants.Length==Counts[i]&&f.variants.Length==Counts[i],"Rank2ProductionPass");
                for(int j=0;j<Counts[i];j++) {
                    var keys=Key(p.variants[j].keywords);
                    // Manifest's registered and filter engine sets must match by
                    // exact set, not guessed row order.
                    Need(f.variants.Count(v=>Key(v.engineKeywords).SequenceEqual(keys))==1,"Rank2ProductionFilterJoin");
                    var v=new ShaderVariantCollection.ShaderVariant(target,Modes[i],keys);
                    Need(collection.Add(v)&&collection.Contains(v),"Rank2ProductionVariantRegistration");
                }
            }
            Need(collection.variantCount==33,"Rank2ProductionVariantPopulation");
            prior=PlayerSettings.GetPreloadedAssets();
            AssetDatabase.CreateAsset(collection,VariantPath);created=true;
            PlayerSettings.SetPreloadedAssets(prior.Concat(new UnityEngine.Object[]{collection}).ToArray());preloadChanged=true;
            AssetDatabase.SaveAssets();
            Rank2BundleCompilerFilter.Begin(target,e.filter_passes);active=true;
            Debug.Log("GT_RANK2_PRODUCTION_FILTER configured=true registeredRoutes=33");
        }
        public void RequireComplete() {
            Need(active,"Rank2ProductionFilterInactive");
            var rows=Rank2BundleCompilerFilter.End();active=false;
            Need(rows!=null&&rows.Length>=4&&rows.Length<=8&&
                rows.Select(r=>r.passIndex.ToString()+":"+r.stage).Distinct().Count()==rows.Length&&
                rows.All(r=>r.passIndex>=0&&r.passIndex<4&&(r.stage=="Vertex"||r.stage=="Fragment")&&
                    r.inputCount==r.keptCount+r.rejectedCount&&r.distinctRoutes==Counts[r.passIndex])&&
                Enumerable.Range(0,4).All(i=>rows.Any(r=>r.passIndex==i&&r.stage=="Vertex"&&r.distinctRoutes==Counts[i])),
                "Rank2ProductionCompilerCoverage");
            Need(!ShaderUtil.ShaderHasError(target)&&Hash(shaderPath)==CandidateSha&&Hash(configPath)==configSha&&Hash(enginePath)==engineSha,
                "Rank2ProductionCommitmentChanged");
            Debug.Log("GT_RANK2_PRODUCTION_FILTER verifiedCallbacks=true registeredRoutes=33 runtimeSelectionVerified=false");
        }
        public void Dispose() {
            if(active){Rank2BundleCompilerFilter.End();active=false;}
            if(preloadChanged){PlayerSettings.SetPreloadedAssets(prior);preloadChanged=false;}
            if(created){
                Need(AssetDatabase.LoadMainAssetAtPath(VariantPath)==collection,"Rank2ProductionVariantOwnership");
                Need(AssetDatabase.DeleteAsset(VariantPath),"Rank2ProductionVariantCleanup");created=false;
                AssetDatabase.SaveAssets();
            } else if(collection!=null)UnityEngine.Object.DestroyImmediate(collection);
        }
    }
}
#endif
