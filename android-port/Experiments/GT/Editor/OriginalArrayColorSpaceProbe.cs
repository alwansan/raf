#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftGT
{
    // Isolated array import and bundle probe. No Player build or original game scripts.
    public static class OriginalArrayColorSpaceProbe
    {
        [Serializable] private sealed class Sampler
        {
            public int m_FilterMode, m_Aniso, m_WrapU, m_WrapV, m_WrapW;
            public float m_MipBias;
        }
        [Serializable] private sealed class Subresource
        {
            public int layer, mip, bytes;
            public string sha256;
        }
        [Serializable] private sealed class Row
        {
            public string guid, asset_path, source_storage;
            public long native_file_id, source_payload_bytes;
            public int width, height, depth, mipmap_count, graphics_format;
            public bool has_original_source_pixels;
            public Sampler source_sampler;
            public Subresource[] subresources;
        }
        [Serializable] private sealed class Contract
        {
            public string schema;
            public Row[] arrays;
        }
        [Serializable] private sealed class Observation
        {
            public int ordinal, sourceFormat, apiFormat, serializedFormat = -1;
            public int sourceDepth, sourceMips, sourceWidth, sourceHeight;
            public int actualDepth, actualMips, actualWidth, actualHeight;
            public int samplerExact, readableCompared, readableExact;
            public long readableExactBytes;
            public bool serializedFormatPresent, readable, identityExact, dimensionsExact, apiFormatExact, strictExact;
        }
        [Serializable] private sealed class Safe
        {
            public string status = "INCONCLUSIVE";
            public string unityVersion, arm, phase = "admission", failureType, failureCode;
            public int playerColorSpace, activeColorSpace, graphicsDeviceType;
            public Observation[] observations;
            public bool androidVulkanOnly, allStrictExact, diagnosticBundleAttempted, diagnosticBundleBuilt;
            public long privateBundleBytes;
            public bool gamePlayerBuilt, deviceRenderVerified, originalBytesPublished;
        }
        private static void Need(bool ok, string code)
        {
            if (!ok) throw new InvalidOperationException(code);
        }
        private static string Digest(byte[] raw)
        {
            using (var hash = SHA256.Create())
                return BitConverter.ToString(hash.ComputeHash(raw)).Replace("-", "").ToLowerInvariant();
        }
        private static int FloatBits(float v)
        {
            return BitConverter.ToInt32(BitConverter.GetBytes(v), 0);
        }
        public static void Validate()
        {
            var q = new Safe { unityVersion = Application.unityVersion };
            string root = Directory.GetParent(Application.dataPath).FullName;
            string evidence = Path.Combine(root, "ProbeResults");
            Directory.CreateDirectory(evidence);
            int exit = 1;
            try
            {
                q.arm = File.ReadAllText(Path.Combine(evidence, "diagnostic-arm.txt")).Trim();
                Need(q.arm == "baseline" || q.arm == "source_linear", "Arm");
                Need(Application.unityVersion == "2021.3.45f2", "UnpinnedUnity");
                Need(EditorUserBuildSettings.activeBuildTarget == BuildTarget.Android, "WrongActiveTarget");
                q.playerColorSpace = (int)PlayerSettings.colorSpace;
                q.activeColorSpace = (int)QualitySettings.activeColorSpace;
                q.graphicsDeviceType = (int)SystemInfo.graphicsDeviceType;
                Need(q.arm != "source_linear" || q.playerColorSpace == (int)ColorSpace.Linear, "WrongSourceColorSpace");
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan });
                q.androidVulkanOnly = PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[] { GraphicsDeviceType.Vulkan });
                Need(q.androidVulkanOnly, "WrongGraphicsApi");
                Contract data = JsonUtility.FromJson<Contract>(File.ReadAllText(Path.Combine(root, "private-array-probe-contract.json")));
                Need(data != null && data.schema == "GT_PRIVATE_UNITY_ARRAY_PROBE_V2" && data.arrays != null && data.arrays.Length == 9, "Contract");
                var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                var observations = new List<Observation>();
                var assets = new List<string>();
                q.phase = "editor_import";
                for (int ordinal = 0; ordinal < data.arrays.Length; ordinal++)
                {
                    Row row = data.arrays[ordinal];
                    Need(row != null && row.guid != null && row.guid.Length == 32 && seen.Add(row.guid) &&
                        row.native_file_id == 18700000 && row.has_original_source_pixels &&
                        row.width == 1024 && row.height == 1024 && row.depth > 0 && row.mipmap_count == 11 &&
                        (row.graphics_format == 100 || row.graphics_format == 101) &&
                        row.source_sampler != null && row.subresources != null &&
                        row.subresources.Length == row.depth * row.mipmap_count &&
                        row.source_payload_bytes > 0, "ContractRow");
                    string path = AssetDatabase.GUIDToAssetPath(row.guid);
                    Need(path == row.asset_path && !assets.Contains(path), "GuidPath");
                    AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
                    var tex = AssetDatabase.LoadAssetAtPath<Texture2DArray>(path);
                    Need(tex != null, "ArrayClass");
                    var o = new Observation { ordinal = ordinal, sourceFormat = row.graphics_format,
                        sourceWidth = row.width, sourceHeight = row.height, sourceDepth = row.depth, sourceMips = row.mipmap_count,
                        actualWidth = tex.width, actualHeight = tex.height, actualDepth = tex.depth, actualMips = tex.mipmapCount,
                        apiFormat = (int)tex.graphicsFormat, readable = tex.isReadable };
                    o.identityExact = AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex, out string guid, out long fileId) &&
                        String.Equals(guid, row.guid, StringComparison.OrdinalIgnoreCase) && fileId == row.native_file_id;
                    o.dimensionsExact = o.sourceWidth == o.actualWidth && o.sourceHeight == o.actualHeight &&
                        o.sourceDepth == o.actualDepth && o.sourceMips == o.actualMips;
                    o.apiFormatExact = o.sourceFormat == o.apiFormat;
                    var so = new SerializedObject(tex);
                    var format = so.FindProperty("m_Format");
                    if (format != null && (format.propertyType == SerializedPropertyType.Integer || format.propertyType == SerializedPropertyType.Enum))
                    {
                        o.serializedFormatPresent = true;
                        o.serializedFormat = format.intValue;
                    }
                    Sampler s = row.source_sampler;
                    o.samplerExact = ((int)tex.filterMode == s.m_FilterMode ? 1 : 0) + (tex.anisoLevel == s.m_Aniso ? 1 : 0) +
                        ((int)tex.wrapModeU == s.m_WrapU ? 1 : 0) + ((int)tex.wrapModeV == s.m_WrapV ? 1 : 0) +
                        ((int)tex.wrapModeW == s.m_WrapW ? 1 : 0) + (FloatBits(tex.mipMapBias) == FloatBits(s.m_MipBias) ? 1 : 0);
                    long bytes = 0;
                    for (int i = 0; i < row.subresources.Length; i++)
                    {
                        Subresource r = row.subresources[i];
                        Need(r != null && r.layer == i / row.mipmap_count && r.mip == i % row.mipmap_count &&
                            r.sha256 != null && r.sha256.Length == 64, "SubresourceContract");
                        int w = Math.Max(1, row.width >> r.mip), h = Math.Max(1, row.height >> r.mip);
                        Need(r.bytes == ((w+3)/4)*((h+3)/4)*16, "SubresourceExtent");
                        bytes += r.bytes;
                        if (o.readable && o.dimensionsExact && o.apiFormatExact)
                        {
                            o.readableCompared++;
                            var native = tex.GetPixelData<byte>(r.mip, r.layer);
                            if (native.Length == r.bytes && Digest(native.ToArray()) == r.sha256)
                            {
                                o.readableExact++;
                                o.readableExactBytes += r.bytes;
                            }
                        }
                    }
                    Need(bytes == row.source_payload_bytes, "ArrayExtent");
                    o.strictExact = o.identityExact && o.dimensionsExact && o.apiFormatExact && o.samplerExact == 6 &&
                        (!o.readable || o.readableExact == row.subresources.Length);
                    observations.Add(o);
                    assets.Add(path);
                }
                q.observations = observations.ToArray();
                Need(q.observations.Length == 9 && q.observations.Sum(o => o.sourceDepth) == 52 &&
                    q.observations.Sum(o => o.sourceDepth * o.sourceMips) == 572, "ImportPopulation");
                q.allStrictExact = q.observations.All(o => o.strictExact);
                // A diagnostic-only bundle may isolate an API-format discrepancy.
                // This is NOT admission through the original strict import guard.
                if (q.arm == "source_linear" && q.observations.All(o => o.identityExact && o.dimensionsExact && o.samplerExact == 6))
                {
                    q.phase = "diagnostic_bundle";
                    q.diagnosticBundleAttempted = true;
                    string target = Path.Combine(evidence, "private-array-bundle");
                    Directory.CreateDirectory(target);
                    var build = new AssetBundleBuild { assetBundleName = "gt-p03-array-probe", assetNames = assets.ToArray() };
                    var manifest = BuildPipeline.BuildAssetBundles(target, new[] { build },
                        BuildAssetBundleOptions.ForceRebuildAssetBundle | BuildAssetBundleOptions.StrictMode |
                        BuildAssetBundleOptions.ChunkBasedCompression, BuildTarget.Android);
                    string bundle = Path.Combine(target, "gt-p03-array-probe");
                    q.privateBundleBytes = File.Exists(bundle) ? new FileInfo(bundle).Length : 0;
                    q.diagnosticBundleBuilt = manifest != null && q.privateBundleBytes > 0;
                    Need(q.diagnosticBundleBuilt, "BundleMissing");
                }
                q.phase = "complete";
                q.status = "OBSERVED_P03_ARRAY_COLOR_SPACE_ARM";
                exit = 0;
            }
            catch (Exception e)
            {
                q.failureType = e.GetType().Name;
                var allowed = new HashSet<string> { "Arm","UnpinnedUnity","WrongActiveTarget","WrongSourceColorSpace",
                    "WrongGraphicsApi","Contract","ContractRow","GuidPath","ArrayClass","SubresourceContract","SubresourceExtent",
                    "ArrayExtent","ImportPopulation","BundleMissing" };
                q.failureCode = allowed.Contains(e.Message) ? e.Message : "PrivateFailure";
            }
            File.WriteAllText(Path.Combine(evidence, "gt-p03-color-arm-safe.json"), JsonUtility.ToJson(q, true));
            // Emit no per-array identity, paths, source byte hashes, or private exception values.
            Debug.Log("GT_P03_COLOR_ARM_SAFE " + JsonUtility.ToJson(q));
            EditorApplication.Exit(exit);
        }
    }
}
#endif
