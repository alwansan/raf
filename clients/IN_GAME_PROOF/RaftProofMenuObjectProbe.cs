// Authored fixture only. Test serialized reference identity without invoking listeners.
using System;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gate=RaftIndependentProof.RaftProofMenuObjectAudit.Gate;
using Kind=RaftIndependentProof.RaftProofMenuObjectAudit.Kind;
using Scope=RaftIndependentProof.RaftProofMenuObjectAudit.Scope;

namespace RaftIndependentProof
{
    public static class RaftProofMenuObjectProbe
    {
        static void Need(bool b) { if(!b) throw new InvalidOperationException("object listener fixture"); }
        static void Clear(Button b) {
            while(b.onClick.GetPersistentEventCount()>0) UnityEventTools.RemovePersistentListener(b.onClick,0);
        }
        static void Arg(Button b,UnityEngine.Object value,string type) {
            var s=new SerializedObject(b);
            var a=s.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0).FindPropertyRelative("m_Arguments");
            a.FindPropertyRelative("m_ObjectArgument").objectReferenceValue=value;
            a.FindPropertyRelative("m_ObjectArgumentAssemblyTypeName").stringValue=type;
            s.ApplyModifiedPropertiesWithoutUndo();
        }
        static void Check(string run,string name,Button b,Gate gate,Kind type,Scope scope,int count,
                          bool unity=false,bool script=false,bool assignable=false)
        {
            var q=RaftProofMenuObjectAudit.Inspect(b);
            Debug.Log("RAFT_MENU_OBJECT_FIXTURE run="+run+" case="+name+" gate="+q.gate+" type="+q.type+
                " scope="+q.scope+" named="+q.named+" compatible="+q.compatible+
                " unity="+(q.unityExact?"1":"0")+" script="+(q.originalScript?"1":"0")+
                " assignable="+(q.assignable?"1":"0"));
            Need(q.gate==gate && q.type==type && q.scope==scope && q.compatible==count &&
                 q.unityExact==unity && q.originalScript==script && q.assignable==assignable);
        }
        public static void Run(string run)
        {
            Scene previous=SceneManager.GetActiveScene(),scene=default(Scene),other=default(Scene);
            try {
                scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                const string path="Assets/RaftObjectFixture.unity";
                Need(String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path)) && !System.IO.File.Exists(path));
                Need(EditorSceneManager.SaveScene(scene,path));
                other=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                var g=new GameObject("ObjectFixtureButton",typeof(RectTransform),typeof(Button));
                SceneManager.MoveGameObjectToScene(g,scene);
                var label=new GameObject("ObjectFixtureLabel",typeof(RectTransform),typeof(Text));
                SceneManager.MoveGameObjectToScene(label,scene);
                label.transform.SetParent(g.transform,false);
                label.GetComponent<Text>().text="New World";
                var b=g.GetComponent<Button>();
                var go=new GameObject("ObjectFixtureReceiver");
                SceneManager.MoveGameObjectToScene(go,scene);
                var r=go.AddComponent<RaftProofMenuObjectFixtureReceiver>();
                var value=new GameObject("ObjectFixtureArgument");
                SceneManager.MoveGameObjectToScene(value,scene);
                var cross=new GameObject("ObjectFixtureCrossArgument");
                SceneManager.MoveGameObjectToScene(cross,other);
                string goType=typeof(GameObject).AssemblyQualifiedName;
                string transformType=typeof(Transform).AssemblyQualifiedName;
                string objectType=typeof(UnityEngine.Object).AssemblyQualifiedName;
                Check(run,"MISSING",b,Gate.PRIOR_GATE,Kind.UNOBSERVED,Scope.UNOBSERVED,-1);
                UnityEventTools.AddObjectPersistentListener<GameObject>(b.onClick,r.WithGo,value);
                Arg(b,value,goType);
                Check(run,"GAME_OBJECT",b,Gate.EXACT_OBJECT_SIGNATURE,Kind.GAME_OBJECT,Scope.SAME_SCENE,1,true,true,true);
                Arg(b,null,goType);
                Check(run,"NULL",b,Gate.ARGUMENT_NULL,Kind.GAME_OBJECT,Scope.NULL,1,true,true,false);
                Arg(b,value,String.Empty);
                Check(run,"EMPTY",b,Gate.TYPE_EMPTY,Kind.UNOBSERVED,Scope.UNOBSERVED,-1);
                Arg(b,value,"RaftFixtureMissingType, RaftFixtureMissingAssembly");
                Check(run,"UNRESOLVED",b,Gate.TYPE_UNRESOLVED,Kind.UNRESOLVED,Scope.UNOBSERVED,-1);
                Arg(b,value,typeof(int).AssemblyQualifiedName);
                Check(run,"NON_OBJECT",b,Gate.TYPE_NOT_OBJECT,Kind.NON_OBJECT,Scope.UNOBSERVED,-1);
                Arg(b,value,transformType);
                Check(run,"WRONG_SIGNATURE",b,Gate.NO_EXACT_SIGNATURE,Kind.COMPONENT,Scope.UNOBSERVED,0);
                Arg(b,value.transform,goType);
                Check(run,"WRONG_REFERENCE",b,Gate.ARGUMENT_TYPE,Kind.GAME_OBJECT,Scope.SAME_SCENE,1,true,true,false);
                Arg(b,cross,goType);
                Check(run,"CROSS_ARGUMENT",b,Gate.ARGUMENT_SCOPE,Kind.GAME_OBJECT,Scope.OTHER_SCENE,1,true,true,true);
                Clear(b);
                UnityEventTools.AddObjectPersistentListener<Transform>(b.onClick,r.WithComponent,value.transform);
                Arg(b,value.transform,transformType);
                Check(run,"COMPONENT",b,Gate.EXACT_OBJECT_SIGNATURE,Kind.COMPONENT,Scope.SAME_SCENE,1,true,true,true);
                Clear(b);
                var script=MonoScript.FromMonoBehaviour(r);
                Need(script && EditorUtility.IsPersistent(script));
                UnityEventTools.AddObjectPersistentListener<UnityEngine.Object>(b.onClick,r.Any,script);
                Arg(b,script,objectType);
                Check(run,"ASSET",b,Gate.EXACT_OBJECT_SIGNATURE,Kind.UNITY_OBJECT,Scope.ASSET,1,true,true,true);
                Clear(b);
                UnityEventTools.AddObjectPersistentListener<GameObject>(b.onClick,r.Overload,value);
                Arg(b,value,goType);
                Check(run,"OVERLOAD",b,Gate.EXACT_OBJECT_SIGNATURE,Kind.GAME_OBJECT,Scope.SAME_SCENE,1,true,true,true);
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.Off);
                Check(run,"OFF",b,Gate.PRIOR_GATE,Kind.UNOBSERVED,Scope.UNOBSERVED,-1);
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.RuntimeOnly);
                UnityEventTools.AddObjectPersistentListener<GameObject>(b.onClick,r.WithGo,value);
                Check(run,"DUPLICATE",b,Gate.PRIOR_GATE,Kind.UNOBSERVED,Scope.UNOBSERVED,-1);
                Need(r.Calls==0);
                Debug.Log("RAFT_MENU_OBJECT_FIXTURE_PASS run="+run+" cases=14 event_invoked=false fixture_only=true");
            } finally {
                if(other.IsValid() && other.isLoaded) Need(EditorSceneManager.CloseScene(other,true));
                if(scene.IsValid() && scene.isLoaded) Need(EditorSceneManager.CloseScene(scene,true));
                if(previous.IsValid() && previous.isLoaded && SceneManager.GetActiveScene().handle!=previous.handle)
                    Need(SceneManager.SetActiveScene(previous) && SceneManager.GetActiveScene().handle==previous.handle);
            }
        }
    }
}
