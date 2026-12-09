// Source-free real Android Player canary only. Never stage in original RAFT.
using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftIndependentProof
{
    public sealed class RaftProofStartupCanary : MonoBehaviour
    {
#if UNITY_ANDROID && !UNITY_EDITOR
        static string Run => RaftProofSceneWatchConfig.RunId;
        static void Mark(string stage)
        {
            string message="RAFT_PROOF_CANARY run="+Run+" stage="+stage;
            // Independent native Android log as a discriminator for Unity's
            // managed logger, not a fabricated original startup marker.
            try
            {
                using(var log=new AndroidJavaClass("android.util.Log"))
                    log.CallStatic<int>("i","RaftProofCanary",message);
            }
            catch(Exception) { Debug.Log("RAFT_PROOF_CANARY_NATIVE_UNAVAILABLE run="+Run); }
            Debug.Log(message);
        }
        static void Capture(string message,string stack,LogType type)
        {
            if(message.StartsWith("RAFT_",StringComparison.Ordinal))
                RaftAndroid.Diagnostics.AndroidRuntimeLog.UnityMessage(type.ToString(),message+"\n"+stack,true);
        }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Initialize()
        {
            Mark("SUBSYSTEM");
            RaftAndroid.Diagnostics.AndroidRuntimeLog.Initialize();
            Application.logMessageReceivedThreaded-=Capture;
            Application.logMessageReceivedThreaded+=Capture;
            Mark("LOGGER_ATTEMPTED");
        }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void BeforeScene() { Mark("BEFORE_SCENE"); }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AfterScene() { Mark("AFTER_SCENE"); }
        bool reported;
        void Start() { Mark("COMPONENT_START"); }
        void Update()
        {
            if(reported || Time.unscaledTime<5f) return;
            reported=true;
            Mark("FIVE_SECONDS");
            try {
                System.IO.File.WriteAllText(System.IO.Path.Combine(Application.persistentDataPath,"canary-managed-ready.txt"),
                    "RAFT_PROOF_CANARY_FILE run="+Run+" graphics="+SystemInfo.graphicsDeviceType+"\n");
            } catch(Exception) { Debug.Log("RAFT_PROOF_CANARY_FILE_UNAVAILABLE run="+Run); }
            RaftAndroid.Diagnostics.AndroidRuntimeLog.Flush();
        }
#endif
    }
}
