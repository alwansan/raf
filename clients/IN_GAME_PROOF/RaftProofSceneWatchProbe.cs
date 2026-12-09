// Source-free Unity Editor controls, using the actual observer and watch code.
// These scenes never ship or substitute for the original full game scene.
using System;
using System.Collections.Generic;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;

namespace RaftIndependentProof
{
    public static class RaftProofSceneWatchProbe
    {
        static void Need(bool ok) { if(!ok) throw new InvalidOperationException("synthetic scene watch assertion"); }
        static RaftProofTargetObserver Make(Scene scene, string run, int index, bool active)
        {
            var g=new GameObject("SyntheticObserver");
            SceneManager.MoveGameObjectToScene(g,scene);
            g.SetActive(false);
            var r=g.AddComponent<MeshRenderer>();
            var o=g.AddComponent<RaftProofTargetObserver>();
            o.runId=run;
            o.expectedBuildIndex=index;
            o.expectedRenderer=r;
            g.SetActive(active);
            return o;
        }
        static void AssertCounts(List<RaftProofTargetObserver> found,string run,int index,int total,int exact,int active,int enabled)
        {
            var c=RaftProofSceneWatch.Count(found,run,index);
            Need(c.observers==total && c.exact==exact && c.active==active && c.renderersEnabled==enabled);
        }
        public static void Run(string run)
        {
            var index=RaftProofSceneWatchConfig.ExpectedBuildIndex;
            Need(RaftProofSceneWatchConfig.RunId==run && index==17);
            var before=SceneManager.GetActiveScene();
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
            try
            {
                var targets=new List<RaftProofTargetObserver>();
                RaftProofSceneWatch.Collect(scene,targets);
                AssertCounts(targets,run,index,0,0,0,0);
                var o=Make(scene,run,index,false);
                targets.Clear();
                RaftProofSceneWatch.Collect(scene,targets);
                AssertCounts(targets,run,index,1,1,0,0);
                o.gameObject.SetActive(true);
                AssertCounts(targets,run,index,1,1,1,1);
                o.expectedRenderer.forceRenderingOff=true;
                AssertCounts(targets,run,index,1,1,1,0);
                o.expectedRenderer.forceRenderingOff=false;
                o.expectedRenderer.shadowCastingMode=ShadowCastingMode.ShadowsOnly;
                AssertCounts(targets,run,index,1,1,1,0);
                o.expectedRenderer.shadowCastingMode=ShadowCastingMode.On;
                o.expectedRenderer.enabled=false;
                AssertCounts(targets,run,index,1,1,1,0);
                o.expectedRenderer.enabled=true;
                o.enabled=false;
                AssertCounts(targets,run,index,1,1,0,0);
                o.enabled=true;
                Make(scene,"1-1",index,true);
                Make(scene,run,index+1,true);
                var duplicate=Make(scene,run,index,false);
                targets.Clear();
                RaftProofSceneWatch.Collect(scene,targets);
                AssertCounts(targets,run,index,4,2,1,1);
                UnityEngine.Object.DestroyImmediate(duplicate.gameObject);
                AssertCounts(targets,run,index,3,1,1,1);
                Debug.Log("RAFT_SCENE_WATCH_PROBE_PASS run="+run+" inactive_found=true renderer_controls=true wrong_run_index_excluded=true duplicates_detected=true destroyed_excluded=true fixture_only=true");
            }
            finally
            {
                Need(EditorSceneManager.CloseScene(scene,true));
                if(before.IsValid() && before.isLoaded && SceneManager.GetActiveScene().handle!=before.handle)
                    Need(SceneManager.SetActiveScene(before));
            }
        }
    }
}
