// Authored editor-only controls for read-only eligibility and exact user association.
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.InputSystem.Users;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool ok){if(!ok)throw new InvalidOperationException("eligibility control");}
        static string B(bool v)=>v?"true":"false";
        static RaftProofMaskEligibility.Result Sample(string run,string label,string side,InputAction a,InputDevice d,bool point)
        {
            var q=RaftProofMaskEligibility.Describe(a,d,point);
            Debug.Log("RAFT_ELIGIBILITY_DETAIL run="+run+" case="+label+" action="+side+" status="+q.status+
                " admitted="+B(q.admitted)+" group_only="+B(q.groupOnly)+" map_includes="+B(q.mapIncludes)+
                " asset_includes="+B(q.assetIncludes)+" action_mask_absent="+B(q.actionMaskAbsent)+
                " map_mask_absent="+B(q.mapMaskAbsent)+" suppressed="+B(q.groupedCandidatesSuppressed)+
                " bindings="+q.bindings+" candidate_bindings="+q.candidateBindings+" candidate_controls="+q.candidateControls+
                " grouped="+q.groupedCandidateBindings+" empty_group="+q.emptyGroupCandidateBindings+
                " matching_bindings="+q.publicMaskMatchingCandidateBindings+" matching_controls="+q.matchingCandidateControls+
                " resolved_exact="+q.resolvedExactControls+" resolved_total="+q.resolvedTotalControls+
                " overrides="+q.overrideBindings+" empty_paths="+q.emptyPaths+" users="+q.exactAssociatedUsers+
                " users_scheme="+q.associatedUsersWithScheme+" users_paired="+q.associatedUsersPairedExact+
                " users_group="+q.associatedUsersMatchingGroup+" users_paired_group="+q.associatedUsersPairedAndMatchingGroup+
                " users_missing="+q.associatedUsersMissingRequired);
            return q;
        }
        static void Case(string run,string label,InputAction p,InputAction c,InputDevice device,Func<RaftProofMaskEligibility.Result,bool> test)
        {
            var a=Sample(run,label,"POINT",p,device,true);
            var b=Sample(run,label,"CLICK",c,device,false);
            Need(test(a)&&test(b));
            Debug.Log("RAFT_ELIGIBILITY_CONTROL run="+run+" case="+label+" passed=true");
        }
        static bool Core(RaftProofMaskEligibility.Result q,int candidates,int matching,int resolved,bool suppressed)
        {
            return q.admitted&&q.status=="OBSERVED"&&q.candidateControls==candidates&&
                q.matchingCandidateControls==matching&&q.resolvedExactControls==resolved&&
                q.groupedCandidatesSuppressed==suppressed;
        }
        public static void Build()
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run)&&Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            var pkg=UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(InputSystemUIInputModule).Assembly);
            Need(pkg!=null&&pkg.name=="com.unity.inputsystem"&&pkg.version=="1.7.0");
            Debug.Log("RAFT_ELIGIBILITY_PACKAGE run="+run+" exact_package=true");
            Touchscreen touch=null,other=null;Mouse mouse=null;InputActionAsset asset=null;
            InputUser user=default,unrelated=default;
            try
            {
                touch=InputSystem.AddDevice<Touchscreen>();other=InputSystem.AddDevice<Touchscreen>();mouse=InputSystem.AddDevice<Mouse>();
                asset=ScriptableObject.CreateInstance<InputActionAsset>();
                var map=new InputActionMap("AuthoredUI");asset.AddActionMap(map);
                var p=map.AddAction("Point",InputActionType.PassThrough);
                var c=map.AddAction("Click",InputActionType.PassThrough);
                p.AddBinding("<Touchscreen>/primaryTouch/position",groups:"Touch");
                p.AddBinding("<Mouse>/position",groups:"Desktop");
                c.AddBinding("<Touchscreen>/primaryTouch/press",groups:"Touch");
                c.AddBinding("<Mouse>/leftButton",groups:"Desktop");
                asset.AddControlScheme("Desktop").WithBindingGroup("Desktop").WithRequiredDevice("<Mouse>");
                asset.AddControlScheme("Touch").WithBindingGroup("Touch").WithRequiredDevice("<Touchscreen>");
                asset.devices=new InputDevice[]{touch,mouse};map.devices=new InputDevice[]{touch,mouse};
                asset.bindingMask=InputBinding.MaskByGroup("Desktop");map.Enable();
                Case(run,"MASK_EXCLUDES_TOUCH",p,c,touch,q=>Core(q,1,0,0,true)&&q.groupOnly&&q.groupedCandidateBindings==1&&q.mapIncludes&&q.assetIncludes&&q.exactAssociatedUsers==0);
                Case(run,"MASK_PRESERVES_MOUSE",p,c,mouse,q=>Core(q,1,1,1,false)&&q.groupOnly&&q.exactAssociatedUsers==0);
                asset.bindingMask=InputBinding.MaskByGroup("Touch");
                Case(run,"MASK_ALLOWS_TOUCH",p,c,touch,q=>Core(q,1,1,1,false));
                asset.bindingMask=InputBinding.MaskByGroup("Desktop");
                Case(run,"ASSET_AND_MAP_EXCLUDE_EXACT",p,c,other,q=>Core(q,1,0,0,false)&&!q.assetIncludes&&!q.mapIncludes);
                map.devices=new InputDevice[]{mouse};
                Case(run,"MAP_EXCLUDES_EXACT",p,c,touch,q=>Core(q,1,0,0,false)&&q.assetIncludes&&!q.mapIncludes);
                map.devices=new InputDevice[]{touch,mouse};
                p.bindingMask=InputBinding.MaskByGroup("Desktop");c.bindingMask=p.bindingMask;
                Case(run,"OTHER_MASK_PREVENTS_ATTRIBUTION",p,c,touch,q=>Core(q,1,0,0,false)&&!q.actionMaskAbsent);
                p.bindingMask=null;c.bindingMask=null;
                p.ApplyBindingOverride(0,"<Touchscreen>/primaryTouch/delta");c.ApplyBindingOverride(0,"<Touchscreen>/primaryTouch/tap");
                Case(run,"EFFECTIVE_PATH_NOT_EXPECTED_CONTROL",p,c,touch,q=>Core(q,0,0,0,false)&&q.overrideBindings==1);
                p.RemoveBindingOverride(0);c.RemoveBindingOverride(0);
                asset.bindingMask=new InputBinding{groups="Desktop",path="<Mouse>/position"};
                Case(run,"NON_GROUP_MASK",p,c,touch,q=>Core(q,1,0,0,false)&&!q.groupOnly);
                asset.bindingMask=null;
                Case(run,"NO_ASSET_MASK",p,c,touch,q=>!q.admitted&&q.status=="NO_ASSET_MASK");
                map.devices=null;asset.devices=null;
                user=InputUser.PerformPairingWithDevice(touch);
                user=InputUser.PerformPairingWithDevice(mouse,user);
                user.AssociateActionsWithUser(asset);user.ActivateControlScheme("Desktop");
                unrelated=InputUser.PerformPairingWithDevice(other);
                Case(run,"EXACT_USER_DESKTOP_SCHEME",p,c,touch,q=>Core(q,1,0,0,true)&&q.exactAssociatedUsers==1&&
                    q.associatedUsersWithScheme==1&&q.associatedUsersPairedExact==1&&q.associatedUsersMatchingGroup==1&&
                    q.associatedUsersPairedAndMatchingGroup==1&&q.associatedUsersMissingRequired==0);
                user.ActivateControlScheme("Touch");
                Case(run,"EXACT_USER_TOUCH_SCHEME",p,c,touch,q=>Core(q,1,1,1,false)&&q.exactAssociatedUsers==1&&
                    q.associatedUsersWithScheme==1&&q.associatedUsersPairedAndMatchingGroup==1);
                user.UnpairDevicesAndRemoveUser();user=default;
                map.Disable();
                p.AddBinding("<Touchscreen>/primaryTouch/position");
                c.AddBinding("<Touchscreen>/primaryTouch/press");
                asset.devices=new InputDevice[]{touch,mouse};map.devices=new InputDevice[]{touch,mouse};
                asset.bindingMask=InputBinding.MaskByGroup("Desktop");map.Enable();
                Case(run,"GROUPLESS_CANDIDATE_NO_ATTRIBUTION",p,c,touch,q=>q.admitted&&q.groupOnly&&q.candidateBindings==2&&
                    q.candidateControls==1&&q.emptyGroupCandidateBindings==1&&q.groupedCandidateBindings==1&&!q.groupedCandidatesSuppressed);
            }
            finally
            {
                if(unrelated.valid)unrelated.UnpairDevicesAndRemoveUser();
                if(user.valid)user.UnpairDevicesAndRemoveUser();
                if(asset){asset.Disable();UnityEngine.Object.DestroyImmediate(asset);}
                foreach(var d in new InputDevice[]{touch,other,mouse})if(d!=null&&d.added)InputSystem.RemoveDevice(d);
            }
            Debug.Log("RAFT_ELIGIBILITY_COMPLETE run="+run+" cases=12 authored_devices=true read_only_helper=true original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
