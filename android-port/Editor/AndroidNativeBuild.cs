#if UNITY_EDITOR
using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace RaftAndroid.Editor
{
    // Original CI code. Does not replace gameplay or alter recovered scene order.
    public static class AndroidNativeBuild
    {
        public static void ValidateSdkBindings()
        {
            SdkScriptBindingResolver.Rebind(Path.Combine(Application.dataPath, "Editor/RaftAndroid/sdk-script-manifest.json"));
            MicroSplatPropertyTextureRecovery.Restore();
            // Read-only Editor import acceptance after GT's SHA-pinned ZIP2
            // + same-instance original source/Class187/material link gate.
            // The private contract is staged only in the rebuilt project.
            OriginalTextureArrayImportGuard.Validate();
            FmodAndroidValidation.Validate();
            ReportInputBindings();
            ValidatePostFxHistogram();
            // Read-only diagnostics only. Original Source 7-pass Spectrum and
            // 2-pass Foam are not proven restored by an editor pass count.
            GTOriginalWaterPassImportProbe.Report();
            Debug.Log("RAFT_SDK_VALIDATION_COMPLETE noAndroidBuildRequested=true");
        }

        private static void ValidatePostFxHistogram()
        {
            var histogram = Resources.Load<ComputeShader>("Shaders/EyeHistogram");
            if (histogram == null)
                throw new BuildFailedException("Original PostFX histogram Resources identity is unresolved.");
            // The authenticated Windows resource exposes only KEyeHistogram.
            if (!histogram.HasKernel("KEyeHistogram") || histogram.HasKernel("KEyeHistogramClear"))
                throw new BuildFailedException("Original one-kernel PostFX histogram contract mismatch.");
            int kernel = histogram.FindKernel("KEyeHistogram");
            histogram.GetKernelThreadGroupSizes(kernel, out uint x, out uint y, out uint z);
            if (kernel != 0 || x != 16u || y != 16u || z != 1u)
                throw new BuildFailedException("PostFX histogram kernel index or thread-group mismatch.");
            Debug.Log("RAFT_POSTFX_COMPUTE_GATE resource=Shaders/EyeHistogram kernels=1 imported=true deviceDispatchVerified=false");
        }

        private static void ReportInputBindings()
        {
            var guids = AssetDatabase.FindAssets("t:InputActionAsset");
            int assets = 0, bindings = 0, touch = 0, mouse = 0, keyboard = 0, gamepad = 0;
            foreach (string guid in guids)
            {
                var asset = AssetDatabase.LoadAssetAtPath<UnityEngine.InputSystem.InputActionAsset>(AssetDatabase.GUIDToAssetPath(guid));
                if (asset == null) continue;
                assets++;
                foreach (var map in asset.actionMaps)
                foreach (var binding in map.bindings)
                {
                    bindings++;
                    string path = binding.effectivePath ?? "";
                    if (path.IndexOf("<Touchscreen>", StringComparison.OrdinalIgnoreCase) >= 0) touch++;
                    if (path.IndexOf("<Mouse>", StringComparison.OrdinalIgnoreCase) >= 0) mouse++;
                    if (path.IndexOf("<Keyboard>", StringComparison.OrdinalIgnoreCase) >= 0) keyboard++;
                    if (path.IndexOf("<Gamepad>", StringComparison.OrdinalIgnoreCase) >= 0) gamepad++;
                }
            }
            Debug.Log("RAFT_INPUT_BINDING_INVENTORY assets=" + assets + " bindings=" + bindings +
                      " touchscreen=" + touch + " mouse=" + mouse + " keyboard=" + keyboard +
                      " gamepad=" + gamepad + " deviceBehaviorVerified=false");
        }

        public static void Build()
        {
            ValidateSdkBindings();
            // Production-only: never package a dummy/malformed original
            // Spectrum even if Unity BuildPlayer or AssetRipper succeeded.
            GTOriginalWaterPassImportProbe.RequireOriginalSpectrumSevenPasses();
            GTOriginalWaterPassImportProbe.RequireOriginalFoamTwoPasses();
            GTOriginalWaterPassImportProbe.RequireOriginalDepthTopology();
            FmodAndroidValidation.RequireOriginalBanks();
            // Owner prioritizes complete original data over package size. Use the
            // platform's normal Android imports, with NO forced resize/recompression.
            EditorUserBuildSettings.androidBuildSubtarget = MobileTextureSubtarget.ASTC;
            string textureProfile = Argument("-raftTextureProfile", "fidelity");
            if (textureProfile != "fidelity" && textureProfile != "mobile")
                throw new BuildFailedException("Unknown Android texture profile.");
            if (textureProfile == "mobile")
            {
                AndroidTextureBudget.Apply();
                AndroidTextureBudget.CompressUncompressedColour();
            }
            Debug.Log("RAFT_ANDROID_TEXTURE_PROFILE mode=" + textureProfile +
                      " forcedDownscaleOrRecompression=" + (textureProfile == "mobile"));
            if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
                throw new BuildFailedException("Unity must be launched with the Android build target.");

            PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android, "com.alwansan.raft.androidtest");
            PlayerSettings.productName = "Raft Android Test";
            // Force Android's launch Activity to landscape before the first Unity frame.
            // The runtime may still permit both landscape rotations after startup.
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
            PlayerSettings.allowedAutorotateToPortrait = false;
            PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = true;
            PlayerSettings.allowedAutorotateToLandscapeRight = true;
            PlayerSettings.enableFrameTimingStats = true;
            EditorUserBuildSettings.exportAsGoogleAndroidProject = false;
            EditorUserBuildSettings.buildAppBundle = false;
            // Standalone delivery is retried only with measured Android colour
            // compression; split mode remains an explicit private diagnostic option.
            string packageLayout = Argument("-raftPackageLayout", "split");
            if (packageLayout != "standalone" && packageLayout != "split")
                throw new BuildFailedException("Unknown Android package layout.");
            bool splitExpansion = packageLayout == "split";
            PlayerSettings.Android.useAPKExpansionFiles = splitExpansion;
            Debug.Log("RAFT_ANDROID_PACKAGE_LAYOUT mode=" + packageLayout +
                      " companionRequired=" + splitExpansion + " originalDataRetained=true deviceVerified=false");

            string version = Argument("-androidVersionCode", "1");
            if (!int.TryParse(version, out int code) || code <= 0)
                throw new BuildFailedException("Android version code must be a positive integer.");
            PlayerSettings.Android.bundleVersionCode = code;

            string output = Argument("-customBuildPath", "builds/Android/RaftAndroidExperimental.apk");
            if (!output.EndsWith(".apk", StringComparison.OrdinalIgnoreCase))
                throw new BuildFailedException("Expected an APK output path.");
            output = Path.GetFullPath(output);
            Directory.CreateDirectory(Path.GetDirectoryName(output));

            var scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray();
            // This recovered game has exactly 40 original level scenes. A one-scene
            // or partial export must never be presented as a complete Raft APK.
            // Case-insensitive uniqueness also rejects case-only collisions on Linux.
            if (scenes.Length != 40 ||
                scenes.Distinct(StringComparer.OrdinalIgnoreCase).Count() != 40 ||
                scenes.Any(s => !s.EndsWith(".unity", StringComparison.OrdinalIgnoreCase) ||
                                !File.Exists(s)))
                throw new BuildFailedException("Expected exactly 40 distinct existing original Unity scenes; refusing a partial Android APK.");
            Debug.Log("RAFT_ANDROID_SCENE_GATE originalScenes=40 uniquePaths=true");

            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{UnityEngine.Rendering.GraphicsDeviceType.Vulkan});
            if(Application.unityVersion!="2021.3.45f2" ||
               EditorUserBuildSettings.activeBuildTarget!=BuildTarget.Android ||
               !PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{UnityEngine.Rendering.GraphicsDeviceType.Vulkan}))
                throw new InvalidOperationException();
            // Retain the instanced variants validated by the Android bundle probes.
            var graphics=AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset").Single();
            var settings=new SerializedObject(graphics);
            var stripping=settings.FindProperty("m_InstancingStripping");
            if(stripping==null || stripping.propertyType!=SerializedPropertyType.Enum)
                throw new InvalidOperationException("instancing_property_missing");
            int keep=Array.FindIndex(stripping.enumNames,n=>String.Equals(n.Replace(" ",""),"KeepAll",StringComparison.OrdinalIgnoreCase));
            if(keep<0) throw new InvalidOperationException("instancing_enum_missing");
            stripping.enumValueIndex=keep;
            settings.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
            settings.Update();
            if(settings.FindProperty("m_InstancingStripping").enumValueIndex!=keep)
                throw new InvalidOperationException("instancing_settings_drift");
            Debug.Log("RAFT_ANDROID_GRAPHICS VulkanOnly=true instancing=KeepAll");
            Debug.Log("RAFT_ANDROID_NATIVE_CONFIG backend=" +
                      PlayerSettings.GetScriptingBackend(BuildTargetGroup.Android) +
                      " architectures=" + PlayerSettings.Android.targetArchitectures +
                      " enabledScenes=" + scenes.Length);

            var playerOptions = new BuildPlayerOptions
            {
                scenes = scenes,
                target = BuildTarget.Android,
                locationPathName = output,
                options = BuildOptions.CompressWithLz4
            };
            // BuildPlayerOptions otherwise selects Generic even after an ASTC import.
            bool privateAstc = Argument("-raftPrivatePlayerAstc", "0") == "1";
            if (privateAstc)
            {
                if (textureProfile != "fidelity" || EditorUserBuildSettings.androidBuildSubtarget != MobileTextureSubtarget.ASTC)
                    throw new BuildFailedException("Unexpected private player texture settings");
                playerOptions.subtarget = (int)EditorUserBuildSettings.androidBuildSubtarget;
                Debug.Log("RAFT_PRIVATE_PLAYER_ASTC requested=" + playerOptions.subtarget);
            }
            var report = BuildPipeline.BuildPlayer(playerOptions);
            if (privateAstc && EditorUserBuildSettings.androidBuildSubtarget != MobileTextureSubtarget.ASTC)
                throw new BuildFailedException("Private player texture subtarget changed during build");
            ReportDiagnosticClasses(report);
            Debug.Log("RAFT_ANDROID_NATIVE_RESULT result=" + report.summary.result +
                      " errors=" + report.summary.totalErrors +
                      " bytes=" + report.summary.totalSize);
            if (report.summary.result != BuildResult.Succeeded)
                throw new BuildFailedException("Native ARM64 Android build failed; inspect the preceding Unity diagnostics.");
            string companion = Path.ChangeExtension(output, ".main.obb");
            if (splitExpansion)
            {
                if (!File.Exists(companion) || new FileInfo(companion).Length == 0)
                    throw new BuildFailedException("Split Android build produced no nonempty companion OBB.");
                Debug.Log("RAFT_ANDROID_OBB_OUTPUT present=true bytes=" +
                          new FileInfo(companion).Length +
                          " integrityVerifiedByPrivateCI=false deviceMountedVerified=false");
            }
            else if (File.Exists(companion))
                throw new BuildFailedException("Standalone Android output unexpectedly includes an OBB.");
        }

        private static void ReportDiagnosticClasses(BuildReport report)
        {
            var classes = new SortedDictionary<string, int>(StringComparer.Ordinal);
            var unknown = new SortedDictionary<string, int>(StringComparer.Ordinal);
            int occurrences = 0;
            foreach (var step in report.steps)
            foreach (var message in step.messages)
            {
                if (message.type != LogType.Error && message.type != LogType.Assert &&
                    message.type != LogType.Exception) continue;
                occurrences++;
                string text = (message.content ?? "").ToLowerInvariant();
                string category =
                    text.Contains("kfirstvalidstandalonetarget") ? "standalone_target_assertion" :
                    text.Contains("texture2d.setpixels") && text.Contains("unsupported") ? "property_texture_write" :
                    text.Contains("nullreferenceexception") ? "null_reference" :
                    text.Contains("shader") ? "shader" :
                    text.Contains("texture") ? "other_texture" :
                    text.Contains("serializ") ? "serialization" :
                    text.Contains("script") ? "script_binding" : "other";
                if (!classes.ContainsKey(category)) classes[category] = 0;
                classes[category]++;
                if (category == "other")
                {
                    string digest;
                    using (var sha = SHA256.Create())
                        digest = BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(text)))
                            .Replace("-", "").Substring(0, 16).ToLowerInvariant();
                    if (!unknown.ContainsKey(digest)) unknown[digest] = 0;
                    unknown[digest]++;
                }
            }
            Debug.Log("RAFT_BUILDREPORT_DIAGNOSTIC_CLASSES messageOccurrences=" + occurrences +
                      " categories=" + string.Join(",", classes.Select(p => p.Key + ":" + p.Value)) +
                      " unknownMessageHashes=" + string.Join(",", unknown.Take(12).Select(p => p.Key + ":" + p.Value)) +
                      " notEquivalentToSummaryTotalErrors=true");
        }

        private static string Argument(string name, string fallback)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < args.Length; ++i)
                if (args[i] == name) return args[i + 1];
            return fallback;
        }
    }
}
#endif
