// Scoped original UI candidate. No pairing, masks, source injection or scene operations.
// Only use on an idle exact active UI module. Fail closed if its map is not UI-only.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.InputSystem.Users;
using UnityEngine.InputSystem.Utilities;

namespace RaftIndependentProof
{
    public static class RaftProofUiTouchRepair
    {
        public const string PointPath="<Touchscreen>/touch*/position",ClickPath="<Touchscreen>/touch*/press";
        public sealed class Result
        {
            public string status="UNAVAILABLE";
            public bool applied,rollbackVerified;
            public int uiActions,enabledActions,pairedTouchDevices;
        }
        static bool SameBinding(InputBinding a,InputBinding b)
        {
            return a.id==b.id&&a.name==b.name&&a.path==b.path&&a.action==b.action&&a.groups==b.groups&&
                a.interactions==b.interactions&&a.processors==b.processors&&a.overridePath==b.overridePath&&
                a.overrideInteractions==b.overrideInteractions&&a.overrideProcessors==b.overrideProcessors&&
                a.isComposite==b.isComposite&&a.isPartOfComposite==b.isPartOfComposite;
        }
        static bool SameMask(InputBinding? a,InputBinding? b)
        {return a.HasValue==b.HasValue&&(!a.HasValue||SameBinding(a.Value,b.Value));}
        static InputDevice[] CopyScope(ReadOnlyArray<InputDevice>? scope)
        {
            if(!scope.HasValue)return null;
            var a=new InputDevice[scope.Value.Count];for(int i=0;i<a.Length;i++)a[i]=scope.Value[i];return a;
        }
        static bool ScopeSame(InputDevice[] a,ReadOnlyArray<InputDevice>? b)
        {
            if(a==null)return !b.HasValue;
            if(!b.HasValue||a.Length!=b.Value.Count)return false;
            for(int i=0;i<a.Length;i++)if(!ReferenceEquals(a[i],b.Value[i]))return false;return true;
        }
        static bool Has(InputDevice[] scope,InputDevice d)
        {
            if(scope==null)return true;
            foreach(var x in scope)if(ReferenceEquals(x,d))return true;return false;
        }
        static InputActionReference[] Refs(InputSystemUIInputModule m)
        {
            return new[]{m.point,m.leftClick,m.rightClick,m.middleClick,m.scrollWheel,m.move,m.submit,m.cancel,
                m.trackedDevicePosition,m.trackedDeviceOrientation};
        }
        sealed class State
        {
            public InputAction action;
            public InputBinding[] bindings;
            public InputBinding? mask;
            public bool enabled,allowTouchDelta;
            public readonly List<InputControl> controls=new List<InputControl>();
            public State(InputAction a,bool allowTouch)
            {
                action=a;enabled=a.enabled;mask=a.bindingMask;allowTouchDelta=allowTouch;
                bindings=new InputBinding[a.bindings.Count];
                for(int i=0;i<bindings.Length;i++)bindings[i]=a.bindings[i];
                if(enabled)foreach(var c in a.controls)if(!allowTouchDelta||!(c.device is Touchscreen))controls.Add(c);
            }
            public bool Same(int delta,string path,string group)
            {
                if(action.enabled!=enabled||!SameMask(mask,action.bindingMask)||action.bindings.Count!=bindings.Length+delta)return false;
                for(int i=0;i<bindings.Length;i++)if(!SameBinding(bindings[i],action.bindings[i]))return false;
                if(delta==1)
                {
                    var b=action.bindings[bindings.Length];
                    if(b.path!=path||b.groups!=group||b.overridePath!=null||b.isComposite||b.isPartOfComposite)return false;
                }
                if(enabled)
                {
                    var now=new List<InputControl>();
                    foreach(var c in action.controls)if(!allowTouchDelta||!(c.device is Touchscreen))now.Add(c);
                    if(now.Count!=controls.Count)return false;
                    foreach(var c in now)if(!controls.Contains(c))return false;
                }
                return true;
            }
        }
        static bool TwoSimple(InputAction a)
        {
            if(a==null||!a.enabled||a.type!=InputActionType.PassThrough||a.bindingMask.HasValue||a.bindings.Count!=2)return false;
            foreach(var b in a.bindings)
                if(b.isComposite||b.isPartOfComposite||String.IsNullOrEmpty(b.effectivePath)||
                    b.effectivePath.Length>4096||b.overridePath!=null)return false;
            return true;
        }
        static bool RestoreStates(List<State> states)
        {
            try
            {
                foreach(var s in states)if(s.enabled&&!s.action.enabled)s.action.Enable();
                foreach(var s in states)if(s.action.enabled!=s.enabled)return false;
                return true;
            }
            catch(Exception){return false;}
        }
        public static Result Apply(InputSystemUIInputModule module)
        {
            var r=new Result();InputAction p=null,c=null;InputActionMap map=null;InputActionAsset asset=null;
            List<State> states=null,others=null;InputBinding? assetMask=null,mapMask=null;
            InputDevice[] assetDevices=null,mapDevices=null;InputUser owner=default;
            bool began=false;
            try
            {
                var es=EventSystem.current;
                if(!es||!module||module.GetType()!=typeof(InputSystemUIInputModule)||es.currentInputModule!=module||
                    !module.isActiveAndEnabled||!es.isActiveAndEnabled||module.gameObject!=es.gameObject||
                    !Application.isFocused||Input.touchCount!=0||Input.GetMouseButton(0))
                {r.status="NOT_IDLE_EXACT_MODULE";return r;}
                p=module.point?module.point.action:null;c=module.leftClick?module.leftClick.action:null;
                if(!TwoSimple(p)||!TwoSimple(c)||ReferenceEquals(p,c)||p.actionMap==null||!ReferenceEquals(p.actionMap,c.actionMap))
                {r.status="PAIR_SHAPE";return r;}
                map=p.actionMap;asset=map.asset;
                if(!asset||!ReferenceEquals(module.actionsAsset,asset)||map.bindingMask.HasValue)
                {r.status="ASSET_SHAPE";return r;}
                assetMask=asset.bindingMask;mapMask=map.bindingMask;
                if(!assetMask.HasValue||String.IsNullOrEmpty(assetMask.Value.groups)||
                    assetMask.Value.groups.Length>256||assetMask.Value.groups.Contains(";")||
                    !String.IsNullOrEmpty(assetMask.Value.path)||!String.IsNullOrEmpty(assetMask.Value.action))
                {r.status="GROUP_SHAPE";return r;}
                string group=assetMask.Value.groups;
                var refs=Refs(module);var own=new HashSet<InputAction>();
                foreach(var q in refs)if(q&&q.action!=null)own.Add(q.action);
                // Every action of the edited map must be explicitly referenced by this UI module.
                // No assertion of exclusive external subscribers; preserve identities and bindings.
                if(map.actions.Count<2||map.actions.Count>16)
                {r.status="MAP_BOUND";return r;}
                foreach(var a in map.actions)if(!own.Contains(a))
                {r.status="NON_UI_MAP_ACTION";return r;}
                int pRefs=0,cRefs=0;
                foreach(var q in refs)if(q){if(ReferenceEquals(q.action,p))pRefs++;if(ReferenceEquals(q.action,c))cRefs++;}
                if(pRefs!=1||cRefs!=1){r.status="SHARED_UI_SLOT";return r;}
                var modules=Resources.FindObjectsOfTypeAll<InputSystemUIInputModule>();
                if(modules.Length>32){r.status="MODULE_BOUND";return r;}
                foreach(var m in modules)
                {
                    if(!m||m==module||!m.gameObject.scene.IsValid())continue;
                    foreach(var q in Refs(m))
                        if(q&&q.action!=null&&ReferenceEquals(q.action.actionMap,map))
                        {r.status="SHARED_UI_MAP";return r;}
                }
                if(InputUser.all.Count>64||InputSystem.devices.Count>64){r.status="OWNER_BOUND";return r;}
                int users=0;
                foreach(var u in InputUser.all)
                    if(u.valid&&ReferenceEquals(u.actions,asset)){owner=u;users++;}
                if(users!=1||!owner.controlScheme.HasValue||owner.hasMissingRequiredDevices||
                    !String.Equals(owner.controlScheme.Value.bindingGroup,group,StringComparison.OrdinalIgnoreCase))
                {r.status="OWNER_SHAPE";return r;}
                assetDevices=CopyScope(asset.devices);mapDevices=CopyScope(map.devices);
                foreach(var d in InputSystem.devices)
                {
                    if(!(d is Touchscreen)||!d.added||!d.enabled)continue;
                    var a=RaftProofPathResolution.Describe(p,d,true);var b=RaftProofPathResolution.Describe(c,d,false);
                    if(!a.admitted||!b.admitted||a.findRole!=0||b.findRole!=0)
                    {r.status="EXISTING_OR_UNKNOWN_TOUCH_PATH";return r;}
                    bool paired=false;
                    foreach(var x in owner.pairedDevices)if(ReferenceEquals(x,d))paired=true;
                    if(paired&&Has(assetDevices,d)&&Has(mapDevices,d))r.pairedTouchDevices++;
                }
                if(r.pairedTouchDevices<1){r.status="NO_PAIRED_TOUCH";return r;}
                states=new List<State>();
                foreach(var a in map.actions)
                {
                    if(a.bindings.Count>64||a.controls.Count>4096){r.status="ACTION_BOUND";return r;}
                    var s=new State(a,ReferenceEquals(a,p)||ReferenceEquals(a,c));states.Add(s);if(s.enabled)r.enabledActions++;
                }
                r.uiActions=states.Count;
                others=new List<State>();
                if(asset.actionMaps.Count>64){r.status="ACTION_BOUND";return r;}
                foreach(var otherMap in asset.actionMaps)
                {
                    if(ReferenceEquals(otherMap,map))continue;
                    foreach(var a in otherMap.actions)
                    {
                        if(others.Count>=256||a.bindings.Count>64||a.controls.Count>4096){r.status="ACTION_BOUND";return r;}
                        others.Add(new State(a,false));
                    }
                }
                began=true;
                map.Disable();
                p.AddBinding(PointPath,groups:group);c.AddBinding(ClickPath,groups:group);
                if(!RestoreStates(states))throw new InvalidOperationException();
                foreach(var s in states)
                {
                    int delta=ReferenceEquals(s.action,p)||ReferenceEquals(s.action,c)?1:0;
                    if(!s.Same(delta,ReferenceEquals(s.action,p)?PointPath:ClickPath,group))throw new InvalidOperationException();
                }
                foreach(var s in others)if(!s.Same(0,null,null))throw new InvalidOperationException();
                if(!SameMask(assetMask,asset.bindingMask)||!SameMask(mapMask,map.bindingMask)||
                    !ScopeSame(assetDevices,asset.devices)||!ScopeSame(mapDevices,map.devices)||
                    !owner.valid||!ReferenceEquals(owner.actions,asset)||!owner.controlScheme.HasValue||
                    !String.Equals(owner.controlScheme.Value.bindingGroup,group,StringComparison.OrdinalIgnoreCase)||
                    !assetMask.Value.Matches(p.bindings[2])||!assetMask.Value.Matches(c.bindings[2])||
                    !ReferenceEquals(module.point.action,p)||!ReferenceEquals(module.leftClick.action,c))
                    throw new InvalidOperationException();
                int resolved=0;
                foreach(var d in owner.pairedDevices)
                {
                    if(!(d is Touchscreen)||!d.added||!d.enabled||!Has(assetDevices,d)||!Has(mapDevices,d))continue;
                    var a=RaftProofPathResolution.Describe(p,d,true);var b=RaftProofPathResolution.Describe(c,d,false);
                    if(a.admitted&&b.admitted&&a.liveRole>0&&b.liveRole>0)resolved++;
                }
                if(resolved<1)throw new InvalidOperationException();
                r.status="APPLIED";r.applied=true;return r;
            }
            catch(Exception)
            {
                if(!began){r.status="UNAVAILABLE";return r;}
                r.status="ROLLBACK_UNVERIFIED";
                try
                {
                    map.Disable();
                    foreach(var a in new[]{p,c})
                    {
                        string path=ReferenceEquals(a,p)?PointPath:ClickPath;
                        if(a.bindings.Count==3&&a.bindings[2].path==path&&a.bindings[2].groups==assetMask.Value.groups)
                            a.ChangeBinding(2).Erase();
                    }
                    bool ok=RestoreStates(states);
                    foreach(var s in states)ok&=s.Same(0,null,null);
                    foreach(var s in others)ok&=s.Same(0,null,null);
                    ok&=SameMask(assetMask,asset.bindingMask)&&SameMask(mapMask,map.bindingMask)&&
                        ScopeSame(assetDevices,asset.devices)&&ScopeSame(mapDevices,map.devices);
                    if(ok){r.rollbackVerified=true;r.status="ROLLED_BACK";}
                }
                catch(Exception){}
                return r;
            }
        }
    }
}
