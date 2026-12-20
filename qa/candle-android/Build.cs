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
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        new GameObject("Candle").AddComponent<Candle>();
        if (!EditorSceneManager.SaveScene(scene,"Assets/Test.unity")) throw new System.Exception();
        var report=BuildPipeline.BuildPlayer(new[]{"Assets/Test.unity"},"Candle.apk",BuildTarget.Android,BuildOptions.CompressWithLz4);
        if(report.summary.result!=BuildResult.Succeeded) throw new System.Exception();
        EditorApplication.Exit(0);
    }
}
