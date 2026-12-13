// Passive candidate-specific observation. No queued input, action enabling,
// selection, module replacement, receiver invocation, or event handling.
// Raw-event observation is at this subscriber's position, not final disposition.
// Counts correlate the exact InputDevice object, not individual causal events.
using System;
using System.Collections.Generic;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.InputSystem.UI;

namespace RaftIndependentProof
{
    public sealed class RaftProofInputSystemTraffic : IDisposable
    {
        public sealed class Row
        {
            public string source="UNKNOWN";
            public int rawState,rawHandledAtObservation,pointPerformed,pointCanceled,
                clickNonzero,clickZero,clickCanceled,otherControls;
        }
        readonly Dictionary<InputDevice,Row> rows=new Dictionary<InputDevice,Row>();
        const int MaxDevices=8, MaxCount=65535;
        readonly EventSystem system;
        readonly InputSystemUIInputModule module;
        readonly InputActionReference pointRef,clickRef;
        readonly InputAction point,click;
        bool subscribed,invalid,disposed;
        public bool Valid {get {try{return !invalid && !disposed && Stable();}catch(Exception){return false;}}}
        public RaftProofInputSystemTraffic(EventSystem expected,BaseInputModule current)
        {
            system=expected;
            module=current as InputSystemUIInputModule;
            try
            {
                if(!module || module.GetType()!=typeof(InputSystemUIInputModule) ||
                    !RaftProofModuleProcessAudit.CurrentExact(system,module)){invalid=true;return;}
                pointRef=module.point;clickRef=module.leftClick;
                point=pointRef?pointRef.action:null;click=clickRef?clickRef.action:null;
                Attach();
            }
            catch(Exception){invalid=true;Dispose();}
        }
        // Editor-only authored action-map calibration. This constructor is
        // absent from the Android player. It never claims a live UI module.
#if UNITY_EDITOR
        readonly bool authoredEditor;
        internal RaftProofInputSystemTraffic(InputActionReference p,InputActionReference c)
        {
            authoredEditor=true;pointRef=p;clickRef=c;
            try
            {
                point=pointRef?pointRef.action:null;click=clickRef?clickRef.action:null;
                Attach();
            }
            catch(Exception){invalid=true;Dispose();}
        }
#endif
        void Attach()
        {
            if(!Stable()){invalid=true;return;}
            // Subscribe only; never enable or change an action, binding or device.
            subscribed=true;
            InputSystem.onEvent+=Raw;
            point.performed+=Point;point.canceled+=Point;
            click.performed+=Click;click.canceled+=Click;
        }
        bool Stable()
        {
            if(!pointRef || !clickRef || point==null || click==null ||
                ReferenceEquals(point,click) || !ReferenceEquals(pointRef.action,point) ||
                !ReferenceEquals(clickRef.action,click) || !point.enabled || !click.enabled)return false;
#if UNITY_EDITOR
            if(authoredEditor)return UnityEngine.Application.isBatchMode && !UnityEngine.Application.isPlaying;
#endif
            return RaftProofModuleProcessAudit.CurrentExact(system,module) &&
                module.GetType()==typeof(InputSystemUIInputModule) &&
                module.point==pointRef && module.leftClick==clickRef;
        }
        Row Get(InputDevice d)
        {
            if(d==null || !(d is Mouse || d is Touchscreen))return null;
            Row r;
            if(rows.TryGetValue(d,out r))return r;
            if(rows.Count>=MaxDevices){invalid=true;return null;}
            r=new Row{source=d is Mouse?"MOUSE":"TOUCHSCREEN"};rows.Add(d,r);return r;
        }
        void Inc(ref int n){if(n>=MaxCount)invalid=true;else n++;}
        static bool Exact(InputControl c,bool isPoint)
        {
            if(c==null)return false;
            var m=c.device as Mouse;
            if(m!=null)return isPoint?c==m.position:c==m.leftButton;
            var t=c.device as Touchscreen;
            if(t==null)return false;
            var primary=t.primaryTouch;
            if(primary!=null && (isPoint?c==primary.position:c==primary.press))return true;
            foreach(var finger in t.touches)
                if(finger!=null && (isPoint?c==finger.position:c==finger.press))return true;
            return false;
        }
        void Raw(InputEventPtr e,InputDevice d)
        {
            try
            {
                if(!Valid){invalid=true;return;}
                if(!e.IsA<StateEvent>() && !e.IsA<DeltaStateEvent>())return;
                var r=Get(d);if(r==null)return;
                Inc(ref r.rawState);
                if(e.handled)Inc(ref r.rawHandledAtObservation);
            }
            catch(Exception){invalid=true;}
        }
        void Point(InputAction.CallbackContext c)
        {
            try
            {
                if(!Valid || !ReferenceEquals(c.action,point)){invalid=true;return;}
                var r=Get(c.control?.device);if(r==null)return;
                if(!Exact(c.control,true)){Inc(ref r.otherControls);return;}
                if(c.performed)Inc(ref r.pointPerformed);
                else if(c.canceled)Inc(ref r.pointCanceled);
            }
            catch(Exception){invalid=true;}
        }
        void Click(InputAction.CallbackContext c)
        {
            try
            {
                if(!Valid || !ReferenceEquals(c.action,click)){invalid=true;return;}
                var r=Get(c.control?.device);if(r==null)return;
                if(!Exact(c.control,false) || !(c.control is ButtonControl))
                {Inc(ref r.otherControls);return;}
                // Nonzero/zero value is not a claim of a UI press threshold or dispatch.
                if(c.canceled){Inc(ref r.clickCanceled);return;}
                if(c.performed)
                {
                    float value=c.ReadValue<float>();
                    if(float.IsNaN(value)||float.IsInfinity(value)){invalid=true;return;}
                    if(value!=0f)Inc(ref r.clickNonzero);else Inc(ref r.clickZero);
                }
            }
            catch(Exception){invalid=true;}
        }
        // Snapshot for a caller-supplied exact source device, no IDs or names.
        // Null means unavailable or no observed traffic for this device.
        public Row Snapshot(InputDevice d)
        {
            Row r;
            if(!Valid || d==null || !rows.TryGetValue(d,out r))return null;
            return new Row{source=r.source,rawState=r.rawState,rawHandledAtObservation=r.rawHandledAtObservation,
                pointPerformed=r.pointPerformed,pointCanceled=r.pointCanceled,
                clickNonzero=r.clickNonzero,clickZero=r.clickZero,clickCanceled=r.clickCanceled,
                otherControls=r.otherControls};
        }
        public void Dispose()
        {
            if(disposed)return;
            disposed=true;
            if(!subscribed)return;
            subscribed=false;
            InputSystem.onEvent-=Raw;
            if(point!=null){point.performed-=Point;point.canceled-=Point;}
            if(click!=null){click.performed-=Click;click.canceled-=Click;}
            rows.Clear();
        }
    }
}
