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
                map.Enable();InputSystem.Update();
                observer=new RaftProofInputSystemTraffic(rp,rc);
                Need(observer.Valid && observer.Snapshot(mouse)==null && observer.Snapshot(touch)==null &&
                    observer.Snapshot(other)==null && p.enabled && c.enabled);
                Pass();
                Begin("RAW_ONLY");
                MouseStateAt(other,new Vector2(19,23),true);
                MouseStateAt(other,new Vector2(21,25),false);
                var o=observer.Snapshot(other);
                Need(o!=null && o.source=="MOUSE" && o.rawState>=2 &&
                    o.pointPerformed==0 && o.pointCanceled==0 && o.clickNonzero==0 &&
                    o.clickZero==0 && o.clickCanceled==0 && o.otherControls==0 &&
                    observer.Snapshot(mouse)==null && observer.Snapshot(touch)==null);
                Pass();
                Begin("MOUSE_ACTION");
                MouseStateAt(mouse,new Vector2(29,31),false);
                MouseStateAt(mouse,new Vector2(31,33),true);
                MouseStateAt(mouse,new Vector2(33,35),false);
                Need(Positive(observer.Snapshot(mouse),"MOUSE") && observer.Snapshot(touch)==null);
                var before=observer.Snapshot(mouse);
                Pass();
                Begin("TOUCH_ACTION");
                TouchStateAt(touch,TouchPhase.Began,new Vector2(43,47));
                TouchStateAt(touch,TouchPhase.Moved,new Vector2(45,49));
                TouchStateAt(touch,TouchPhase.Ended,new Vector2(45,49));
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
