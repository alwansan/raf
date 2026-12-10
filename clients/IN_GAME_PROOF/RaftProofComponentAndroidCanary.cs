// Source-free Android fixture. Never stage into the original game.
// No events are invoked; inspect only authored persistent calls and exact witnesses.
using System;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.Rendering;

namespace RaftIndependentProof
{
    public sealed class RaftProofComponentAndroidCanary : MonoBehaviour
    {
        public Button valid, missing, disabledCall, duplicate, nullArgument, wrongMode;
        public RaftProofMenuObjectFixtureReceiver receiver, otherReceiver;
        public Component argument, alternate;
        public string storedType;
#if UNITY_ANDROID && !UNITY_EDITOR
        bool reported;
        static void Emit(string suffix)
        {
            string message="RAFT_PROOF_COMPONENT_ANDROID run="+RaftProofSceneWatchConfig.RunId+" "+suffix;
            try { using(var log=new AndroidJavaClass("android.util.Log"))
                log.CallStatic<int>("i","RaftProofComponent",message); }
            catch(Exception) { Debug.Log("RAFT_PROOF_COMPONENT_NATIVE_UNAVAILABLE run="+RaftProofSceneWatchConfig.RunId); }
            Debug.Log(message);
        }
        void Check(string name,Button b,MonoBehaviour r,Component value,string type)
        {
            var gate=RaftProofComponentMenuBinding.Inspect(b,r,"WithComponent",value,type);
            Emit("case="+name+" gate="+gate);
        }
        void Update()
        {
            if(reported || Time.unscaledTime<6f) return;
            reported=true;
            try {
                Check("VALID",valid,receiver,argument,storedType);
                Check("WRONG_RECEIVER",valid,otherReceiver,argument,storedType);
                Check("WRONG_ARGUMENT",valid,receiver,alternate,storedType);
                Check("WRONG_TYPE",valid,receiver,argument,typeof(int).AssemblyQualifiedName);
                Check("WRONG_STORED_TYPE",valid,receiver,argument,typeof(Component).AssemblyQualifiedName);
                Check("MISSING",missing,receiver,argument,storedType);
                Check("OFF",disabledCall,receiver,argument,storedType);
                Check("DUPLICATE",duplicate,receiver,argument,storedType);
                Check("NULL",nullArgument,receiver,argument,storedType);
                Check("MODE",wrongMode,receiver,argument,storedType);
                bool zero=receiver && otherReceiver && receiver.Calls==0 && otherReceiver.Calls==0;
                Emit("complete=true cases=10 zero_calls="+(zero?"true":"false")+" gles="+
                    (SystemInfo.graphicsDeviceType==GraphicsDeviceType.OpenGLES3?"true":"false"));
            } catch(Exception) { Emit("unavailable=true"); }
        }
#endif
    }
}
