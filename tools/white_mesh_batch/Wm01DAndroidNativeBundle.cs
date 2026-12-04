using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftGT
{
    public static class Rank2BundleShaderValidation
    {
        private static readonly int[] Counts = { 8, 13, 8, 4 };
        private static readonly PassType[] Passes = {
            PassType.ForwardBase, PassType.ForwardAdd, PassType.Deferred, PassType.ShadowCaster
        };
        [Serializable] private sealed class PackFile { public string path, file, metaFile, sha256, metaSha256, address, guid; public long fileId; }
        [Serializable] private sealed class PackInput { public string runId, candidateSha; public PackFile[] files; }
        private static PackInput StageOriginals(string privateRoot,string runId,string projectRoot,string candidateSha) {
            var dir=Path.Combine(privateRoot,"integrated");
            var p=JsonUtility.FromJson<PackInput>(File.ReadAllText(Path.Combine(dir,"input.json")));
            if(p==null||p.runId!=runId||p.candidateSha!=candidateSha||p.files.Length!=18||
               p.files.Select(x=>x.path).Distinct().Count()!=18||p.files.Select(x=>x.guid).Distinct().Count()!=18||
               p.files.Select(x=>x.address).Distinct().Count()!=18)throw new InvalidOperationException("WM01PackPopulation");
            foreach(var f in p.files){
                if(!f.path.StartsWith("Assets/",StringComparison.Ordinal)||f.path.Contains("..")||f.path.Contains("\\")||
                    Path.GetFileName(f.file)!=f.file||Path.GetFileName(f.metaFile)!=f.metaFile)
                    throw new InvalidOperationException("WM01PackPath");
                var target=Path.Combine(projectRoot,f.path);var raw=Path.Combine(dir,f.file);var meta=Path.Combine(dir,f.metaFile);
                if(HashFile(raw)!=f.sha256||HashFile(meta)!=f.metaSha256||File.Exists(target)||File.Exists(target+".meta"))
                    throw new InvalidOperationException("WM01PackCommitment");
                Directory.CreateDirectory(Path.GetDirectoryName(target));File.Copy(raw,target,false);File.Copy(meta,target+".meta",false);
            }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            foreach(var f in p.files){
                var obj=AssetDatabase.LoadMainAssetAtPath(f.path);
                if(obj==null||!AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out string g,out long id)||g!=f.guid||id!=f.fileId||
                    HashFile(Path.Combine(projectRoot,f.path))!=f.sha256||HashFile(Path.Combine(projectRoot,f.path)+".meta")!=f.metaSha256)
                    throw new InvalidOperationException("WM01PackImportedIdentity");
            }
            return p;
        }
        [Serializable] private sealed class Variant { public string[] keywords; }
        [Serializable] private sealed class PassRoutes { public string passType; public Variant[] variants; }
        [Serializable] private sealed class RouteManifest
        {
            public int schema_version;
            public string candidate_sha256;
            public string source_manifest_sha256;
            public PassRoutes[] passes;
            public Rank2BundleCompilerFilter.FilterPass[] filter_passes;
        }

        [Serializable]
        private sealed class Result
        {
            public string unityVersion;
            public string runId;
            public string failureType;
            public string checkpoint;
            public int passCount;
            public int propertyCount;
            public int registeredRoutes;
            public int errors;
            public string[] compilerErrorGroups;
            public bool compilerFilterConfigured;
            public int preBuildErrorCount = -1;
            public int preBuildUnmappedGuardCount = -1;
            public Rank2BundleCompilerFilter.SafeRow[] compilerFilterRows;
            public bool androidVulkanOnly;
            public bool privateBundleCompiled;
            public int receiptSchemaVersion;
            public string candidateSha256;
            public string engineRouteManifestSha256;
            public string sourceManifestSha256;
            public string bundleSha256;
            public long bundleBytes;
        }

        public static void Validate()
        {
            var result = new Result { receiptSchemaVersion = 2,
                unityVersion = Application.unityVersion, failureType = "" };
            var output = Path.Combine(Directory.GetParent(Application.dataPath).FullName, "ProbeResults");
            Directory.CreateDirectory(output);
            var receiptPath = Path.Combine(output, "gt-rank2-bundle-unity-safe.json");
            var bundleDirectory = Path.Combine(output, "Private");
            int exitCode = 1;
            try
            {
                result.checkpoint = "fresh_output";
                if (File.Exists(receiptPath) || Directory.Exists(bundleDirectory) || File.Exists(bundleDirectory))
                    throw new InvalidOperationException("Rank2BundleOutputAlreadyExists");
                var args = Environment.GetCommandLineArgs();
                int runIndex = Array.IndexOf(args, "-gtMipRunId");
                if (runIndex < 0 || runIndex + 1 >= args.Length)
                    throw new InvalidOperationException("MissingRunId");
                result.runId = args[runIndex + 1];
                const string privateRoot = "/github/workspace/gt-rank2-bundle-private";
                if (File.ReadAllText(Path.Combine(privateRoot, "editor-output-private")).Trim() != result.runId ||
                    EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android ||
                    !BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Android, BuildTarget.Android))
                    throw new InvalidOperationException("PrivateAndroidEditorGuard");
                if (Application.unityVersion != "2021.3.45f2")
                    throw new InvalidOperationException("UnexpectedEditorVersion");
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan });
                result.androidVulkanOnly = PlayerSettings.GetGraphicsAPIs(BuildTarget.Android)
                    .SequenceEqual(new[] { GraphicsDeviceType.Vulkan });
                const string shaderPath = "Assets/GTRank2Bundle.shader";
                var candidatePath = Path.Combine(Application.dataPath, "GTRank2Bundle.shader");
                var candidateSha=HashFile(Path.Combine(privateRoot,"candidate.shader"));
                var pack=StageOriginals(privateRoot,result.runId,Directory.GetParent(Application.dataPath).FullName,candidateSha);
                result.candidateSha256 = HashFile(candidatePath);
                if(result.candidateSha256!=candidateSha)throw new InvalidOperationException("WM01PackCandidate");
                const string collectionPath = "Assets/GTRank2Bundle.shadervariants";
                result.checkpoint = "import";
                AssetDatabase.ImportAsset(shaderPath,
                    ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
                var shader = AssetDatabase.LoadAssetAtPath<Shader>(shaderPath);
                if (shader == null)
                    throw new InvalidOperationException("Rank2BundleShaderMissing");
                result.passCount = shader.passCount;
                result.propertyCount = shader.GetPropertyCount();
                int originalPropertyCount;
                if (!Int32.TryParse(File.ReadAllText(Path.Combine(privateRoot, "source-property-count")), out originalPropertyCount)
                    || originalPropertyCount < 1 || originalPropertyCount > 128 || result.propertyCount != originalPropertyCount)
                    throw new InvalidOperationException("OriginalSourcePropertyCountMismatch");
                var counts = Counts;
                var passes = new PassType[counts.Length];
                if (result.passCount != counts.Length)
                    throw new InvalidOperationException("Rank2BundleShaderPassCountMismatch");

                result.checkpoint = "register";
                var routePath = Path.Combine(privateRoot, "engine.json");
                var routeInfo = new FileInfo(routePath);
                if (!routeInfo.Exists || routeInfo.Length <= 0 || routeInfo.Length > 16L * 1024 * 1024)
                    throw new InvalidOperationException("Rank2BundleRouteFileSizeInvalid");
                var routeBytes = File.ReadAllBytes(routePath);
                if (routeBytes.Length != routeInfo.Length)
                    throw new InvalidOperationException("Rank2BundleRouteFileSizeChanged");
                result.engineRouteManifestSha256 = HashBytes(routeBytes);
                var routeManifest = JsonUtility.FromJson<RouteManifest>(
                    new UTF8Encoding(false, true).GetString(routeBytes));
                if (routeManifest == null || routeManifest.schema_version != 2 ||
                    routeManifest.candidate_sha256 != result.candidateSha256 ||
                    !IsSha256(routeManifest.source_manifest_sha256))
                    throw new InvalidOperationException("Rank2BundleRouteCommitmentMismatch");
                // Carried commitment only: Unity does not authenticate the private source packet.
                result.sourceManifestSha256 = routeManifest.source_manifest_sha256;
                var routes = routeManifest.passes;
                if (routes == null || (routes.Length != counts.Length ||
                    routes.Where((pass, index) => pass == null || pass.variants == null ||
                        pass.variants.Length != counts[index]).Any()))
                    throw new InvalidOperationException("Rank2BundleEngineRouteCountMismatch");
                for (int pass = 0; pass < routes.Length; ++pass)
                {
                    PassType actual;
                    if (!Enum.TryParse(routes[pass].passType, out actual) ||
                        actual.ToString() != routes[pass].passType ||
                        !new[] { PassType.Normal, PassType.ForwardBase, PassType.ForwardAdd,
                            PassType.Deferred, PassType.ShadowCaster }.Contains(actual))
                        throw new InvalidOperationException("Rank2BundleUnprovedPassType");
                    if (actual != Passes[pass]) throw new InvalidOperationException("Rank2PassModeMismatch");
                    passes[pass] = actual;
                }
                var collection = new ShaderVariantCollection();
                for (int pass = 0; pass < passes.Length; ++pass)
                {
                    for (int variant = 0; variant < counts[pass]; ++variant)
                    {
                        var keywords = routes[pass].variants[variant].keywords;
                        if (keywords == null || keywords.Any(key => key.StartsWith("GT_ORIGINAL_921_")) ||
                            keywords.Distinct().Count() != keywords.Length)
                            throw new InvalidOperationException("Rank2BundleSyntheticOrDuplicateKeyword");
                        var variantEntry = new ShaderVariantCollection.ShaderVariant(shader, passes[pass], keywords);
                        if (!collection.Add(variantEntry) || !collection.Contains(variantEntry))
                            throw new InvalidOperationException("Rank2BundleVariantNotRegistered");
                        ++result.registeredRoutes;
                    }
                }
                AssetDatabase.CreateAsset(collection, collectionPath);
                var materials=pack.files.Where(f=>f.path.EndsWith(".mat",StringComparison.Ordinal)).Select(f=>AssetDatabase.LoadAssetAtPath<Material>(f.path)).ToArray();
                var textures=pack.files.Where(f=>f.path.EndsWith(".asset",StringComparison.Ordinal)).Select(f=>AssetDatabase.LoadAssetAtPath<Texture2D>(f.path)).ToArray();
                if(materials.Length!=5||textures.Length!=12||materials.Any(m=>m==null||m.shader!=shader)||textures.Any(t=>t==null))throw new InvalidOperationException("WM01PackDependencies");
                AssetDatabase.SaveAssets();
                // Detect any reserialization or identity drift before the Android build.
                foreach(var f in pack.files){
                    string path=Path.Combine(Directory.GetParent(Application.dataPath).FullName,f.path);
                    if(HashFile(path)!=f.sha256||HashFile(path+".meta")!=f.metaSha256)
                        throw new InvalidOperationException("WM01PackPreBuildDrift");
                }

                const string bundleName = "gt-rank2-bundle";
                Directory.CreateDirectory(bundleDirectory);
                var bundle = new AssetBundleBuild {
                    assetBundleName = bundleName, assetNames = pack.files.Select(f=>f.path).Concat(new[]{collectionPath}).ToArray(),
                    addressableNames = pack.files.Select(f=>f.address).Concat(new[]{"wm01_routes"}).ToArray()
                };
                result.checkpoint = "compile";
                var preErrors = ShaderUtil.GetShaderMessages(shader)
                    .Where(message => message.severity.ToString() == "Error").ToArray();
                result.preBuildErrorCount = preErrors.Length;
                result.preBuildUnmappedGuardCount = preErrors.Count(message =>
                    message.message.IndexOf("Unmapped_original_keyword_set", StringComparison.OrdinalIgnoreCase) >= 0);
                Rank2BundleCompilerFilter.Begin(shader, routeManifest.filter_passes);
                result.compilerFilterConfigured = true;
                AssetBundleManifest manifest;
                try
                {
                    manifest = BuildPipeline.BuildAssetBundles(bundleDirectory, new[] { bundle },
                        BuildAssetBundleOptions.ForceRebuildAssetBundle | BuildAssetBundleOptions.StrictMode,
                        BuildTarget.Android);
                }
                finally
                {
                    result.compilerFilterRows = Rank2BundleCompilerFilter.End();
                }
                result.checkpoint = "compiler_results";
                var errors = ShaderUtil.GetShaderMessages(shader)
                    .Where(message => message.severity.ToString() == "Error").ToArray();
                result.errors = errors.Length;
                result.compilerErrorGroups = errors
                    .GroupBy(message => ErrorCategory(message.message))
                    .OrderByDescending(group => group.Count())
                    .ThenBy(group => group.Min(message => message.line))
                    .Take(16)
                    .Select(group => $"{group.Key} firstLine={group.Min(message => message.line)} count={group.Count()}")
                    .ToArray();
                var artifact = new FileInfo(Path.Combine(bundleDirectory, bundleName));
                if (manifest == null || !artifact.Exists || artifact.Length <= 0 ||
                    artifact.Length > 512L * 1024 * 1024 || result.errors != 0 ||
                    ShaderUtil.ShaderHasError(shader) || !result.androidVulkanOnly ||
                    result.registeredRoutes != counts.Sum())
                    throw new InvalidOperationException("Rank2BundleBundleNotVerified");
                result.checkpoint = "byte_commitments";
                if (HashFile(candidatePath) != result.candidateSha256 ||
                    HashFile(routePath) != result.engineRouteManifestSha256)
                    throw new InvalidOperationException("Rank2BundleInputChangedDuringBuild");
                result.bundleSha256 = HashFile(artifact.FullName, out result.bundleBytes);
                result.checkpoint = "verified";
                result.privateBundleCompiled = true;
                exitCode = 0;
            }
            catch (Exception exception)
            {
                result.failureType = exception.GetType().Name;
                result.privateBundleCompiled = false;
                exitCode = 1;
            }
            File.WriteAllText(receiptPath,
                JsonUtility.ToJson(result, true));
            Debug.Log("GT_ORIGINAL_921_UNITY_SAFE " + JsonUtility.ToJson(result));
            EditorApplication.Exit(exitCode);
        }

        private static bool IsSha256(string text)
        {
            return text != null && text.Length == 64 && text.All(c =>
                (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'));
        }

        private static string HashBytes(byte[] bytes)
        {
            using (var hash = SHA256.Create())
                return BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
        }

        private static string HashFile(string path)
        {
            long length;
            return HashFile(path, out length);
        }

        private static string HashFile(string path, out long length)
        {
            using (var input = File.OpenRead(path))
            using (var hash = SHA256.Create())
            {
                length = input.Length;
                if (length <= 0)
                    throw new InvalidOperationException("Rank2BundleEmptyCommitmentFile");
                var digest = hash.ComputeHash(input);
                if (input.Length != length || input.Position != length)
                    throw new InvalidOperationException("Rank2BundleCommitmentFileSizeChanged");
                return BitConverter.ToString(digest).Replace("-", "").ToLowerInvariant();
            }
        }

        private static string ErrorCategory(string message)
        {
            string[] categories = {
                "unmapped_original_keyword_set",
                "entry point", "undeclared identifier", "redefinition", "already defined",
                "no matching", "cannot convert", "cannot map", "invalid semantic", "duplicate",
                "unsupported", "unexpected token", "syntax error", "unrecognized",
                "out of bounds", "overlapping", "failed to compile",
                "packoffset", "constant buffer", "cbuffer", "overlap", "not supported",
                "not allowed", "invalid", "expected", "missing", "unimplemented", "conflict"
            };
            // Unity includes private identifiers in many messages. Report only
            // diagnostic phrases from this source-controlled vocabulary.
            var matches = categories.Where(category =>
                message.IndexOf(category, StringComparison.OrdinalIgnoreCase) >= 0).ToArray();
            return matches.Length == 0 ? "other" : String.Join(", ", matches);
        }
    }
}
