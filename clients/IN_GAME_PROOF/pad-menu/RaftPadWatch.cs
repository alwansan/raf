// Test-only observer. Never selects controls, invokes callbacks or loads scenes.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace RaftIndependentProof
{
    [DefaultExecutionOrder(-10100)]
    public sealed class RaftPadWatch : MonoBehaviour
    {
        RaftProofMenuRoute route;
        Component panel;
        float next;
        int seq;
        string run;
        bool pressed;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (Application.platform != RuntimePlatform.Android ||
                SystemInfo.graphicsDeviceType != GraphicsDeviceType.Vulkan) return;
            var root = new GameObject("QA pad observer");
            DontDestroyOnLoad(root);
            root.AddComponent<RaftPadWatch>();
        }

        // Only return a direction when the actual navigation graph reaches the target.
        static string Direction(Selectable start, Selectable goal)
        {
            if (!start) return "NONE";
            if (start == goal) return "TARGET";
            var todo = new Queue<Selectable>();
            var first = new Dictionary<Selectable,string>();
            first.Add(start,"");
            todo.Enqueue(start);
            string[] dirs = {"up","down","left","right"};
            while (todo.Count > 0 && first.Count <= 128)
            {
                var item = todo.Dequeue();
                var adj = new[] { item.FindSelectableOnUp(), item.FindSelectableOnDown(),
                                  item.FindSelectableOnLeft(), item.FindSelectableOnRight() };
                for (int i=0;i<adj.Length;i++)
                {
                    var n = adj[i];
                    if (!n || !n.isActiveAndEnabled || !n.IsInteractable() || first.ContainsKey(n)) continue;
                    var step = item==start ? dirs[i] : first[item];
                    if (n == goal) return step;
                    first.Add(n,step);
                    todo.Enqueue(n);
                }
            }
            return "BLOCKED";
        }

        int openSamples, worldSeq, menuScene, rendered, lastRender=-1;
        bool submitted;
        Camera playerCamera;
        static object Field(Component c,string name)
        {
            if(!c || c.GetType().Assembly.GetName().Name!="Assembly-CSharp") return null;
            var field=c.GetType().GetField(name,System.Reflection.BindingFlags.Public |
                System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance |
                System.Reflection.BindingFlags.Static);
            return field==null ? null : field.GetValue(c);
        }
        static Component Unique(string name)
        {
            var type=System.Type.GetType(name+", Assembly-CSharp");
            if(type==null || !typeof(Component).IsAssignableFrom(type)) return null;
            var objects=UnityEngine.Object.FindObjectsOfType(type);
            return objects.Length==1 ? objects[0] as Component : null;
        }
        void Rendered(Camera c)
        {
            if(playerCamera && c==playerCamera && Time.frameCount!=lastRender){
                lastRender=Time.frameCount;
                rendered++;
            }
        }
        void OnEnable(){InputSystem.onEvent+=PadEvent;}
        void OnDisable(){InputSystem.onEvent-=PadEvent;}
        void OnDestroy(){Camera.onPostRender-=Rendered;}

        // Observe the incoming native state before action callbacks or EventSystem
        // dispatch. A short down/up can fit entirely between two MonoBehaviour updates.
        Gamepad sourcePad;
        bool held;
        void PadEvent(InputEventPtr evt, InputDevice device)
        {
            var pad=device as Gamepad;
            if(pad==null || !pad.native || evt.handled ||
               (!evt.IsA<StateEvent>() && !evt.IsA<DeltaStateEvent>()))return;
            float value;
            if(!pad.buttonSouth.ReadValueFromEvent(evt,out value))return;
            if(sourcePad!=null && sourcePad!=pad)return;
            bool now=value>=0.5f;
            if(held==now)return;
            held=now;
            if(!now || !panel || run==null || !Application.isFocused || submitted)return;
            sourcePad=pad;
            Debug.Log("RAFT_PAD_EDGE run="+run+" phase="+(openSamples>=2?"WORLD":"MENU"));
            Sample(pad,true);
        }
        string WorldState(bool down)
        {
            var scene=SceneManager.GetActiveScene();
            if(submitted){
                if(!scene.isLoaded || scene.buildIndex<0 || scene.buildIndex==menuScene) return "LOADING";
                var net=Unique("Raft_Network");
                // LoadSceneManager.Load hides the overlays and enables input
                // before clearing IsLoadingScene. Ignore earlier camera draws.
                var loader=Field(net,"loadSceneManager") as Component;
                var load=Field(loader,"loadPanel") as GameObject;
                var wait=Field(loader,"waitPanel") as GameObject;
                if(!loader || !object.Equals(Field(loader,"IsGameSceneLoaded"),true) ||
                   !object.Equals(Field(loader,"IsLoadingScene"),false) ||
                   !object.Equals(Field(loader,"IsLoadingLobbyScene"),false) ||
                   !load || load.activeInHierarchy || !wait || wait.activeInHierarchy) {
                    playerCamera=null;rendered=0;lastRender=-1;
                    return "OVERLAY";
                }
                var manager=Unique("GameManager");
                if(!object.Equals(Field(manager,"IsInNewGame"),true) ||
                   !object.Equals(Field(net,"isHost"),true) ||
                   !object.Equals(Field(net,"gameManagerStartCalled"),true)) return "SCENE";
                var player=Field(net,"localPlayer") as Component;
                var raft=Field(manager,"raftTransform") as Transform;
                var water=Field(manager,"water") as Component;
                var cam=Field(player,"camera") as Camera;
                if(!player || !object.Equals(Field(player,"isLocalPlayer"),true) ||
                   !player.gameObject.activeInHierarchy || !raft || !raft.gameObject.activeInHierarchy ||
                   !water || !water.gameObject.activeInHierarchy || !cam || !cam.isActiveAndEnabled)
                    return "SPAWN";
                if(cam!=playerCamera){playerCamera=cam;rendered=0;lastRender=-1;}
                return rendered>=4 && Time.frameCount-lastRender<=2 ? "PLAYABLE" : "CAMERA";
            }
            if(!panel || scene.buildIndex!=menuScene) return "INVALID";
            var box=Unique("NewGameBox");
            if(!box || !box.gameObject.activeInHierarchy) return "WAIT";
            var input=Field(box,"inputfield_GameName") as InputField;
            var create=Field(box,"createGameButton") as Button;
            var es=EventSystem.current;
            if(!input || !create || !es || !input.isActiveAndEnabled || !input.IsInteractable()) return "WAIT";
            var selected=es.currentSelectedGameObject;
            var current=selected ? selected.GetComponent<Selectable>() : null;
            if(input.text.Length==0){
                if(input.isFocused) return "TYPE";
                return current==input ? "FOCUS" : Direction(current,input);
            }
            if(input.text!="RaftProof") return "EDITING";
            if(input.isFocused) return "FINISH";
            if(!create.isActiveAndEnabled || !create.IsInteractable()) return "WAIT";
            if(!object.Equals(Field(box,"multiplayerAllowed"),false)) return "ONLINE";
            var receiver=box as MonoBehaviour;
            if(!RaftProofMenuRoute.ExactReceiver(create,receiver,"Button_CreateNewGame")) return "BINDING";
            if(current!=create) return Direction(current,create);
            if(!down) return "CREATE";
            submitted=true;
            Camera.onPostRender+=Rendered;
            return "SUBMIT";
        }
        void Update(){Sample(Gamepad.current,false);}
        void Sample(Gamepad pad,bool down)
        {
            if (!Application.isFocused || seq >= 1200) return;
            if(openSamples>=2){
                if(worldSeq>=1800) return;
                if(!down && Time.unscaledTime<next) return;
                next=Time.unscaledTime+(submitted?1f:.5f);
                string world=WorldState(down);
                Debug.Log("RAFT_WORLD run="+run+" seq="+(++worldSeq)+" state="+world+" frames="+rendered);
                return;
            }
            if (!panel)
            {
                if (run != null || Time.unscaledTime < next) return;
                next = Time.unscaledTime + 0.5f;
                var routes = FindObjectsOfType<RaftProofMenuRoute>();
                if (routes.Length != 1 || !routes[0].componentMode || !routes[0].BindingExact()) return;
                route = routes[0];
                panel = route.expectedArgument;
                if (!panel || panel.gameObject.activeInHierarchy) { panel=null; return; }
                run = route.runId;
            }
            var es = EventSystem.current;
            if (!down && Time.unscaledTime < next) return;
            next = Time.unscaledTime + 0.5f;
            bool open = panel.gameObject.activeInHierarchy;
            string state = "WAIT";
            if (open){ state="OPEN";menuScene=route.sceneIndex;openSamples++; }
            else if (route && route.BindingExact() && route.expectedButton.IsInteractable() &&
                     route.expectedButton.isActiveAndEnabled && route.expectedReceiver.gameObject.activeInHierarchy &&
                     SceneManager.GetActiveScene().buildIndex == route.sceneIndex && es && es.isActiveAndEnabled &&
                     es.currentInputModule && es.currentInputModule.isActiveAndEnabled)
            {
                var selected = es.currentSelectedGameObject;
                state = Direction(selected ? selected.GetComponent<Selectable>() : null,route.expectedButton);
            }
            if (down && (pressed || state!="TARGET")) state="INVALID";
            pressed |= down;
            Debug.Log("RAFT_PAD run="+run+" seq="+(++seq)+" state="+state+" pad="+(pad==null?0:1)+" down="+(down?1:0));
        }
    }
}
