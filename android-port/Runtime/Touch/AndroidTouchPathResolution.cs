// Read-only path-resolution comparison. Never changes actions, masks, devices or users.
using System;
using System.Collections.Generic;
using UnityEngine.InputSystem;

namespace RaftAndroid.TouchInput
{
    public static class AndroidTouchPathResolution
    {
        public sealed class Result
        {
            public string status="UNAVAILABLE";
            public bool admitted,findMatchesSame,findLiveSame;
            public int bindings,emptyPaths,overrides,findBindings,matchBindings,
                findAll,matchAll,findRole,matchRole,findLegacyRole,matchLegacyRole,liveAll,liveRole,
                findTopLevelRole,matchTopLevelRole;
            internal readonly List<InputControl> found=new List<InputControl>();
            internal readonly List<InputControl> live=new List<InputControl>();
        }
        static bool Has(List<InputControl> a,InputControl c)
        { foreach(var x in a)if(ReferenceEquals(x,c))return true;return false; }
        static void Add(List<InputControl> a,InputControl c)
        {if(c!=null&&!Has(a,c))a.Add(c);}
        static bool Same(List<InputControl> a,List<InputControl> b)
        {if(a.Count!=b.Count)return false;foreach(var c in a)if(!Has(b,c))return false;return true;}
        static int Intersection(List<InputControl> a,List<InputControl> b)
        {int n=0;foreach(var c in a)if(Has(b,c))n++;return n;}
        static void Roles(InputDevice d,bool point,List<InputControl> legacy,List<InputControl> top)
        {
            if(d is Touchscreen t)
            {
                if(t.primaryTouch!=null)Add(legacy,point?(InputControl)t.primaryTouch.position:t.primaryTouch.press);
                foreach(var finger in t.touches)
                    if(finger!=null)Add(legacy,point?(InputControl)finger.position:finger.press);
                Add(top,point?(InputControl)t.position:t.press);
            }
            else if(d is Mouse m)
            {
                Add(legacy,point?(InputControl)m.position:m.leftButton);
                Add(top,point?(InputControl)m.position:m.press);
            }
        }
        public static Result Describe(InputAction action,InputDevice device,bool point)
        {
            var q=new Result();
            try
            {
                if(action==null||!action.enabled||device==null||!device.added||!device.enabled||
                    !(device is Touchscreen||device is Mouse)){q.status="NOT_EXACT_SOURCE";return q;}
                q.bindings=action.bindings.Count;
                if(q.bindings<1||q.bindings>64||device.allControls.Count>512||InputSystem.devices.Count>64)
                {q.status="BOUND";return q;}
                var legacy=new List<InputControl>();var top=new List<InputControl>();
                Roles(device,point,legacy,top);
                var role=new List<InputControl>(legacy);
                foreach(var c in top)Add(role,c);
                if(role.Count==0||role.Count>64){q.status="BOUND";return q;}
                var matching=new List<InputControl>();
                foreach(var b in action.bindings)
                {
                    if(b.isComposite||b.isPartOfComposite){q.status="COMPOSITE_UNSUPPORTED";return q;}
                    var path=b.effectivePath;
                    if(path!=null&&path.Length>4096){q.status="BOUND";return q;}
                    if(b.overridePath!=null)q.overrides++;
                    if(String.IsNullOrEmpty(path)){q.emptyPaths++;continue;}
                    var localFind=new List<InputControl>();
                    using(var controls=InputSystem.FindControls(path))
                    {
                        if(controls.Count>4096){q.status="BOUND";return q;}
                        foreach(var c in controls)if(ReferenceEquals(c.device,device))Add(localFind,c);
                    }
                    var localMatch=new List<InputControl>();
                    if(InputControlPath.Matches(path,device))Add(localMatch,device);
                    foreach(var c in device.allControls)if(InputControlPath.Matches(path,c))Add(localMatch,c);
                    if(localFind.Count>0)q.findBindings++;
                    if(localMatch.Count>0)q.matchBindings++;
                    foreach(var c in localFind)Add(q.found,c);
                    foreach(var c in localMatch)Add(matching,c);
                }
                if(action.controls.Count>4096){q.status="BOUND";return q;}
                foreach(var c in action.controls)if(ReferenceEquals(c.device,device))Add(q.live,c);
                q.findAll=q.found.Count;q.matchAll=matching.Count;q.liveAll=q.live.Count;
                q.findRole=Intersection(q.found,role);q.matchRole=Intersection(matching,role);
                q.findLegacyRole=Intersection(q.found,legacy);q.matchLegacyRole=Intersection(matching,legacy);
                q.findTopLevelRole=Intersection(q.found,top);q.matchTopLevelRole=Intersection(matching,top);
                q.liveRole=Intersection(q.live,role);
                q.findMatchesSame=Same(q.found,matching);q.findLiveSame=Same(q.found,q.live);
                q.admitted=true;q.status="OBSERVED";return q;
            }
            catch(Exception){q.status="UNAVAILABLE";q.admitted=false;return q;}
        }
    }
}
