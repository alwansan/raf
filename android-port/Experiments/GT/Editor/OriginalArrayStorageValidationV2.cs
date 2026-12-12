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
    public static class OriginalArrayStorageValidationV2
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
        [Serializable] private sealed class Safe
        {
            public string status = "INCONCLUSIVE";
            public string unityVersion, phase = "admission", failureType, failureCode;
            public int arrays, layers, mipSubresources, guidFileIdExact, shapeFieldsExact, samplerFieldsExact;
            public int readableArrays, unreadableArrays, readableSubresources, unreadableSubresources, exactReadableSubresources;
            public long sourceBytes, exactReadableBytes, privateBundleBytes;
            public bool androidVulkanOnly, editorImportVerified, privateAndroidArrayBundleBuilt;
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
                Need(Application.unityVersion == "2021.3.45f2", "UnpinnedUnity");
                Need(EditorUserBuildSettings.activeBuildTarget == BuildTarget.Android, "WrongActiveTarget");
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan });
                q.androidVulkanOnly = PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[] { GraphicsDeviceType.Vulkan });
                Need(q.androidVulkanOnly, "WrongGraphicsApi");
                Contract data = JsonUtility.FromJson<Contract>(File.ReadAllText(Path.Combine(root, "private-array-probe-contract.json")));
                Need(data != null && data.schema == "GT_PRIVATE_UNITY_ARRAY_PROBE_V2" && data.arrays != null && data.arrays.Length == 9, "Contract");
                var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                var assets = new List<string>();
                q.phase = "editor_import";
                foreach (Row row in data.arrays)
                {
                    Need(row != null && row.guid != null && row.guid.Length == 32 && seen.Add(row.guid) &&
                        row.native_file_id == 18700000 && row.has_original_source_pixels &&
                        row.width == 1024 && row.height == 1024 && row.depth > 0 && row.mipmap_count == 11 &&
                        (row.graphics_format == 100 || row.graphics_format == 101) &&
                        row.source_sampler != null && row.subresources != null &&
                        row.subresources.Length == row.depth * row.mipmap_count &&
                        row.source_payload_bytes > 0 && (row.source_storage == "inline" || row.source_storage == "stream"), "ContractRow");
                    string path = AssetDatabase.GUIDToAssetPath(row.guid);
                    Need(path == row.asset_path && !assets.Contains(path), "GuidPath");
                    AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
                    var tex = AssetDatabase.LoadAssetAtPath<Texture2DArray>(path);
                    Need(tex != null, "ArrayClass");
                    Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex, out string guid, out long fileId) &&
                        String.Equals(guid, row.guid, StringComparison.OrdinalIgnoreCase) && fileId == row.native_file_id, "GuidFileId");
                    q.guidFileIdExact++;
                    Need(tex.width == row.width && tex.height == row.height && tex.depth == row.depth &&
                        tex.mipmapCount == row.mipmap_count && (int)tex.graphicsFormat == row.graphics_format, "ShapeFormat");
                    q.shapeFieldsExact += 5;
                    Sampler s = row.source_sampler;
                    Need((int)tex.filterMode == s.m_FilterMode && tex.anisoLevel == s.m_Aniso &&
                        (int)tex.wrapModeU == s.m_WrapU && (int)tex.wrapModeV == s.m_WrapV &&
                        (int)tex.wrapModeW == s.m_WrapW && FloatBits(tex.mipMapBias) == FloatBits(s.m_MipBias), "Sampler");
                    q.samplerFieldsExact += 6;
                    if (tex.isReadable) q.readableArrays++; else q.unreadableArrays++;
                    long bytes = 0;
                    for (int i = 0; i < row.subresources.Length; i++)
                    {
                        Subresource r = row.subresources[i];
                        Need(r != null && r.layer == i / row.mipmap_count && r.mip == i % row.mipmap_count &&
                            r.sha256 != null && r.sha256.Length == 64, "SubresourceContract");
                        int w = Math.Max(1, row.width >> r.mip), h = Math.Max(1, row.height >> r.mip);
                        Need(r.bytes == ((w+3)/4)*((h+3)/4)*16, "SubresourceExtent");
                        bytes += r.bytes;
                        if (tex.isReadable)
                        {
                            q.readableSubresources++;
                            var native = tex.GetPixelData<byte>(r.mip, r.layer);
                            Need(native.Length == r.bytes && Digest(native.ToArray()) == r.sha256, "ReadablePayload");
                            q.exactReadableSubresources++;
                            q.exactReadableBytes += r.bytes;
                        }
                        else q.unreadableSubresources++;
                    }
                    Need(bytes == row.source_payload_bytes, "ArrayExtent");
                    q.sourceBytes += bytes;
                    q.layers += row.depth;
                    q.mipSubresources += row.subresources.Length;
                    assets.Add(path);
                    q.arrays++;
                }
                Need(q.arrays == 9 && q.layers == 52 && q.mipSubresources == 572 && q.sourceBytes == 72702656 &&
                    q.guidFileIdExact == 9 && q.shapeFieldsExact == 45 && q.samplerFieldsExact == 54 &&
                    q.readableArrays + q.unreadableArrays == 9 &&
                    q.readableSubresources + q.unreadableSubresources == 572 &&
                    q.exactReadableSubresources == q.readableSubresources, "ImportPopulation");
                q.editorImportVerified = true;
                q.phase = "android_bundle";
                string target = Path.Combine(evidence, "private-array-bundle");
                Directory.CreateDirectory(target);
                var build = new AssetBundleBuild { assetBundleName = "gt-p03-array-probe", assetNames = assets.ToArray() };
                var manifest = BuildPipeline.BuildAssetBundles(target, new[] { build },
                    BuildAssetBundleOptions.ForceRebuildAssetBundle | BuildAssetBundleOptions.StrictMode |
                    BuildAssetBundleOptions.ChunkBasedCompression, BuildTarget.Android);
                string bundle = Path.Combine(target, "gt-p03-array-probe");
                q.privateBundleBytes = File.Exists(bundle) ? new FileInfo(bundle).Length : 0;
                q.privateAndroidArrayBundleBuilt = manifest != null && q.privateBundleBytes > 0;
                Need(q.privateAndroidArrayBundleBuilt, "BundleMissing");
                q.phase = "complete";
                q.status = "OBSERVED_P03_UNITY_ARRAY_IMPORT_AND_PRIVATE_ANDROID_BUNDLE";
                exit = 0;
            }
            catch (Exception e)
            {
                q.failureType = e.GetType().Name;
                // Only our bounded reason codes, never exception text containing private names.
                var allowed = new HashSet<string> { "UnpinnedUnity","WrongActiveTarget","WrongGraphicsApi","Contract","ContractRow","GuidPath",
                    "ArrayClass","GuidFileId","ShapeFormat","Sampler","SubresourceContract","SubresourceExtent","ReadablePayload",
                    "ArrayExtent","ImportPopulation","BundleMissing" };
                q.failureCode = allowed.Contains(e.Message) ? e.Message : "PrivateFailure";
            }
            string safe = JsonUtility.ToJson(q, true);
            File.WriteAllText(Path.Combine(evidence, "gt-p03-editor-safe.json"), safe);
            Debug.Log("GT_P03_UNITY_ARRAY_SAFE " + JsonUtility.ToJson(q));
            EditorApplication.Exit(exit);
        }
    }
}
#endif
