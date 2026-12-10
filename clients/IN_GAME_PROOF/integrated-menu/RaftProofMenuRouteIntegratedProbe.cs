// Authored source-free fixture for the exact integrated build-copy annotation path.
// No original assets, no player build, no input or event invocation.
using System;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public static class RaftProofMenuRouteIntegratedProbe
    {
        static void Need(bool ok) { if(!ok) throw new InvalidOperationException("integrated menu route fixture"); }
        static void Pass(string run,string name,bool ok)
        {
            Need(ok);
            Debug.Log("RAFT_MENU_INTEGRATED_FIXTURE run="+run+" case="+name+" pass=true");
        }
        static Button Make(Scene scene,string name)
        {
            var g=new GameObject(name,typeof(RectTransform),typeof(Button));
            SceneManager.MoveGameObjectToScene(g,scene);
            var label=new GameObject("Label",typeof(RectTransform),typeof(Text));
            SceneManager.MoveGameObjectToScene(label,scene);
            label.transform.SetParent(g.transform,false);
            label.GetComponent<Text>().text="New World";
            return g.GetComponent<Button>();
        }
        static void ReplaceArgument(Button button,Component value)
        {
            var s=new SerializedObject(button);
            var a=s.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0)
                .FindPropertyRelative("m_Arguments").FindPropertyRelative("m_ObjectArgument");
            a.objectReferenceValue=value;
            s.ApplyModifiedPropertiesWithoutUndo();
        }
        public static void Run(string run)
        {
            const string path="Assets/RaftIntegratedMenuFixture.unity";
            var prior=SceneManager.GetActiveScene();
            Scene scene=default(Scene);
            try
            {
                Need(String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path)) && !System.IO.File.Exists(path));
                scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                Need(EditorSceneManager.SaveScene(scene,path));
                var legacy=Make(scene,"LegacyButton");
                var legacyReceiver=legacy.gameObject.AddComponent<RaftProofMenuRouteFixtureReceiver>();
                UnityEventTools.AddPersistentListener(legacy.onClick,legacyReceiver.NewWorld);
                bool admitted;
                RaftProofMenuRoute watch;
                Pass(run,"LEGACY",RaftProofMenuRouteEditor.TryAnnotate(legacy,scene.buildIndex,run,false,out admitted,out watch)
                    && admitted && watch && !watch.componentMode && watch.BindingExact());
                var b=Make(scene,"ComponentButton");
                var r=b.gameObject.AddComponent<RaftProofMenuObjectFixtureReceiver>();
                var v=new GameObject("Argument");
                var alternate=new GameObject("Alternate");
                SceneManager.MoveGameObjectToScene(v,scene);
                SceneManager.MoveGameObjectToScene(alternate,scene);
                UnityEventTools.AddObjectPersistentListener<Transform>(b.onClick,r.WithComponent,v.transform);
                Pass(run,"OPT_OUT",!RaftProofMenuRouteEditor.TryAnnotate(b,scene.buildIndex,run,false,out admitted,out watch)
                    && !admitted && !watch && !b.GetComponent<RaftProofMenuRoute>());
                Pass(run,"COMPONENT",RaftProofMenuRouteEditor.TryAnnotate(b,scene.buildIndex,run,true,out admitted,out watch)
                    && admitted && watch && watch.componentMode && watch.expectedButton==b &&
                    watch.expectedReceiver==r && watch.expectedArgument==v.transform &&
                    !String.IsNullOrEmpty(watch.expectedStoredType) && watch.BindingExact());
                RaftProofMenuRoute second;
                Pass(run,"DUPLICATE_ANNOTATION",!RaftProofMenuRouteEditor.TryAnnotate(b,scene.buildIndex,run,true,out admitted,out second)
                    && admitted && !second && b.GetComponents<RaftProofMenuRoute>().Length==1);
                ReplaceArgument(b,alternate.transform);
                Pass(run,"SWAPPED_ARGUMENT",!watch.BindingExact());
                ReplaceArgument(b,v.transform);
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.Off);
                Pass(run,"OFF",!watch.BindingExact());
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.RuntimeOnly);
                string type=watch.expectedStoredType;
                watch.expectedStoredType=typeof(int).AssemblyQualifiedName;
                Pass(run,"WRONG_TYPE",!watch.BindingExact());
                watch.expectedStoredType=type;
                watch.componentMode=false;
                Pass(run,"NO_LEGACY_FALLBACK",!watch.BindingExact());
                watch.componentMode=true;
                Pass(run,"RESTORED",watch.BindingExact() && r.Calls==0 && legacyReceiver.Calls==0);
                Need(EditorSceneManager.SaveScene(scene,path));
                Need(EditorSceneManager.CloseScene(scene,true));
                scene=EditorSceneManager.OpenScene(path,OpenSceneMode.Additive);
                var roots=scene.GetRootGameObjects();
                RaftProofMenuRoute loaded=null,loadedLegacy=null;
                foreach(var root in roots)
                {
                    if(root.name=="ComponentButton") loaded=root.GetComponent<RaftProofMenuRoute>();
                    if(root.name=="LegacyButton") loadedLegacy=root.GetComponent<RaftProofMenuRoute>();
                }
                Pass(run,"RELOADED",loaded && loadedLegacy && loaded.componentMode && !loadedLegacy.componentMode &&
                    loaded.BindingExact() && loadedLegacy.BindingExact() &&
                    ((RaftProofMenuObjectFixtureReceiver)loaded.expectedReceiver).Calls==0 &&
                    ((RaftProofMenuRouteFixtureReceiver)loadedLegacy.expectedReceiver).Calls==0);
                Debug.Log("RAFT_MENU_INTEGRATED_FIXTURE_PASS run="+run+" cases=10 event_invoked=false fixture_only=true");
            }
            finally
            {
                if(scene.IsValid() && scene.isLoaded) Need(EditorSceneManager.CloseScene(scene,true));
                if(prior.IsValid() && prior.isLoaded && SceneManager.GetActiveScene().handle!=prior.handle)
                    Need(SceneManager.SetActiveScene(prior));
            }
        }
    }
}
