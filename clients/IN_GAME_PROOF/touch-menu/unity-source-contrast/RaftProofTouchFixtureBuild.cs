// Authored-only Unity Android fixture. No original game data, no direct event invocation.
using System;
using System.IO;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool b) { if(!b) throw new InvalidOperationException("touch fixture build gate"); }
        static RectTransform Rect(GameObject g,Transform parent,Vector2 lo,Vector2 hi)
        {
            var r=(RectTransform)g.transform;
            r.SetParent(parent,false);
            r.anchorMin=lo;r.anchorMax=hi;r.offsetMin=Vector2.zero;r.offsetMax=Vector2.zero;
            r.localScale=Vector3.one;
            return r;
        }
        public static void Build()
        {
            string run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run) && Application.isBatchMode &&
                Application.unityVersion=="2021.3.45f2" && EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            Debug.Log("RAFT_TOUCH_FIXTURE_BUILD_PHASE run="+run+" stage=SCENE");
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var cam=new GameObject("Fixture Camera").AddComponent<Camera>();
            cam.clearFlags=CameraClearFlags.SolidColor;
            cam.backgroundColor=new Color(0.12f,0.16f,0.22f);
            var events=new GameObject("Fixture EventSystem",typeof(EventSystem),typeof(RaftProofDerivedStandalone));
            Need(events.GetComponents<BaseInputModule>().Length==1 && events.GetComponent<BaseInputModule>().GetType()==typeof(RaftProofDerivedStandalone));
            var root=new GameObject("Fixture Canvas",typeof(RectTransform),typeof(Canvas),typeof(GraphicRaycaster));
            root.GetComponent<Canvas>().renderMode=RenderMode.ScreenSpaceOverlay;
            var g=new GameObject("Fixture Button",typeof(RectTransform),typeof(Image),typeof(Button));
            Rect(g,root.transform,new Vector2(.58f,.20f),new Vector2(.85f,.48f));
            var button=g.GetComponent<Button>();
            var image=g.GetComponent<Image>();
            image.color=new Color(.3f,.8f,.5f,1f);
            button.targetGraphic=image;
            var label=new GameObject("Fixture Label",typeof(RectTransform),typeof(Text));
            Rect(label,g.transform,Vector2.zero,Vector2.one);
            var txt=label.GetComponent<Text>();
            txt.text="New World";txt.font=Resources.GetBuiltinResource<Font>("Arial.ttf");
            txt.fontSize=32;txt.alignment=TextAnchor.MiddleCenter;txt.color=Color.black;txt.raycastTarget=false;
            var cover=new GameObject("Fixture Blocking Overlay",typeof(RectTransform),typeof(Image));
            Rect(cover,root.transform,new Vector2(.58f,.20f),new Vector2(.85f,.48f));
            cover.GetComponent<Image>().color=new Color(.9f,.25f,.2f,1f);
            cover.GetComponent<Image>().raycastTarget=true;
            // A real, initially inactive authored settings panel. The
            // serialized Component receiver will open it only via the button.
            var value=new GameObject("Fixture Argument").transform;
            value.gameObject.SetActive(false);
            var panel=new GameObject("Fixture Settings Panel",typeof(RectTransform));
            Rect(panel,root.transform,new Vector2(.08f,.15f),new Vector2(.48f,.80f));
            for(int i=0;i<2;i++)
            {
                var option=new GameObject("Fixture Option "+i,typeof(RectTransform),typeof(Image),typeof(Button));
                Rect(option,panel.transform,new Vector2(.1f,.15f+i*.4f),new Vector2(.9f,.4f+i*.4f));
                option.GetComponent<Button>().targetGraphic=option.GetComponent<Image>();
            }
            panel.SetActive(false);
            var host=new GameObject("Fixture Host");
            var receiver=host.AddComponent<RaftProofTouchFixtureReceiver>();
            receiver.runId=run;receiver.expectedArgument=value;receiver.settingsPanel=panel;
            var mode=File.ReadAllText(Path.Combine(Application.dataPath,"../ProjectSettings/ProofEffect.txt")).Trim();
            Need(mode=="effect" || mode=="no_effect");receiver.noEffect=mode=="no_effect";
            Debug.Log("RAFT_POINTER_FIXTURE_MODE run="+run+" mode="+mode);
            UnityEventTools.AddObjectPersistentListener<Transform>(button.onClick,receiver.WithComponent,value);
            const string scenePath="Assets/AuthoredTouchFixture.unity";
            Need(EditorSceneManager.SaveScene(scene,scenePath));
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(scenePath,true)};
            Debug.Log("RAFT_TOUCH_FIXTURE_BUILD_PHASE run="+run+" stage=ANNOTATE");
            bool admitted;RaftProofMenuRoute route;
            Need(RaftProofMenuRouteEditor.TryAnnotate(button,0,run,true,out admitted,out route));
            Need(admitted && route && route.componentMode && route.expectedButton==button &&
                route.expectedReceiver==receiver && route.expectedArgument==value && receiver.calls==0);
            var witness=g.AddComponent<RaftProofMenuTouchWitness>();witness.route=route;
            var monitor=new GameObject("Fixture Independent Progression Witness").AddComponent<RaftProofMenuProgression>();
            monitor.route=route;monitor.runId=run;
            var decoy=new GameObject("Fixture Negative Receiver").AddComponent<RaftProofTouchFixtureReceiver>();
            decoy.runId=run;decoy.expectedArgument=value;decoy.decoy=true;
            var entry=new GameObject("Fixture Independent Receiver Entry").AddComponent<RaftProofReceiverEntry>();
            entry.route=route;entry.runId=run;
            Need(entry.GetComponents<Component>().Length==2 && !entry.transform.parent);
            RaftProofReceiverEntryWeaver.Prepare(route,run);
            var pointer=new GameObject("Fixture Independent Pointer Witness").AddComponent<RaftProofPointerDispatch>();
            pointer.route=route;pointer.runId=run;
            Need(pointer.GetComponents<Component>().Length==2 && !pointer.transform.parent);
            Need(!panel.activeSelf && !value.gameObject.activeSelf && !monitor.transform.parent && monitor.GetComponents<Component>().Length==2);
            var source=new GameObject("Fixture Independent Source Witness").AddComponent<RaftProofSourceContrast>();
            source.route=route;source.receiver=receiver;source.runId=run;
            Need(source.GetComponents<Component>().Length==2 && !source.transform.parent);
            var control=host.AddComponent<RaftProofTouchFixtureControl>();
            control.runId=run;control.button=button;control.overlay=cover;control.receiver=receiver;
            Need(EditorSceneManager.SaveScene(scene,scenePath));
            Debug.Log("RAFT_PROOF_MENU_ROUTE_BUILD run="+run+" matching_buttons=1 admitted_receivers=1 annotated=1");
            Debug.Log("RAFT_TOUCH_FIXTURE_ANNOTATION run="+run+" exact_component=true fixture_only=true event_invoked=false");
            Debug.Log("RAFT_TOUCH_FIXTURE_BUILD_PHASE run="+run+" stage=SETTINGS");
            PlayerSettings.companyName="Raft Proof Fixture";
            PlayerSettings.productName="Authored Touch Fixture";
            PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android,"com.alwansan.raft.proofcanary");
            PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android,ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures=AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion=AndroidSdkVersions.AndroidApiLevel23;
            PlayerSettings.Android.targetSdkVersion=AndroidSdkVersions.AndroidApiLevelAuto;
            PlayerSettings.Android.useAPKExpansionFiles=false;
            PlayerSettings.Android.bundleVersionCode=1;
            PlayerSettings.defaultInterfaceOrientation=UIOrientation.LandscapeLeft;
            PlayerSettings.fullScreenMode=FullScreenMode.FullScreenWindow;
            EditorUserBuildSettings.exportAsGoogleAndroidProject=false;
            EditorUserBuildSettings.androidBuildSubtarget=MobileTextureSubtarget.ASTC;
            EditorUserBuildSettings.buildAppBundle=false;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
            var apis=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
            Need(apis.Length==1 && apis[0]==GraphicsDeviceType.Vulkan &&
                PlayerSettings.Android.targetArchitectures==AndroidArchitecture.ARM64);
            string folder=Path.GetFullPath(Path.Combine(Application.dataPath,"../../proof-native-private/builds"));
            Directory.CreateDirectory(folder);
            Debug.Log("RAFT_TOUCH_FIXTURE_BUILD_PHASE run="+run+" stage=BUILD");
            var result=BuildPipeline.BuildPlayer(new BuildPlayerOptions{
                scenes=new[]{scenePath},locationPathName=Path.Combine(folder,"TouchFixture.apk"),
                target=BuildTarget.Android,options=BuildOptions.CompressWithLz4});
            if(result!=null) Debug.Log("RAFT_TOUCH_FIXTURE_BUILD_REPORT run="+run+
                " result="+result.summary.result+" errors="+result.summary.totalErrors+" warnings="+result.summary.totalWarnings);
            Need(result!=null && result.summary.result==BuildResult.Succeeded && result.summary.totalErrors==0);
            RaftProofReceiverEntryWeaver.RequireApplied(run);
            Debug.Log("RAFT_TOUCH_FIXTURE_BUILD_PASS run="+run+" fixture_only=true original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
