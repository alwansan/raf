// Build only the authored source-free Android startup canary.
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build.Reporting;
using UnityEditor.Build;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static string phase="ENTRY";
        static void Stage(string run,string name)
        {
            phase=name;
            Debug.Log("RAFT_PROOF_CANARY_PHASE run="+run+" stage="+name);
        }
        static void Need(bool condition) { if(!condition) throw new InvalidOperationException("canary build contract"); }
        static string Kind(Exception ex)
        {
            return ex is BuildFailedException ? "BuildFailedException" :
                ex is InvalidOperationException ? "InvalidOperationException" :
                ex is ArgumentException ? "ArgumentException" :
                ex is IOException ? "IOException" : "OtherException";
        }
        public static void Build()
        {
            string run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(run==RaftProofSceneWatchConfig.RunId && RaftProofSceneWatchConfig.ExpectedBuildIndex==0);
            Need(Application.isBatchMode && Application.unityVersion=="2021.3.45f2" &&
                 EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            try {
            Stage(run,"NEW_SCENE");
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            Stage(run,"ADD_CAMERA");
            var camera=new GameObject("AuthoredCanaryCamera").AddComponent<Camera>();
            camera.clearFlags=CameraClearFlags.SolidColor;
            camera.backgroundColor=new Color(0.08f,0.72f,0.32f,1f);
            Stage(run,"ADD_HOST");
            var host=new GameObject("AuthoredCanaryHost");
            host.AddComponent<RaftProofStartupCanary>();
            Stage(run,"ADD_INACTIVE_OBSERVER");
            var inactive=new GameObject("AuthoredInactiveObserver");
            inactive.SetActive(false);
            var renderer=inactive.AddComponent<MeshRenderer>();
            var observer=inactive.AddComponent<RaftProofTargetObserver>();
            observer.runId=run;
            observer.expectedBuildIndex=0;
            observer.expectedRenderer=renderer;
            const string scenePath="Assets/AuthoredCanary.unity";
            Stage(run,"SAVE_SCENE");
            Need(EditorSceneManager.SaveScene(scene,scenePath));
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(scenePath,true)};
            Stage(run,"PLAYER_SETTINGS");
            PlayerSettings.companyName="Raft Proof Fixture";
            PlayerSettings.productName="Authored Android Canary";
            PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android,"com.alwansan.raft.proofcanary");
            PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android,ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures=AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion=AndroidSdkVersions.AndroidApiLevel23;
            PlayerSettings.Android.targetSdkVersion=AndroidSdkVersions.AndroidApiLevelAuto;
            PlayerSettings.Android.useAPKExpansionFiles=false;
            PlayerSettings.Android.bundleVersionCode=1;
            EditorUserBuildSettings.exportAsGoogleAndroidProject=false;
            EditorUserBuildSettings.androidBuildSubtarget=MobileTextureSubtarget.ASTC;
            Stage(run,"GRAPHICS_SETTINGS");
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            var apis=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
            Need(apis.Length==1 && apis[0]==GraphicsDeviceType.Vulkan);
            EditorUserBuildSettings.buildAppBundle=false;
            Stage(run,"OUTPUT_PATH");
            string folder=Path.GetFullPath(Path.Combine(Application.dataPath,"../../proof-native-private/builds"));
            Directory.CreateDirectory(folder);
            Debug.Log("RAFT_PROOF_CANARY_BUILD_BEGIN run="+run+" fixture_only=true");
            // Reverse the previous arm order and add the native guest ABI.
            // Same authored scene, graphics settings and package identity.
            foreach(var arm in new[]{"GLES","VKX64","VK"})
            {
                var api=arm=="GLES"?GraphicsDeviceType.OpenGLES3:GraphicsDeviceType.Vulkan;
                var arch=arm=="VKX64"?AndroidArchitecture.X86_64:AndroidArchitecture.ARM64;
                PlayerSettings.Android.targetArchitectures=arch;
                Need(PlayerSettings.Android.targetArchitectures==arch);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{api});
                var actual=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
                Need(actual.Length==1 && actual[0]==api);
                Stage(run,"BUILD_PLAYER");
                Debug.Log("RAFT_PROOF_CANARY_ARM_BEGIN run="+run+" arm="+arm);
                var result=BuildPipeline.BuildPlayer(new BuildPlayerOptions{
                    scenes=new[]{scenePath},locationPathName=Path.Combine(folder,"Canary-"+arm+".apk"),
                    target=BuildTarget.Android,options=BuildOptions.CompressWithLz4});
                Stage(run,"BUILD_REPORT");
                if(result!=null) Debug.Log("RAFT_PROOF_CANARY_ARM_REPORT run="+run+" arm="+arm+" result="+result.summary.result+" errors="+result.summary.totalErrors+" warnings="+result.summary.totalWarnings);
                Need(result!=null && result.summary.result==BuildResult.Succeeded);
            }
            Debug.Log("RAFT_PROOF_CANARY_BUILD_PASS run="+run+" fixture_only=true original_game=false");
            EditorApplication.Exit(0);
            } catch(Exception ex) {
                Debug.Log("RAFT_PROOF_CANARY_FAILURE run="+run+" stage="+phase+" kind="+Kind(ex));
                throw;
            }
        }
    }
}
