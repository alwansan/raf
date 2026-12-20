using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;

public static class CandleBuild
{
    public static void Build()
    {
        PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android,"org.raftqa.candle");
        PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android,ScriptingImplementation.IL2CPP);
        PlayerSettings.Android.targetArchitectures=AndroidArchitecture.ARM64;
        PlayerSettings.Android.minSdkVersion=AndroidSdkVersions.AndroidApiLevel23;
        PlayerSettings.Android.useAPKExpansionFiles=false;
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
        PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
        PlayerSettings.colorSpace=ColorSpace.Linear;
        var data=System.IO.File.ReadAllBytes("pattern.bin");
        var array=new Texture2DArray(1024,1024,2,TextureFormat.DXT5,true,false);
        int offset=0;
        for(int layer=0;layer<2;layer++)
            for(int mip=0;mip<11;mip++)
            {
                int blocks=((1024>>mip)+3)/4;
                array.SetPixelData(data,mip,layer,offset);
                offset+=blocks*blocks*16;
            }
        if(offset!=data.Length) throw new System.Exception("BC3 array size");
        array.Apply(false,false);
        AssetDatabase.CreateAsset(array,"Assets/Resources/Patterns.asset");
        AssetDatabase.SaveAssets();
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        new GameObject("Candle").AddComponent<Candle>();
        if (!EditorSceneManager.SaveScene(scene,"Assets/Test.unity")) throw new System.Exception();
        var report=BuildPipeline.BuildPlayer(new[]{"Assets/Test.unity"},"Candle.apk",BuildTarget.Android,BuildOptions.CompressWithLz4);
        if(report.summary.result!=BuildResult.Succeeded) throw new System.Exception();
        EditorApplication.Exit(0);
    }
}

// Only this disposable project uses the Google-hosted Maven Central mirror.
// Unity passes the unityLibrary directory, not the Gradle project root.
public sealed class CandleRepositories : UnityEditor.Android.IPostGenerateGradleAndroidProject
{
    public int callbackOrder { get { return 100; } }

    public void OnPostGenerateGradleAndroidProject(string path)
    {
        var root = System.IO.Directory.GetParent(path).FullName;
        const string repo = "maven { url 'https://maven-central.storage-download.googleapis.com/maven2/' }";
        int changes = 0;
        foreach (var name in new[] { "build.gradle", "settings.gradle" })
        {
            var file = System.IO.Path.Combine(root,name);
            if (!System.IO.File.Exists(file)) continue;
            var source = System.IO.File.ReadAllText(file);
            var updated = System.Text.RegularExpressions.Regex.Replace(source,
                @"(?m)^(?<indent>[ \t]*)(?=mavenCentral\s*\(\s*\)|gradlePluginPortal\s*\(\s*\))",
                match => {
                    changes++;
                    return match.Value + repo + "\n" + match.Value;
                });
            if (updated != source) System.IO.File.WriteAllText(file,updated);
        }
        Debug.Log("RAFT_CANDLE_MAVEN_MIRROR insertions=" + changes);
        if (changes == 0) throw new System.InvalidOperationException("Missing Gradle repository anchors");
    }
}
