// Authored negative controls. Not part of any original player.
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using System.Collections.Generic;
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
        bool initial,reported,negativeObserved;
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
        void ObserveNegative()
        {
            if(negativeObserved || phase>1) return;
            var route=button.GetComponent<RaftProofMenuRoute>();
            var es=EventSystem.current;
            var rect=(RectTransform)button.transform;
            if(!route || !route.BindingExact() || !es || !es.currentInputModule ||
                !es.currentInputModule.isActiveAndEnabled || Screen.width<=0 || Screen.height<=0) return;
            var point=RectTransformUtility.WorldToScreenPoint(null,rect.TransformPoint(rect.rect.center));
            var data=new PointerEventData(es){position=point,button=PointerEventData.InputButton.Left};
            var hits=new List<RaycastResult>();es.RaycastAll(data,hits);
            if(hits.Count==0) return;
            bool topExact=RaftProofMenuRoute.ExactTopHit(hits,button.gameObject);
            bool ok=phase==0 ? button.IsInteractable() && overlay.activeInHierarchy &&
                hits[0].gameObject==overlay && !topExact :
                !button.IsInteractable() && !overlay.activeInHierarchy && topExact;
            if(!ok) return;
            negativeObserved=true;
            Debug.Log("RAFT_TOUCH_FIXTURE_NEGATIVE run="+runId+" state="+
                (phase==0?"OVERLAY":"DISABLED")+" binding=true top_hit="+
                (phase==0?"OVERLAY":"BUTTON")+" interactable="+
                (phase==0?"true":"false")+" fixture_only=true");
        }
        void Update()
        {
            if(!initial || reported) return;
            ObserveNegative();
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
                phase=1;phaseTime=now;negativeObserved=false;Log("DISABLED");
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
