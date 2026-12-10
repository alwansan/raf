// Source-free editor parity controls for the exact measured Component-mode route.
// No game assets, no player build, no input, no event invocation.
using System;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gate=RaftIndependentProof.RaftProofComponentMenuBinding.Gate;

namespace RaftIndependentProof
{
    public static class RaftProofComponentMenuBindingProbe
    {
        static void Need(bool b) { if(!b) throw new InvalidOperationException("component menu fixture"); }
        static void SetArgument(Button b,Component value,string type) {
            var s=new SerializedObject(b);
            var a=s.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0).FindPropertyRelative("m_Arguments");
            a.FindPropertyRelative("m_ObjectArgument").objectReferenceValue=value;
            a.FindPropertyRelative("m_ObjectArgumentAssemblyTypeName").stringValue=type;
            s.ApplyModifiedPropertiesWithoutUndo();
        }
        static void SetMode(Button b,PersistentListenerMode mode) {
            var s=new SerializedObject(b);
            s.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0)
             .FindPropertyRelative("m_Mode").intValue=(int)mode;
            s.ApplyModifiedPropertiesWithoutUndo();
        }
        static void Check(string run,string name,Button b,MonoBehaviour r,string method,Component argument,string type,
                          Gate expected,bool editorExpected)
        {
            var gate=RaftProofComponentMenuBinding.Inspect(b,r,method,argument,type);
            MonoBehaviour got;string gotMethod,gotType;Component gotArg;
            bool admitted=RaftProofComponentMenuBindingEditor.TryReceiver(b,out got,out gotMethod,out gotArg,out gotType);
            bool identity=admitted && got==r && gotMethod==method && gotArg==argument && gotType==type;
            Debug.Log("RAFT_MENU_COMPONENT_FIXTURE run="+run+" case="+name+" gate="+gate+
                " editor="+(admitted?"1":"0")+" identity="+(identity?"1":"0"));
            Need(gate==expected && admitted==editorExpected);
            if(!admitted) Need(got==null && gotMethod==null && gotArg==null && gotType==null);
            if(expected==Gate.EXACT) Need(identity);
            if(name=="REPLACED" || name=="WRONG_STORED_TYPE" || name=="WRONG_RECEIVER")
                Need(admitted && !identity);
        }
        public static void Run(string run)
        {
            Scene previous=SceneManager.GetActiveScene(),scene=default(Scene),other=default(Scene);
            try {
                scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                const string path="Assets/RaftComponentBindingFixture.unity";
                Need(String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path)) && !System.IO.File.Exists(path));
                Need(EditorSceneManager.SaveScene(scene,path));
                other=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                var g=new GameObject("ComponentBindingButton",typeof(RectTransform),typeof(Button));
                SceneManager.MoveGameObjectToScene(g,scene);
                var label=new GameObject("ComponentBindingLabel",typeof(RectTransform),typeof(Text));
                SceneManager.MoveGameObjectToScene(label,scene);
                label.transform.SetParent(g.transform,false);
                var text=label.GetComponent<Text>();text.text="New World";
                var b=g.GetComponent<Button>();
                var go=new GameObject("ComponentBindingReceiver");
                SceneManager.MoveGameObjectToScene(go,scene);
                var r=go.AddComponent<RaftProofMenuObjectFixtureReceiver>();
                var otherReceiver=go.AddComponent<RaftProofMenuObjectFixtureReceiver>();
                var value=new GameObject("ComponentBindingArgument");
                SceneManager.MoveGameObjectToScene(value,scene);
                var alternate=new GameObject("ComponentBindingAlternate");
                SceneManager.MoveGameObjectToScene(alternate,scene);
                string type=typeof(Transform).AssemblyQualifiedName;
                const string method="WithComponent";
                Check(run,"MISSING",b,r,method,value.transform,type,Gate.LISTENER,false);
                UnityEventTools.AddObjectPersistentListener<Transform>(b.onClick,r.WithComponent,value.transform);
                SetArgument(b,value.transform,type);
                // Unity serialization may canonicalize the stored type string; obtain the exact witness.
                MonoBehaviour captured;string capturedMethod,capturedType;Component capturedArgument;
                Need(RaftProofComponentMenuBindingEditor.TryReceiver(b,out captured,out capturedMethod,out capturedArgument,out capturedType));
                Need(captured==r && capturedMethod==method && capturedArgument==value.transform);
                type=capturedType;
                Check(run,"VALID",b,r,method,value.transform,type,Gate.EXACT,true);
                Check(run,"WRONG_RECEIVER",b,otherReceiver,method,value.transform,type,Gate.LISTENER,true);
                SetArgument(b,alternate.transform,type);
                Check(run,"REPLACED",b,r,method,value.transform,type,Gate.ARGUMENT,true);
                SetArgument(b,value.transform,type);
                Check(run,"WRONG_STORED_TYPE",b,r,method,value.transform,typeof(Component).AssemblyQualifiedName,Gate.STORED_TYPE,true);
                Check(run,"WRONG_TYPE",b,r,method,value.transform,typeof(int).AssemblyQualifiedName,Gate.TYPE,true);
                SetMode(b,PersistentListenerMode.Void);
                Check(run,"MODE",b,r,method,value.transform,type,Gate.MODE,false);
                SetMode(b,PersistentListenerMode.Object);
                SetArgument(b,null,type);
                Check(run,"NULL",b,r,method,value.transform,type,Gate.ARGUMENT,false);
                SetArgument(b,value.transform,type);
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.Off);
                Check(run,"OFF",b,r,method,value.transform,type,Gate.STATE,false);
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.RuntimeOnly);
                UnityEventTools.AddObjectPersistentListener<Transform>(b.onClick,r.WithComponent,value.transform);
                Check(run,"DUPLICATE",b,r,method,value.transform,type,Gate.LISTENER,false);
                UnityEventTools.RemovePersistentListener(b.onClick,1);
                SceneManager.MoveGameObjectToScene(value,other);
                Check(run,"CROSS_ARGUMENT",b,r,method,value.transform,type,Gate.SCENE,false);
                SceneManager.MoveGameObjectToScene(value,scene);
                SceneManager.MoveGameObjectToScene(go,other);
                Check(run,"CROSS_RECEIVER",b,r,method,value.transform,type,Gate.SCENE,false);
                SceneManager.MoveGameObjectToScene(go,scene);
                text.text="Load World";
                Check(run,"LABEL",b,r,method,value.transform,type,Gate.BUTTON,false);
                text.text="New World";
                UnityEventTools.RemovePersistentListener(b.onClick,0);
                UnityEventTools.AddObjectPersistentListener<Transform>(b.onClick,r.Overload,value.transform);
                SetArgument(b,value.transform,type);
                Check(run,"OVERLOAD",b,r,"Overload",value.transform,type,Gate.METHOD,false);
                UnityEventTools.RemovePersistentListener(b.onClick,0);
                UnityEventTools.AddObjectPersistentListener<Transform>(b.onClick,r.WithComponent,value.transform);
                SetArgument(b,value.transform,type);
                Check(run,"RESTORED",b,r,method,value.transform,type,Gate.EXACT,true);
                Need(r.Calls==0 && otherReceiver.Calls==0);
                Need(EditorSceneManager.SaveScene(scene,path));
                Need(EditorSceneManager.CloseScene(scene,true));
                scene=EditorSceneManager.OpenScene(path,OpenSceneMode.Additive);
                Need(scene.IsValid() && scene.isLoaded);
                var roots=scene.GetRootGameObjects();
                Button reloaded=null;Transform reloadedArgument=null;
                foreach(var root in roots) {
                    if(root.name=="ComponentBindingButton") reloaded=root.GetComponent<Button>();
                    if(root.name=="ComponentBindingArgument") reloadedArgument=root.transform;
                }
                Need(reloaded && reloadedArgument && reloaded.onClick.GetPersistentEventCount()==1);
                var reloadedReceiver=reloaded.onClick.GetPersistentTarget(0) as RaftProofMenuObjectFixtureReceiver;
                Need(reloadedReceiver && reloadedReceiver.Calls==0);
                Check(run,"RELOADED",reloaded,reloadedReceiver,method,reloadedArgument,type,Gate.EXACT,true);
                Debug.Log("RAFT_MENU_COMPONENT_FIXTURE_PASS run="+run+" cases=16 event_invoked=false fixture_only=true");
            } finally {
                if(other.IsValid() && other.isLoaded) Need(EditorSceneManager.CloseScene(other,true));
                if(scene.IsValid() && scene.isLoaded) Need(EditorSceneManager.CloseScene(scene,true));
                if(previous.IsValid() && previous.isLoaded && SceneManager.GetActiveScene().handle!=previous.handle)
                    Need(SceneManager.SetActiveScene(previous) && SceneManager.GetActiveScene().handle==previous.handle);
            }
        }
    }
}
