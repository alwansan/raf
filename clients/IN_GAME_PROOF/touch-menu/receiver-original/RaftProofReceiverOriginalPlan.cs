// Inspect only authenticated disposable original project after owner SDK validation.
// Never save a scene, invoke a receiver or mutate an original button.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public static class RaftProofReceiverOriginalPlan
    {
        static void Need(bool ok,string code)
        {
            if(!ok)throw new BuildFailedException("RAFT_RECEIVER_ORIGINAL_PLAN_GATE "+code);
        }
        static string Sha(string path)
        {
            using(var h=SHA256.Create())
            using(var s=File.OpenRead(path))
                return Convert.ToBase64String(h.ComputeHash(s));
        }
        public static void Prepare(string run)
        {
            Need(!String.IsNullOrEmpty(run) && Application.isBatchMode &&
                Application.unityVersion=="2021.3.45f2" &&
                EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android &&
                Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RECEIVER_ENTRY")=="1","environment");
            var paths=EditorBuildSettings.scenes.Where(s=>s.enabled).Select(s=>s.path).ToArray();
            Need(paths.Length==40 && paths.Distinct(StringComparer.OrdinalIgnoreCase).Count()==40 &&
                paths.All(p=>p.EndsWith(".unity",StringComparison.OrdinalIgnoreCase)&&File.Exists(p)),"scenes");
            var before=paths.Select(Sha).ToArray();
            var previous=Enumerable.Range(0,SceneManager.sceneCount).Select(SceneManager.GetSceneAt).ToArray();
            var active=SceneManager.GetActiveScene();
            Need(active.IsValid() && active.isLoaded && previous.Any(s=>s.handle==active.handle) &&
                previous.All(s=>s.IsValid() && !s.isDirty),"prior_setup");
            int matches=0,scenes=0;
            foreach(var path in paths)
            {
                var scene=SceneManager.GetSceneByPath(path);
                bool opened=!(scene.IsValid() && scene.isLoaded);
                try
                {
                    if(opened)scene=EditorSceneManager.OpenScene(path,OpenSceneMode.Additive);
                    Need(scene.IsValid() && scene.isLoaded && !scene.isDirty && scene.path==path,"scene_open");
                    var buttons=scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<Button>(true))
                        .Where(RaftProofMenuRoute.LabelMatches).ToArray();
                    Need(matches+buttons.Length<=1,"unique_button");
                    foreach(var b in buttons)
                    {
                        RaftProofReceiverEntryWeaver.Prepare(b,run);
                        matches++;
                    }
                    Need(!scene.isDirty,"scene_dirty");
                    scenes++;
                }
                finally
                {
                    if(SceneManager.GetActiveScene().handle!=active.handle)
                        Need(SceneManager.SetActiveScene(active),"restore_active");
                    if(opened && scene.IsValid() && scene.isLoaded)
                        Need(EditorSceneManager.CloseScene(scene,true),"close_scene");
                    var after=Enumerable.Range(0,SceneManager.sceneCount).Select(SceneManager.GetSceneAt).ToArray();
                    Need(after.Select(s=>s.handle).SequenceEqual(previous.Select(s=>s.handle)) &&
                        after.All(s=>s.IsValid() && !s.isDirty) &&
                        SceneManager.GetActiveScene().handle==active.handle,"restore_setup");
                }
            }
            Need(matches==1 && scenes==40 && before.SequenceEqual(paths.Select(Sha)),"final_identity");
            Debug.Log("RAFT_RECEIVER_ORIGINAL_PLAN run="+run+" scenes=40 exact_routes=1 scene_bytes_unchanged=true event_invoked=false");
        }
    }
}
