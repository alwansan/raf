using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
namespace RaftGT {
    // Original bytes enter this disposable Assets only inside the guarded method.
    public static class VolumetricOrdinal12Probe {
        [Serializable] private sealed class Arm {
            public string id;
            public string phase = "not_started";
            public int passCount;
            public int compilerErrors = -1;
            public bool sourceUnchanged;
            public bool bundleBuilt;
            public string sourceSha256;
            public string bundleSha256;
            public string errorCategory = "";
        }
        [Serializable] private sealed class Result {
            public string runId;
            public string unityVersion;
            public bool guardVerified;
            public bool androidVulkanOnly;
            public bool assetsRemoved;
            public Arm[] arms;
            public bool gamePlayerBuilt;
        }
        static string Sha(string file) {
            using (var s = SHA256.Create())
            using (var f = File.OpenRead(file))
                return BitConverter.ToString(s.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
        }
        static string Arg(string name) {
            string[] args = Environment.GetCommandLineArgs();
            int idx = Array.IndexOf(args, name);
            if (idx < 0 || idx + 1 >= args.Length) throw new InvalidOperationException();
            return args[idx + 1];
        }
        static string Category(string message) {
            string[] words = { "redefinition", "undeclared identifier", "no matching",
                "syntax error", "packoffset", "invalid semantic", "constant buffer",
                "unsupported", "cannot convert", "entry point", "overlap" };
            return words.FirstOrDefault(x => message.IndexOf(x, StringComparison.OrdinalIgnoreCase) >= 0) ?? "other";
        }
        static Arm Test(string scratch, string id, int expected) {
            var a = new Arm { id = id };
            string input = Path.Combine(scratch, id + "-private.shader");
            string path = "Assets/GTOrdinal_" + id + ".shader";
            string file = Path.Combine(Application.dataPath, "GTOrdinal_" + id + ".shader");
            string outdir = Path.Combine(scratch, id + "-bundle");
            string bundle = Path.Combine(outdir, "gtprobe");
            try {
                a.phase = "source";
                if (File.Exists(file) || !File.Exists(input)) throw new InvalidOperationException();
                a.sourceSha256 = Sha(input);
                File.Copy(input, file, false);
                a.phase = "import";
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
                var shader = AssetDatabase.LoadAssetAtPath<Shader>(path);
                if (shader == null) throw new InvalidOperationException();
                a.passCount = shader.passCount;
                var initial = ShaderUtil.GetShaderMessages(shader).Where(m => m.severity.ToString() == "Error").ToArray();
                a.compilerErrors = initial.Length;
                if (initial.Length != 0) a.errorCategory = Category(initial[0].message);
                if (a.passCount != expected || initial.Length != 0) return a;
                a.phase = "bundle";
                string material = "Assets/GTOrdinal_" + id + ".mat";
                AssetDatabase.CreateAsset(new Material(shader), material);
                AssetDatabase.SaveAssets();
                Directory.CreateDirectory(outdir);
                var manifest = BuildPipeline.BuildAssetBundles(outdir, new[] {
                    new AssetBundleBuild { assetBundleName = "gtprobe", assetNames = new[] { path, material } }
                }, BuildAssetBundleOptions.ForceRebuildAssetBundle | BuildAssetBundleOptions.StrictMode, BuildTarget.Android);
                var errors = ShaderUtil.GetShaderMessages(shader).Where(m => m.severity.ToString() == "Error").ToArray();
                a.compilerErrors = errors.Length;
                if (errors.Length != 0) a.errorCategory = Category(errors[0].message);
                a.sourceUnchanged = Sha(file) == a.sourceSha256 && Sha(input) == a.sourceSha256;
                a.bundleBuilt = manifest != null && File.Exists(bundle) && new FileInfo(bundle).Length > 0
                    && a.compilerErrors == 0 && !ShaderUtil.ShaderHasError(shader) && a.sourceUnchanged;
                if (a.bundleBuilt) { a.bundleSha256 = Sha(bundle); a.phase = "complete"; }
            } catch (Exception) {
                if (String.IsNullOrEmpty(a.errorCategory)) a.errorCategory = "exception";
            } finally {
                AssetDatabase.DeleteAsset("Assets/GTOrdinal_" + id + ".mat");
                AssetDatabase.DeleteAsset(path);
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            }
            return a;
        }
        public static void Validate() {
            string root = Directory.GetParent(Application.dataPath).FullName;
            string scratch = Path.Combine(Directory.GetParent(root).FullName, "gt-volumetric-unity-private");
            var r = new Result { unityVersion = Application.unityVersion, arms = new Arm[0] };
            int exit = 2;
            try {
                r.runId = Arg("-gtVolumetricRunId");
                string marker = Path.Combine(scratch, "editor-output-private");
                r.guardVerified = File.Exists(marker) && File.ReadAllText(marker).Trim() == r.runId;
                if (!r.guardVerified || r.unityVersion != "2021.3.45f2" || EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
                    throw new InvalidOperationException();
                if (Directory.GetFiles(Application.dataPath, "*.shader", SearchOption.AllDirectories).Length != 0)
                    throw new InvalidOperationException();
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan });
                r.androidVulkanOnly = PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[] { GraphicsDeviceType.Vulkan });
                if (!r.androidVulkanOnly) throw new InvalidOperationException();
                r.arms = new[] { Test(scratch, "standalone", 1), Test(scratch, "hybrid", 13) };
                r.assetsRemoved = Directory.GetFiles(Application.dataPath, "*.shader", SearchOption.AllDirectories).Length == 0
                    && Directory.GetFiles(Application.dataPath, "*.mat", SearchOption.AllDirectories).Length == 0;
                exit = r.assetsRemoved && r.arms.All(a => a.bundleBuilt) ? 0 : 1;
            } catch (Exception) { }
            File.WriteAllText(Path.Combine(scratch, "unity-result-private.json"), JsonUtility.ToJson(r, true));
            EditorApplication.Exit(exit);
        }
    }
}
