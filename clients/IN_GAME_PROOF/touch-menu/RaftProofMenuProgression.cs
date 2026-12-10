// Independent read-only menu progression witness. No UI handlers, event
// listeners, input injection, direct method calls, scene loads or UI changes.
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
    [DefaultExecutionOrder(-10000)]
    [DisallowMultipleComponent]
    public sealed class RaftProofMenuProgression : MonoBehaviour
    {
        public RaftProofMenuRoute route;
        public string runId;
        int menuScene,phase,finger,began,ended,canceled,other;
        bool started,stopped;
        float nextIdle,finishTime;
        int afterIndex;
        readonly float[] afterTimes={0.25f,1f,3f,10f,30f,120f};
        readonly HashSet<int> baseline=new HashSet<int>();
        static string B(bool v){return v?"true":"false";}
        void Emit(string row){Debug.Log("RAFT_PROOF_MENU_PROGRESS_"+row+" run="+runId);}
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
            Debug.Log("RAFT_PROOF_MENU_PROGRESS_STATE run="+runId+" kind="+kind+
                " seq="+n+flags+" added="+added+" removed="+removed);
        }
        void Phase(string name,bool hit)
        {
            Debug.Log("RAFT_PROOF_MENU_PROGRESS_INPUT run="+runId+" phase="+name+
                " exact_hit="+B(hit)+" began="+began+" ended="+ended+" canceled="+canceled+" other="+other);
        }
        void Update()
        {
            if(!started || stopped)return;
            try
            {
                float now=Time.realtimeSinceStartup;
                if(phase==0 && now>=nextIdle)
                {
                    nextIdle=now+2f;
                    // Bound idle logging. No coordinates or object names.
                    if(now<=420f)State("IDLE",0);
                }
                if(stopped)return;
                if(Input.touchCount>8){stopped=true;Emit("UNAVAILABLE");return;}
                for(int i=0;i<Input.touchCount;i++)
                {
                    var t=Input.GetTouch(i);
                    if(t.phase==TouchPhase.Began)
                    {
                        began++;
                        if(phase!=0 || Input.touchCount!=1){other++;Phase("OTHER",false);stopped=true;return;}
                        State("BASE",0);if(stopped)return;
                        finger=t.fingerId;phase=1;Phase("BEGAN",Hit(t.position));
                    }
                    else if(t.phase==TouchPhase.Ended || t.phase==TouchPhase.Canceled)
                    {
                        bool cancel=t.phase==TouchPhase.Canceled;
                        if(cancel)canceled++;else ended++;
                        if(phase!=1 || finger!=t.fingerId){other++;Phase("OTHER",false);stopped=true;return;}
                        Phase(cancel?"CANCELED":"ENDED",Hit(t.position));
                        phase=2;finishTime=now;
                    }
                    else if(phase!=1 || finger!=t.fingerId)
                    {
                        other++;Phase("OTHER",false);stopped=true;return;
                    }
                }
            }
            catch(Exception){stopped=true;Emit("UNAVAILABLE");}
        }
        void LateUpdate()
        {
            if(!started || stopped || phase!=2 || afterIndex>=afterTimes.Length)return;
            try
            {
                if(Time.realtimeSinceStartup-finishTime<afterTimes[afterIndex])return;
                afterIndex++;
                State("AFTER",afterIndex);
            }
            catch(Exception){stopped=true;Emit("UNAVAILABLE");}
        }
    }
}
