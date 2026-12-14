// Read-only public Input System path cross-check. No action or device mutation.
using System;
using System.Collections.Generic;
using UnityEngine.InputSystem;

namespace RaftIndependentProof
{
    public static class RaftProofPathFamilies
    {
        public sealed class Result
        {
            public string status="UNAVAILABLE",family="UNKNOWN";
            public bool admitted, matchFindParity;
            public int expected, narrow, top, matchedNarrow, matchedWide, foundExactDevice,
                foundNarrow, foundWide, foundOtherExact, foundOtherDevices;
        }
        public static string Family(string path,bool point)
        {
            if(String.IsNullOrEmpty(path))return "EMPTY";
            string s=path.ToLowerInvariant(),want=point?"position":"press";
            if(s.StartsWith("<touchscreen>",StringComparison.Ordinal))
            {
                var tail=s.Substring("<touchscreen>".Length);
                if(tail=="/primarytouch/"+want)return "TOUCH_PRIMARY";
                if(tail=="/touch*/"+want)return "TOUCH_WILDCARD";
                if(tail=="/"+want)return "TOUCH_TOP_LEVEL";
                return "TOUCH_OTHER";
            }
            if(s.StartsWith("<pointer>",StringComparison.Ordinal))return s=="<pointer>/"+want?"POINTER_TOP_LEVEL":"POINTER_OTHER";
            if(s.StartsWith("<mouse>",StringComparison.Ordinal))return "MOUSE";
            if(s.StartsWith("<pen>",StringComparison.Ordinal))return "PEN";
            if(s.StartsWith("<gamepad>",StringComparison.Ordinal))return "GAMEPAD";
            if(s.StartsWith("<keyboard>",StringComparison.Ordinal))return "KEYBOARD";
            return s.StartsWith("<",StringComparison.Ordinal)?"OTHER_LAYOUT":"OTHER_PATH";
        }
        static void Add(List<InputControl> list,InputControl x)
        {
            if(x!=null&&!Has(list,x))list.Add(x);
        }
        static bool Has(List<InputControl> list,InputControl x)
        {
            foreach(var y in list)if(ReferenceEquals(x,y))return true;
            return false;
        }
        static List<InputControl> Narrow(Touchscreen t,bool point)
        {
            var list=new List<InputControl>();
            if(t.primaryTouch!=null)Add(list,point?(InputControl)t.primaryTouch.position:t.primaryTouch.press);
            foreach(var finger in t.touches)
                if(finger!=null)Add(list,point?(InputControl)finger.position:finger.press);
            return list;
        }
        public static Result Describe(string path,Touchscreen exact,bool point)
        {
            var q=new Result();
            try
            {
                if(exact==null||!exact.added||!exact.enabled){q.status="NOT_EXACT_SOURCE";return q;}
                if(path==null||path.Length>4096){q.status="BOUND";return q;}
                q.family=Family(path,point);
                if(path.Length==0){q.status="EMPTY_PATH";return q;}
                var narrow=Narrow(exact,point);
                var wide=new List<InputControl>(narrow);
                Add(wide,point?(InputControl)exact.position:exact.press);
                q.narrow=narrow.Count;q.expected=wide.Count;q.top=wide.Count-narrow.Count;
                if(narrow.Count<1||wide.Count>64||InputSystem.devices.Count>64){q.status="BOUND";return q;}
                var matched=new List<InputControl>();
                foreach(var c in wide)
                    if(InputControlPath.Matches(path,c))
                    {Add(matched,c);if(Has(narrow,c))q.matchedNarrow++;}
                q.matchedWide=matched.Count;
                var found=new List<InputControl>();
                using(var controls=InputSystem.FindControls(path))
                {
                    if(controls.Count>2048){q.status="BOUND";return q;}
                    var exactAll=new List<InputControl>();var other=new List<InputControl>();
                    foreach(var c in controls)
                    {
                        if(c==null)continue;
                        if(!ReferenceEquals(c.device,exact)){Add(other,c);continue;}
                        Add(exactAll,c);
                        if(Has(wide,c))Add(found,c);
                    }
                    q.foundExactDevice=exactAll.Count;q.foundOtherDevices=other.Count;
                    q.foundWide=found.Count;q.foundOtherExact=exactAll.Count-found.Count;
                    foreach(var c in found)if(Has(narrow,c))q.foundNarrow++;
                }
                q.matchFindParity=matched.Count==found.Count;
                foreach(var c in matched)if(!Has(found,c))q.matchFindParity=false;
                q.status="OBSERVED";q.admitted=true;return q;
            }
            catch(Exception){q.admitted=false;q.matchFindParity=false;q.status="UNAVAILABLE";return q;}
        }
    }
}
