// Build only the authored source-free Android startup canary.
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool condition) { if(!condition) throw new InvalidOperationException("canary build contract"); }
        public static void Build()
        {
            string run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(run==RaftProofSceneWatchConfig.RunId && RaftProofSceneWatchConfig.ExpectedBuildIndex==0);
            Need(Application.isBatchMode && Application.unityVersion=="2021.3.45f2" &&
                 EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var camera=new GameObject("AuthoredCanaryCamera").AddComponent<Camera>();
            camera.clearFlags=CameraClearFlags.SolidColor;
            camera.backgroundColor=Color.black;
            var host=new GameObject("AuthoredCanaryHost");
            host.AddComponent<RaftProofStartupCanary>();
            var inactive=new GameObject("AuthoredInactiveObserver");
            inactive.SetActive(false);
            var renderer=inactive.AddComponent<MeshRenderer>();
            var observer=inactive.AddComponent<RaftProofTargetObserver>();
            observer.runId=run;
            observer.expectedBuildIndex=0;
            observer.expectedRenderer=renderer;
            const string scenePath="Assets/AuthoredCanary.unity";
            Need(EditorSceneManager.SaveScene(scene,scenePath));
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(scenePath,true)};
            PlayerSettings.companyName="Raft Proof Fixture";
            PlayerSettings.productName="Authored Android Canary";
            PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android,"com.alwansan.raft.proofcanary");
            PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android,ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures=AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion=AndroidSdkVersions.AndroidApiLevel23;
            PlayerSettings.Android.targetSdkVersion=AndroidSdkVersions.AndroidApiLevelAuto;
            PlayerSettings.Android.useAPKExpansionFiles=false;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            var apis=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
            Need(apis.Length==1 && apis[0]==GraphicsDeviceType.Vulkan);
            EditorUserBuildSettings.buildAppBundle=false;
            string folder=Path.GetFullPath(Path.Combine(Application.dataPath,"../../proof-native-private/builds"));
            Directory.CreateDirectory(folder);
            Debug.Log("RAFT_PROOF_CANARY_BUILD_BEGIN run="+run+" fixture_only=true");
            var result=BuildPipeline.BuildPlayer(new BuildPlayerOptions{
                scenes=new[]{scenePath},locationPathName=Path.Combine(folder,"Canary.apk"),
                target=BuildTarget.Android,options=BuildOptions.None});
            Need(result!=null && result.summary.result==BuildResult.Succeeded);
            Debug.Log("RAFT_PROOF_CANARY_BUILD_PASS run="+run+" fixture_only=true original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
