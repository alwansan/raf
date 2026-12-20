#if UNITY_ANDROID && !UNITY_EDITOR
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.OnScreen;
using RaftAndroid.Platform;

// Authored fixture has no game log service. Do not alter the overlay itself.
namespace RaftAndroid.Diagnostics {
    public static class AndroidRuntimeLog {
        public static void Write(string area,string operation,string detail,bool warning=false) {}
    }
}
namespace RaftAndroid.Platform {
    // Report UI is not exercised in this fixture.
    public sealed class AndroidTestDiagnostics : MonoBehaviour {
        public string TouchReportPreview(){throw new System.InvalidOperationException();}
        public void CopyTouchReport(){throw new System.InvalidOperationException();}
    }
}
public sealed class StickTrial : MonoBehaviour {
    AndroidTouchGamepadOverlay overlay;
    Gamepad pad;
    int stage, quiet;
    bool pushed, failed, together, single;
    string lastHealth, lastWait;
    bool bindingLost;
    float started;
    void WaitFor(string code) {
        if(lastWait==code)return;
        lastWait=code;
        Debug.Log("RAFT_STICKS WAIT "+code);
    }
    string Health() {
        if(!Application.isFocused)return "FOCUS";
        var host=UnityEngine.Object.FindObjectOfType<RaftAndroid.TouchInput.AndroidUiTouchHost>();
        if(!host || !host.isActiveAndEnabled)return "HOST";
        var flags=System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance;
        var binding=host.GetType().GetField("binding",flags).GetValue(host) as RaftAndroid.TouchInput.AndroidUiTouchBinding;
        if(binding==null)return "ABSENT";
        if(!binding.applied)return "RELEASED";
        if(binding.status!="NATIVE_UI" || binding.pairedTouchDevices!=0)return "PAIRING";
        foreach(var user in UnityEngine.InputSystem.Users.InputUser.all)
            foreach(var device in user.pairedDevices)if(device is Touchscreen)return "PAIRING";
        if(!binding.Valid) {
            var type=binding.GetType();
            if((int)type.GetField("originalDisableCount",flags).GetValue(binding)!=0)return "DISABLED";
            if(!(bool)type.GetMethod("OriginalExact",flags).Invoke(binding,new object[]{false}))return "ORIGINAL";
            if(!(bool)type.GetMethod("CloneExact",flags).Invoke(binding,null))return "CLONE";
            if(!(bool)type.GetMethod("LiveTouch",flags).Invoke(binding,null))return "SCOPE";
            return "REFERENCES";
        }
        return binding.Point.bindings[2].groups=="Fixture" && binding.Click.bindings[2].groups=="Fixture" ? "OK" : "GROUP";
    }
    int overlap, held, released, oneFingerFrames;
    bool interrupted;
    float firstHeld;
    void Start() {
        started=Time.realtimeSinceStartup;
        overlay=GetComponent<AndroidTouchGamepadOverlay>();
        panel=GetComponent<AndroidTouchUiPanel>();
        if(!panel || !overlay || overlay.Visible || !GetComponent<AndroidTouchPointer>()){Fail();return;}
    }
    AndroidTouchUiPanel panel;
    bool requested,visible;
    Gamepad detached;
    int neutral;
    void Reopen() {
        if(!panel.Ready || overlay.Editing || bindingLost){Fail();return;}
        if(stage==3) {
            if(overlay.Visible)return;
            if(pad==null || pad.added || GameObject.Find("RaftAndroidOptionalTouchGamepad")){Fail();return;}
            detached=pad;
            pad=null;
            stage=4;
            Debug.Log("RAFT_STICKS DETACHED");
            return;
        }
        if(detached.added){Fail();return;}
        if(!overlay.Visible){if(stage!=4)Fail();return;}
        if(stage==4) {
            var root=GameObject.Find("RaftAndroidOptionalTouchGamepad");
            if(!root)return;
            var sticks=root.GetComponentsInChildren<OnScreenStick>();
            if(sticks.Length!=2){Fail();return;}
            OnScreenStick move=null;
            foreach(var stick in sticks) {
                if(stick.control==null)return;
                var owner=stick.control.device as Gamepad;
                if(owner==null || !owner.added || owner==detached || (pad!=null && pad!=owner)){Fail();return;}
                pad=owner;
                if(stick.name=="Move" && stick.control==pad.leftStick)move=stick;
                else if(stick.name!="Look" || stick.control!=pad.rightStick){Fail();return;}
            }
            if(!move || pad.leftStick.ReadValue().magnitude>0.05f || pad.rightStick.ReadValue().magnitude>0.05f){Fail();return;}
            if(++neutral<3)return;
            var rt=(RectTransform)move.transform;
            var xy=RectTransformUtility.WorldToScreenPoint(null,rt.TransformPoint(rt.rect.center));
            Debug.Log("RAFT_STICKS REOPEN "+Mathf.RoundToInt(xy.x)+" "+Mathf.RoundToInt(Screen.height-xy.y));
            stage=5;
            return;
        }
        if(!pad.added || pad.rightStick.ReadValue().magnitude>0.05f){Fail();return;}
        var value=pad.leftStick.ReadValue();
        if(value.y>0.45f && Mathf.Abs(value.x)<0.15f)pushed=true;
        if(!pushed || value.magnitude>0.05f || Touchscreen.current==null || Touchscreen.current.primaryTouch.press.isPressed){
            quiet=0;return;
        }
        if(++quiet==3){Debug.Log("RAFT_STICKS REOPEN_RELEASED");stage=6;}
    }
    void ToggleTarget() {
        if(!panel.Ready || overlay.Visible){if(overlay.Visible)Fail();return;}
        Canvas.ForceUpdateCanvases();
        foreach(var button in panel.GetComponentsInChildren<UnityEngine.UI.Button>()) {
            if(button.name!="Show Xbox" || !button.IsInteractable())continue;
            var rt=(RectTransform)button.transform;
            var xy=RectTransformUtility.WorldToScreenPoint(null,rt.TransformPoint(rt.rect.center));
            var es=UnityEngine.EventSystems.EventSystem.current;
            var hits=new System.Collections.Generic.List<UnityEngine.EventSystems.RaycastResult>();
            es.RaycastAll(new UnityEngine.EventSystems.PointerEventData(es){position=xy},hits);
            if(hits.Count==0 || hits[0].gameObject.GetComponentInParent<UnityEngine.UI.Button>()!=button)return;
            requested=true;
            Debug.Log("RAFT_STICKS TOGGLE "+Mathf.FloorToInt(xy.x)+" "+(Screen.height-1-Mathf.FloorToInt(xy.y)));
            return;
        }
    }
    void Fail(){failed=true;Debug.Log("RAFT_STICKS FAIL");}
    void LateUpdate() {
        if(failed || stage>=6)return;
        try { Observe(); }
        catch(System.Exception){Debug.Log("RAFT_STICKS OBSERVER_EXCEPTION");Fail();}
    }
    void Observe() {
        string health=Health();
        if(health!=lastHealth){Debug.Log("RAFT_STICKS BINDING "+health);lastHealth=health;}
        if(Time.realtimeSinceStartup-started<1f)return;
        if(health!="OK")bindingLost=true;
        if(!requested){ToggleTarget();return;}
        if(!visible) {
            if(!overlay.Visible)return;
            if(!panel.Ready || overlay.Editing || bindingLost){Fail();return;}
            visible=true;
            Debug.Log("RAFT_STICKS OVERLAY_VISIBLE");
            return;
        }
        if(stage>=3){Reopen();return;}
        if(stage==2) {
            if(pad==null || !pad.added){Fail();return;}
            var move=pad.leftStick.ReadValue();
            var look=pad.rightStick.ReadValue();
            int fingers=0;
            if(Touchscreen.current!=null)
                foreach(var t in Touchscreen.current.touches)if(t.press.isPressed)fingers++;
            bool forward=move.y>0.45f && Mathf.Abs(move.x)<0.15f;
            bool turn=look.x< -0.45f && Mathf.Abs(look.y)<0.15f;
            bool centered=look.magnitude<0.05f;
            if(fingers==2) {
                WaitFor(forward?(turn?"BOTH_ACTIVE":"MOVE_ONLY"):(turn?"LOOK_ONLY":"NEITHER"));
                if(!together) {
                    overlap=forward && turn?overlap+1:0;
                    if(overlap==2){together=true;Debug.Log("RAFT_STICKS BOTH");}
                }
            }
            if(!together)return;
            if(fingers==1) {
                oneFingerFrames++;
                WaitFor(forward?(centered?"MOVE_HELD":"LOOK_PENDING"):
                    (centered?"MOVE_LOST":"BOTH_DRIFT"));
                if(!forward || (held>0 && !centered)) {
                    interrupted=true;
                    Debug.Log("RAFT_STICKS INTERRUPTED");
                    Fail();return;
                }
                if(centered) {
                    if(held++==0)firstHeld=Time.realtimeSinceStartup;
                    if(!single && held>=2 && Time.realtimeSinceStartup-firstHeld>=0.25f) {
                        single=true;
                        Debug.Log("RAFT_STICKS LEFT_HELD");
                    }
                }
            }
            if(fingers==0) {
                if(released==0)WaitFor("LIFT_FRAMES "+oneFingerFrames+" "+held);
                if(!single || interrupted){Fail();return;}
                released=move.magnitude<0.05f && centered?released+1:0;
                if(released==3){Debug.Log(bindingLost?"RAFT_STICKS BINDING_FAILED":"RAFT_STICKS BOTH_RELEASED");stage++;}
            }
            return;
        }
        if(!overlay || !overlay.Visible || overlay.Editing){Fail();return;}
        if(quiet==0) {
            var panel=GameObject.Find("RaftAndroidOptionalTouchGamepad");
            if(!panel){WaitFor("PANEL");return;}
            var sticks=panel.GetComponentsInChildren<OnScreenStick>();
            if(sticks.Length!=2){WaitFor("COUNT"+sticks.Length);return;}
            OnScreenStick target=null;
            foreach(var s in sticks) {
                if(s.control==null){WaitFor("CONTROL");return;}
                var owner=s.control.device as Gamepad;
                if(owner==null || (pad!=null && pad!=owner)){Fail();return;}
                pad=owner;
                if(s.name==(stage==0?"Move":"Look"))target=s;
            }
            if(!target || target.useIsolatedInputActions ||
                target.control!=(stage==0?pad.leftStick:pad.rightStick)){Fail();return;}
            var rt=(RectTransform)target.transform;
            var xy=RectTransformUtility.WorldToScreenPoint(null,rt.TransformPoint(rt.rect.center));
            Debug.Log("RAFT_STICKS TARGET "+stage+" "+Mathf.RoundToInt(xy.x)+" "+Mathf.RoundToInt(Screen.height-xy.y));
            Debug.Log("RAFT_STICKS BOUNDS "+Screen.width+" "+Screen.height);
            quiet=1;
        }
        if(!pad.added){Fail();return;}
        var left=pad.leftStick.ReadValue();
        var right=pad.rightStick.ReadValue();
        var active=stage==0?left:right;
        var other=stage==0?right:left;
        if(other.magnitude>0.05f){Fail();return;}
        if(!pushed) {
            if((stage==0?active.y:-active.x)>0.45f && Mathf.Abs(stage==0?active.x:active.y)<0.15f)
                pushed=true;
            return;
        }
        if(active.magnitude>0.05f || Touchscreen.current==null || Touchscreen.current.primaryTouch.press.isPressed) {
            quiet=1;return;
        }
        if(++quiet<4)return;
        Debug.Log("RAFT_STICKS RELEASE "+stage);
        stage++;quiet=0;pushed=false;
    }
}
#endif
