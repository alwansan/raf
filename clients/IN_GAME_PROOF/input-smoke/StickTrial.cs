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
public sealed class StickTrial : MonoBehaviour {
    AndroidTouchGamepadOverlay overlay;
    Gamepad pad;
    int stage, quiet;
    bool pushed, failed, together, single;
    bool BindingLive() {
        var host=UnityEngine.Object.FindObjectOfType<RaftAndroid.TouchInput.AndroidUiTouchHost>();
        if(!host || !host.isActiveAndEnabled || !Application.isFocused)return false;
        var slot=host.GetType().GetField("binding",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
        var binding=slot.GetValue(host) as RaftAndroid.TouchInput.AndroidUiTouchBinding;
        return binding!=null && binding.Valid && binding.Point.bindings[2].groups=="Touch" &&
            binding.Click.bindings[2].groups=="Touch";
    }
    int overlap, held, released;
    void Start() {
        overlay=gameObject.AddComponent<AndroidTouchGamepadOverlay>();
        try {
            if(!overlay.SetVisible(true)){Fail();return;}
            Debug.Log("RAFT_STICKS OVERLAY_VISIBLE");
        }catch(System.Exception){Debug.Log("RAFT_STICKS OVERLAY_ERROR");Fail();}
    }
    void Fail(){failed=true;Debug.Log("RAFT_STICKS FAIL");}
    void LateUpdate() {
        if(failed || stage>2)return;
        if(!BindingLive()) {
            if(quiet!=0 || stage==2){Debug.Log("RAFT_STICKS LOST_BINDING");Fail();}
            return;
        }
        if(stage==2) {
            if(pad==null || !pad.added){Fail();return;}
            var move=pad.leftStick.ReadValue();
            var look=pad.rightStick.ReadValue();
            int fingers=0;
            if(Touchscreen.current!=null)
                foreach(var t in Touchscreen.current.touches)if(t.press.isPressed)fingers++;
            bool forward=move.y>0.45f && Mathf.Abs(move.x)<0.15f;
            bool turn=look.x< -0.45f && Mathf.Abs(look.y)<0.15f;
            if(fingers==2 && forward && turn) {
                if(++overlap==2){together=true;Debug.Log("RAFT_STICKS BOTH");}
            }
            if(fingers==1 && forward && look.magnitude<0.05f) {
                if(++held==2){single=true;Debug.Log("RAFT_STICKS LEFT_HELD");}
            }
            if(fingers==0 && together && single && move.magnitude<0.05f && look.magnitude<0.05f) {
                if(++released==3){Debug.Log("RAFT_STICKS BOTH_RELEASED");stage++;}
            }
            return;
        }
        if(!overlay || !overlay.Visible || overlay.Editing){Fail();return;}
        if(quiet==0) {
            var panel=GameObject.Find("RaftAndroidOptionalTouchGamepad");
            if(!panel)return;
            var sticks=panel.GetComponentsInChildren<OnScreenStick>();
            if(sticks.Length!=2)return;
            OnScreenStick target=null;
            foreach(var s in sticks) {
                if(s.control==null)return;
                var owner=s.control.device as Gamepad;
                if(owner==null || (pad!=null && pad!=owner)){Fail();return;}
                pad=owner;
                if(s.name==(stage==0?"Move":"Look"))target=s;
            }
            if(!target || !target.useIsolatedInputActions ||
                target.control!=(stage==0?pad.leftStick:pad.rightStick)){Fail();return;}
            var rt=(RectTransform)target.transform;
            var xy=RectTransformUtility.WorldToScreenPoint(null,rt.TransformPoint(rt.rect.center));
            Debug.Log("RAFT_STICKS TARGET "+stage+" "+Mathf.RoundToInt(xy.x)+" "+Mathf.RoundToInt(Screen.height-xy.y));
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
