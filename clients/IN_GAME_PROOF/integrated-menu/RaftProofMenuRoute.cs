// Conservative original UI route observation. Never invokes a UnityEvent,
// injects input, alters a control, forces a scene, or adds pointer handlers.
// The private build-copy editor processor supplies the actual serialized
// Button and original receiver. Unknown/custom/localized routes stay unproved.
using System;
using System.Linq;
using System.Reflection;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace RaftIndependentProof
{
    [DisallowMultipleComponent]
    public sealed class RaftProofMenuRoute : MonoBehaviour
    {
        public string runId;
        public int sceneIndex;
        public Button expectedButton;
        public MonoBehaviour expectedReceiver;
        public string expectedMethod;
        // Opt-in only for the measured Object-mode same-scene Component route.
        public bool componentMode;
        public Component expectedArgument;
        public string expectedStoredType;
        private float nextSample;
        private int samples;
        private bool observed;

        public static bool LabelMatches(Button button)
        {
            if(!button) return false;
            int matches=0;
            foreach(var component in button.GetComponentsInChildren<Component>(true))
            {
                if(!component) continue;
                string label=null;
                var text=component as Text;
                if(text) label=text.text;
                else
                {
                    // No new TMP dependency or unknown component invocation.
                    Type type=component.GetType();
                    while(type!=null && type.FullName!="TMPro.TMP_Text") type=type.BaseType;
                    if(type!=null && type.Assembly.GetName().Name=="Unity.TextMeshPro")
                    {
                        var p=type.GetProperty("text",BindingFlags.Instance|BindingFlags.Public);
                        if(p!=null && p.PropertyType==typeof(string) && p.GetIndexParameters().Length==0)
                            label=p.GetValue(component,null) as string;
                    }
                }
                if(label!=null && String.Equals(label.Trim(),"New World",StringComparison.OrdinalIgnoreCase))
                {
                    // A nested different Button does not label its parent.
                    if(component.GetComponentInParent<Button>(true)==button) matches++;
                }
            }
            return matches==1;
        }

        public static bool ExactReceiver(Button button,MonoBehaviour receiver,string method)
        {
            if(!button || !receiver || String.IsNullOrEmpty(method) ||
                receiver.GetType().Assembly.GetName().Name!="Assembly-CSharp") return false;
            var click=button.onClick;
            if(click==null || click.GetPersistentEventCount()!=1 ||
                click.GetPersistentTarget(0)!=receiver || click.GetPersistentMethodName(0)!=method ||
                click.GetPersistentListenerState(0)==UnityEngine.Events.UnityEventCallState.Off) return false;
            var methods=receiver.GetType().GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance)
                .Where(m=>m.Name==method && !m.IsGenericMethod && m.ReturnType==typeof(void) &&
                    m.GetParameters().Length==0 && m.DeclaringType.Assembly.GetName().Name=="Assembly-CSharp").ToArray();
            return methods.Length==1;
        }

        public bool BindingExact()
        {
            if(!expectedButton || expectedButton.gameObject!=gameObject ||
               !gameObject.scene.IsValid() || !gameObject.scene.isLoaded ||
               gameObject.scene.buildIndex!=sceneIndex || !expectedReceiver ||
               expectedReceiver.gameObject.scene!=gameObject.scene ||
               !LabelMatches(expectedButton)) return false;
            if(componentMode)
                return RaftProofComponentMenuBinding.Inspect(expectedButton,expectedReceiver,
                    expectedMethod,expectedArgument,expectedStoredType)==RaftProofComponentMenuBinding.Gate.EXACT;
            // Never fall back from a failed Component witness to the legacy shape.
            return !expectedArgument && String.IsNullOrEmpty(expectedStoredType) &&
                   ExactReceiver(expectedButton,expectedReceiver,expectedMethod);
        }

        public static bool ExactTopHit(System.Collections.Generic.IEnumerable<RaycastResult> results,GameObject expected)
        {
            var first=results.FirstOrDefault(r=>r.gameObject);
            return first.gameObject && expected &&
                ExecuteEvents.GetEventHandler<IPointerClickHandler>(first.gameObject)==expected &&
                ExecuteEvents.GetEventHandler<IPointerDownHandler>(first.gameObject)==expected;
        }

        void Update()
        {
            if(observed || samples>=60 || Time.unscaledTime<nextSample) return;
            nextSample=Time.unscaledTime+1f;
            samples++;
            try { Observe(); }
            catch(Exception)
            {
                observed=true;
                Debug.Log("RAFT_PROOF_MENU_ROUTE_RUNTIME_UNAVAILABLE run="+runId);
            }
        }

        void Observe()
        {
            if(!BindingExact() || !expectedButton.isActiveAndEnabled ||
                !expectedButton.IsInteractable() || !expectedReceiver.gameObject.activeInHierarchy) return;
            var system=EventSystem.current;
            var rect=expectedButton.transform as RectTransform;
            var canvas=expectedButton.GetComponentInParent<Canvas>();
            if(!system || !system.isActiveAndEnabled || !system.currentInputModule ||
                !system.currentInputModule.isActiveAndEnabled || !rect || !canvas ||
                !canvas.isActiveAndEnabled || !canvas.rootCanvas || canvas.rootCanvas.targetDisplay!=0 ||
                Screen.width<=0 || Screen.height<=0) return;
            var root=canvas.rootCanvas;
            Camera camera=root.renderMode==RenderMode.ScreenSpaceOverlay ? null : root.worldCamera;
            if(root.renderMode!=RenderMode.ScreenSpaceOverlay && (!camera || !camera.isActiveAndEnabled)) return;
            var point=RectTransformUtility.WorldToScreenPoint(camera,rect.TransformPoint(rect.rect.center));
            if(Single.IsNaN(point.x) || Single.IsNaN(point.y) || Single.IsInfinity(point.x) ||
                Single.IsInfinity(point.y) || point.x<0 || point.x>=Screen.width || point.y<0 || point.y>=Screen.height)
                return;
            var data=new PointerEventData(system){position=point,button=PointerEventData.InputButton.Left};
            var results=new System.Collections.Generic.List<RaycastResult>();
            system.RaycastAll(data,results);
            if(!ExactTopHit(results,gameObject)) return;
            observed=true;
            // No coordinates, scene names, class/method identifiers or input
            // payload are logged; a separate reviewed route can use private data.
            Debug.Log("RAFT_PROOF_MENU_ROUTE_READY run="+runId+
                " original_button=true persistent_receiver=true label_exact=true top_hit_exact=true"+
                " event_system_ready=true interactable=true input_injected=false");
        }
    }
}
