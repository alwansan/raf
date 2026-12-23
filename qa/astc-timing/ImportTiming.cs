using System;
using System.IO;
using UnityEditor;
using UnityEngine;

public sealed class ImportTiming : AssetPostprocessor
{
    static readonly string[] Kinds = { "Color", "Normal", "Data" };
    static string Asset(string kind) => "Assets/" + kind + ".png";
    static string Log(string kind) => "Library/count-" + kind + ".txt";

    void OnPreprocessTexture()
    {
        foreach (var kind in Kinds) {
            if (assetPath != Asset(kind)) continue;
            var importer = (TextureImporter)assetImporter;
            importer.textureType = kind == "Normal" ? TextureImporterType.NormalMap : TextureImporterType.Default;
            importer.sRGBTexture = kind == "Color";
            importer.isReadable = true;
            importer.mipmapEnabled = true;
        }
    }

    void OnPostprocessTexture(Texture2D image)
    {
        foreach (var kind in Kinds)
            if (assetPath == Asset(kind)) File.AppendAllText(Log(kind), "1\n");
    }

    public static void Measure()
    {
        var mode = File.ReadAllText("mode.txt");
        bool early = mode == "early";
        if ((!early && mode != "late") || PlayerSettings.colorSpace != ColorSpace.Linear ||
            EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
            throw new Exception("Unexpected platform");
        foreach (var kind in Kinds) {
            var image = AssetDatabase.LoadAssetAtPath<Texture2D>(Asset(kind));
            Debug.Log("RAFT_IMPORT_INITIAL " + mode + " " + kind + " " + image.format);
            if (File.ReadAllLines(Log(kind)).Length != 1 ||
                image.format.ToString().StartsWith("ASTC") != early)
                throw new Exception("Unexpected initial import");
        }
        var watch = System.Diagnostics.Stopwatch.StartNew();
        EditorUserBuildSettings.androidBuildSubtarget = MobileTextureSubtarget.ASTC;
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        foreach (var kind in Kinds) {
            var importer = (TextureImporter)AssetImporter.GetAtPath(Asset(kind));
            var image = AssetDatabase.LoadAssetAtPath<Texture2D>(Asset(kind));
            int count = File.ReadAllLines(Log(kind)).Length;
            Debug.Log("RAFT_IMPORT_FINAL " + mode + " " + kind + " " + image.format + " " + count);
            if (!image.format.ToString().StartsWith("ASTC") || count != (early ? 1 : 2) ||
                image.width != 512 || image.height != 512 || image.mipmapCount != 10 ||
                importer.sRGBTexture != (kind == "Color") ||
                importer.GetPlatformTextureSettings("Android").overridden)
                throw new Exception("Unexpected final import");
            File.WriteAllBytes(kind + ".bin", image.GetRawTextureData());
        }
        Debug.Log("RAFT_IMPORT_SWITCH_MS " + mode + " " + watch.ElapsedMilliseconds);
        EditorApplication.Exit(0);
    }
}
