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
    public sealed class RaftProofPointerDispatchEditor : IProcessSceneWithReport
    {
        public int callbackOrder => 1003;
        public void OnProcessScene(Scene scene,BuildReport report)
        {
            string run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            if(report==null || report.summary.platform!=BuildTarget.Android ||
                String.IsNullOrEmpty(run) ||
                String.IsNullOrEmpty(Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN")) ||
                Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_COMPONENT_ROUTE")!="1" ||
                Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_TOUCH_ROUTE")!="1" ||
                Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_MENU_PROGRESSION")!="1" ||
                Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_POINTER_DISPATCH")!="1") return;
            var original=EditorBuildSettings.scenes.Where(s=>s.enabled).Select(s=>s.path).ToArray();
            int index=Array.IndexOf(original,scene.path);
            if(original.Length!=40 || index<0 || !scene.IsValid() || !scene.isLoaded) return;
            var routes=scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<RaftProofMenuRoute>(true)).ToArray();
            if(routes.Length==0) return;
            bool added=false;
            GameObject root=null;
            try
            {
                if(routes.Length!=1) return;
                var r=routes[0];
                if(!r || r.runId!=run || r.sceneIndex!=index || !r.componentMode ||
                    !r.expectedButton || r.expectedButton.gameObject!=r.gameObject ||
                    !r.expectedReceiver || !r.expectedArgument ||
                    r.expectedReceiver.gameObject.scene!=scene || r.expectedArgument.gameObject.scene!=scene ||
                    !r.GetComponent<RaftProofMenuTouchWitness>() ||
                    r.GetComponent<RaftProofMenuTouchWitness>().route!=r ||
                    scene.GetRootGameObjects().Any(g=>g.GetComponentsInChildren<RaftProofPointerDispatch>(true).Length!=0)) return;
                var progression=scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<RaftProofMenuProgression>(true)).ToArray();
                if(progression.Length!=1 || !progression[0] || progression[0].route!=r ||
                    progression[0].runId!=run || progression[0].transform.parent ||
                    progression[0].GetComponents<Component>().Length!=2) return;
                MonoBehaviour receiver;string method,type;Component argument;
                if(!RaftProofMenuRouteEditor.TryBinding(r.expectedButton,true,out receiver,out method,out argument,out type)
                    || receiver!=r.expectedReceiver || argument!=r.expectedArgument || method!=r.expectedMethod ||
                    type!=r.expectedStoredType) return;
                root=new GameObject("Raft Independent Pointer Dispatch Witness");
                if(root.scene!=scene) SceneManager.MoveGameObjectToScene(root,scene);
                if(root.scene!=scene || root.transform.parent) return;
                var witness=root.AddComponent<RaftProofPointerDispatch>();
                witness.route=r;witness.runId=run;
                if(root.GetComponents<Component>().Length!=2) return;
                added=true;
            }
            catch(Exception) { added=false; }
            finally
            {
                if(!added && root) UnityEngine.Object.DestroyImmediate(root);
                Debug.Log("RAFT_PROOF_POINTER_BUILD run="+run+" routes="+routes.Length+
                    " annotated="+(added?"1":"0")+" input_injected=false");
            }
        }
    }
}
