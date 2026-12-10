// Authored negative controls. Not part of any original player.
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.Rendering;

namespace RaftIndependentProof
{
    public sealed class RaftProofTouchFixtureControl : MonoBehaviour
    {
        public string runId;
        public Button button;
        public GameObject overlay;
        public RaftProofTouchFixtureReceiver receiver;
        int phase;
        float phaseTime;
        float callObservedAt=-1f;
        bool initial,reported;
        int began,ended,canceled;
        void Log(string state)
        {
            Debug.Log("RAFT_TOUCH_FIXTURE_PHASE run="+runId+" state="+state+
                " calls="+receiver.calls+" fixture_only=true");
        }
        void Start()
        {
            Screen.fullScreen=true;
            initial=true;
            phaseTime=Time.realtimeSinceStartup;
            overlay.SetActive(true);
            button.interactable=true;
            Log("OVERLAY");
        }
        void Update()
        {
            if(!initial || reported) return;
            for(int i=0;i<Input.touchCount;i++)
            {
                var t=Input.GetTouch(i);
                if(t.phase==TouchPhase.Began) began++;
                else if(t.phase==TouchPhase.Ended) ended++;
                else if(t.phase==TouchPhase.Canceled) canceled++;
            }
            if(receiver.calls!=0 && phase!=2)
            {
                reported=true;Log("EARLY_CALL");return;
            }
            float now=Time.realtimeSinceStartup;
            if(phase==0 && now-phaseTime>=15f)
            {
                button.interactable=false;
                overlay.SetActive(false);
                phase=1;phaseTime=now;Log("DISABLED");
            }
            else if(phase==1 && now-phaseTime>=15f)
            {
                button.interactable=true;
                phase=2;phaseTime=now;Log("OPEN");
            }
            if(phase==2 && receiver.calls==0 && now-phaseTime>=240f)
            {
                reported=true;Log("TIMEOUT");return;
            }
            if(phase==2 && receiver.calls>0)
            {
                // Allow the real Input end phase and any unintended repeat to
                // finish before reporting; do not simulate or invoke anything.
                if(callObservedAt<0) { callObservedAt=now;return; }
                if(now-callObservedAt<3f) return;
                reported=true;
                Debug.Log("RAFT_TOUCH_FIXTURE_RESULT run="+runId+
                    " calls="+receiver.calls+" wrong_arguments="+receiver.wrongArguments+
                    " began="+began+" ended="+ended+" canceled="+canceled+
                    " android="+(Application.platform==RuntimePlatform.Android?"true":"false")+
                    " vulkan="+(SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan?"true":"false")+
                    " fixture_only=true");
            }
        }
    }
}
