// Authored editor-only action traffic calibration. Only this fixture injects
// synthetic states into its own newly added devices. Never runs in the game.
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.InputSystem.UI;
using TouchPhase = UnityEngine.InputSystem.TouchPhase;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static string run,stage="ENTRY";
        static void Need(bool value){if(!value)throw new InvalidOperationException("traffic control");}
        static void Begin(string label)
        {stage=label;Debug.Log("RAFT_TRAFFIC_STAGE run="+run+" case="+label);}
        static void Pass()
        {Debug.Log("RAFT_TRAFFIC_CONTROL run="+run+" case="+stage+" admitted=true");}
        static void MouseStateAt(Mouse m,Vector2 pos,bool pressed)
        {
            InputSystem.QueueStateEvent(m,new MouseState{position=pos}.WithButton(MouseButton.Left,pressed));
            InputSystem.Update();
        }
        static void TouchStateAt(Touchscreen t,TouchPhase phase,Vector2 pos)
        {
            InputSystem.QueueStateEvent(t,new TouchState{touchId=11,phase=phase,position=pos,
                pressure=phase==TouchPhase.Ended?0f:1f});
            InputSystem.Update();
        }
        static bool Positive(RaftProofInputSystemTraffic.Row r,string source)
        {
            return r!=null && r.source==source && r.rawState>=2 &&
                r.pointPerformed>=1 && r.clickNonzero>=1 && r.clickZero+r.clickCanceled>=1 &&
                r.otherControls==0 && r.rawHandledAtObservation==0;
        }
        // Independent fixture callback counters discriminate observer defects
        // from action processing or state transport. Never export raw values.
        sealed class Direct
        {
            readonly InputDevice device;
            public int pointPerformed,pointCanceled,clickNonzero,clickZero,clickCanceled;
            public Direct(InputDevice d){device=d;}
            public void Point(InputAction.CallbackContext c)
            {
                if(c.control==null || c.control.device!=device)return;
                if(c.performed)pointPerformed++;
                else if(c.canceled)pointCanceled++;
            }
            public void Click(InputAction.CallbackContext c)
            {
                if(c.control==null || c.control.device!=device)return;
                if(c.canceled)clickCanceled++;
                else if(c.performed)
                {
                    if(c.ReadValue<float>()!=0f)clickNonzero++;else clickZero++;
                }
            }
        }
        static bool Has(InputAction a,InputControl control)
        {
            foreach(var c in a.controls)if(ReferenceEquals(c,control))return true;
            return false;
        }
        static string B(bool b){return b?"true":"false";}
        static int Count(RaftProofInputSystemTraffic.Row row,Func<RaftProofInputSystemTraffic.Row,int> get)
        {return row==null?0:get(row);}
        static void Observe(RaftProofInputSystemTraffic observer,InputDevice device,
            InputAction p,InputAction c,InputControl pointControl,InputControl clickControl,
            Direct direct,bool pointState,bool clickReleased)
        {
            var row=observer.Snapshot(device);
            Debug.Log("RAFT_TRAFFIC_OBSERVATION run="+run+" case="+stage+
                " valid="+B(observer.Valid)+" row="+B(row!=null)+
                " point_enabled="+B(p.enabled)+" click_enabled="+B(c.enabled)+
                " point_bound="+B(Has(p,pointControl))+" click_bound="+B(Has(c,clickControl))+
                " point_state="+B(pointState)+" click_released="+B(clickReleased)+
                " raw="+Count(row,x=>x.rawState)+" handled="+Count(row,x=>x.rawHandledAtObservation)+
                " point="+Count(row,x=>x.pointPerformed)+" point_cancel="+Count(row,x=>x.pointCanceled)+
                " click_nonzero="+Count(row,x=>x.clickNonzero)+" click_zero="+Count(row,x=>x.clickZero)+
                " click_cancel="+Count(row,x=>x.clickCanceled)+" other="+Count(row,x=>x.otherControls)+
                " direct_point="+direct.pointPerformed+" direct_point_cancel="+direct.pointCanceled+
                " direct_nonzero="+direct.clickNonzero+" direct_zero="+direct.clickZero+
                " direct_cancel="+direct.clickCanceled);
        }
        public static void Build()
        {
            run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run) && Application.isBatchMode && !Application.isPlaying &&
                Application.unityVersion=="2021.3.45f2" &&
                EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            Mouse mouse=null,other=null;
            Touchscreen touch=null;
            InputActionAsset asset=null;
            InputActionReference rp=null,rc=null;
            RaftProofInputSystemTraffic observer=null;
            var previousUpdate=InputSystem.settings.updateMode;
            try
            {
                Begin("PACKAGE");
                var pkg=UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(InputSystemUIInputModule).Assembly);
                Need(pkg!=null && pkg.name=="com.unity.inputsystem" && pkg.version=="1.7.0" &&
                    RaftProofModuleProcessAudit.Describe(typeof(InputSystemUIInputModule)).valid);
                Pass();
                Begin("SETUP");
                InputSystem.settings.updateMode=InputSettings.UpdateMode.ProcessEventsManually;
                mouse=InputSystem.AddDevice<Mouse>();
                other=InputSystem.AddDevice<Mouse>();
                touch=InputSystem.AddDevice<Touchscreen>();
                asset=ScriptableObject.CreateInstance<InputActionAsset>();
                var map=new InputActionMap("AuthoredTraffic");
                asset.AddActionMap(map);
                var p=map.AddAction("Point",InputActionType.PassThrough,"<Mouse>/position");
                p.AddBinding("<Touchscreen>/primaryTouch/position");
                var c=map.AddAction("Click",InputActionType.PassThrough,"<Mouse>/leftButton");
                c.AddBinding("<Touchscreen>/primaryTouch/press");
                map.devices=new InputDevice[]{mouse,touch};
                rp=InputActionReference.Create(p);rc=InputActionReference.Create(c);
                Need(!p.enabled && !c.enabled);
                Pass();
                Begin("MISSING_MODULE");
                using(var missing=new RaftProofInputSystemTraffic(null,(UnityEngine.EventSystems.BaseInputModule)null))
                    Need(!missing.Valid && missing.Snapshot(mouse)==null);
                Pass();
                Begin("DISABLED");
                using(var disabled=new RaftProofInputSystemTraffic(rp,rc))
                    Need(!disabled.Valid && disabled.Snapshot(mouse)==null);
                Need(!p.enabled && !c.enabled);
                Pass();
                Begin("ATTACH");
                var dm=new Direct(mouse);var dt=new Direct(touch);var dx=new Direct(other);
                p.performed+=dm.Point;p.canceled+=dm.Point;c.performed+=dm.Click;c.canceled+=dm.Click;
                p.performed+=dt.Point;p.canceled+=dt.Point;c.performed+=dt.Click;c.canceled+=dt.Click;
                p.performed+=dx.Point;p.canceled+=dx.Point;c.performed+=dx.Click;c.canceled+=dx.Click;
                map.Enable();InputSystem.Update();
                observer=new RaftProofInputSystemTraffic(rp,rc);
                Need(observer.Valid && observer.Snapshot(mouse)==null && observer.Snapshot(touch)==null &&
                    observer.Snapshot(other)==null && p.enabled && c.enabled);
                Pass();
                Begin("RAW_ONLY");
                MouseStateAt(other,new Vector2(19,23),true);
                MouseStateAt(other,new Vector2(21,25),false);
                var o=observer.Snapshot(other);
                Observe(observer,other,p,c,other.position,other.leftButton,dx,
                    other.position.ReadValue()==new Vector2(21,25),!other.leftButton.isPressed);
                Need(o!=null && o.source=="MOUSE" && o.rawState>=2 &&
                    o.pointPerformed==0 && o.pointCanceled==0 && o.clickNonzero==0 &&
                    o.clickZero==0 && o.clickCanceled==0 && o.otherControls==0 &&
                    observer.Snapshot(mouse)==null && observer.Snapshot(touch)==null);
                Pass();
                Begin("MOUSE_ACTION");
                MouseStateAt(mouse,new Vector2(29,31),false);
                MouseStateAt(mouse,new Vector2(31,33),true);
                MouseStateAt(mouse,new Vector2(33,35),false);
                Observe(observer,mouse,p,c,mouse.position,mouse.leftButton,dm,
                    mouse.position.ReadValue()==new Vector2(33,35),!mouse.leftButton.isPressed);
                Need(Positive(observer.Snapshot(mouse),"MOUSE") && observer.Snapshot(touch)==null);
                var before=observer.Snapshot(mouse);
                Pass();
                Begin("TOUCH_ACTION");
                TouchStateAt(touch,TouchPhase.Began,new Vector2(43,47));
                TouchStateAt(touch,TouchPhase.Moved,new Vector2(45,49));
                TouchStateAt(touch,TouchPhase.Ended,new Vector2(45,49));
                Observe(observer,touch,p,c,touch.primaryTouch.position,touch.primaryTouch.press,dt,
                    touch.primaryTouch.position.ReadValue()==new Vector2(45,49),!touch.primaryTouch.press.isPressed);
                Need(Positive(observer.Snapshot(touch),"TOUCHSCREEN"));
                Pass();
                Begin("DEVICE_ISOLATION");
                var after=observer.Snapshot(mouse);
                var otherAfter=observer.Snapshot(other);
                Need(after!=null && before.rawState==after.rawState &&
                    before.pointPerformed==after.pointPerformed && before.clickNonzero==after.clickNonzero &&
                    before.clickZero==after.clickZero && before.clickCanceled==after.clickCanceled &&
                    otherAfter!=null && otherAfter.rawState==o.rawState && otherAfter.pointPerformed==0 &&
                    otherAfter.clickNonzero==0 && observer.Valid);
                Pass();
                Begin("DETACH");
                observer.Dispose();
                Need(!observer.Valid && observer.Snapshot(mouse)==null && p.enabled && c.enabled);
                MouseStateAt(mouse,new Vector2(55,57),false);
                Need(!observer.Valid && observer.Snapshot(mouse)==null);
                Pass();
                Begin("REATTACH");
                observer=new RaftProofInputSystemTraffic(rp,rc);
                Need(observer.Valid && observer.Snapshot(mouse)==null);
                MouseStateAt(mouse,new Vector2(57,59),true);
                MouseStateAt(mouse,new Vector2(59,61),false);
                Need(Positive(observer.Snapshot(mouse),"MOUSE") && observer.Snapshot(other)==null);
                Pass();
                Begin("INVALIDATED");
                map.Disable();
                Need(!observer.Valid && observer.Snapshot(mouse)==null);
                Pass();
            }
            catch(Exception){Debug.Log("RAFT_TRAFFIC_FAILED run="+run+" case="+stage);throw;}
            finally
            {
                if(observer!=null)observer.Dispose();
                if(asset)asset.Disable();
                if(rp)UnityEngine.Object.DestroyImmediate(rp);
                if(rc)UnityEngine.Object.DestroyImmediate(rc);
                if(asset)UnityEngine.Object.DestroyImmediate(asset);
                if(mouse!=null && mouse.added)InputSystem.RemoveDevice(mouse);
                if(other!=null && other.added)InputSystem.RemoveDevice(other);
                if(touch!=null && touch.added)InputSystem.RemoveDevice(touch);
                InputSystem.settings.updateMode=previousUpdate;
            }
            Debug.Log("RAFT_TRAFFIC_COMPLETE run="+run+" cases=12 authored_devices=true synthetic_events=true ui_module_executed=false original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
