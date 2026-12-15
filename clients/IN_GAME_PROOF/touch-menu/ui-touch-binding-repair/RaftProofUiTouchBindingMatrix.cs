// Authored fixture only. Test additive UI bindings without removing an existing mask or device filter.
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.InputSystem.Users;
using UnityEngine.InputSystem.UI;
using UnityEngine.InputSystem.Utilities;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException("RAFT_UI_BINDING_FIXTURE "+code);}
        static string B(bool b)=>b?"true":"false";
        static List<InputBinding> Bindings(InputAction a)
        {var r=new List<InputBinding>();foreach(var b in a.bindings)r.Add(b);return r;}
        static bool Same(InputBinding a,InputBinding b)
        {
            return a.id==b.id&&a.name==b.name&&a.path==b.path&&a.action==b.action&&
                a.groups==b.groups&&a.interactions==b.interactions&&a.processors==b.processors&&
                a.overridePath==b.overridePath&&a.overrideInteractions==b.overrideInteractions&&
                a.overrideProcessors==b.overrideProcessors&&a.isComposite==b.isComposite&&a.isPartOfComposite==b.isPartOfComposite;
        }
        static bool Prefix(InputAction a,List<InputBinding> old,int delta)
        {
            if(a.bindings.Count!=old.Count+delta)return false;
            for(int i=0;i<old.Count;i++)if(!Same(a.bindings[i],old[i]))return false;
            return true;
        }
        static List<InputControl> OtherControls(InputAction a)
        {var r=new List<InputControl>();foreach(var x in a.controls)if(!(x.device is Touchscreen))r.Add(x);return r;}
        static bool SameControls(List<InputControl> a,List<InputControl> b)
        {if(a.Count!=b.Count)return false;foreach(var x in a)if(!b.Contains(x))return false;return true;}
        static bool ScopeEqual(ReadOnlyArray<InputDevice>? a,ReadOnlyArray<InputDevice>? b)
        {
            if(a.HasValue!=b.HasValue)return false;
            if(!a.HasValue)return true;
            if(a.Value.Count!=b.Value.Count)return false;
            for(int i=0;i<a.Value.Count;i++)if(!ReferenceEquals(a.Value[i],b.Value[i]))return false;
            return true;
        }
        sealed class Events
        {
            public int point,down,up,canceled,other,raw;
            public void Attach(InputAction p,InputAction c,InputDevice expected)
            {
                p.performed+=x=>{if(x.control!=null&&ReferenceEquals(x.control.device,expected))point++;else other++;};
                c.performed+=x=>{if(x.control==null||!ReferenceEquals(x.control.device,expected))other++;
                    else if(x.ReadValue<float>()!=0f)down++;else up++;};
                c.canceled+=x=>{if(x.control!=null&&ReferenceEquals(x.control.device,expected))canceled++;else other++;};
            }
            public int Release=>up+canceled;
        }
        static void Touch(Touchscreen t,int id,Vector2 pos, UnityEngine.InputSystem.TouchPhase phase)
        {
            InputSystem.QueueStateEvent(t,new TouchState{touchId=id,position=pos,phase=phase,
                pressure=phase==UnityEngine.InputSystem.TouchPhase.Ended?0f:1f});
            InputSystem.Update();
        }
        static void Evidence(string run,string mode,bool late,string phase,Events e,Touchscreen t,Vector2 pos)
        {
            int pressed=0,position=0;
            foreach(var finger in t.touches)
            {
                if(finger.press.isPressed)pressed++;
                if(finger.position.ReadValue()==pos)position++;
            }
            Debug.Log("RAFT_UI_BINDING_EVENT run="+run+" mode="+mode+" late="+B(late)+" phase="+phase+
                " raw="+e.raw+" point="+e.point+" down="+e.down+" zero="+e.up+" canceled="+e.canceled+" other="+e.other+
                " slot_pressed="+pressed+" slot_position="+position+" primary_pressed="+B(t.primaryTouch.press.isPressed)+
                " primary_position="+B(t.primaryTouch.position.ReadValue()==pos));
        }
        static void Case(string run,string mode,bool late)
        {
            var asset=ScriptableObject.CreateInstance<InputActionAsset>();
            InputUser user=default;
            Touchscreen t=null,unpaired=null;Mouse m=null;Pen pen=null;Keyboard keyboard=null;Gamepad pad=null;
            try
            {
                m=InputSystem.AddDevice<Mouse>();pen=InputSystem.AddDevice<Pen>();
                keyboard=InputSystem.AddDevice<Keyboard>();pad=InputSystem.AddDevice<Gamepad>();
                t=InputSystem.AddDevice<Touchscreen>();unpaired=InputSystem.AddDevice<Touchscreen>();
                var ui=new InputActionMap("AuthoredUI");asset.AddActionMap(ui);
                var gameplay=new InputActionMap("AuthoredOther");asset.AddActionMap(gameplay);
                var p=ui.AddAction("Point",InputActionType.PassThrough);
                var c=ui.AddAction("Click",InputActionType.PassThrough);
                p.expectedControlType="Vector2";c.expectedControlType="Button";
                p.AddBinding("<Mouse>/position",groups:"Fixture");p.AddBinding("<Pen>/position",groups:"Fixture");
                c.AddBinding("<Mouse>/leftButton",groups:"Fixture");c.AddBinding("<Pen>/tip",groups:"Fixture");
                var other=ui.AddAction("Other",InputActionType.Button);
                other.AddBinding("<Keyboard>/space",groups:"Fixture");
                var move=gameplay.AddAction("Move",InputActionType.Button);
                move.AddBinding("<Gamepad>/buttonSouth",groups:"Fixture");
                asset.AddControlScheme("Fixture").WithRequiredDevice("<Mouse>").WithOptionalDevice("<Pen>")
                    .WithOptionalDevice("<Keyboard>").WithOptionalDevice("<Gamepad>").WithOptionalDevice("<Touchscreen>");
                user=InputUser.PerformPairingWithDevice(m);
                user=InputUser.PerformPairingWithDevice(pen,user);
                user=InputUser.PerformPairingWithDevice(keyboard,user);
                user=InputUser.PerformPairingWithDevice(pad,user);
                if(!late)user=InputUser.PerformPairingWithDevice(t,user);
                user.AssociateActionsWithUser(asset);user.ActivateControlScheme("Fixture");
                Need(user.valid&&ReferenceEquals(user.actions,asset)&&user.controlScheme.HasValue&&!user.hasMissingRequiredDevices,"USER");
                var mask=asset.bindingMask;
                Need(mask.HasValue&&mask.Value.groups=="Fixture"&&String.IsNullOrEmpty(mask.Value.path)&&String.IsNullOrEmpty(mask.Value.action),"MASK");
                var aScope=asset.devices;var mScope=ui.devices;
                var oldP=Bindings(p);var oldC=Bindings(c);var oldO=Bindings(other);var oldM=Bindings(move);
                bool initial=mode.EndsWith("_INITIAL",StringComparison.Ordinal);
                bool primary=mode.StartsWith("PRIMARY_",StringComparison.Ordinal);
                string pointPath=primary?"<Touchscreen>/primaryTouch/position":"<Touchscreen>/touch*/position";
                string clickPath=primary?"<Touchscreen>/primaryTouch/press":"<Touchscreen>/touch*/press";
                var oldPC=new List<InputControl>{m.position,pen.position};
                var oldCC=new List<InputControl>{m.leftButton,pen.tip};
                var oldOC=new List<InputControl>{keyboard.spaceKey};
                var oldMC=new List<InputControl>{pad.buttonSouth};
                if(!initial)
                {
                    asset.Enable();
                    var baseP=RaftProofPathResolution.Describe(p,t,true);
                    var baseC=RaftProofPathResolution.Describe(c,t,false);
                    Need(baseP.admitted&&baseC.admitted&&baseP.bindings==2&&baseC.bindings==2&&
                        baseP.findRole==0&&baseC.findRole==0&&baseP.liveRole==0&&baseC.liveRole==0,"BASELINE");
                    Need(SameControls(oldPC,OtherControls(p))&&SameControls(oldCC,OtherControls(c))&&
                        SameControls(oldOC,OtherControls(other))&&SameControls(oldMC,OtherControls(move)),"OTHER_CONTROLS");
                    asset.Disable();
                }
                // Both branches add exactly the same two binding types; only first-enable history differs.
                p.AddBinding(pointPath,groups:mask.Value.groups);
                c.AddBinding(clickPath,groups:mask.Value.groups);
                Need(Prefix(p,oldP,1)&&Prefix(c,oldC,1)&&Prefix(other,oldO,0)&&Prefix(move,oldM,0),"EXACT_DELTA");
                Need(p.bindings[2].path==pointPath&&c.bindings[2].path==clickPath&&
                    p.bindings[2].groups==mask.Value.groups&&c.bindings[2].groups==mask.Value.groups&&
                    mask.Value.Matches(p.bindings[2])&&mask.Value.Matches(c.bindings[2]),"APPEND_GROUP");
                Need(asset.bindingMask.HasValue&&Same(asset.bindingMask.Value,mask.Value)&&ScopeEqual(asset.devices,aScope)&&ScopeEqual(ui.devices,mScope)&&
                    !ui.bindingMask.HasValue&&!p.bindingMask.HasValue&&!c.bindingMask.HasValue&&ReferenceEquals(user.actions,asset)&&
                    user.controlScheme.HasValue&&user.controlScheme.Value.bindingGroup=="Fixture","UNCHANGED_SCOPE");
                asset.Enable();
                Need(p.enabled&&c.enabled&&other.enabled&&move.enabled,"ENABLE_STATE");
                if(late)
                {
                    var before=RaftProofPathResolution.Describe(p,t,true);
                    var beforeC=RaftProofPathResolution.Describe(c,t,false);
                    Need(before.admitted&&beforeC.admitted&&before.findRole>0&&beforeC.findRole>0&&before.liveRole==0&&beforeC.liveRole==0,"LATE_FILTER");
                    user=InputUser.PerformPairingWithDevice(t,user);
                }
                var a=RaftProofPathResolution.Describe(p,t,true);var b=RaftProofPathResolution.Describe(c,t,false);
                var x=RaftProofPathResolution.Describe(p,unpaired,true);var y=RaftProofPathResolution.Describe(c,unpaired,false);
                Need(a.admitted&&b.admitted&&a.findRole>=(primary?1:2)&&b.findRole>=(primary?1:2)&&a.findLiveSame&&b.findLiveSame&&a.liveRole==a.findRole&&b.liveRole==b.findRole,"TOUCH_RESOLUTION");
                Need(x.admitted&&y.admitted&&x.findRole>0&&y.findRole>0&&x.liveRole==0&&y.liveRole==0,"UNPAIRED_FILTER");
                Need(SameControls(oldPC,OtherControls(p))&&SameControls(oldCC,OtherControls(c))&&
                    SameControls(oldOC,OtherControls(other))&&SameControls(oldMC,OtherControls(move)),"OTHER_CONTROLS");
                Need(asset.bindingMask.HasValue&&Same(asset.bindingMask.Value,mask.Value)&&ReferenceEquals(user.actions,asset)&&!user.hasMissingRequiredDevices,"USER_AFTER");
                // Drain enable/pairing initial-state processing before counting the authored gesture.
                InputSystem.Update();
                var touchEvents=new Events();touchEvents.Attach(p,c,t);
                int otherBefore=touchEvents.other;
                bool touchSupported=false;
                Action<InputEventPtr,InputDevice> raw=(evt,device)=>{
                    if(ReferenceEquals(device,t)&&(evt.IsA<StateEvent>()||evt.IsA<DeltaStateEvent>()))touchEvents.raw++;
                };
                InputSystem.onEvent+=raw;
                try
                {
                    Touch(t,11,new Vector2(10,20),UnityEngine.InputSystem.TouchPhase.Began);
                    Evidence(run,mode,late,"BEGAN",touchEvents,t,new Vector2(10,20));
                    Touch(t,11,new Vector2(30,40),UnityEngine.InputSystem.TouchPhase.Moved);
                    Evidence(run,mode,late,"MOVED",touchEvents,t,new Vector2(30,40));
                    Touch(t,11,new Vector2(30,40),UnityEngine.InputSystem.TouchPhase.Ended);
                    Evidence(run,mode,late,"ENDED",touchEvents,t,new Vector2(30,40));
                    Need(touchEvents.raw>=3,"TOUCH_TRANSPORT");
                    touchSupported=touchEvents.point>0&&touchEvents.down>0&&touchEvents.Release>0&&touchEvents.other==otherBefore;
                    int tp=touchEvents.point,td=touchEvents.down,tu=touchEvents.up,tc=touchEvents.canceled,tr=touchEvents.raw;
                    Touch(unpaired,11,new Vector2(50,60),UnityEngine.InputSystem.TouchPhase.Began);
                    Touch(unpaired,11,new Vector2(50,60),UnityEngine.InputSystem.TouchPhase.Ended);
                    Evidence(run,mode,late,"UNPAIRED",touchEvents,t,new Vector2(30,40));
                    Need(touchEvents.point==tp&&touchEvents.down==td&&touchEvents.up==tu&&touchEvents.canceled==tc&&touchEvents.raw==tr&&touchEvents.other==otherBefore,"UNPAIRED_EVENTS");
                }
                finally{InputSystem.onEvent-=raw;}
                var mouseEvents=new Events();mouseEvents.Attach(p,c,m);
                InputSystem.QueueStateEvent(m,new MouseState{position=new Vector2(20,30)}.WithButton(MouseButton.Left));InputSystem.Update();
                InputSystem.QueueStateEvent(m,new MouseState{position=new Vector2(25,35)});InputSystem.Update();
                bool mouseSupported=mouseEvents.point>0&&mouseEvents.down>0&&mouseEvents.Release>0&&mouseEvents.other==0;
                int keys=0,pads=0;other.performed+=_=>keys++;move.performed+=_=>pads++;
                InputSystem.QueueStateEvent(keyboard,new KeyboardState(Key.Space));InputSystem.Update();
                InputSystem.QueueStateEvent(keyboard,new KeyboardState());InputSystem.Update();
                InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(GamepadButton.South));InputSystem.Update();
                InputSystem.QueueStateEvent(pad,new GamepadState());InputSystem.Update();
                bool supported=touchSupported&&mouseSupported&&keys>0&&pads>0;
                Debug.Log("RAFT_UI_BINDING_CONTROL run="+run+" mode="+mode+" late="+B(late)+" outcome="+(supported?"SUPPORTED":"CALLBACK_FAILURE")+
                    " point="+a.liveRole+" click="+b.liveRole+" exact_delta=true masks_preserved=true unpaired_excluded=true"+
                    " other_controls_preserved=true touch_events="+B(touchSupported)+" mouse_events="+B(mouseSupported)+
                    " keyboard_events="+B(keys>0)+" gamepad_events="+B(pads>0));
            }
            finally
            {
                asset.Disable();
                if(user.valid)user.UnpairDevicesAndRemoveUser();
                UnityEngine.Object.DestroyImmediate(asset);
                foreach(var d in new InputDevice[]{t,unpaired,m,pen,keyboard,pad})if(d!=null&&d.added)InputSystem.RemoveDevice(d);
            }
        }
        public static void Build()
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run)&&Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android,"EDITOR");
            var pkg=UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(InputSystemUIInputModule).Assembly);
            Need(pkg!=null&&pkg.name=="com.unity.inputsystem"&&pkg.version=="1.7.0","PACKAGE");
            Debug.Log("RAFT_UI_BINDING_PACKAGE run="+run+" exact=true");
            var oldMode=InputSystem.settings.updateMode;
            try
            {
                InputSystem.settings.updateMode=InputSettings.UpdateMode.ProcessEventsManually;
                Case(run,"PRIMARY_INITIAL",false);
                Case(run,"PRIMARY_REENABLE",false);
                Case(run,"WILDCARD_INITIAL",false);
                Case(run,"WILDCARD_REENABLE",false);
                Case(run,"PRIMARY_INITIAL",true);
                Case(run,"PRIMARY_REENABLE",true);
            }
            finally{InputSystem.settings.updateMode=oldMode;}
            Debug.Log("RAFT_UI_BINDING_COMPLETE run="+run+" cases=6 fixture_only=true original_game=false ui_handler_verified=false");
            EditorApplication.Exit(0);
        }
    }
}
