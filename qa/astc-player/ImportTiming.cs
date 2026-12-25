using System;
using System.IO;
using UnityEditor;
using UnityEngine;

public sealed class ImportTiming : AssetPostprocessor
{
    static readonly string[] Kinds = { "Color", "Normal", "Data" };
    static string Asset(string kind) => "Assets/Resources/" + kind + ".png";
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
        if ((mode != "explicit" && mode != "control") ||
            PlayerSettings.colorSpace != ColorSpace.Linear ||
            EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android ||
            EditorUserBuildSettings.androidBuildSubtarget != MobileTextureSubtarget.ASTC)
            throw new Exception("Unexpected platform or compression");
        const string scene = "Assets/Probe.unity";
        var blank = UnityEditor.SceneManagement.EditorSceneManager.NewScene(
            UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,
            UnityEditor.SceneManagement.NewSceneMode.Single);
        new GameObject("Probe").AddComponent<Camera>();
        foreach (var path in new[]{RaftCursorImport.Primary, RaftCursorImport.Source}) {
            var cursor = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            File.WriteAllBytes(cursor.name+".bin", cursor.GetRawTextureData());
            var material = new Material(Shader.Find("Unlit/Texture"));
            material.mainTexture = cursor;
            AssetDatabase.CreateAsset(material, "Assets/Resources/"+cursor.name+".mat");
        }
        if (!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(blank, scene))
            throw new Exception("Scene save failed");
        PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[]{UnityEngine.Rendering.GraphicsDeviceType.Vulkan});
        EditorUserBuildSettings.buildAppBundle = false;
        var options = new BuildPlayerOptions {
            scenes = new[]{scene}, target = BuildTarget.Android,
            locationPathName = "Probe.apk", options = BuildOptions.CompressWithLz4
        };
        if (mode == "explicit") options.subtarget = (int)EditorUserBuildSettings.androidBuildSubtarget;
        foreach (var kind in Kinds) {
            var image = AssetDatabase.LoadAssetAtPath<Texture2D>(Asset(kind));
            if (File.ReadAllLines(Log(kind)).Length != 1 || !image.format.ToString().StartsWith("ASTC"))
                throw new Exception("Unexpected initial import");
            File.WriteAllBytes(kind + ".bin", image.GetRawTextureData());
        }
        var result = BuildPipeline.BuildPlayer(options);
        if (result.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
            throw new Exception("Player build failed");
        foreach (var kind in Kinds)
            Debug.Log("RAFT_PLAYER_IMPORT " + mode + " " + kind + " requested=" + options.subtarget +
                " count=" + File.ReadAllLines(Log(kind)).Length + " final=" + EditorUserBuildSettings.androidBuildSubtarget);
        EditorApplication.Exit(0);
    }
}
