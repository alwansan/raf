// Synthetic scene lifecycle probe. No game files or build output.
using System;
using System.IO;
using System.Globalization;
using UnityEditor.Build;
using System.Linq;
using System.Reflection;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace RaftIndependentProof
{
    public static class RaftProofSceneProbe
    {
        const string Fixture = "Assets/SyntheticTarget.unity";
        const string Prior = "Assets/SyntheticPrior.unity";
        static readonly Type Gate = typeof(RaftProofBuildGate);
        const BindingFlags StaticPrivate = BindingFlags.NonPublic | BindingFlags.Static;
        static void Require(bool ok) { if (!ok) throw new InvalidOperationException("synthetic probe contract"); }
        static object Call(string name, params object[] args)
        {
            return Gate.GetMethod(name, StaticPrivate).Invoke(null,args);
        }
        static void Field(string name, object value) { Gate.GetField(name,StaticPrivate).SetValue(null,value); }
        // Bind the actual private method once, without MethodInfo.Invoke's
        // exception wrapper; the direct call must propagate the same object.
        static readonly Action<string,string,Action<Scene>> Inspect =
            (Action<string,string,Action<Scene>>)Delegate.CreateDelegate(
                typeof(Action<string,string,Action<Scene>>),Gate.GetMethod("InspectScene",StaticPrivate));
        static string Kind(Exception e)
        {
            while(e is TargetInvocationException && e.InnerException!=null) e=e.InnerException;
            if(e is ArgumentException) return "ArgumentException";
            if(e is NullReferenceException) return "NullReferenceException";
            if(e is InvalidOperationException) return "InvalidOperationException";
            return "OtherException";
        }
        static void MakeFixtures()
        {
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var root=new GameObject("SyntheticRoot");
            var target=new GameObject("SyntheticTarget");
            target.transform.SetParent(root.transform,false);
            var second=new GameObject("SyntheticOther");
            second.transform.SetParent(root.transform,false);
            for(int i=0;i<5;i++) new GameObject("SyntheticExtra"+i).transform.SetParent(root.transform,false);
            var shader=Shader.Find("Standard");
            Require(shader);
            var clone=new Material(shader);
            AssetDatabase.CreateAsset(clone,"Assets/SyntheticMaterial.mat");
            var mesh=new Mesh();
            mesh.vertices=Enumerable.Range(0,12).Select(i=>new Vector3(i%3,i/3,0)).ToArray();
            mesh.triangles=Enumerable.Range(0,12).ToArray();
            AssetDatabase.CreateAsset(mesh,"Assets/SyntheticMesh.asset");
            var filter=target.AddComponent<MeshFilter>(); filter.sharedMesh=mesh;
            var r=target.AddComponent<MeshRenderer>(); r.sharedMaterial=clone;
            second.AddComponent<MeshFilter>().sharedMesh=mesh;
            second.AddComponent<MeshRenderer>();
            target.AddComponent<RaftProofTargetObserver>();
            AssetDatabase.SaveAssets();
            Require(EditorSceneManager.SaveScene(scene,Fixture));
            var prior=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            new GameObject("SyntheticPriorRoot");
            Require(EditorSceneManager.SaveScene(prior,Prior));
        }

        static void Verify(Scene scene, string run)
        {
            Require(scene.IsValid() && scene.isLoaded && scene.path==Fixture);
            var rr=(MeshRenderer[])Call("Renderers",scene);
            Require(rr.Length==2 && rr.All(r=>r));
            // Independently anchor the known synthetic target to serialized YAML.
            var raw=File.ReadAllText(Fixture);
            var ids=Regex.Matches(raw,@"(?m)^--- !u!23 &(-?\d+)[ \t]*\r?$")
                .Cast<Match>().Select(m=>Int64.Parse(m.Groups[1].Value,CultureInfo.InvariantCulture)).OrderBy(i=>i).ToArray();
            Require(ids.Length==2);
            var t=rr.Single(r=>r.gameObject.name=="SyntheticTarget");
            var id=unchecked((long)GlobalObjectId.GetGlobalObjectIdSlow(t).targetObjectId);
            var goid=unchecked((long)GlobalObjectId.GetGlobalObjectIdSlow(t.gameObject).targetObjectId);
            Require(ids.Contains(id));
            var guid=AssetDatabase.AssetPathToGUID(Fixture);
            Require(rr.Count(r=>(bool)Call("SceneId",r,guid,id))==1);
            Require((bool)Call("SceneId",t.gameObject,guid,goid));
            Require(!(bool)Call("SceneId",t,guid,id+1));
            var clone=AssetDatabase.LoadAssetAtPath<Material>("Assets/SyntheticMaterial.mat");
            var mesh=AssetDatabase.LoadAssetAtPath<Mesh>("Assets/SyntheticMesh.asset");
            var planType=Gate.GetNestedType("Plan",BindingFlags.NonPublic);
            var censusDigest=(string)Call("AnchorDigest",ids);
            var json="{\"vertices\":12,\"renderer_id\":"+id.ToString(CultureInfo.InvariantCulture)+
                ",\"scene_documents\":"+Regex.Matches(raw,@"(?m)^--- !u!").Count+
                ",\"scene_renderer_headers\":"+ids.Length+
                ",\"scene_explicit_renderer_count\":"+ids.Length+
                ",\"scene_script_headers\":"+Regex.Matches(raw,@"(?m)^--- !u!114 ").Count+
                ",\"target_hierarchy_depth\":2,\"scene_renderer_anchor_sha\":\""+censusDigest+
                "\",\"scene_renderer_ids\":["+String.Join(",",ids.Select(i=>i.ToString(CultureInfo.InvariantCulture)))+"]}";
            var plan=JsonUtility.FromJson(json,planType);
            Require(((long[])planType.GetField("scene_renderer_ids").GetValue(plan)).SequenceEqual(ids));
            Field("plan",plan); Field("mesh",mesh); Field("clone",clone); Field("shader",clone.shader);
            try
            {
                Require((bool)Call("Binding",t));
                Require(!(bool)Call("Binding",rr.Single(r=>r!=t)));
                Require(rr.Count(r=>r.sharedMaterials.Contains(clone))==1);
                Require(scene.rootCount==1 && scene.GetRootGameObjects().Sum(x=>x.GetComponentsInChildren<MonoBehaviour>(true).Length)>0);
                Call("ValidateSceneContext",scene,rr,t.transform,run);
                bool rejectedMissing=false, rejectedDepth=false;
                try { Call("ValidateSceneContext",scene,new[]{t},t.transform,run); }
                catch(TargetInvocationException e) { rejectedMissing=e.InnerException is BuildFailedException &&
                    e.InnerException.Message=="RAFT_PROOF_GATE full_scene_renderer_census"; }
                planType.GetField("target_hierarchy_depth").SetValue(plan,3);
                try { Call("ValidateSceneContext",scene,rr,t.transform,run); }
                catch(TargetInvocationException e) { rejectedDepth=e.InnerException is BuildFailedException &&
                    e.InnerException.Message=="RAFT_PROOF_GATE full_scene_hierarchy_depth"; }
                finally { planType.GetField("target_hierarchy_depth").SetValue(plan,2); }
                Require(rejectedMissing && rejectedDepth);
                Debug.Log("RAFT_SCENE_CONTEXT_PROBE_PASS run="+run+" single_root=true all_anchors=true missing_rejected=true wrong_depth_rejected=true");
                var h=(int[])Call("Hierarchy",t.transform);
                Require(h.Length==2 && h[1]==0);
            }
            finally { RaftProofBuildGate.Abort(); }
        }

        public static void Run(string run)
        {
            EditorSettings.serializationMode=SerializationMode.ForceText;
            MakeFixtures();
            // Verify cross-language signed 64-bit manifest deserialization and digest.
            var limits=new[]{Int64.MinValue,Int64.MaxValue};
            var limitsPlan=JsonUtility.FromJson("{\"scene_renderer_ids\":[-9223372036854775808,9223372036854775807]}",Gate.GetNestedType("Plan",BindingFlags.NonPublic));
            Require(((long[])limitsPlan.GetType().GetField("scene_renderer_ids").GetValue(limitsPlan)).SequenceEqual(limits));
            var expected=File.ReadAllText("Assets/AnchorDigestExpected.txt").Trim();
            Require((string)Call("AnchorDigest",limits)==expected);
            Debug.Log("RAFT_SCENE_CONTEXT_DIGEST_PASS run="+run+" signed64=true python_parity=true");
            var prior=EditorSceneManager.OpenScene(Prior,OpenSceneMode.Single);
            var saved=EditorSceneManager.GetSceneManagerSetup();
            Require(saved.Length==1 && saved[0].path==Prior && saved[0].isLoaded && saved[0].isActive);
            var opened=EditorSceneManager.OpenScene(Fixture,OpenSceneMode.Single);
            Verify(opened,run);
            EditorSceneManager.RestoreSceneManagerSetup(saved);
            Require(SceneManager.sceneCount==1 && SceneManager.GetActiveScene().path==Prior);
            Debug.Log("RAFT_SCENE_PROBE_SAVED_PASS run="+run+" target_helpers=true saved_restore=true");

            // Reproduce the old single-open + restore contract for an untitled scene.
            var empty=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            Require(String.IsNullOrEmpty(empty.path) && !empty.isDirty);
            var unsaved=EditorSceneManager.GetSceneManagerSetup();
            opened=EditorSceneManager.OpenScene(Fixture,OpenSceneMode.Single);
            Verify(opened,run);
            var result="success";
            try
            {
                EditorSceneManager.RestoreSceneManagerSetup(unsaved);
                if(SceneManager.sceneCount!=1 || !String.IsNullOrEmpty(SceneManager.GetActiveScene().path))
                    result="wrong_setup";
            }
            catch(Exception e) { result=Kind(e); }
            Debug.Log("RAFT_SCENE_PROBE_UNTITLED run="+run+" setup_count="+unsaved.Length+" restore="+result);

            // Exercise the actual corrected gate helper, not a duplicate.
            empty=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            Require(!empty.isDirty && String.IsNullOrEmpty(empty.path));
            int previousHandle=empty.handle;
            Inspect(Fixture,run,s=>Verify(s,run));
            Require(SceneManager.sceneCount==1 && SceneManager.GetActiveScene().handle==previousHandle &&
                    !SceneManager.GetActiveScene().isDirty && String.IsNullOrEmpty(SceneManager.GetActiveScene().path));
            Debug.Log("RAFT_SCENE_PROBE_ADDITIVE_PASS run="+run+" untitled_preserved=true target_helpers=true");

            // Inject an inspection failure: the same exception must escape,
            // and the exact prior untitled scene must still be restored.
            var sentinel=new InvalidOperationException("synthetic primary failure");
            Exception observed=null;
            try { Inspect(Fixture,run,s=>{ throw sentinel; }); }
            catch(Exception e) { observed=e; }
            bool originalException=System.Object.ReferenceEquals(observed,sentinel);
            bool sameCount=SceneManager.sceneCount==1;
            bool sameActive=SceneManager.GetActiveScene().handle==previousHandle;
            bool priorValid=empty.IsValid() && empty.isLoaded;
            bool priorClean=priorValid && !empty.isDirty;
            bool priorUntitled=priorValid && String.IsNullOrEmpty(empty.path);
            Debug.Log("RAFT_SCENE_PROBE_PRIMARY_OBSERVED run="+run+
                " kind="+(observed==null?"None":Kind(observed))+
                " same_exception="+originalException.ToString().ToLowerInvariant()+
                " same_count="+sameCount.ToString().ToLowerInvariant()+
                " same_active="+sameActive.ToString().ToLowerInvariant()+
                " prior_valid="+priorValid.ToString().ToLowerInvariant()+
                " prior_clean="+priorClean.ToString().ToLowerInvariant()+
                " prior_untitled="+priorUntitled.ToString().ToLowerInvariant());
            Require(originalException && sameCount && sameActive && priorValid && priorClean && priorUntitled);
            Debug.Log("RAFT_SCENE_PROBE_PRIMARY_PASS run="+run+" original_exception=true previous_preserved=true");

            // A target already loaded must not be closed or replaced.
            string existingPhase="OPEN_PRIOR";
            try
            {
                prior=EditorSceneManager.OpenScene(Prior,OpenSceneMode.Single);
                existingPhase="OPEN_TARGET";
                opened=EditorSceneManager.OpenScene(Fixture,OpenSceneMode.Additive);
                existingPhase="ACTIVATE_PRIOR";
                bool alreadyActive=SceneManager.GetActiveScene().handle==prior.handle;
                bool legacyResult=SceneManager.SetActiveScene(prior);
                bool activeExact=SceneManager.GetActiveScene().handle==prior.handle;
                Debug.Log("RAFT_SCENE_PROBE_ACTIVATION run="+run+
                    " already_active="+alreadyActive.ToString().ToLowerInvariant()+
                    " legacy_return="+legacyResult.ToString().ToLowerInvariant()+
                    " active_exact="+activeExact.ToString().ToLowerInvariant());
                Require(prior.IsValid() && prior.isLoaded && activeExact);
                existingPhase="INSPECT_EXISTING";
                int savedHandle=prior.handle, targetHandle=opened.handle;
                Inspect(Fixture,run,s=>Verify(s,run));
                existingPhase="VERIFY_PRESERVED";
                Require(SceneManager.sceneCount==2 && SceneManager.GetActiveScene().handle==savedHandle &&
                        opened.IsValid() && opened.isLoaded && opened.handle==targetHandle);
                Debug.Log("RAFT_SCENE_PROBE_EXISTING_PASS run="+run+" loaded_target_preserved=true active_restored=true");

                // Also test the idempotent activation of an already-active target.
                existingPhase="ACTIVATE_TARGET";
                Require((bool)Call("ActivateExact",opened));
                existingPhase="INSPECT_ACTIVE_TARGET";
                Inspect(Fixture,run,s=>Verify(s,run));
                existingPhase="VERIFY_ACTIVE_TARGET";
                Require(SceneManager.sceneCount==2 && SceneManager.GetActiveScene().handle==targetHandle &&
                        opened.IsValid() && opened.isLoaded && prior.IsValid() && prior.isLoaded);
                Debug.Log("RAFT_SCENE_PROBE_ACTIVE_PASS run="+run+" already_active_preserved=true");
            }
            catch(Exception e)
            {
                Debug.Log("RAFT_SCENE_PROBE_EXISTING_FAILURE run="+run+" phase="+existingPhase+" kind="+Kind(e));
                throw;
            }
        }
    }
}
