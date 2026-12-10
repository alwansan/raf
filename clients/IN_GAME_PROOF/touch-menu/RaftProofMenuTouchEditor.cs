// Original disposable build copy only. Runs after the tested menu annotation.
// No changes to the original button/listener, no saved scene edit and no input.
using System;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace RaftIndependentProof
{
    public sealed class RaftProofMenuTouchEditor : IProcessSceneWithReport
    {
        public int callbackOrder => 1001;
        public void OnProcessScene(Scene scene,BuildReport report)
        {
            string run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            if(report==null || report.summary.platform!=BuildTarget.Android ||
                String.IsNullOrEmpty(run) ||
                String.IsNullOrEmpty(Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN")) ||
                Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_COMPONENT_ROUTE")!="1" ||
                Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_TOUCH_ROUTE")!="1") return;
            var original=EditorBuildSettings.scenes.Where(s=>s.enabled).Select(s=>s.path).ToArray();
            int index=Array.IndexOf(original,scene.path);
            if(original.Length!=40 || index<0 || !scene.IsValid() || !scene.isLoaded) return;
            var routes=scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<RaftProofMenuRoute>(true)).ToArray();
            if(routes.Length==0) return;
            bool added=false;
            try
            {
                if(routes.Length!=1) return;
                var r=routes[0];
                if(!r || r.runId!=run || r.sceneIndex!=index || !r.componentMode ||
                    !r.expectedButton || r.expectedButton.gameObject!=r.gameObject ||
                    !r.expectedReceiver || !r.expectedArgument ||
                    r.expectedReceiver.gameObject.scene!=scene || r.expectedArgument.gameObject.scene!=scene ||
                    r.GetComponent<RaftProofMenuTouchWitness>()) return;
                MonoBehaviour receiver;string method,type;Component argument;
                if(!RaftProofMenuRouteEditor.TryBinding(r.expectedButton,true,out receiver,out method,out argument,out type)
                    || receiver!=r.expectedReceiver || argument!=r.expectedArgument || method!=r.expectedMethod ||
                    type!=r.expectedStoredType) return;
                var witness=r.gameObject.AddComponent<RaftProofMenuTouchWitness>();
                witness.route=r;
                added=true;
            }
            catch(Exception) { added=false; }
            finally
            {
                Debug.Log("RAFT_PROOF_TOUCH_ROUTE_BUILD run="+run+" routes="+routes.Length+
                    " annotated="+(added?"1":"0")+" input_injected=false");
            }
        }
    }
}
