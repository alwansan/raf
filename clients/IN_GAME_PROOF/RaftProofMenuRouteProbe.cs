// Source-free Editor probe. No original content and no game input.
using System;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public static class RaftProofMenuRouteProbe
    {
        static void Need(bool ok) { if(!ok) throw new InvalidOperationException("synthetic menu route assertion"); }
        static Button Create(Scene scene,string label,out Text text)
        {
            var g=new GameObject("SyntheticButton",typeof(RectTransform),typeof(Button));
            SceneManager.MoveGameObjectToScene(g,scene);
            var child=new GameObject("SyntheticLabel",typeof(RectTransform),typeof(Text));
            SceneManager.MoveGameObjectToScene(child,scene);
            child.transform.SetParent(g.transform,false);
            text=child.GetComponent<Text>();
            text.text=label;
            return g.GetComponent<Button>();
        }
        static bool Admitted(Button b,MonoBehaviour expected)
        {
            MonoBehaviour r;
            string name;
            bool ok=RaftProofMenuRouteEditor.TryReceiver(b,out r,out name);
            if(ok) Need(r==expected && name=="NewWorld");
            return ok;
        }
        public static void Run(string run)
        {
            var before=SceneManager.GetActiveScene();
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
            var other=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
            try
            {
                Text label;
                var button=Create(scene,"New World",out label);
                var g=new GameObject("SyntheticOriginalReceiver");
                SceneManager.MoveGameObjectToScene(g,scene);
                var receiver=g.AddComponent<RaftProofMenuRouteFixtureReceiver>();
                Need(RaftProofMenuRoute.LabelMatches(button) && !Admitted(button,receiver));
                UnityEventTools.AddPersistentListener(button.onClick,receiver.NewWorld);
                Need(Admitted(button,receiver));
                label.text="  NEW WORLD  ";
                Need(Admitted(button,receiver));
                label.text="Load World";
                Need(!Admitted(button,receiver));
                label.text="New World";
                button.onClick.SetPersistentListenerState(0,UnityEventCallState.Off);
                Need(!Admitted(button,receiver));
                button.onClick.SetPersistentListenerState(0,UnityEventCallState.RuntimeOnly);
                Need(Admitted(button,receiver));
                var serialized=new SerializedObject(button);
                var mode=serialized.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0).FindPropertyRelative("m_Mode");
                int previous=mode.intValue;
                mode.intValue=(int)PersistentListenerMode.Int;
                serialized.ApplyModifiedPropertiesWithoutUndo();
                Need(!Admitted(button,receiver));
                serialized.Update();
                serialized.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0).FindPropertyRelative("m_Mode").intValue=previous;
                serialized.ApplyModifiedPropertiesWithoutUndo();
                Need(Admitted(button,receiver));
                UnityEventTools.AddPersistentListener(button.onClick,receiver.NewWorld);
                Need(!Admitted(button,receiver));
                UnityEventTools.RemovePersistentListener(button.onClick,1);
                Need(Admitted(button,receiver));
                SceneManager.MoveGameObjectToScene(g,other);
                Need(!Admitted(button,receiver));
                SceneManager.MoveGameObjectToScene(g,scene);
                Need(Admitted(button,receiver));
                Text nestedLabel;
                var nested=Create(scene,"New World",out nestedLabel);
                nested.transform.SetParent(button.transform,false);
                label.text="Unrelated";
                Need(!RaftProofMenuRoute.LabelMatches(button) && RaftProofMenuRoute.LabelMatches(nested));
                label.text="New World";
                Need(Admitted(button,receiver));
                var top=new RaycastResult{gameObject=label.gameObject};
                var blocked=new RaycastResult{gameObject=nestedLabel.gameObject};
                Need(RaftProofMenuRoute.ExactTopHit(new[]{top,blocked},button.gameObject));
                Need(!RaftProofMenuRoute.ExactTopHit(new[]{blocked,top},button.gameObject));
                Need(!RaftProofMenuRoute.ExactTopHit(new RaycastResult[0],button.gameObject));
                button.enabled=false;
                Need(!RaftProofMenuRoute.ExactTopHit(new[]{top},button.gameObject));
                Need(receiver.Calls==0);
                Debug.Log("RAFT_MENU_ROUTE_PROBE_PASS run="+run+" exact_serialized_receiver=true disabled_duplicate_cross_scene_rejected=true nested_label_excluded=true exact_top_hit=true no_event_invoked=true fixture_only=true");
            }
            finally
            {
                Need(EditorSceneManager.CloseScene(other,true));
                Need(EditorSceneManager.CloseScene(scene,true));
                if(before.IsValid() && before.isLoaded && SceneManager.GetActiveScene().handle!=before.handle)
                    Need(SceneManager.SetActiveScene(before));
            }
        }
    }
}
