// Standalone authored Android fixture, never staged in original game.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    [DefaultExecutionOrder(-11000)]
    public sealed class RaftProofTrafficFixture : MonoBehaviour
    {
        public string runId;
        public GameObject eventHost;
        public Button button;
        public Image feedback;
        InputActionAsset asset;
        InputActionReference pointRef,clickRef;
        EventSystem system;
        InputSystemUIInputModule module;
        RaftProofInputSystemTraffic observer;
        int calls,seq;
        float next;
        bool ready,failed;
        static string B(bool b){return b?"true":"false";}
        void Fail(){if(!failed)Debug.Log("RAFT_TRAFFIC_ANDROID_UNAVAILABLE run="+runId);failed=true;}
        void Awake()
        {
            try
            {
#if !ENABLE_INPUT_SYSTEM
                Fail();return;
#endif
                if(Application.platform!=RuntimePlatform.Android ||
                    SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan ||
                    !eventHost || eventHost.activeSelf || !button || !feedback ||
                    !System.Text.RegularExpressions.Regex.IsMatch(runId??"","^[0-9]+-[0-9]+$"))
                {Fail();return;}
                system=eventHost.GetComponent<EventSystem>();
                module=eventHost.GetComponent<InputSystemUIInputModule>();
                if(!system || !module || eventHost.GetComponents<BaseInputModule>().Length!=1)
                {Fail();return;}
                asset=ScriptableObject.CreateInstance<InputActionAsset>();
                var map=new InputActionMap("AuthoredUI");asset.AddActionMap(map);
                var p=map.AddAction("Point",InputActionType.PassThrough,"<Mouse>/position");
                p.expectedControlType="Vector2";
                p.AddBinding("<Touchscreen>/touch*/position");
                var c=map.AddAction("Click",InputActionType.PassThrough,"<Mouse>/leftButton");
                c.expectedControlType="Button";
                c.AddBinding("<Touchscreen>/touch*/press");
                pointRef=InputActionReference.Create(p);clickRef=InputActionReference.Create(c);
                module.actionsAsset=asset;module.point=pointRef;module.leftClick=clickRef;
                button.onClick.AddListener(Received);
                eventHost.SetActive(true);
            }
            catch(Exception){Fail();}
        }
        void Received()
        {
            calls++;
            feedback.color=Color.green;
        }
        bool Hit()
        {
            var hits=new List<RaycastResult>();
            system.RaycastAll(new PointerEventData(system){position=new Vector2(Screen.width/2f,Screen.height/2f)},hits);
            return hits.Count>0 && hits[0].gameObject==button.gameObject && button.IsInteractable();
        }
        sealed class Totals
        {
            public int rows,raw,handled,point,down,up,other,positive;
            public void Add(RaftProofInputSystemTraffic.Row r)
            {
                if(r==null)return;
                rows++;raw+=r.rawState;handled+=r.rawHandledAtObservation;
                point+=r.pointPerformed;down+=r.clickNonzero;up+=r.clickZero+r.clickCanceled;other+=r.otherControls;
                if(r.rawState>=2 && r.pointPerformed>0 && r.clickNonzero>0 && r.clickZero+r.clickCanceled>0 && r.otherControls==0)positive++;
            }
            public string Format(string p)
            {
                return " "+p+"_rows="+rows+" "+p+"_raw="+raw+" "+p+"_handled="+handled+
                    " "+p+"_point="+point+" "+p+"_down="+down+" "+p+"_up="+up+
                    " "+p+"_other="+other+" "+p+"_positive="+positive;
            }
        }
        void Update()
        {
            if(failed || seq>=120)return;
            try
            {
                if(!ready)
                {
                    if(!Application.isFocused || Screen.width<=0 || Screen.height<=0 ||
                        !RaftProofModuleProcessAudit.CurrentExact(system,module) || !Hit() || calls!=0)return;
                    var m=RaftProofModuleProcessAudit.Describe(module.GetType());
                    if(!m.valid || m.lineage!="OTHER_BASE" || m.moduleOrigin!="OTHER_ASSEMBLY" ||
                        m.processOrigin!="OTHER_ASSEMBLY" || m.declaration!="SELF"){Fail();return;}
                    observer=new RaftProofInputSystemTraffic(system,module);
                    if(!observer.Valid){Fail();return;}
                    ready=true;
                    Debug.Log("RAFT_TRAFFIC_ANDROID_READY run="+runId+" width="+Screen.width+
                        " height="+Screen.height+" exact_type=true current=true hit=true vulkan=true");
                }
                if(!observer.Valid || !Application.isFocused || SceneManager.GetActiveScene().buildIndex!=0)
                {Fail();return;}
                if(Time.realtimeSinceStartup<next)return;
                next=Time.realtimeSinceStartup+0.5f;seq++;
                var mouse=new Totals();var touch=new Totals();
                foreach(var d in InputSystem.devices)
                {
                    if(d is Mouse)mouse.Add(observer.Snapshot(d));
                    else if(d is Touchscreen)touch.Add(observer.Snapshot(d));
                }
                Debug.Log("RAFT_TRAFFIC_ANDROID_SAMPLE run="+runId+" seq="+seq+
                    " calls="+calls+" effect="+B(feedback.color==Color.green)+
                    " current="+B(observer.Valid)+mouse.Format("mouse")+touch.Format("touch"));
            }
            catch(Exception){Fail();}
        }
        void OnDestroy()
        {
            if(observer!=null)observer.Dispose();
            if(pointRef)Destroy(pointRef);if(clickRef)Destroy(clickRef);
            if(asset)Destroy(asset);
        }
    }
}
