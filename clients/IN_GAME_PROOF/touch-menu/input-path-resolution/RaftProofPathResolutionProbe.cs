// Authored editor-only verification. Only the fixture owns/mutates its devices and actions.
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool b){if(!b)throw new InvalidOperationException("path resolution control");}
        static string B(bool x)=>x?"true":"false";
        static RaftProofPathResolution.Result Sample(string run,string label,string side,InputAction a,InputDevice d,bool point)
        {
            var q=RaftProofPathResolution.Describe(a,d,point);
            Debug.Log("RAFT_PATH_DETAIL run="+run+" case="+label+" action="+side+" status="+q.status+
                " admitted="+B(q.admitted)+" find_matches_same="+B(q.findMatchesSame)+" find_live_same="+B(q.findLiveSame)+
                " bindings="+q.bindings+" empty="+q.emptyPaths+" overrides="+q.overrides+
                " find_bindings="+q.findBindings+" match_bindings="+q.matchBindings+" find_all="+q.findAll+
                " match_all="+q.matchAll+" find_role="+q.findRole+" match_role="+q.matchRole+
                " find_legacy="+q.findLegacyRole+" match_legacy="+q.matchLegacyRole+
                " find_top="+q.findTopLevelRole+" match_top="+q.matchTopLevelRole+" live_all="+q.liveAll+" live_role="+q.liveRole);
            return q;
        }
        static void Case(string run,string label,InputDevice exact,InputDevice[] scope,string pointPath,string clickPath,int expectedRole,
            bool masked=false,bool overridePath=false,bool empty=false)
        {
            var asset=ScriptableObject.CreateInstance<InputActionAsset>();
            try
            {
                var map=new InputActionMap("AuthoredUI");asset.AddActionMap(map);
                var p=map.AddAction("Point",InputActionType.PassThrough);
                var c=map.AddAction("Click",InputActionType.PassThrough);
                p.AddBinding(pointPath,groups:"Fixture");c.AddBinding(clickPath,groups:"Fixture");
                if(overridePath){p.ApplyBindingOverride(0,"<Touchscreen>/primaryTouch/position");c.ApplyBindingOverride(0,"<Touchscreen>/primaryTouch/press");}
                if(empty){p.ApplyBindingOverride(0,"");c.ApplyBindingOverride(0,"");}
                asset.devices=scope;map.devices=scope;
                if(masked)asset.bindingMask=InputBinding.MaskByGroup("Other");
                map.Enable();
                var a=Sample(run,label,"POINT",p,exact,true);var b=Sample(run,label,"CLICK",c,exact,false);
                foreach(var q in new[]{a,b})
                {
                    Need(q.admitted&&q.status=="OBSERVED"&&q.bindings==1);
                    if(expectedRole>0)Need(q.findRole>=expectedRole);
                    if(expectedRole==0)Need(q.findRole==0);
                    if(masked)Need(q.findRole>0&&q.liveAll==0&&!q.findLiveSame);
                    else Need(q.findLiveSame&&q.findAll==q.liveAll&&q.findRole==q.liveRole);
                    if(overridePath||empty)Need(q.overrides==1);
                    if(empty)Need(q.emptyPaths==1&&q.findAll==0&&q.matchAll==0);
                }
                Debug.Log("RAFT_PATH_CONTROL run="+run+" case="+label+" passed=true");
            }
            finally{asset.Disable();UnityEngine.Object.DestroyImmediate(asset);}
        }
        public static void Build()
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run)&&Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            var pkg=UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(InputSystemUIInputModule).Assembly);
            Need(pkg!=null&&pkg.name=="com.unity.inputsystem"&&pkg.version=="1.7.0");
            Debug.Log("RAFT_PATH_PACKAGE run="+run+" exact_package=true");
            Touchscreen t=null,other=null;Mouse m=null;Keyboard k=null;
            try
            {
                t=InputSystem.AddDevice<Touchscreen>();other=InputSystem.AddDevice<Touchscreen>();
                m=InputSystem.AddDevice<Mouse>();k=InputSystem.AddDevice<Keyboard>();
                var scope=new InputDevice[]{t,m,k};
                Case(run,"TOUCH_PRIMARY",t,scope,"<Touchscreen>/primaryTouch/position","<Touchscreen>/primaryTouch/press",1);
                Case(run,"TOUCH_WILDCARD",t,scope,"<Touchscreen>/touch*/position","<Touchscreen>/touch*/press",2);
                Case(run,"TOUCH_TOP",t,scope,"<Touchscreen>/position","<Touchscreen>/press",-1);
                Case(run,"POINTER_TOP",t,scope,"<Pointer>/position","<Pointer>/press",-1);
                Case(run,"POINTER_MOUSE",m,scope,"<Pointer>/position","<Pointer>/press",1);
                Case(run,"MOUSE_EXPLICIT",m,scope,"<Mouse>/position","<Mouse>/leftButton",1);
                Case(run,"MOUSE_NOT_TOUCH",t,scope,"<Mouse>/position","<Mouse>/leftButton",0);
                Case(run,"OTHER_TOUCH_ROLE",t,scope,"<Touchscreen>/primaryTouch/delta","<Touchscreen>/primaryTouch/tap",0);
                Case(run,"KEYBOARD_NOT_TOUCH",t,scope,"<Keyboard>/space","<Keyboard>/enter",0);
                Case(run,"EFFECTIVE_OVERRIDE",t,scope,"<Mouse>/position","<Mouse>/leftButton",1,overridePath:true);
                Case(run,"EMPTY_OVERRIDE",t,scope,"<Touchscreen>/primaryTouch/position","<Touchscreen>/primaryTouch/press",0,empty:true);
                Case(run,"MASK_EXCLUDES_RESOLVED",t,scope,"<Touchscreen>/primaryTouch/position","<Touchscreen>/primaryTouch/press",1,masked:true);
            }
            finally
            {foreach(var d in new InputDevice[]{t,other,m,k})if(d!=null&&d.added)InputSystem.RemoveDevice(d);}
            Debug.Log("RAFT_PATH_COMPLETE run="+run+" cases=12 authored_devices=true read_only_helper=true original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
