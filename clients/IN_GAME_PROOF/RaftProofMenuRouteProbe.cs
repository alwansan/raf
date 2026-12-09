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
        static string phase;
        static void Need(bool ok) { if(!ok) throw new InvalidOperationException("synthetic menu route assertion"); }
        static string Kind(Exception ex) =>
            ex is InvalidOperationException?"InvalidOperationException":
            ex is ArgumentException?"ArgumentException":
            ex is NullReferenceException?"NullReferenceException":"OtherException";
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
            // Authored fixture-only predicate census. No original game object,
            // file path, method name or exception payload is printed.
            int listeners=b.onClick.GetPersistentEventCount();
            var script=MonoScript.FromMonoBehaviour(expected);
            string path=script?AssetDatabase.GetAssetPath(script):"";
            string guid;
            long id;
            bool identity=script && AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out guid,out id) &&
                !String.IsNullOrEmpty(guid) && id!=0;
            var calls=new SerializedObject(b).FindProperty("m_OnClick.m_PersistentCalls.m_Calls");
            var call=calls!=null && calls.isArray && calls.arraySize==1 ? calls.GetArrayElementAtIndex(0):null;
            var mode=call==null?null:call.FindPropertyRelative("m_Mode");
            var target=call==null?null:call.FindPropertyRelative("m_Target");
            var method=call==null?null:call.FindPropertyRelative("m_MethodName");
            bool methodMode=mode!=null && (mode.intValue==(int)PersistentListenerMode.Void || mode.intValue==(int)PersistentListenerMode.EventDefined);
            bool serializedExact=target!=null && method!=null && target.objectReferenceValue==expected && method.stringValue=="NewWorld";
            bool[] flags={ok,RaftProofMenuRoute.LabelMatches(b),listeners==1,
                listeners==1 && b.onClick.GetPersistentTarget(0)==expected,
                listeners==1 && RaftProofMenuRoute.ExactReceiver(b,expected,b.onClick.GetPersistentMethodName(0)),
                b.gameObject.scene==expected.gameObject.scene,!EditorUtility.IsPersistent(expected),
                calls!=null && calls.isArray && calls.arraySize==1,methodMode,serializedExact,
                script && script.GetClass()==expected.GetType(),path.StartsWith("Assets/Scripts/",StringComparison.Ordinal),
                System.IO.File.Exists(path),identity};
            Debug.Log("RAFT_MENU_ROUTE_FIXTURE_PREDICATES phase="+phase+" flags="+String.Concat(Array.ConvertAll(flags,x=>x?"1":"0")));
            if(ok) Need(r==expected && name=="NewWorld");
            return ok;
        }
        public static void Run(string run)
        {
            phase="SCENE_SETUP";
            Debug.Log("RAFT_MENU_ROUTE_SETUP run="+run+" phase=ENTER");
            var before=SceneManager.GetActiveScene();
            Scene scene=default(Scene),other=default(Scene);
            try
            {
                scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                Debug.Log("RAFT_MENU_ROUTE_SETUP run="+run+" phase=FIRST_CREATED");
                // Unity allows only one untitled additive scene in this
                // editor context. Save the authored, empty fixture before
                // creating another; never touch the caller's scene.
                const string firstPath="Assets/RaftMenuRouteFixtureFirst.unity";
                Need(String.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(firstPath)) &&
                     !System.IO.File.Exists(System.IO.Path.Combine(
                         System.IO.Path.GetDirectoryName(Application.dataPath),firstPath)));
                Need(EditorSceneManager.SaveScene(scene,firstPath) &&
                     scene.path==firstPath && scene.isLoaded);
                Debug.Log("RAFT_MENU_ROUTE_SETUP run="+run+" phase=FIRST_SAVED");
                other=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
                Debug.Log("RAFT_MENU_ROUTE_SETUP run="+run+" phase=SECOND_CREATED");
                phase="CREATE";
                Text label;
                var button=Create(scene,"New World",out label);
                var g=new GameObject("SyntheticOriginalReceiver");
                SceneManager.MoveGameObjectToScene(g,scene);
                var receiver=g.AddComponent<RaftProofMenuRouteFixtureReceiver>();
                phase="MISSING";
                Need(RaftProofMenuRoute.LabelMatches(button) && !Admitted(button,receiver));
                phase="VALID";
                UnityEventTools.AddPersistentListener(button.onClick,receiver.NewWorld);
                Need(Admitted(button,receiver));
                phase="CASE_TRIM";
                label.text="  NEW WORLD  ";
                Need(Admitted(button,receiver));
                phase="WRONG_LABEL";
                label.text="Load World";
                Need(!Admitted(button,receiver));
                label.text="New World";
                phase="LISTENER_OFF";
                button.onClick.SetPersistentListenerState(0,UnityEventCallState.Off);
                Need(!Admitted(button,receiver));
                phase="LISTENER_ON";
                button.onClick.SetPersistentListenerState(0,UnityEventCallState.RuntimeOnly);
                Need(Admitted(button,receiver));
                phase="MODE";
                var serialized=new SerializedObject(button);
                var mode=serialized.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0).FindPropertyRelative("m_Mode");
                int previous=mode.intValue;
                mode.intValue=(int)PersistentListenerMode.Int;
                serialized.ApplyModifiedPropertiesWithoutUndo();
                Need(!Admitted(button,receiver));
                phase="RESTORE_MODE";
                serialized.Update();
                serialized.FindProperty("m_OnClick.m_PersistentCalls.m_Calls").GetArrayElementAtIndex(0).FindPropertyRelative("m_Mode").intValue=previous;
                serialized.ApplyModifiedPropertiesWithoutUndo();
                Need(Admitted(button,receiver));
                phase="DUPLICATE";
                UnityEventTools.AddPersistentListener(button.onClick,receiver.NewWorld);
                Need(!Admitted(button,receiver));
                phase="REMOVE_DUPLICATE";
                UnityEventTools.RemovePersistentListener(button.onClick,1);
                Need(Admitted(button,receiver));
                phase="CROSS_SCENE";
                SceneManager.MoveGameObjectToScene(g,other);
                Need(!Admitted(button,receiver));
                phase="RETURN_SCENE";
                SceneManager.MoveGameObjectToScene(g,scene);
                Need(Admitted(button,receiver));
                phase="NESTED_LABEL";
                Text nestedLabel;
                var nested=Create(scene,"New World",out nestedLabel);
                nested.transform.SetParent(button.transform,false);
                label.text="Unrelated";
                Need(!RaftProofMenuRoute.LabelMatches(button) && RaftProofMenuRoute.LabelMatches(nested));
                label.text="New World";
                Need(Admitted(button,receiver));
                phase="TOP_HIT";
                var top=new RaycastResult{gameObject=label.gameObject};
                var blocked=new RaycastResult{gameObject=nestedLabel.gameObject};
                Need(RaftProofMenuRoute.ExactTopHit(new[]{top,blocked},button.gameObject));
                Need(!RaftProofMenuRoute.ExactTopHit(new[]{blocked,top},button.gameObject));
                Need(!RaftProofMenuRoute.ExactTopHit(new RaycastResult[0],button.gameObject));
                phase="DISABLED_HIT";
                button.enabled=false;
                Need(!RaftProofMenuRoute.ExactTopHit(new[]{top},button.gameObject));
                phase="NO_INVOKE";
                Need(receiver.Calls==0);
                Debug.Log("RAFT_MENU_ROUTE_PROBE_PASS run="+run+" exact_serialized_receiver=true disabled_duplicate_cross_scene_rejected=true nested_label_excluded=true exact_top_hit=true no_event_invoked=true fixture_only=true");
            }
            catch(Exception ex)
            {
                Debug.Log("RAFT_MENU_ROUTE_FIXTURE_FAILURE run="+run+" phase="+phase+" kind="+Kind(ex));
                throw;
            }
            finally
            {
                Debug.Log("RAFT_MENU_ROUTE_SETUP run="+run+" phase=CLOSE_SECOND");
                if(other.IsValid() && other.isLoaded) Need(EditorSceneManager.CloseScene(other,true));
                Debug.Log("RAFT_MENU_ROUTE_SETUP run="+run+" phase=CLOSE_FIRST");
                if(scene.IsValid() && scene.isLoaded) Need(EditorSceneManager.CloseScene(scene,true));
                Debug.Log("RAFT_MENU_ROUTE_SETUP run="+run+" phase=RESTORE_PRIOR");
                if(before.IsValid() && before.isLoaded && SceneManager.GetActiveScene().handle!=before.handle)
                {
                    SceneManager.SetActiveScene(before);
                    Need(SceneManager.GetActiveScene().handle==before.handle);
                }
                Debug.Log("RAFT_MENU_ROUTE_SETUP run="+run+" phase=DONE");
            }
        }
    }
}
