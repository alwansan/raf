// Opt-in diagnostic player gate. This is NOT a replacement builder or a
// bypass of AndroidNativeBuild's production/SDK/water/audio requirements.
// It verifies and marks one original scene object in the build COPY only.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace RaftIndependentProof
{
    public sealed class RaftProofBuildGate : IPreprocessBuildWithReport, IProcessSceneWithReport, IPostprocessBuildWithReport
    {
        [Serializable] sealed class Plan
        {
            public string run_id, scene_path, scene_sha, mesh_guid, clone_path, clone_guid, clone_sha,
                source_material_path, shader_path, candidate_name, candidate_shader_sha;
            public int scene_build_index, vertices;
            public long renderer_id, game_object_id, mesh_id;
        }
        [Serializable] sealed class Packet
        {
            public string run_id, name, sha256;
            public Wm01IntegratedOriginalFilter.Lane[] lanes;
        }
        sealed class Slot
        {
            public string name;
            public Texture texture;
            public Vector2 scale, offset;
        }
        static Plan plan;
        static Material clone;
        static Mesh mesh;
        static Shader shader;
        static int[] hierarchy;
        static Slot[] slots;
        static string[] keywords;
        static int marked;
        static bool filtering;
        public int callbackOrder { get { return Int32.MaxValue - 1; } }

        static void Require(bool ok, string phase)
        {
            if (!ok) throw new BuildFailedException("RAFT_PROOF_GATE " + phase);
        }
        static string Hash(string path)
        {
            using (var sha = SHA256.Create())
            using (var f = File.OpenRead(path))
                return BitConverter.ToString(sha.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
        }
        static bool AssetId(Object o, string guid, long id)
        {
            if (!o) return false;
            return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o, out string g, out long n) && g == guid && n == id;
        }
        static bool SceneId(Object o, string guid, long id)
        {
            var a = GlobalObjectId.GetGlobalObjectIdSlow(o);
            return a.assetGUID.ToString() == guid && unchecked((long)a.targetObjectId) == id;
        }
        static MeshRenderer[] Renderers(Scene s)
        {
            return s.GetRootGameObjects().SelectMany(x => x.GetComponentsInChildren<MeshRenderer>(true)).ToArray();
        }
        static int[] Hierarchy(Transform t)
        {
            var a = new List<int>();
            for (; t != null; t = t.parent) a.Add(t.GetSiblingIndex());
            a.Reverse(); return a.ToArray();
        }
        static Slot[] Slots(Material m)
        {
            var so = new SerializedObject(m);
            var p = so.FindProperty("m_SavedProperties.m_TexEnvs");
            Require(p != null && p.isArray && p.arraySize == 9, "saved_texture_slots");
            var a = new List<Slot>();
            for (int i = 0; i < p.arraySize; i++)
            {
                var el = p.GetArrayElementAtIndex(i);
                var n = el.FindPropertyRelative("first").stringValue;
                var v = el.FindPropertyRelative("second");
                a.Add(new Slot {name = n,
                    texture = v.FindPropertyRelative("m_Texture").objectReferenceValue as Texture,
                    scale = v.FindPropertyRelative("m_Scale").vector2Value,
                    offset = v.FindPropertyRelative("m_Offset").vector2Value});
            }
            Require(a.Select(x => x.name).Distinct(StringComparer.Ordinal).Count() == 9, "unique_texture_slots");
            return a.OrderBy(x => x.name, StringComparer.Ordinal).ToArray();
        }
        static bool Bits(float a, float b) =>
            BitConverter.ToInt32(BitConverter.GetBytes(a), 0) == BitConverter.ToInt32(BitConverter.GetBytes(b), 0);
        static bool Same(Vector2 a, Vector2 b) => Bits(a.x,b.x) && Bits(a.y,b.y);
        static bool ExactSlots(Slot[] a, Slot[] b) => a.Length == b.Length && a.Zip(b, (x,y) =>
            x.name == y.name && x.texture == y.texture && Same(x.scale,y.scale) && Same(x.offset,y.offset)).All(x => x);
        static string[] Keywords(Material m) => m.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).ToArray();
        static bool Binding(MeshRenderer r)
        {
            var f = r.GetComponent<MeshFilter>();
            return r.enabled && r.gameObject.activeInHierarchy && f && f.sharedMesh == mesh &&
                r.sharedMaterials.Length == 1 && r.sharedMaterials[0] == clone &&
                clone.shader == shader && mesh.vertexCount == plan.vertices;
        }

        // Open the original scene before entering BuildPipeline, never
        // open or close scenes inside a build callback.
        public static void Prepare()
        {
            string path = Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN");
            Require(!String.IsNullOrEmpty(path) && Application.isBatchMode && Application.unityVersion == "2021.3.45f2" &&
                EditorUserBuildSettings.activeBuildTarget == BuildTarget.Android, "environment");
            Require(plan == null && !filtering, "not_reentrant");
            var run = Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            var packetPath = Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PACKET");
            Require(!String.IsNullOrEmpty(run) && !String.IsNullOrEmpty(packetPath) &&
                File.Exists(path) && File.Exists(packetPath), "private_inputs");
            plan = JsonUtility.FromJson<Plan>(File.ReadAllText(path));
            var packet = JsonUtility.FromJson<Packet>(File.ReadAllText(packetPath));
            Require(plan != null && packet != null && plan.run_id == run && packet.run_id == run &&
                plan.vertices == 12 && plan.candidate_name == "Hidden/WM01/FifthFullDiagnostic" &&
                packet.name == plan.candidate_name && packet.sha256 == plan.candidate_shader_sha &&
                packet.lanes != null && packet.lanes.Length == 7 && packet.lanes.Sum(x => x.variants.Length) == 564,
                "candidate_packet");
            Require(PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan}),
                "require_vulkan_configuration");
            var scenes = EditorBuildSettings.scenes.Where(x=>x.enabled).Select(x=>x.path).ToArray();
            Require(scenes.Length == 40 && scenes.Distinct(StringComparer.OrdinalIgnoreCase).Count() == 40 &&
                plan.scene_build_index >= 0 && plan.scene_build_index < scenes.Length &&
                scenes[plan.scene_build_index] == plan.scene_path && scenes.All(File.Exists), "original_build_scene_order");
            Require(Hash(plan.scene_path) == plan.scene_sha && Hash(plan.clone_path) == plan.clone_sha &&
                Hash(plan.shader_path) == plan.candidate_shader_sha, "private_file_preimage");
            clone = AssetDatabase.LoadAssetAtPath<Material>(plan.clone_path);
            shader = AssetDatabase.LoadAssetAtPath<Shader>(plan.shader_path);
            var original = AssetDatabase.LoadAssetAtPath<Material>(plan.source_material_path);
            Require(AssetId(clone,plan.clone_guid,2100000) && original && original != clone && shader &&
                clone.shader == shader && shader.name == plan.candidate_name && shader.GetPropertyCount() == 27 &&
                !ShaderUtil.ShaderHasError(shader), "candidate_import");
            slots = Slots(clone);
            Require(ExactSlots(slots,Slots(original)) && slots.Where(x=>x.texture).Select(x=>x.texture).Distinct().Count()==4 &&
                slots.All(x=>clone.HasProperty(x.name)), "imported_texture_edges");
            keywords = Keywords(clone);
            Require(keywords.SequenceEqual(Keywords(original)), "imported_keywords");
            Require(!Enumerable.Range(0,SceneManager.sceneCount).Select(SceneManager.GetSceneAt).Any(x=>x.isDirty),
                "no_unsaved_scenes");
            var setup = EditorSceneManager.GetSceneManagerSetup();
            try
            {
                var scene = EditorSceneManager.OpenScene(plan.scene_path,OpenSceneMode.Single);
                var guid = AssetDatabase.AssetPathToGUID(plan.scene_path);
                var rr = Renderers(scene);
                var selected = rr.Where(x=>SceneId(x,guid,plan.renderer_id)).ToArray();
                Require(selected.Length == 1 && SceneId(selected[0].gameObject,guid,plan.game_object_id), "original_scene_anchors");
                var target = selected[0];
                var filter = target.GetComponent<MeshFilter>();
                mesh = filter ? filter.sharedMesh : null;
                Require(AssetId(mesh,plan.mesh_guid,plan.mesh_id) && Binding(target) &&
                    rr.Count(x=>x.sharedMaterials.Contains(clone)) == 1, "original_scene_unique_binding");
                Require(rr.Length > 1 && scene.GetRootGameObjects().Length > 1 &&
                    scene.GetRootGameObjects().Sum(x=>x.GetComponentsInChildren<MonoBehaviour>(true).Length)>0,
                    "full_scene_context");
                hierarchy = Hierarchy(target.transform);
            }
            finally
            {
                // Never save the opened game scene or a diagnostic observer.
                EditorSceneManager.RestoreSceneManagerSetup(setup);
            }
            Require(Hash(plan.scene_path) == plan.scene_sha && Hash(plan.clone_path) == plan.clone_sha, "import_no_disk_drift");
            marked = 0;
            Wm01IntegratedOriginalFilter.Begin(shader,packet.lanes);
            filtering = true;
            Debug.Log("RAFT_PROOF_GATE_PREBUILD run="+run+" originalScenes=40 targetUnique=true importedTextureSlots=9");
        }

        public void OnPreprocessBuild(BuildReport report)
        {
            if (String.IsNullOrEmpty(Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN"))) return;
            Require(plan != null && filtering && report.summary.platform == BuildTarget.Android &&
                Hash(plan.scene_path) == plan.scene_sha && Hash(plan.clone_path) == plan.clone_sha &&
                PlayerSettings.GetGraphicsAPIs(BuildTarget.Android).SequenceEqual(new[]{GraphicsDeviceType.Vulkan}), "prepared_build_entry");
        }
        public static void Abort()
        {
            if (filtering) Wm01IntegratedOriginalFilter.End();
            filtering=false;plan=null;clone=null;mesh=null;shader=null;hierarchy=null;slots=null;keywords=null;
        }
        public void OnProcessScene(Scene scene, BuildReport report)
        {
            if (plan == null || report == null || report.summary.platform != BuildTarget.Android) return;
            var selected = Renderers(scene).Where(r=>r.sharedMaterials.Contains(clone)).ToArray();
            if (scene.path != plan.scene_path)
            {
                Require(selected.Length == 0, "clone_outside_target_scene");
                return;
            }
            Require(marked == 0 && selected.Length == 1 && Binding(selected[0]) &&
                Hierarchy(selected[0].transform).SequenceEqual(hierarchy), "build_copy_target");
            var r = selected[0];
            Require(!r.GetComponent<RaftProofTargetObserver>(), "no_prior_observer");
            var o = r.gameObject.AddComponent<RaftProofTargetObserver>();
            o.runId=plan.run_id; o.expectedBuildIndex=plan.scene_build_index;
            o.expectedRenderer=r; o.expectedFilter=r.GetComponent<MeshFilter>();
            o.expectedMesh=mesh; o.expectedMaterial=clone; o.expectedShader=shader;
            o.expectedKeywords=keywords; o.texturePropertyNames=slots.Select(x=>x.name).ToArray();
            o.expectedTextures=slots.Select(x=>x.texture).ToArray();
            o.expectedTextureScales=slots.Select(x=>x.scale).ToArray();
            o.expectedTextureOffsets=slots.Select(x=>x.offset).ToArray();
            marked++;
            Debug.Log("RAFT_PROOF_GATE_BUILD_COPY_TARGET run="+plan.run_id+" observerCount=1");
        }
        public void OnPostprocessBuild(BuildReport report)
        {
            if (plan == null) return;
            try
            {
                var rows = filtering ? Wm01IntegratedOriginalFilter.End() : new Wm01IntegratedOriginalFilter.Entry[0];
                filtering = false;
                Require(marked == 1 && rows.Any(x=>x.kept) &&
                    rows.Where(x=>x.kept).All(x=>x.platform=="Vulkan") &&
                    !ShaderUtil.ShaderHasError(shader) && Hash(plan.scene_path)==plan.scene_sha, "postbuild_gate");
                Debug.Log("RAFT_PROOF_GATE_POSTBUILD run="+plan.run_id+" marked=1 keptCompilerRows="+
                    rows.Count(x=>x.kept)+" candidateOnlyFilter=true gpuProof=false");
            }
            finally {plan=null;clone=null;mesh=null;shader=null;hierarchy=null;slots=null;keywords=null;}
        }
    }

    // Invoke only in the authorized, fully staged disposable diagnostic project.
    // The existing builder still enforces its complete SDK, audio, scene, water
    // and packaging gates. No replacement or short-circuit of that builder.
    public static class RaftProofBuildEntry
    {
        public static void Build()
        {
            if (String.IsNullOrEmpty(Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN")))
                throw new BuildFailedException("RAFT_PROOF_GATE missing_private_plan");
            var apis = PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
            var defaults = PlayerSettings.GetUseDefaultGraphicsAPIs(BuildTarget.Android);
            try
            {
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                RaftProofBuildGate.Prepare();
                RaftAndroid.Editor.AndroidNativeBuild.Build();
            }
            finally
            {
                RaftProofBuildGate.Abort();
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,apis);
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,defaults);
            }
        }
    }
}
