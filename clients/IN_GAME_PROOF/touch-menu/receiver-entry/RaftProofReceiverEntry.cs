// Diagnostic method-entry witness. No event invocation, handlers, input or state mutation.
// Inserted call observes only the exact serialized receiver and Component argument.
using System;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.Rendering;

namespace RaftIndependentProof
{
    [DefaultExecutionOrder(-8000)]
    [DisallowMultipleComponent]
    public sealed class RaftProofReceiverEntry : MonoBehaviour
    {
        public RaftProofMenuRoute route;
        public string runId;
        static RaftProofReceiverEntry current;
        int phase, finger, count, ignored;
        bool stopped;
        void Emit(string s) { Debug.Log("RAFT_PROOF_RECEIVER_"+s+" run="+runId); }
        void Fail() { if(!stopped) Emit("UNAVAILABLE");stopped=true; }
        void Awake()
        {
            if(current || transform.parent || GetComponents<Component>().Length!=2 ||
                !route || route.runId!=runId || !route.componentMode ||
                !route.expectedReceiver || !route.expectedArgument ||
                !Regex.IsMatch(runId??"","^[0-9]+-[0-9]+$") ||
                Application.platform!=RuntimePlatform.Android ||
                SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan)
            {Fail();return;}
            DontDestroyOnLoad(gameObject);
            current=this;
            Emit("READY");
        }
        void OnDestroy() { if(current==this)current=null; }
        void Update()
        {
            if(stopped || phase==2)return;
            try
            {
                if(Input.touchCount==0)return;
                if(Input.touchCount!=1){Fail();return;}
                var t=Input.GetTouch(0);
                if(t.phase==TouchPhase.Began)
                {
                    if(phase!=0){Fail();return;}
                    finger=t.fingerId;phase=1;Emit("BEGIN");
                }
                else if(t.phase==TouchPhase.Ended)
                {
                    if(phase!=1 || finger!=t.fingerId){Fail();return;}
                    phase=2;Emit("END");
                }
                else if(t.phase==TouchPhase.Canceled || phase!=1 || finger!=t.fingerId)
                    Fail();
            }
            catch(Exception){Fail();}
        }
        // Called only by the independently checked injected method-entry call.
        // Never let a diagnostic exception disrupt the original method.
        public static void Observe(MonoBehaviour receiver, Component argument)
        {
            var w=current;
            if(!w || w.stopped)return;
            try
            {
                if(!w.route || !w.route.expectedReceiver || !w.route.expectedArgument)
                {w.Fail();return;}
                if(receiver!=w.route.expectedReceiver)
                {
                    if(++w.ignored<=8)
                        Debug.Log("RAFT_PROOF_RECEIVER_OTHER run="+w.runId+" count="+w.ignored);
                    else w.Fail();
                    return;
                }
                if(++w.count>8){w.Fail();return;}
                bool exact=argument && argument==w.route.expectedArgument;
                // Exact same receiver is independently scoped to the normal touch.
                // Phase only describes observation order, not the caller identity.
                Debug.Log("RAFT_PROOF_RECEIVER_ENTRY run="+w.runId+" count="+w.count+
                    " exact_argument="+(exact?"true":"false")+" phase="+w.phase);
            }
            catch(Exception)
            {
                try {w.Fail();} catch(Exception) {}
            }
        }
    }
}
