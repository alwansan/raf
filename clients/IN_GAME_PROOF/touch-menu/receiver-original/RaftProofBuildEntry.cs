using System;
using UnityEditor;
using UnityEditor.Build;
using UnityEngine.Rendering;

namespace RaftIndependentProof
{
    // Invoke only in the authorized, fully staged disposable diagnostic project.
    // The existing builder still enforces its complete SDK, audio, scene, water
    // and packaging gates. No replacement or short-circuit of that builder.
    public static class RaftProofBuildEntry
    {
        public static void Build()
        {
            var run = Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            UnityEngine.Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run=" + run);
            if (String.IsNullOrEmpty(Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_PLAN")))
                throw new BuildFailedException("RAFT_PROOF_GATE missing_private_plan");
            var apis = PlayerSettings.GetGraphicsAPIs(BuildTarget.Android);
            var defaults = PlayerSettings.GetUseDefaultGraphicsAPIs(BuildTarget.Android);
            try
            {
                PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android,false);
                PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,new[]{GraphicsDeviceType.Vulkan});
                UnityEngine.Debug.Log("RAFT_PROOF_CHECKPOINT_VULKAN_SET run=" + run);
                RaftProofSdkTransition.Begin();
                UnityEngine.Debug.Log("RAFT_PROOF_CHECKPOINT_BUILDER_CALL run=" + run);
                RaftAndroid.Editor.AndroidNativeBuild.Build();
                RaftProofReceiverEntryWeaver.RequireApplied(run);
                UnityEngine.Debug.Log("RAFT_RECEIVER_ORIGINAL_APPLIED run="+run+" copy_verified=true instrumentation_applied=true");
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
