// Authored isolated Android player: one real UI button, one exact input module.
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool b){if(!b)throw new InvalidOperationException("traffic android build gate");}
        static void Rect(GameObject g,Transform parent,Vector2 lo,Vector2 hi)
        {
            var r=(RectTransform)g.transform;r.SetParent(parent,false);
            r.anchorMin=lo;r.anchorMax=hi;r.offsetMin=Vector2.zero;r.offsetMax=Vector2.zero;
        }
        public static void Build()
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run) && Application.isBatchMode &&
                Application.unityVersion=="2021.3.45f2" &&
                EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            var settings=AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset");
            Need(settings.Length>0);
            var so=new SerializedObject(settings[0]);var input=so.FindProperty("activeInputHandler");
            Need(input!=null);
            input.intValue=2;so.ApplyModifiedPropertiesWithoutUndo();AssetDatabase.SaveAssets();
            so.Update();Need(so.FindProperty("activeInputHandler").intValue==2);
            Debug.Log("RAFT_TRAFFIC_BUILD_INPUT run="+run+" both_backends=true fixture_only=true");
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var camera=new GameObject("Authored Camera").AddComponent<Camera>();
            camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;
            var es=new GameObject("Authored Events");es.SetActive(false);
            es.AddComponent<EventSystem>();es.AddComponent<InputSystemUIInputModule>();
            var canvas=new GameObject("Authored Canvas",typeof(RectTransform),typeof(Canvas),typeof(GraphicRaycaster));
            canvas.GetComponent<Canvas>().renderMode=RenderMode.ScreenSpaceOverlay;
            var g=new GameObject("Authored Button",typeof(RectTransform),typeof(Image),typeof(Button));
            Rect(g,canvas.transform,new Vector2(.25f,.25f),new Vector2(.75f,.75f));
            var b=g.GetComponent<Button>();var image=g.GetComponent<Image>();
            image.color=Color.red;b.targetGraphic=image;b.transition=Selectable.Transition.None;
            var host=new GameObject("Authored Traffic Witness").AddComponent<RaftProofTrafficFixture>();
            host.runId=run;host.eventHost=es;host.button=b;host.feedback=image;
            const string scenePath="Assets/AuthoredTraffic.unity";
            Need(EditorSceneManager.SaveScene(scene,scenePath));
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(scenePath,true)};
            PlayerSettings.companyName="Raft Proof Fixture";PlayerSettings.productName="Authored Traffic Fixture";
            PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android,"com.alwansan.raft.proofcanary");
            PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android,ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures=AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion=AndroidSdkVersions.AndroidApiLevel23;
            PlayerSettings.Android.targetSdkVersion=AndroidSdkVersions.AndroidApiLevelAuto;
            PlayerSettings.Android.useAPKExpansionFiles=false;PlayerSettings.Android.bundleVersionCode=1;
            PlayerSettings.defaultInterfaceOrientation=UIOrientation.LandscapeLeft;
            PlayerSettings.fullScreenMode=FullScreenMode.FullScreenWindow;
            EditorUserBuildSettings.exportAsGoogleAndroidProject=false;
            EditorUserBuildSettings.androidBuildSubtarget=MobileTextureSubtarget.ASTC;
            EditorUserBuildSettings.buildAppBundle=false;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            Need(PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).Length==1 &&
                PlayerSettings.GetGraphicsAPIs(BuildTarget.Android)[0]==GraphicsDeviceType.Vulkan);
            var folder=Path.GetFullPath(Path.Combine(Application.dataPath,"../../proof-native-private/builds"));
            Directory.CreateDirectory(folder);
            Debug.Log("RAFT_TRAFFIC_ANDROID_BUILD run="+run+" phase=BUILD");
            var result=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{scenePath},
                locationPathName=Path.Combine(folder,"TouchFixture.apk"),target=BuildTarget.Android,
                options=BuildOptions.CompressWithLz4});
            if(result!=null)Debug.Log("RAFT_TRAFFIC_ANDROID_REPORT run="+run+" result="+result.summary.result+
                " errors="+result.summary.totalErrors+" warnings="+result.summary.totalWarnings);
            Need(result!=null && result.summary.result==BuildResult.Succeeded && result.summary.totalErrors==0);
            Debug.Log("RAFT_TRAFFIC_ANDROID_BUILD_PASS run="+run+" fixture_only=true original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
