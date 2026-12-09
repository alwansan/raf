// Authored fixtures only, no game scene or input.
using System;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gate=RaftIndependentProof.RaftProofMenuReceiverAudit.Gate;

namespace RaftIndependentProof
{
    public static class RaftProofMenuReceiverAuditProbe
    {
        static void Need(bool yes) { if(!yes) throw new InvalidOperationException("menu receiver audit fixture"); }
        static void Check(string run,string name,Button b,Gate expected,int listeners)
        {
            int count;
            Gate actual=RaftProofMenuReceiverAudit.Inspect(b,out count);
            Debug.Log("RAFT_MENU_RECEIVER_AUDIT_FIXTURE run="+run+" case="+name+" gate="+actual+" listeners="+count);
            Need(actual==expected && count==listeners);
        }
        public static void Run(string run)
        {
            Scene previous=SceneManager.GetActiveScene(),scene=default(Scene),other=default(Scene);
            try {
                scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                const string path="Assets/RaftReceiverAuditFixture.unity";
                Need(String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path)) && !System.IO.File.Exists(path));
                Need(EditorSceneManager.SaveScene(scene,path));
                other=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                var g=new GameObject("AuthoredAuditButton",typeof(RectTransform),typeof(Button));
                SceneManager.MoveGameObjectToScene(g,scene);
                var child=new GameObject("AuthoredAuditLabel",typeof(RectTransform),typeof(Text));
                SceneManager.MoveGameObjectToScene(child,scene);
                child.transform.SetParent(g.transform,false);
                var text=child.GetComponent<Text>(); text.text="New World";
                var b=g.GetComponent<Button>();
                var rgo=new GameObject("AuthoredAuditReceiver");
                SceneManager.MoveGameObjectToScene(rgo,scene);
                var r=rgo.AddComponent<RaftProofMenuRouteFixtureReceiver>();
                Check(run,"MISSING",b,Gate.LISTENER_COUNT,0);
                UnityEventTools.AddPersistentListener(b.onClick,r.NewWorld);
                Check(run,"VALID",b,Gate.PASS,1);
                text.text="Load World";
                Check(run,"LABEL",b,Gate.LABEL,-1);
                text.text="New World";
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.Off);
                Check(run,"OFF",b,Gate.LISTENER_OFF,1);
                b.onClick.SetPersistentListenerState(0,UnityEventCallState.RuntimeOnly);
                Check(run,"RESTORED",b,Gate.PASS,1);
                var ser=new SerializedObject(b);
                var mode=ser.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0).FindPropertyRelative("m_Mode");
                int old=mode.intValue;
                mode.intValue=(int)PersistentListenerMode.Int;
                ser.ApplyModifiedPropertiesWithoutUndo();
                Check(run,"MODE",b,Gate.SERIALIZED_MODE,1);
                ser.Update();
                ser.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0).FindPropertyRelative("m_Mode").intValue=old;
                ser.ApplyModifiedPropertiesWithoutUndo();
                Check(run,"MODE_RESTORED",b,Gate.PASS,1);
                UnityEventTools.AddPersistentListener(b.onClick,r.NewWorld);
                Check(run,"DUPLICATE",b,Gate.LISTENER_COUNT,2);
                UnityEventTools.RemovePersistentListener(b.onClick,1);
                SceneManager.MoveGameObjectToScene(rgo,other);
                Check(run,"CROSS_SCENE",b,Gate.RECEIVER_SCENE,1);
                SceneManager.MoveGameObjectToScene(rgo,scene);
                Check(run,"RETURNED",b,Gate.PASS,1);
                UnityEventTools.RemovePersistentListener(b.onClick,0);
                UnityEventTools.AddIntPersistentListener(b.onClick,r.WithValue,1);
                Check(run,"SIGNATURE",b,Gate.METHOD_SIGNATURE,1);
                UnityEventTools.RemovePersistentListener(b.onClick,0);
                UnityEventTools.AddPersistentListener(b.onClick,r.NewWorld);
                Check(run,"FINAL",b,Gate.PASS,1);
                Need(r.Calls==0);
                Debug.Log("RAFT_MENU_RECEIVER_AUDIT_PASS run="+run+" cases=12 legacy_parity=true no_event_invoked=true fixture_only=true");
            } finally {
                if(other.IsValid() && other.isLoaded) Need(EditorSceneManager.CloseScene(other,true));
                if(scene.IsValid() && scene.isLoaded) Need(EditorSceneManager.CloseScene(scene,true));
                if(previous.IsValid() && previous.isLoaded && SceneManager.GetActiveScene().handle!=previous.handle)
                    Need(SceneManager.SetActiveScene(previous) && SceneManager.GetActiveScene().handle==previous.handle);
            }
        }
    }
}
