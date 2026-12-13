// Passive authored Unity source contrast witness. No input mutation or UI invocation.
using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    [DefaultExecutionOrder(-11000)]
    [DisallowMultipleComponent]
    public sealed class RaftProofSourceContrast : MonoBehaviour
    {
        public string runId;
        public RaftProofMenuRoute route;
        public RaftProofTouchFixtureReceiver receiver;
        bool ready,stopped;
        int tPhase,mPhase,finger,edgeCount,samples;
        int scene;
        EventSystem observedSystem;
        BaseInputModule observedModule;
        float finish=-1f;
        void Emit(string row) { Debug.Log("RAFT_UNITY_SOURCE_"+row+" run="+runId); }
        static string B(bool x) {return x?"true":"false";}
        void Fail() {if(!stopped)Emit("UNAVAILABLE");stopped=true;}
        void Awake()
        {
            if(!route || !receiver || route.expectedReceiver!=receiver || route.runId!=runId ||
                !Regex.IsMatch(runId??"","^[0-9]+-[0-9]+$") || transform.parent ||
                GetComponents<Component>().Length!=2 || Application.platform!=RuntimePlatform.Android ||
                SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan)
            {Fail();return;}
            scene=route.sceneIndex;
        }
        bool Hit(Vector2 point)
        {
            var es=EventSystem.current;
            if(!es || !es.currentInputModule || !es.currentInputModule.isActiveAndEnabled ||
                !route || !route.expectedButton || !route.expectedButton.IsInteractable() ||
                !route.BindingExact() || !Application.isFocused ||
                SceneManager.GetActiveScene().buildIndex!=scene)return false;
            var hits=new List<RaycastResult>();
            es.RaycastAll(new PointerEventData(es){position=point,button=PointerEventData.InputButton.Left},hits);
            return RaftProofMenuRoute.ExactTopHit(hits,route.expectedButton.gameObject);
        }
        // Independent read-only observation of the live module, not a Process call.
        void ObserveModule(string stage,string hit)
        {
            try
            {
                var system=EventSystem.current;
                var module=system?system.currentInputModule:null;
                bool exact=RaftProofModuleProcessAudit.CurrentExact(system,module);
                bool stable=exact && system==observedSystem && module==observedModule;
                var q=RaftProofModuleProcessAudit.Describe(module?module.GetType():null);
                var selected=system?system.currentSelectedGameObject:null;
                string selection=!selected?"NONE":selected==route.expectedButton.gameObject?"TARGET":"OTHER";
                Debug.Log("RAFT_MODULE_RUNTIME stage="+stage+" frame="+Time.frameCount+
                    " status="+q.status+" lineage="+q.lineage+" module="+q.moduleOrigin+
                    " process="+q.processOrigin+" declaration="+q.declaration+
                    " current="+B(exact)+" stable="+B(stable)+" selected="+selection+
                    " hit="+hit+" run="+runId);
            }
            catch(Exception){Debug.Log("RAFT_MODULE_RUNTIME_UNAVAILABLE run="+runId);}
        }
        int Selectables()
        {
            int n=0;
            foreach(var s in Selectable.allSelectablesArray)
                if(s && s.isActiveAndEnabled && s.IsInteractable() && s.gameObject.scene.buildIndex==scene)n++;
            return n;
        }
        bool Baseline()
        {
            return route && route.expectedArgument && route.expectedButton && receiver &&
                receiver.calls==0 && receiver.wrongArguments==0 && !receiver.noEffect &&
                !route.expectedArgument.gameObject.activeInHierarchy &&
                receiver.settingsPanel && !receiver.settingsPanel.activeInHierarchy &&
                Selectables()==1 && route.BindingExact() && route.expectedButton.IsInteractable() &&
                SceneManager.GetActiveScene().buildIndex==scene && Application.isFocused;
        }
        void Edge(string mode,string phase,Vector2 pos,int touches)
        {
            if(++edgeCount>8){Fail();return;}
            bool hit=Hit(pos);
            Emit("EDGE mode="+mode+" phase="+phase+" hit="+B(hit)+
                " touches="+touches+" frame="+Time.frameCount+" calls="+receiver.calls);
            ObserveModule(mode+"_"+phase,B(hit));
        }
        void Update()
        {
            if(stopped)return;
            try
            {
                if(!ready)
                {
                    // Never admit before overlay and disabled controls are gone:
                    // driver separately requires prior fixture negative controls and exact fresh point.
                    if(!Baseline() || Input.touchCount!=0 || Input.GetMouseButton(0))return;
                    var system=EventSystem.current;
                    var module=system?system.currentInputModule:null;
                    if(!RaftProofModuleProcessAudit.CurrentExact(system,module))return;
                    observedSystem=system;observedModule=module;
                    ready=true;Emit("READY baseline=true");
                    ObserveModule("READY","NA");
                }
                if(Input.touchCount>1){Fail();return;}
                if(Input.touchCount==1)
                {
                    var t=Input.GetTouch(0);
                    if(t.phase==TouchPhase.Began)
                    {
                        if(tPhase!=0){Fail();return;}
                        tPhase=1;finger=t.fingerId;Edge("TOUCH","DOWN",t.position,1);
                    }
                    else if(t.phase==TouchPhase.Ended)
                    {
                        if(tPhase!=1 || t.fingerId!=finger){Fail();return;}
                        tPhase=2;Edge("TOUCH","UP",t.position,1);
                        if(finish<0)finish=Time.realtimeSinceStartup;
                    }
                    else if(t.phase==TouchPhase.Canceled || tPhase!=1 || t.fingerId!=finger)
                    {Fail();return;}
                }
                if(Input.GetMouseButtonDown(0))
                {
                    if(mPhase!=0){Fail();return;}
                    mPhase=1;Edge("MOUSE","DOWN",Input.mousePosition,Input.touchCount);
                }
                if(Input.GetMouseButtonUp(0))
                {
                    if(mPhase!=1){Fail();return;}
                    mPhase=2;Edge("MOUSE","UP",Input.mousePosition,Input.touchCount);
                    if(finish<0)finish=Time.realtimeSinceStartup;
                }
            }
            catch(Exception){Fail();}
        }
        void LateUpdate()
        {
            if(stopped || finish<0 || samples>=3)return;
            try
            {
                if(Time.realtimeSinceStartup-finish<1f+samples)return;
                samples++;
                Emit("AFTER seq="+samples+" calls="+receiver.calls+
                    " wrong="+receiver.wrongArguments+
                    " argument="+B(route.expectedArgument && route.expectedArgument.gameObject.activeInHierarchy)+
                    " panel="+B(receiver.settingsPanel && receiver.settingsPanel.activeInHierarchy)+
                    " selectable="+Selectables()+" same_scene="+B(SceneManager.GetActiveScene().buildIndex==scene));
                ObserveModule("AFTER"+samples,"NA");
            }
            catch(Exception){Fail();}
        }
    }
}
