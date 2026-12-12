// Passive observation of the real legacy uGUI pointer cache. No input injection,
// pointer handlers, listeners, event invocation, data creation or mutation.
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;

namespace RaftIndependentProof
{
    [DefaultExecutionOrder(-9000)]
    [DisallowMultipleComponent]
    public sealed class RaftProofPointerDispatch : MonoBehaviour
    {
        public RaftProofMenuRoute route;
        public string runId;
        BaseInputModule module;
        EventSystem system;
        FieldInfo pointerField;
        int phase, finger, pendingFrame=-1;
        string pending;
        bool stopped, ready;
        static string B(bool v) { return v?"true":"false"; }
        void Emit(string row) { Debug.Log("RAFT_PROOF_POINTER_"+row+" run="+runId); }
        void Fail() { if(!stopped) Emit("UNAVAILABLE"); stopped=true; }

        void Awake()
        {
            if(transform.parent || !route || route.gameObject==gameObject ||
                GetComponents<Component>().Length!=2 ||
                !Regex.IsMatch(runId??"","^[0-9]+-[0-9]+$") ||
                route.runId!=runId || !route.componentMode ||
                Application.platform!=RuntimePlatform.Android ||
                SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan)
            { Fail(); return; }
            DontDestroyOnLoad(gameObject);
            pointerField=typeof(PointerInputModule).GetField("m_PointerData",
                BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.DeclaredOnly);
        }
        string ModuleKind(BaseInputModule m)
        {
            if(!m)return "NONE";
            var t=m.GetType();
            if(t==typeof(StandaloneInputModule))return "STANDALONE";
            if(t.FullName=="UnityEngine.EventSystems.TouchInputModule" &&
                t.Assembly==typeof(PointerInputModule).Assembly)return "TOUCH";
            return "OTHER";
        }
        bool ExactHandler(GameObject g)
        {
            return g && route && route.expectedButton &&
                ExecuteEvents.GetEventHandler<IPointerClickHandler>(g)==route.expectedButton.gameObject &&
                ExecuteEvents.GetEventHandler<IPointerDownHandler>(g)==route.expectedButton.gameObject;
        }
        void Snapshot(string stage)
        {
            if(!system || !module || EventSystem.current!=system ||
                system.currentInputModule!=module || !system.isActiveAndEnabled ||
                !module.isActiveAndEnabled || !route || !route.expectedButton)
            { Fail();return; }
            string kind=ModuleKind(module);
            bool supported=kind=="STANDALONE" || kind=="TOUCH";
            bool cache=false,present=false,left=false,eligible=false,dragging=false,
                press=false,raw=false,hit=false,enter=false,drag=false;
            if(supported && pointerField!=null &&
                pointerField.FieldType==typeof(Dictionary<int,PointerEventData>))
            {
                var data=pointerField.GetValue(module) as Dictionary<int,PointerEventData>;
                if(data!=null && data.Count<=64)
                {
                    cache=true;
                    PointerEventData p;
                    if(data.TryGetValue(finger,out p))
                    {
                        if(p==null || p.pointerId!=finger){Fail();return;}
                        present=true;
                        left=p.button==PointerEventData.InputButton.Left;
                        eligible=p.eligibleForClick;dragging=p.dragging;
                        press=p.pointerPress==route.expectedButton.gameObject;
                        raw=ExactHandler(p.rawPointerPress);
                        hit=ExactHandler(p.pointerCurrentRaycast.gameObject);
                        enter=ExactHandler(p.pointerEnter);
                        drag=p.pointerDrag!=null;
                    }
                }
            }
            Debug.Log("RAFT_PROOF_POINTER_STATE run="+runId+" stage="+stage+
                " module="+kind+" input_override="+B(module.inputOverride!=null)+
                " cache="+B(cache)+" present="+B(present)+" left="+B(left)+
                " eligible="+B(eligible)+" dragging="+B(dragging)+" press_exact="+B(press)+
                " raw_exact="+B(raw)+" hit_exact="+B(hit)+" enter_exact="+B(enter)+" drag_target="+B(drag));
            RaftProofPointerLineage.Observe(runId,stage,system,module,finger,route.expectedButton.gameObject);
        }
        void Update()
        {
            if(stopped || phase==2)return;
            try
            {
                if(!ready)
                {
                    var es=EventSystem.current;
                    if(!es || !es.isActiveAndEnabled || !es.currentInputModule ||
                        !es.currentInputModule.isActiveAndEnabled)return;
                    system=es;module=es.currentInputModule;
                    ready=true;Emit("READY");
                }
                if(pendingFrame!=-1){Fail();return;}
                if(Input.touchCount==0)return;
                if(Input.touchCount!=1){Fail();return;}
                var t=Input.GetTouch(0);
                if(t.phase==TouchPhase.Began)
                {
                    if(phase!=0){Fail();return;}
                    finger=t.fingerId;phase=1;pending="BEGIN";
                }
                else if(t.phase==TouchPhase.Ended || t.phase==TouchPhase.Canceled)
                {
                    if(phase!=1 || finger!=t.fingerId || t.phase==TouchPhase.Canceled){Fail();return;}
                    phase=2;pending="END";
                }
                else
                {
                    if(phase!=1 || finger!=t.fingerId)Fail();
                    return;
                }
                pendingFrame=Time.frameCount;
                Snapshot("PRE_"+pending);
            }
            catch(Exception){Fail();}
        }
        void LateUpdate()
        {
            if(stopped || pendingFrame==-1)return;
            try
            {
                if(Time.frameCount!=pendingFrame){Fail();return;}
                Snapshot("POST_"+pending);
                pendingFrame=-1;
                if(phase==2 && !stopped){Emit("COMPLETE");stopped=true;}
            }
            catch(Exception){Fail();}
        }
    }
}
