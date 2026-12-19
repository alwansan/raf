#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace RaftAndroid.Editor
{
    // After prefab import, the real resource must resolve independently of OnValidate.
    public sealed class WaterRegistryGuard : IPreprocessBuildWithReport
    {
        public int callbackOrder => -100;
        public void OnPreprocessBuild(BuildReport report)
        {
            if (report.summary.platform != BuildTarget.Android) return;
            var registry = Resources.Load<ScriptableObject>("ShaderUtility");
            if (!registry || registry.GetType().FullName != "UltimateWater.Internal.ShaderUtility")
                throw new BuildFailedException("Original UltimateWater ShaderUtility resource missing after import.");
            using (var data = new SerializedObject(registry))
            {
                var refs = data.FindProperty("_References");
                if (refs == null || !refs.isArray || refs.arraySize != 12)
                    throw new BuildFailedException("Unexpected UltimateWater shader registry size.");
                var ids = new System.Collections.Generic.HashSet<int>();
                for (int i = 0; i < refs.arraySize; i++)
                {
                    var shader = refs.GetArrayElementAtIndex(i).objectReferenceValue as Shader;
                    if (!shader || !ids.Add(shader.GetInstanceID()))
                        throw new BuildFailedException("Missing or duplicate UltimateWater shader at slot " + i);
                }
            }
            Debug.Log("RAFT_WATER_REGISTRY resolved=true distinctShaders=12 pixelsVerified=false");
        }
    }
}
#endif
