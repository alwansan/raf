// Authored controls: serialized mode inspection only. No event invocation.
using System;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gate=RaftIndependentProof.RaftProofMenuSignatureAudit.Gate;
using Mode=RaftIndependentProof.RaftProofMenuSignatureAudit.Mode;

namespace RaftIndependentProof
{
    public static class RaftProofMenuSignatureProbe
    {
        static void Need(bool b) { if(!b) throw new InvalidOperationException("menu signature fixture"); }
        static void Clear(Button b) {
            while(b.onClick.GetPersistentEventCount()>0) UnityEventTools.RemovePersistentListener(b.onClick,0);
        }
        static void SetMode(Button b,PersistentListenerMode mode) {
            var s=new SerializedObject(b);
            s.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0)
             .FindPropertyRelative("m_Mode").intValue=(int)mode;
            s.ApplyModifiedPropertiesWithoutUndo();
        }
        static void Check(string run,string name,Button b,Gate gate,Mode mode,int compatible=-1,int legacy=-1,int named=-1)
        {
            var q=RaftProofMenuSignatureAudit.Inspect(b);
            Debug.Log("RAFT_MENU_SIGNATURE_FIXTURE run="+run+" case="+name+" gate="+q.gate+" mode="+q.mode+
                " compatible="+q.compatible+" legacy="+q.legacy+" named="+q.named+
                " unity="+(q.unityExact?"1":"0")+" script="+(q.originalScript?"1":"0"));
            Need(q.gate==gate && q.mode==mode && (compatible<0 || q.compatible==compatible) &&
                 (legacy<0 || q.legacy==legacy) && (named<0 || q.named==named));
            if(gate==Gate.EXACT_MODE_SIGNATURE) Need(q.unityExact && q.originalScript && q.compatible==1);
        }
        public static void Run(string run)
        {
            Scene previous=SceneManager.GetActiveScene(),scene=default(Scene),other=default(Scene);
            try {
                scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                const string path="Assets/RaftSignatureFixture.unity";
                Need(String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path)) && !System.IO.File.Exists(path));
                Need(EditorSceneManager.SaveScene(scene,path));
                other=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                var g=new GameObject("SignatureFixtureButton",typeof(RectTransform),typeof(Button));
                SceneManager.MoveGameObjectToScene(g,scene);
                var child=new GameObject("SignatureFixtureLabel",typeof(RectTransform),typeof(Text));
                SceneManager.MoveGameObjectToScene(child,scene);
                child.transform.SetParent(g.transform,false);
                child.GetComponent<Text>().text="New World";
                var b=g.GetComponent<Button>();
                var target=new GameObject("SignatureFixtureReceiver");
                SceneManager.MoveGameObjectToScene(target,scene);
                var r=target.AddComponent<RaftProofMenuSignatureFixtureReceiver>();
                Check(run,"MISSING",b,Gate.LISTENER_COUNT,Mode.UNOBSERVED);
                UnityEventTools.AddPersistentListener(b.onClick,r.Zero);
                SetMode(b,PersistentListenerMode.Void);
                Check(run,"VOID",b,Gate.EXACT_MODE_SIGNATURE,Mode.VOID,1,1,1);
                SetMode(b,PersistentListenerMode.EventDefined);
                Check(run,"EVENT",b,Gate.EXACT_MODE_SIGNATURE,Mode.EVENT_DEFINED,1,1,1);
                Clear(b);UnityEventTools.AddIntPersistentListener(b.onClick,r.WithInt,1);
                Check(run,"INT",b,Gate.EXACT_MODE_SIGNATURE,Mode.INT,1,0,1);
                SetMode(b,PersistentListenerMode.Void);
                Check(run,"WRONG_MODE",b,Gate.NO_EXACT_SIGNATURE,Mode.VOID,0,0,1);
                SetMode(b,PersistentListenerMode.Object);
                Check(run,"OBJECT",b,Gate.OBJECT_MODE_UNSUPPORTED,Mode.OBJECT);
                Clear(b);UnityEventTools.AddFloatPersistentListener(b.onClick,r.WithFloat,1f);
                Check(run,"FLOAT",b,Gate.EXACT_MODE_SIGNATURE,Mode.FLOAT,1,0,1);
                Clear(b);UnityEventTools.AddStringPersistentListener(b.onClick,r.WithString,"fixture");
                Check(run,"STRING",b,Gate.EXACT_MODE_SIGNATURE,Mode.STRING,1,0,1);
                Clear(b);UnityEventTools.AddBoolPersistentListener(b.onClick,r.WithBool,true);
                Check(run,"BOOL",b,Gate.EXACT_MODE_SIGNATURE,Mode.BOOL,1,0,1);
                Clear(b);UnityEventTools.AddIntPersistentListener(b.onClick,r.Overload,1);
                Check(run,"OVERLOAD",b,Gate.EXACT_MODE_SIGNATURE,Mode.INT,1,1,2);
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.Off);
                Check(run,"OFF",b,Gate.LISTENER_STATE,Mode.UNOBSERVED);
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.RuntimeOnly);
                SceneManager.MoveGameObjectToScene(target,other);
                Check(run,"CROSS_SCENE",b,Gate.RECEIVER_SCENE,Mode.UNOBSERVED);
                SceneManager.MoveGameObjectToScene(target,scene);
                UnityEventTools.AddIntPersistentListener(b.onClick,r.WithInt,1);
                Check(run,"DUPLICATE",b,Gate.LISTENER_COUNT,Mode.UNOBSERVED);
                Need(r.Calls==0);
                Debug.Log("RAFT_MENU_SIGNATURE_FIXTURE_PASS run="+run+" cases=13 event_invoked=false fixture_only=true");
            } finally {
                if(other.IsValid() && other.isLoaded) Need(EditorSceneManager.CloseScene(other,true));
                if(scene.IsValid() && scene.isLoaded) Need(EditorSceneManager.CloseScene(scene,true));
                if(previous.IsValid() && previous.isLoaded && SceneManager.GetActiveScene().handle!=previous.handle)
                    Need(SceneManager.SetActiveScene(previous) && SceneManager.GetActiveScene().handle==previous.handle);
            }
        }
    }
}
