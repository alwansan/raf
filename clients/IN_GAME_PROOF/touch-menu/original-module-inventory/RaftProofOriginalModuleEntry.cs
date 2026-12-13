// Editor-only Object listener and module metadata diagnostic in the authenticated disposable original export.
// Never build a player, attach an observer, invoke events or save a scene.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool ok) { if(!ok) throw new InvalidOperationException("original menu audit contract"); }
        static string Sha(string path)
        {
            using(var h=SHA256.Create())
            using(var s=File.OpenRead(path))
                return Convert.ToBase64String(h.ComputeHash(s));
        }
        public static void Build()
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run) && Application.isBatchMode &&
                 Application.unityVersion=="2021.3.45f2" &&
                 EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Need(File.Exists(Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN")) &&
                 File.Exists(Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PACKET")));
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            var old=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
            bool automatic=PlayerSettings.GetUseDefaultGraphicsAPIs(BuildTarget.Android);
            try
            {
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                var actual=PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
                Need(actual.Length==1 && actual[0]==GraphicsDeviceType.Vulkan);
                Debug.Log("RAFT_PROOF_CHECKPOINT_VULKAN_SET run="+run);
                // Same unmodified owner validation as the previous real player build.
                RaftAndroid.Editor.AndroidNativeBuild.ValidateSdkBindings();
                AssetDatabase.SaveAssets();
                Debug.Log("RAFT_MENU_ORIGINAL_AUDIT_SDK run="+run+" validated=true");
                InspectAll(run);
            }
            finally
            {
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,old);
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,automatic);
            }
            EditorApplication.Exit(0);
        }
        static void InspectAll(string run)
        {
            var paths=EditorBuildSettings.scenes.Where(s=>s.enabled).Select(s=>s.path).ToArray();
            Need(paths.Length==40 && paths.Distinct(StringComparer.OrdinalIgnoreCase).Count()==40 &&
                 paths.All(p=>p.EndsWith(".unity",StringComparison.OrdinalIgnoreCase)&&File.Exists(p)));
            var before=paths.Select(Sha).ToArray();
            var inventory=new RaftProofOriginalModuleInventory(run);
            int scenes=0,preloaded=0,dirty=0,matched=0,unavailable=0,admitted=0;
            var previous=SceneManager.GetActiveScene();
            int initialCount=SceneManager.sceneCount;
            foreach(string path in paths)
            {
                Scene scene=SceneManager.GetSceneByPath(path);
                bool opened=!(scene.IsValid() && scene.isLoaded);
                if(!opened) preloaded++;
                try
                {
                    if(opened) scene=EditorSceneManager.OpenScene(path,OpenSceneMode.Additive);
                    Need(scene.IsValid() && scene.isLoaded && scene.path==path);
                    if(scene.isDirty) dirty++;
                    var buttons=scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<Button>(true))
                        .Where(RaftProofMenuRoute.LabelMatches).ToArray();
                    Need(matched+buttons.Length<=128);
                    foreach(var b in buttons)
                    {
                        matched++;
                        int listeners;
                        var reason=RaftProofMenuReceiverAudit.Inspect(b,out listeners);
                        if(reason==RaftProofMenuReceiverAudit.Gate.PASS) admitted++;
                        if(reason==RaftProofMenuReceiverAudit.Gate.UNAVAILABLE ||
                           reason==RaftProofMenuReceiverAudit.Gate.PARITY_MISMATCH) unavailable++;
                        Need(listeners>=-1 && listeners<=100000);
                        Debug.Log("RAFT_MENU_ORIGINAL_AUDIT_ROW run="+run+" gate="+reason+" listeners="+listeners);
                        // Retain the strict original gate and inspect its actual rejection.
                        var signature=RaftProofMenuSignatureAudit.Inspect(b);
                        Need(signature.named>=-1 && signature.named<=9999 &&
                             signature.legacy>=-1 && signature.legacy<=9999 &&
                             signature.compatible>=-1 && signature.compatible<=9999);
                        Debug.Log("RAFT_MENU_ORIGINAL_SIGNATURE_ROW run="+run+
                            " gate="+signature.gate+" mode="+signature.mode+
                            " compatible="+signature.compatible+" legacy="+signature.legacy+
                            " named="+signature.named+" unity="+(signature.unityExact?"1":"0")+
                            " script="+(signature.originalScript?"1":"0"));
                        var obj=RaftProofMenuObjectAudit.Inspect(b);
                        Need(obj.named>=-1 && obj.named<=9999 && obj.compatible>=-1 && obj.compatible<=9999);
                        Debug.Log("RAFT_MENU_ORIGINAL_OBJECT_ROW run="+run+
                            " gate="+obj.gate+" type="+obj.type+" scope="+obj.scope+
                            " named="+obj.named+" compatible="+obj.compatible+
                            " unity="+(obj.unityExact?"1":"0")+" script="+(obj.originalScript?"1":"0")+
                            " assignable="+(obj.assignable?"1":"0"));
                    }
                    inventory.Observe(scene,scenes,buttons.Length>0);
                    scenes++;
                }
                finally
                {
                    if(opened && scene.IsValid() && scene.isLoaded)
                        Need(EditorSceneManager.CloseScene(scene,true));
                    if(previous.IsValid() && previous.isLoaded &&
                       SceneManager.GetActiveScene().handle!=previous.handle)
                        Need(SceneManager.SetActiveScene(previous) &&
                             SceneManager.GetActiveScene().handle==previous.handle);
                }
            }
            inventory.Finish();
            bool bytesExact=before.SequenceEqual(paths.Select(Sha));
            Need(bytesExact && SceneManager.sceneCount==initialCount && scenes==40);
            Debug.Log("RAFT_MENU_ORIGINAL_AUDIT_SUMMARY run="+run+" scenes="+scenes+
                " matched="+matched+" admitted="+admitted+" unavailable="+unavailable+
                " preloaded="+preloaded+" dirty="+dirty+
                " scene_bytes_unchanged=true build_player=false event_invoked=false");
        }
    }
}
