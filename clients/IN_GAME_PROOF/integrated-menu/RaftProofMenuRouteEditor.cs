// Private full-scene build-copy annotation, never a saved scene mutation.
// Original serialized call mode + original script identity must be admitted.
// A label is only a candidate selector, not a proof of gameplay semantics.
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public sealed class RaftProofMenuRouteEditor : IProcessSceneWithReport
    {
        public int callbackOrder => 1000;
        public static bool TryReceiver(Button button,out MonoBehaviour receiver,out string method)
        {
            receiver=null;
            method=null;
            if(!RaftProofMenuRoute.LabelMatches(button) || button.onClick==null ||
                button.onClick.GetPersistentEventCount()!=1) return false;
            var candidate=button.onClick.GetPersistentTarget(0) as MonoBehaviour;
            string name=button.onClick.GetPersistentMethodName(0);
            if(!RaftProofMenuRoute.ExactReceiver(button,candidate,name) ||
                candidate.gameObject.scene!=button.gameObject.scene ||
                EditorUtility.IsPersistent(candidate)) return false;
            var serialized=new SerializedObject(button);
            var calls=serialized.FindProperty("m_OnClick.m_PersistentCalls.m_Calls");
            if(calls==null || !calls.isArray || calls.arraySize!=1) return false;
            var call=calls.GetArrayElementAtIndex(0);
            var mode=call.FindPropertyRelative("m_Mode");
            var target=call.FindPropertyRelative("m_Target");
            var methodName=call.FindPropertyRelative("m_MethodName");
            if(mode==null || target==null || methodName==null || target.objectReferenceValue!=candidate ||
                methodName.stringValue!=name ||
                (mode.intValue!=(int)PersistentListenerMode.Void &&
                 mode.intValue!=(int)PersistentListenerMode.EventDefined)) return false;
            var script=MonoScript.FromMonoBehaviour(candidate);
            if(!script || script.GetClass()!=candidate.GetType()) return false;
            var path=AssetDatabase.GetAssetPath(script);
            string guid;
            long id;
            if(String.IsNullOrEmpty(path) || !path.StartsWith("Assets/Scripts/",StringComparison.Ordinal) ||
                !path.EndsWith(".cs",StringComparison.Ordinal) || !File.Exists(path) ||
                !AssetDatabase.TryGetGUIDAndLocalFileIdentifier(script,out guid,out id) ||
                String.IsNullOrEmpty(guid) || id==0) return false;
            receiver=candidate;
            method=name;
            return true;
        }

        public static bool TryBinding(Button button,bool allowComponent,out MonoBehaviour receiver,
                                      out string method,out Component argument,out string storedType)
        {
            argument=null;storedType=null;
            if(TryReceiver(button,out receiver,out method)) return true;
            if(!allowComponent) return false;
            return RaftProofComponentMenuBindingEditor.TryReceiver(button,out receiver,out method,
                                                                  out argument,out storedType);
        }

        // Only the disposable build scene is annotated by the processor.
        // The source-free fixture also exercises this exact method on authored scenes.
        public static bool TryAnnotate(Button button,int index,string run,bool allowComponent,
                                       out bool admitted,out RaftProofMenuRoute watch)
        {
            admitted=false;watch=null;
            MonoBehaviour receiver;string method,storedType;Component argument;
            if(!TryBinding(button,allowComponent,out receiver,out method,out argument,out storedType)) return false;
            admitted=true;
            if(button.GetComponent<RaftProofMenuRoute>()) return false;
            watch=button.gameObject.AddComponent<RaftProofMenuRoute>();
            watch.runId=run;watch.sceneIndex=index;watch.expectedButton=button;
            watch.expectedReceiver=receiver;watch.expectedMethod=method;
            watch.componentMode=argument!=null;watch.expectedArgument=argument;watch.expectedStoredType=storedType;
            return true;
        }

        public void OnProcessScene(Scene scene,BuildReport report)
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            if(report==null || report.summary.platform!=BuildTarget.Android ||
                String.IsNullOrEmpty(run) || String.IsNullOrEmpty(Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN")))
                return;
            // Map the build copy to the original enabled scene order, not the
            // transient editor Scene.buildIndex. Unknown copies are ignored.
            var original=EditorBuildSettings.scenes.Where(s=>s.enabled).Select(s=>s.path).ToArray();
            int index=Array.IndexOf(original,scene.path);
            if(original.Length!=40 || index<0 || !scene.IsValid() || !scene.isLoaded) return;
            int matches=0,admitted=0,annotated=0;
            try
            {
                var buttons=scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<Button>(true))
                    .Where(RaftProofMenuRoute.LabelMatches).ToArray();
                matches=buttons.Length;
                if(matches!=1) return;
                var b=buttons[0];
                bool allowComponent=String.Equals(Environment.GetEnvironmentVariable(
                    "RAFT_INDEPENDENT_PROOF_COMPONENT_ROUTE"),"1",StringComparison.Ordinal);
                bool accepted;
                RaftProofMenuRoute watch;
                bool added=TryAnnotate(b,index,run,allowComponent,out accepted,out watch);
                admitted=accepted?1:0;
                annotated=added?1:0;
                if(added)
                    Debug.Log("RAFT_PROOF_COMPONENT_ROUTE_ANNOTATED run="+run+
                        " mode="+(watch.componentMode?"COMPONENT":"LEGACY")+" input_injected=false");
            }
            catch(Exception)
            {
                Debug.Log("RAFT_PROOF_MENU_ROUTE_AUDIT_UNAVAILABLE run="+run);
            }
            finally
            {
                if(matches>0)
                    Debug.Log("RAFT_PROOF_MENU_ROUTE_BUILD run="+run+" matching_buttons="+matches+
                        " admitted_receivers="+admitted+" annotated="+annotated);
            }
        }
    }
}
