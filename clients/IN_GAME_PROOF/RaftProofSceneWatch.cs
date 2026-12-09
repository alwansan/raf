// Read-only runtime reachability audit. No added scene objects, gameplay calls,
// forced load, visibility, camera changes, UI input or rendering commands.
// Run id and target build index are generated from the private installed plan.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace RaftIndependentProof
{
    public static class RaftProofSceneWatch
    {
        public sealed class Counts
        {
            public int observers, exact, active, renderersEnabled;
        }
        // Includes inactive objects. An OnEnable-only probe cannot distinguish
        // an unloaded target scene from an inactive target in a loaded scene.
        public static void Collect(Scene scene,List<RaftProofTargetObserver> result)
        {
            if (!scene.IsValid() || !scene.isLoaded) return;
            var buffer=new List<RaftProofTargetObserver>();
            foreach(var root in scene.GetRootGameObjects())
            {
                buffer.Clear();
                root.GetComponentsInChildren(true,buffer);
                result.AddRange(buffer);
            }
        }
        public static Counts Count(IEnumerable<RaftProofTargetObserver> observers,string run,int index)
        {
            var c=new Counts();
            foreach(var o in observers)
            {
                if(!o) continue;
                c.observers++;
                if(o.runId!=run || o.expectedBuildIndex!=index) continue;
                c.exact++;
                if(!o.isActiveAndEnabled || !o.gameObject.activeInHierarchy) continue;
                c.active++;
                var r=o.expectedRenderer;
                if(r && r.gameObject==o.gameObject && r.enabled &&
                    !r.forceRenderingOff && r.shadowCastingMode!=ShadowCastingMode.ShadowsOnly)
                    c.renderersEnabled++;
            }
            return c;
        }

        static readonly List<RaftProofTargetObserver> targets=new List<RaftProofTargetObserver>();
        static int targetScenes, lastFrame, cameraFrames, samples, events;
        static bool targetActive, subscribed;
        static string Run => RaftProofSceneWatchConfig.RunId;
        static int Index => RaftProofSceneWatchConfig.ExpectedBuildIndex;
        static string Flag(bool b) => b?"true":"false";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Start()
        {
            if(subscribed) return;
            subscribed=true;
            lastFrame=-1;
            cameraFrames=samples=events=0;
            Debug.Log("RAFT_PROOF_SCENE_WATCH_READY run="+Run+
                " android="+Flag(Application.platform==RuntimePlatform.Android)+
                " vulkan="+Flag(SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan));
            SceneManager.sceneLoaded+=Loaded;
            SceneManager.sceneUnloaded+=Unloaded;
            SceneManager.activeSceneChanged+=ActiveChanged;
            Camera.onPostRender+=CameraRendered;
            Refresh("initial");
        }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reset()
        {
            if(subscribed)
            {
                SceneManager.sceneLoaded-=Loaded;
                SceneManager.sceneUnloaded-=Unloaded;
                SceneManager.activeSceneChanged-=ActiveChanged;
                Camera.onPostRender-=CameraRendered;
            }
            subscribed=false;
            targets.Clear();
            targetScenes=0;
            targetActive=false;
        }
        static void Loaded(Scene scene,LoadSceneMode mode) => Refresh("loaded");
        static void Unloaded(Scene scene) => Refresh("unloaded");
        static void ActiveChanged(Scene before,Scene after) => Refresh("active");
        static void Refresh(string reason)
        {
            targets.Clear();
            targetScenes=0;
            for(int i=0;i<SceneManager.sceneCount;i++)
            {
                var scene=SceneManager.GetSceneAt(i);
                if(!scene.IsValid() || !scene.isLoaded || scene.buildIndex!=Index) continue;
                targetScenes++;
                Collect(scene,targets);
            }
            var active=SceneManager.GetActiveScene();
            targetActive=active.IsValid() && active.isLoaded && active.buildIndex==Index;
            // Keep event census bounded. Refresh always updates the private
            // cache, even after the reporting limit is reached.
            if(events>=128) return;
            events++;
            Report("RAFT_PROOF_SCENE_WATCH_EVENT","reason="+reason+" events="+events);
        }
        static void Report(string marker,string prefix)
        {
            var c=Count(targets,Run,Index);
            Debug.Log(marker+" run="+Run+" "+prefix+
                " target_scenes="+targetScenes+" target_active="+Flag(targetActive)+
                " observers="+c.observers+" exact="+c.exact+
                " active="+c.active+" renderers_enabled="+c.renderersEnabled+
                " camera_frames="+cameraFrames);
        }
        static void CameraRendered(Camera cam)
        {
            if(!cam || cam.cameraType!=CameraType.Game || !cam.isActiveAndEnabled ||
                !cam.gameObject.activeInHierarchy || cam.targetTexture!=null ||
                cam.pixelWidth<=0 || cam.pixelHeight<=0 || lastFrame==Time.frameCount) return;
            lastFrame=Time.frameCount;
            if(cameraFrames<Int32.MaxValue) cameraFrames++;
            if(samples>=120 || (cameraFrames!=1 && cameraFrames%120!=0)) return;
            samples++;
            Report("RAFT_PROOF_SCENE_WATCH_SAMPLE","samples="+samples);
        }
    }
}
