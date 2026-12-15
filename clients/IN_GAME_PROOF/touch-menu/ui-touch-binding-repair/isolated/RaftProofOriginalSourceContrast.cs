// Original disposable repair candidate plus unchanged menu progression witness.
// No UI handler invocation, source injection, scene loads or mask/device edits.
using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace RaftIndependentProof
{
    [DefaultExecutionOrder(-11000)]
    [DisallowMultipleComponent]
    public sealed class RaftProofOriginalSourceContrast : MonoBehaviour
    {
        public RaftProofMenuRoute route;
        public string runId;
        int menuScene,tPhase,mPhase,finger,edges,afterIndex;
        bool started,stopped,baseTaken;
        bool repairAttempted;
        RaftProofIsolatedUiTouchRepair repair;
        RaftProofOriginalTraffic traffic;
        float finishTime=-1f,nextIdle;
        readonly float[] afterTimes={0.25f,1f,3f,10f,30f,120f};
        readonly HashSet<int> baseline=new HashSet<int>();
        static string B(bool v){return v?"true":"false";}
        void Emit(string row){Debug.Log("RAFT_PROOF_SOURCE_"+row+" run="+runId);}
        void Awake()
        {
            // This root is created exclusively by the private build-copy
            // annotator. Preserve the observer, not the original menu objects.
            if(transform.parent || !route || route.gameObject==gameObject ||
                GetComponents<Component>().Length!=2 ||
                !Regex.IsMatch(runId??"","^[0-9]+-[0-9]+$") ||
                route.runId!=runId || !route.componentMode ||
                Application.platform!=RuntimePlatform.Android ||
                SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Vulkan)
            {stopped=true;return;}
            menuScene=route.sceneIndex;
            DontDestroyOnLoad(gameObject);
            started=true;
            traffic=new RaftProofOriginalTraffic(runId,menuScene);
            Emit("READY");
        }
        bool Hit(Vector2 point)
        {
            var es=EventSystem.current;
            if(!route || !route.expectedButton || !es || !es.isActiveAndEnabled ||
                !es.currentInputModule || !es.currentInputModule.isActiveAndEnabled ||
                !Application.isFocused || !route.BindingExact() ||
                !route.expectedButton.isActiveAndEnabled || !route.expectedButton.IsInteractable() ||
                !route.expectedReceiver.gameObject.activeInHierarchy) return false;
            if(float.IsNaN(point.x)||float.IsNaN(point.y)||point.x<0||point.y<0||
                point.x>=Screen.width||point.y>=Screen.height) return false;
            var hits=new List<RaycastResult>();
            es.RaycastAll(new PointerEventData(es){position=point,button=PointerEventData.InputButton.Left},hits);
            return RaftProofMenuRoute.ExactTopHit(hits,route.expectedButton.gameObject);
        }
        bool Snapshot(out HashSet<int> ids,out string flags)
        {
            ids=new HashSet<int>();flags="";
            var controls=FindObjectsOfType<Selectable>();
            if(controls.Length>2048)return false;
            int fields=0,buttons=0;
            foreach(var s in controls)
            {
                if(!s || !s.isActiveAndEnabled || !s.IsInteractable())continue;
                if(!ids.Add(s.GetInstanceID()))return false;
                if(s is Button)buttons++;
                if(s is InputField)fields++;
            }
            bool routeAlive=route && route.expectedButton;
            bool routeActive=routeAlive && route.expectedButton.isActiveAndEnabled;
            bool routeInteractable=routeActive && route.expectedButton.IsInteractable();
            bool argumentAlive=route && route.expectedArgument;
            bool argumentActive=argumentAlive && route.expectedArgument.gameObject.activeInHierarchy;
            bool receiverActive=route && route.expectedReceiver && route.expectedReceiver.gameObject.activeInHierarchy;
            var activeScene=SceneManager.GetActiveScene();
            bool menuActive=activeScene.IsValid() && activeScene.buildIndex==menuScene;
            var menu=SceneManager.GetSceneByBuildIndex(menuScene);
            bool menuLoaded=menu.IsValid() && menu.isLoaded;
            flags=" menu_loaded="+B(menuLoaded)+" menu_active="+B(menuActive)+
                " route_alive="+B(routeAlive)+" route_active="+B(routeActive)+
                " route_interactable="+B(routeInteractable)+" argument_alive="+B(argumentAlive)+
                " argument_active="+B(argumentActive)+" receiver_active="+B(receiverActive)+
                " selectable="+ids.Count+" buttons="+buttons+" input_fields="+fields;
            return true;
        }
        void State(string kind,int n)
        {
            HashSet<int> ids;string flags;
            if(!Snapshot(out ids,out flags)){stopped=true;Emit("UNAVAILABLE");return;}
            int added=0,removed=0;
            if(kind=="BASE")
            {
                baseline.Clear();foreach(int id in ids)baseline.Add(id);
            }
            else if(kind=="AFTER")
            {
                foreach(int id in ids)if(!baseline.Contains(id))added++;
                foreach(int id in baseline)if(!ids.Contains(id))removed++;
            }
            Debug.Log("RAFT_PROOF_SOURCE_STATE run="+runId+" kind="+kind+
                " seq="+n+flags+" added="+added+" removed="+removed);
            if(traffic!=null)traffic.Sample(kind,n);
        }
        void Fail(){if(!stopped)Emit("UNAVAILABLE");stopped=true;}
        void Edge(string mode,string phase,Vector2 point,int touches)
        {
            if(++edges>8){Fail();return;}
            if(!baseTaken){State("BASE",0);baseTaken=true;if(stopped)return;}
            Emit("EDGE mode="+mode+" phase="+phase+" hit="+B(Hit(point))+
                " touches="+touches+" frame="+Time.frameCount);
            if(repair!=null)
                Debug.Log("RAFT_PROOF_UI_TOUCH_REPAIR_EDGE run="+runId+" mode="+mode+
                    " phase="+phase+" frame="+Time.frameCount+" valid="+B(repair.Valid));
            if(traffic!=null)traffic.Sample(mode+"_"+phase,0);
        }
        void Update()
        {
            if(!started || stopped)return;
            try
            {
                float now=Time.realtimeSinceStartup;
                bool menuReady=route && route.expectedButton &&
                    route.expectedButton.isActiveAndEnabled && route.expectedButton.IsInteractable() &&
                    route.BindingExact() && Application.isFocused &&
                    SceneManager.GetActiveScene().buildIndex==menuScene;
                // Exactly one idle attempt before the passive observer attaches or
                // any source witness admits a dispatch. Do not force enable/pair.
                if(!repairAttempted)
                {
                    if(!menuReady||Input.touchCount!=0||Input.GetMouseButton(0))return;
                    var es=EventSystem.current;
                    var m=es?es.currentInputModule:null;
                    if(!RaftProofModuleProcessAudit.CurrentExact(es,m))return;
                    repairAttempted=true;
                    repair=m.GetType()==typeof(InputSystemUIInputModule)?
                        RaftProofIsolatedUiTouchRepair.Apply((InputSystemUIInputModule)m):
                        new RaftProofIsolatedUiTouchRepair{status="NOT_IDLE_EXACT_MODULE"};
                    Debug.Log("RAFT_PROOF_UI_TOUCH_REPAIR_RESULT run="+runId+" status="+repair.status+
                        " applied="+B(repair.applied)+" rollback="+B(repair.rollbackVerified)+
                        " ui_actions="+Math.Min(257,repair.originalMapActions)+" enabled_actions="+repair.originalEnabledActions+
                        " paired_touch="+repair.pairedTouchDevices);
                    if(repair.status=="ROLLBACK_UNVERIFIED"){Fail();return;}
                }
                if(traffic!=null)traffic.Tick(menuReady);
                if(!baseTaken && now>=nextIdle)
                {
                    nextIdle=now+2f;
                    if(now<=420f)State("IDLE",0);
                }
                if(stopped)return;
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
                        if(finishTime<0)finishTime=now;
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
                    if(finishTime<0)finishTime=now;
                }
            }
            catch(Exception){Fail();}
        }
        void OnDestroy()
        {
            if(traffic!=null)traffic.Dispose();
            if(repair!=null)repair.Dispose();
        }
        void LateUpdate()
        {
            if(!started || stopped || finishTime<0 || afterIndex>=afterTimes.Length)return;
            try
            {
                if(Time.realtimeSinceStartup-finishTime<afterTimes[afterIndex])return;
                afterIndex++;
                State("AFTER",afterIndex);
            }
            catch(Exception){Fail();}
        }
    }
}
