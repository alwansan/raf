// Candidate for a large/shared original action map. Never alter that map,
// its bindings, devices or InputUser association. Only the two UI module
// references may be swapped, after an exact equivalence/scope check.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.InputSystem.Users;
using UnityEngine.InputSystem.Utilities;

namespace RaftAndroid.TouchInput
{
    public sealed class AndroidUiTouchBinding : IDisposable
    {
        public string status="UNAVAILABLE";
        public int originalMapActions,originalEnabledActions,pairedTouchDevices;
        public bool applied,rollbackVerified;
        internal string swapFailure;
        public InputAction Point {get{return point;}}
        public InputAction Click {get{return click;}}
        InputSystemUIInputModule module;
        EventSystem system;
        InputActionAsset source,copy;
        InputActionMap sourceMap;
        InputActionReference oldPoint,oldClick,newPoint,newClick;
        InputAction originalPoint,originalClick,point,click;
        InputActionReference[] oldRefs;
        InputBinding? mask;
        InputUser owner;
        readonly List<State> states=new List<State>();
        bool subscribed,swapped,disposed,syncing;
        int originalDisableCount;
        static bool Eq(InputBinding a,InputBinding b,bool identity)
        {
            return (!identity||(a.id==b.id&&a.action==b.action))&&a.name==b.name&&
                a.path==b.path&&a.groups==b.groups&&a.interactions==b.interactions&&a.processors==b.processors&&
                a.overridePath==b.overridePath&&a.overrideInteractions==b.overrideInteractions&&a.overrideProcessors==b.overrideProcessors&&
                a.isComposite==b.isComposite&&a.isPartOfComposite==b.isPartOfComposite;
        }
        static bool MaskEq(InputBinding? a,InputBinding? b)
        {return a.HasValue==b.HasValue&&(!a.HasValue||Eq(a.Value,b.Value,true));}
        static bool Contains(ReadOnlyArray<InputDevice>? a,InputDevice d)
        {
            if(!a.HasValue)return true;
            foreach(var x in a.Value)if(ReferenceEquals(x,d))return true;
            return false;
        }
        static bool SameDevices(ReadOnlyArray<InputDevice>? a,List<InputDevice> b)
        {
            if(!a.HasValue||a.Value.Count!=b.Count)return false;
            for(int i=0;i<b.Count;i++)if(!ReferenceEquals(a.Value[i],b[i]))return false;
            return true;
        }
        static bool SameControls(InputAction a,InputAction b,bool ignoreTouch)
        {
            var x=new HashSet<InputControl>();var y=new HashSet<InputControl>();
            foreach(var c in a.controls)if(!ignoreTouch||!(c.device is Touchscreen))x.Add(c);
            foreach(var c in b.controls)if(!ignoreTouch||!(c.device is Touchscreen))y.Add(c);
            return x.SetEquals(y);
        }
        static InputActionReference[] Refs(InputSystemUIInputModule m)
        {return new[]{m.point,m.leftClick,m.rightClick,m.middleClick,m.scrollWheel,m.move,m.submit,m.cancel,m.trackedDevicePosition,m.trackedDeviceOrientation};}
        sealed class State
        {
            public readonly InputAction action;
            readonly InputBinding[] bindings;
            readonly InputBinding? actionMask;
            readonly bool enabled;
            readonly HashSet<InputControl> controls=new HashSet<InputControl>();
            public State(InputAction a)
            {
                action=a;enabled=a.enabled;actionMask=a.bindingMask;
                bindings=new InputBinding[a.bindings.Count];
                for(int i=0;i<bindings.Length;i++)bindings[i]=a.bindings[i];
                if(enabled)foreach(var c in a.controls)controls.Add(c);
            }
            public bool Same(bool checkControls)
            {
                if(action.enabled!=enabled||!MaskEq(actionMask,action.bindingMask)||bindings.Length!=action.bindings.Count)return false;
                for(int i=0;i<bindings.Length;i++)if(!Eq(bindings[i],action.bindings[i],true))return false;
                if(enabled&&checkControls&&!controls.SetEquals(action.controls))return false;
                return true;
            }
        }
        static bool Simple(InputAction a)
        {
            if(a==null||!a.enabled||a.type!=InputActionType.PassThrough||a.bindingMask.HasValue||
                a.bindings.Count!=2||a.phase!=InputActionPhase.Waiting)return false;
            foreach(var b in a.bindings)
                if(b.isComposite||b.isPartOfComposite||String.IsNullOrEmpty(b.effectivePath)||b.effectivePath.Length>4096||
                    b.overridePath!=null||b.overrideInteractions!=null||b.overrideProcessors!=null)return false;
            return true;
        }
        static InputAction Make(InputActionMap map,InputAction original,string name)
        {
            var a=map.AddAction(name,original.type,interactions:original.interactions,processors:original.processors,
                expectedControlLayout:original.expectedControlType);
            a.wantsInitialStateCheck=original.wantsInitialStateCheck;
            foreach(var b in original.bindings){var q=b;q.id=Guid.NewGuid();a.AddBinding(q);}
            return a;
        }
        bool ExactOwner()
        {
            if(!source||!owner.valid||InputUser.all.Count>64||!ReferenceEquals(owner.actions,source)||
                !owner.controlScheme.HasValue||owner.hasMissingRequiredDevices||
                !MaskEq(mask,source.bindingMask)||sourceMap.bindingMask.HasValue||
                !String.Equals(owner.controlScheme.Value.bindingGroup,mask.Value.groups,StringComparison.OrdinalIgnoreCase))return false;
            int n=0;foreach(var u in InputUser.all)if(u.valid&&ReferenceEquals(u.actions,source))n++;
            return n==1;
        }
        bool Scope(out List<InputDevice> devices)
        {
            devices=new List<InputDevice>();
            if(!ExactOwner()||!source.devices.HasValue||!sourceMap.devices.HasValue||owner.pairedDevices.Count>64)return false;
            foreach(var d in owner.pairedDevices)
                if(d!=null&&d.added&&d.enabled&&Contains(source.devices,d)&&Contains(sourceMap.devices,d)&&!devices.Contains(d))devices.Add(d);
            // A gamepad-only PlayerInput can leave the Android panel unclaimed.
            // Admit only one native touchscreen to the private UI actions, never
            // to gameplay. Never take a screen from another local player.
            if(Application.platform==RuntimePlatform.Android && InputUser.all.Count==1 &&
                InputSystem.devices.Count<=64 && !devices.Exists(d=>d is Touchscreen))
            {
                Touchscreen panel=null;
                foreach(var d in InputSystem.devices)
                {
                    if(!(d is Touchscreen screen)||!screen.native||!screen.added||!screen.enabled)continue;
                    if(panel!=null)return true;
                    panel=screen;
                }
                if(panel!=null && !InputUser.FindUserPairedToDevice(panel).HasValue)
                    devices.Add(panel);
            }
            return true;
        }
        bool OriginalExact(bool controls)
        {
            if(!module||module.actionsAsset!=source||!ExactOwner()||originalDisableCount!=0)return false;
            var refs=Refs(module);
            for(int i=2;i<refs.Length;i++)if(refs[i]!=oldRefs[i])return false;
            foreach(var s in states)if(!s.Same(controls))return false;
            return true;
        }
        bool CloneExact()
        {
            if(!point.enabled||!click.enabled||!MaskEq(copy.bindingMask,mask)||point.bindings.Count!=3||click.bindings.Count!=3)return false;
            for(int i=0;i<2;i++)
                if(!Eq(originalPoint.bindings[i],point.bindings[i],false)||!Eq(originalClick.bindings[i],click.bindings[i],false))return false;
            if(point.bindings[2].path!="<Touchscreen>/touch*/position"||click.bindings[2].path!="<Touchscreen>/touch*/press"||
                !mask.Value.Matches(point.bindings[2])||!mask.Value.Matches(click.bindings[2]))return false;
            return SameControls(originalPoint,point,true)&&SameControls(originalClick,click,true);
        }
        // Refresh the private UI scope without changing any InputUser pairing.
        void Sync()
        {
            if(disposed||!applied||syncing)return;
            syncing=true;
            try
            {
                if(!module||module.point!=newPoint||module.leftClick!=newClick||
                    !ExactOwner()||!originalPoint.enabled||!originalClick.enabled)
                {status="SCOPE_CHANGED";Dispose();return;}
                List<InputDevice> devices;
                if(!Scope(out devices)){status="SCOPE_CHANGED";Dispose();return;}
                if(!SameDevices(copy.devices,devices))
                {
                    copy.devices=new ReadOnlyArray<InputDevice>(devices.ToArray());
                    if(!CloneExact()){status="SCOPE_CHANGED";Dispose();return;}
                    foreach(var a in new[]{point,click})foreach(var c in a.controls)
                        if(!devices.Contains(c.device)){status="SCOPE_CHANGED";Dispose();return;}
                }
            }
            catch(Exception){status="SCOPE_CHANGED";Dispose();}
            finally{syncing=false;}
        }
        void UserChanged(InputUser u,InputUserChange change,InputDevice d)
        {
            // DevicePaired/Unpaired notifications can occur during an input update.
            // Read only the already-associated original scope, not the event device.
            if(u.valid&&owner.valid&&u.id==owner.id)Sync();
        }
        // Unity 1.7 SwapAction releases the last module-owned action.
        // Only tolerate that synchronous release of the exact idle UI slot.
        InputAction releasing;
        int releases;
        void SwapIdle(InputAction action,Action swap)
        {
            if(!action.enabled||action.phase!=InputActionPhase.Waiting)
                throw new InvalidOperationException();
            releasing=action;releases=0;
            try{swap();}
            finally
            {
                releasing=null;
                if(releases==1&&!action.enabled&&ExactOwner())action.Enable();
            }
            if(releases>1||!action.enabled||action.phase!=InputActionPhase.Waiting)
                throw new InvalidOperationException();
        }
        void ActionChanged(object o,InputActionChange change)
        {
            if(change==InputActionChange.ActionDisabled&&releasing!=null&&ReferenceEquals(o,releasing))
            {releases++;return;}
            if(change==InputActionChange.ActionDisabled&&o is InputAction a&&a.actionMap!=null&&a.actionMap.asset==source)
                originalDisableCount++;
            if(change==InputActionChange.ActionMapDisabled&&o is InputActionMap m&&m.asset==source)
                originalDisableCount++;
        }
        public static AndroidUiTouchBinding Apply(InputSystemUIInputModule m)
        {
            var r=new AndroidUiTouchBinding();r.Install(m);return r;
        }
        void Install(InputSystemUIInputModule m)
        {
            try
            {
                module=m;system=EventSystem.current;
                if(!module||module.GetType()!=typeof(InputSystemUIInputModule)||!system||
                    system.currentInputModule!=module||!system.isActiveAndEnabled||!module.isActiveAndEnabled||
                    module.gameObject!=system.gameObject||!Application.isFocused||Input.touchCount!=0||Input.GetMouseButton(0))
                {status="NOT_IDLE";return;}
                oldRefs=Refs(module);oldPoint=module.point;oldClick=module.leftClick;
                originalPoint=oldPoint?oldPoint.action:null;originalClick=oldClick?oldClick.action:null;
                if(!Simple(originalPoint)||!Simple(originalClick)||ReferenceEquals(originalPoint,originalClick)||
                    originalPoint.actionMap==null||!ReferenceEquals(originalPoint.actionMap,originalClick.actionMap))
                {status="PAIR_SHAPE";return;}
                sourceMap=originalPoint.actionMap;source=sourceMap.asset;
                originalMapActions=sourceMap.actions.Count;
                if(originalMapActions<17||originalMapActions>256||!source||module.actionsAsset!=source||
                    sourceMap.bindingMask.HasValue||source.actionMaps.Count>64)
                {status="LARGE_MAP_SHAPE";return;}
                mask=source.bindingMask;
                if(!mask.HasValue||String.IsNullOrEmpty(mask.Value.groups)||mask.Value.groups.Length>256||
                    mask.Value.groups.Contains(";")||!String.IsNullOrEmpty(mask.Value.path)||!String.IsNullOrEmpty(mask.Value.action))
                {status="GROUP_SHAPE";return;}
                for(int i=2;i<oldRefs.Length;i++)
                    if(oldRefs[i]&&(ReferenceEquals(oldRefs[i].action,originalPoint)||ReferenceEquals(oldRefs[i].action,originalClick)))
                    {status="SHARED_SLOT";return;}
                if(oldRefs[0]==oldRefs[1]){status="SHARED_SLOT";return;}
                var modules=Resources.FindObjectsOfTypeAll<InputSystemUIInputModule>();
                if(modules.Length>32){status="MODULE_BOUND";return;}
                foreach(var other in modules)
                {
                    if(!other||other==module||!other.gameObject.scene.IsValid())continue;
                    foreach(var q in Refs(other))if(q&&(ReferenceEquals(q.action,originalPoint)||ReferenceEquals(q.action,originalClick)))
                    {status="SHARED_MODULE";return;}
                }
                if(InputUser.all.Count>64||InputSystem.devices.Count>64){status="OWNER_BOUND";return;}
                int owners=0;foreach(var u in InputUser.all)if(u.valid&&ReferenceEquals(u.actions,source)){owner=u;owners++;}
                List<InputDevice> devices;
                if(owners!=1||!Scope(out devices)){status="OWNER_SHAPE";return;}
                foreach(var d in InputSystem.devices)
                {
                    if(!(d is Touchscreen)||!d.added||!d.enabled)continue;
                    var p=AndroidTouchPathResolution.Describe(originalPoint,d,true);var c=AndroidTouchPathResolution.Describe(originalClick,d,false);
                    if(!p.admitted||!c.admitted||p.findRole!=0||c.findRole!=0)
                    {status="EXISTING_OR_UNKNOWN_TOUCH_PATH";return;}
                    if(devices.Contains(d) && InputUser.FindUserPairedToDevice(d).HasValue)pairedTouchDevices++;
                }
                // Android can add and pair its touchscreen on the first gesture.
                // Sync reevaluates native eligibility and owner scope before input.
                foreach(var map in source.actionMaps)foreach(var a in map.actions)
                {
                    if(states.Count>=256||a.bindings.Count>128||(a.enabled&&a.controls.Count>4096)){status="ACTION_BOUND";return;}
                    states.Add(new State(a));if(a.enabled)originalEnabledActions++;
                }
                copy=ScriptableObject.CreateInstance<InputActionAsset>();
                var ui=new InputActionMap("RaftIndependentIsolatedUI");copy.AddActionMap(ui);
                point=Make(ui,originalPoint,"Point");click=Make(ui,originalClick,"Click");
                copy.bindingMask=mask;copy.devices=new ReadOnlyArray<InputDevice>(devices.ToArray());
                // Check effective control equivalence before adding anything.
                if(!SameControls(originalPoint,point,false)||!SameControls(originalClick,click,false))
                {status="CLONE_MISMATCH";Dispose();return;}
                point.AddBinding("<Touchscreen>/touch*/position",groups:mask.Value.groups);
                click.AddBinding("<Touchscreen>/touch*/press",groups:mask.Value.groups);
                newPoint=InputActionReference.Create(point);newClick=InputActionReference.Create(click);
                if(!OriginalExact(true)){status="ORIGINAL_CHANGED";Dispose();return;}
                InputSystem.onActionChange+=ActionChanged;subscribed=true;swapped=true;
                string slot="POINT";
                try
                {
                    SwapIdle(originalPoint,()=>module.point=newPoint);
                    slot="CLICK";
                    SwapIdle(originalClick,()=>module.leftClick=newClick);
                }
                catch(Exception)
                {
                    swapFailure="SWAP_"+slot+"_EXCEPTION";
                    status=swapFailure;Dispose();return;
                }
                // Keep rejection checks in their original order, but identify the
                // first failed invariant even if teardown cannot verify rollback.
                if(!OriginalExact(true)) swapFailure="SWAP_ORIGINAL";
                else if(!CloneExact()) swapFailure="SWAP_CLONE";
                else if(module.point!=newPoint) swapFailure="SWAP_POINT_REF";
                else if(module.leftClick!=newClick) swapFailure="SWAP_CLICK_REF";
                if(swapFailure!=null){status=swapFailure;Dispose();return;}
                foreach(var a in new[]{point,click})foreach(var c in a.controls)
                    if(!devices.Contains(c.device)){status="CLONE_SCOPE";Dispose();return;}
                bool hasScreen=devices.Exists(d=>d is Touchscreen);
                if(hasScreen&&!LiveTouch()){status="NO_LIVE_TOUCH";Dispose();return;}
                // The disable counter protects the synchronous swap. Device changes
                // later can disable/re-enable actions during binding resolution.
                // Continue checking every live action, mask and reference in Valid.
                InputSystem.onActionChange-=ActionChanged;subscribed=false;
                applied=true;status=pairedTouchDevices>0?"APPLIED":hasScreen?"NATIVE_UI":"ARMED";
                InputUser.onChange+=UserChanged;InputSystem.onBeforeUpdate+=Sync;
            }
            catch(Exception){status="UNAVAILABLE";Dispose();}
        }
        bool LiveTouch()
        {
            List<InputDevice> devices;
            if(!Scope(out devices)||!SameDevices(copy.devices,devices))return false;
            int live=0;
            foreach(var d in devices)if(d is Touchscreen)
            {
                var p=AndroidTouchPathResolution.Describe(point,d,true);var c=AndroidTouchPathResolution.Describe(click,d,false);
                if(!p.admitted||!c.admitted||p.liveRole<=0||c.liveRole<=0||!p.findLiveSame||!c.findLiveSame)return false;
                live++;
            }
            return live>0;
        }
        public bool Valid
        {
            get
            {
                try{return applied&&!disposed&&module&&module.point==newPoint&&module.leftClick==newClick&&
                    OriginalExact(false)&&CloneExact()&&LiveTouch();}
                catch(Exception){return false;}
            }
        }
        public void Dispose()
        {
            if(disposed)return;disposed=true;
            InputUser.onChange-=UserChanged;InputSystem.onBeforeUpdate-=Sync;
            if(subscribed)InputSystem.onActionChange-=ActionChanged;
            bool restored=!swapped;
            try
            {
                // Restore only references that are still ours; do not overwrite
                // a later game-driven module/asset replacement.
                if(swapped&&module&&module.actionsAsset==source)
                {
                    // CustomInputConfig disables the module and switches away from
                    // its map. Respect that state only for an already installed pair.
                    bool suspended=applied&&!module.isActiveAndEnabled&&
                        module.point==newPoint&&module.leftClick==newClick&&
                        !originalPoint.enabled&&!originalClick.enabled;
                    if(suspended)
                        foreach(var action in sourceMap.actions)if(action.enabled){suspended=false;break;}
                    if(module.point==newPoint)module.point=oldPoint;
                    if(module.leftClick==newClick)module.leftClick=oldClick;
                    restored=module.point==oldPoint&&module.leftClick==oldClick&&
                        (suspended ? !module.isActiveAndEnabled&&!originalPoint.enabled&&!originalClick.enabled :
                            originalPoint.enabled&&originalClick.enabled);
                }
                if(copy)copy.Disable();
                if(newPoint)UnityEngine.Object.Destroy(newPoint);
                if(newClick)UnityEngine.Object.Destroy(newClick);
                if(copy)UnityEngine.Object.Destroy(copy);
            }
            catch(Exception){restored=false;}
            applied=false;rollbackVerified=restored;
            if(!restored)status="ROLLBACK_UNVERIFIED";
        }
    }
}
