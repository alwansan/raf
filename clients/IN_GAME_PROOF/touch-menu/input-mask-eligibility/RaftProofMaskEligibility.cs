// Final-only read-only check. No cloning, pairing, mask edits, or input injection.
using System;
using System.Collections.Generic;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Users;

namespace RaftIndependentProof
{
    public static class RaftProofMaskEligibility
    {
        public sealed class Result
        {
            public string status="UNAVAILABLE";
            public bool admitted, groupOnly, mapIncludes, assetIncludes, actionMaskAbsent, mapMaskAbsent;
            public int bindings, candidateBindings, candidateControls, groupedCandidateBindings,
                emptyGroupCandidateBindings, publicMaskMatchingCandidateBindings, matchingCandidateControls,
                resolvedExactControls, resolvedTotalControls, overrideBindings, emptyPaths,
                exactAssociatedUsers, associatedUsersWithScheme, associatedUsersPairedExact,
                associatedUsersMatchingGroup, associatedUsersPairedAndMatchingGroup, associatedUsersMissingRequired;
            public bool groupedCandidatesSuppressed;
        }
        static bool Eq(string a,string b)=>String.Equals(a,b,StringComparison.OrdinalIgnoreCase);
        static bool InScope(UnityEngine.InputSystem.Utilities.ReadOnlyArray<InputDevice>? scope,InputDevice d)
        {
            if(!scope.HasValue)return true;
            foreach(var x in scope.Value)if(ReferenceEquals(x,d))return true;
            return false;
        }
        static void Add(List<InputControl> l,InputControl c)
        {
            if(c==null)return;
            foreach(var x in l)if(ReferenceEquals(x,c))return;
            l.Add(c);
        }
        static bool Contains(List<InputControl> l,InputControl c)
        {
            foreach(var x in l)if(ReferenceEquals(x,c))return true;
            return false;
        }
        static List<InputControl> Candidates(InputDevice d,bool point)
        {
            var l=new List<InputControl>();
            var t=d as Touchscreen;var m=d as Mouse;
            if(t!=null)
            {
                if(t.primaryTouch!=null)Add(l,point?(InputControl)t.primaryTouch.position:t.primaryTouch.press);
                foreach(var finger in t.touches)
                    if(finger!=null)Add(l,point?(InputControl)finger.position:finger.press);
            }
            if(m!=null)Add(l,point?(InputControl)m.position:m.leftButton);
            return l;
        }
        static bool Bounded(string s)=>s==null||s.Length<=4096;
        static bool MaskBound(InputBinding b)=>Bounded(b.path)&&Bounded(b.action)&&Bounded(b.groups);
        public static Result Describe(InputAction action,InputDevice device,bool point)
        {
            var q=new Result();
            try
            {
                var map=action?.actionMap;var asset=map?.asset;
                if(action==null||!asset||!action.enabled||device==null||!device.added||!device.enabled||
                    !(device is Mouse||device is Touchscreen))
                {q.status="NOT_EXACT_SOURCE";return q;}
                q.bindings=action.bindings.Count;
                if(q.bindings<1||q.bindings>64||InputUser.all.Count>64){q.status="BOUND";return q;}
                var mask=asset.bindingMask;
                if(!mask.HasValue){q.status="NO_ASSET_MASK";return q;}
                if(!MaskBound(mask.Value)){q.status="BOUND";return q;}
                q.groupOnly=!String.IsNullOrEmpty(mask.Value.groups)&&String.IsNullOrEmpty(mask.Value.path)&&String.IsNullOrEmpty(mask.Value.action);
                q.actionMaskAbsent=!action.bindingMask.HasValue;q.mapMaskAbsent=!map.bindingMask.HasValue;
                q.mapIncludes=InScope(map.devices,device);q.assetIncludes=InScope(asset.devices,device);
                var exact=Candidates(device,point);
                if(exact.Count<1||exact.Count>64){q.status="BOUND";return q;}
                var unmasked=new List<InputControl>();var matched=new List<InputControl>();
                foreach(var b in action.bindings)
                {
                    if(b.isComposite||b.isPartOfComposite){q.status="COMPOSITE_UNSUPPORTED";return q;}
                    if(!MaskBound(b)||!Bounded(b.effectivePath)||!Bounded(b.overridePath))
                    {q.status="BOUND";return q;}
                    if(b.overridePath!=null)q.overrideBindings++;
                    if(String.IsNullOrEmpty(b.effectivePath)){q.emptyPaths++;continue;}
                    var local=new List<InputControl>();
                    foreach(var candidate in exact)
                        if(InputControlPath.Matches(b.effectivePath,candidate))Add(local,candidate);
                    if(local.Count==0)continue;
                    q.candidateBindings++;
                    bool grouped=!String.IsNullOrEmpty(b.groups);
                    if(grouped)q.groupedCandidateBindings++;else q.emptyGroupCandidateBindings++;
                    bool maskMatch=mask.Value.Matches(b);
                    if(maskMatch)q.publicMaskMatchingCandidateBindings++;
                    foreach(var candidate in local)
                    {Add(unmasked,candidate);if(maskMatch)Add(matched,candidate);}
                }
                q.candidateControls=unmasked.Count;q.matchingCandidateControls=matched.Count;
                var controls=action.controls;
                if(controls.Count>256){q.status="BOUND";return q;}
                q.resolvedTotalControls=controls.Count;
                var live=new List<InputControl>();
                foreach(var candidate in controls)if(Contains(exact,candidate))Add(live,candidate);
                q.resolvedExactControls=live.Count;
                foreach(var user in InputUser.all)
                {
                    if(!user.valid||!ReferenceEquals(user.actions,asset))continue;
                    q.exactAssociatedUsers++;
                    var paired=user.pairedDevices;
                    if(paired.Count>256){q.status="BOUND";return q;}
                    bool has=false;foreach(var d in paired)if(ReferenceEquals(d,device))has=true;
                    if(has)q.associatedUsersPairedExact++;
                    var scheme=user.controlScheme;
                    if(!scheme.HasValue)continue;
                    q.associatedUsersWithScheme++;
                    if(user.hasMissingRequiredDevices)q.associatedUsersMissingRequired++;
                    bool group=q.groupOnly&&Eq(scheme.Value.bindingGroup,mask.Value.groups);
                    if(group)q.associatedUsersMatchingGroup++;
                    if(group&&has)q.associatedUsersPairedAndMatchingGroup++;
                }
                q.admitted=true;q.status="OBSERVED";
                // Conservative: no conclusion for empty groups, composite bindings,
                // other masks/scopes or non-group-only mask; public Matches is not
                // assumed to duplicate every internal binding-resolution detail.
                q.groupedCandidatesSuppressed=q.groupOnly&&q.actionMaskAbsent&&q.mapMaskAbsent&&
                    q.mapIncludes&&q.assetIncludes&&q.candidateBindings>0&&q.candidateControls>0&&
                    q.groupedCandidateBindings==q.candidateBindings&&q.emptyGroupCandidateBindings==0&&
                    q.publicMaskMatchingCandidateBindings==0&&q.matchingCandidateControls==0&&q.resolvedExactControls==0;
                return q;
            }
            catch(Exception){q.status="UNAVAILABLE";q.admitted=false;q.groupedCandidatesSuppressed=false;return q;}
        }
    }
}
