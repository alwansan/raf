// Test-only observer. Never selects controls, invokes callbacks or loads scenes.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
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
        static string Direction(Selectable start, Button goal)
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

        void Update()
        {
            if (!Application.isFocused || seq >= 1200) return;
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
            var pad = Gamepad.current;
            bool down = pad != null && pad.buttonSouth.wasPressedThisFrame;
            if (!down && Time.unscaledTime < next) return;
            next = Time.unscaledTime + 0.5f;
            bool open = panel.gameObject.activeInHierarchy;
            string state = "WAIT";
            if (open) state = "OPEN";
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
