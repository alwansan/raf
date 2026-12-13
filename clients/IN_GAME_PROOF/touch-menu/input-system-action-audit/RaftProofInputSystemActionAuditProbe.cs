// Authored editor controls only; no original scenes, input event injection,
// Process invocation, or claim of Android hardware / UI dispatch.
using System;
using UnityEditor;
using UnityEditor.PackageManager;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool ok){if(!ok)throw new InvalidOperationException("input action metadata control");}
        static void Check(string run,string label,RaftProofInputSystemActionAudit.Result q,
            string status,bool enabled,int exactMin,int sourceMin,bool exactZero)
        {
            Need(q.status==status && q.enabled==enabled && q.exactControls>=exactMin &&
                q.sourceControls>=sourceMin && (!exactZero || q.exactControls==0) &&
                q.exactControls<=q.sourceControls && q.sourceControls<=q.controls && !q.activeExact);
            Debug.Log("RAFT_INPUT_ACTION_CONTROL run="+run+" case="+label+" admitted=true");
        }
        public static void Build()
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run) && Application.isBatchMode &&
                Application.unityVersion=="2021.3.45f2" &&
                EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            var t=typeof(InputSystemUIInputModule);
            var pkg=UnityEditor.PackageManager.PackageInfo.FindForAssembly(t.Assembly);
            var m=RaftProofModuleProcessAudit.Describe(t);
            Need(pkg!=null && pkg.name=="com.unity.inputsystem" && pkg.version=="1.7.0" &&
                t.Assembly==typeof(InputSystem).Assembly && t.Assembly.GetName().Name=="Unity.InputSystem" &&
                m.valid && m.lineage=="OTHER_BASE" && m.moduleOrigin=="OTHER_ASSEMBLY" &&
                m.processOrigin=="OTHER_ASSEMBLY" && m.declaration=="SELF");
            Debug.Log("RAFT_INPUT_ACTION_PACKAGE run="+run+" exact_package=true exact_virtual_slot=true");
            Mouse mouse=null;
            Touchscreen touch=null;
            InputActionAsset asset=null;
            InputActionReference rp=null,rc=null,rd=null,rr=null,rt=null;
            try
            {
                mouse=InputSystem.AddDevice<Mouse>();
                touch=InputSystem.AddDevice<Touchscreen>();
                asset=ScriptableObject.CreateInstance<InputActionAsset>();
                var map=new InputActionMap("AuthoredUI");
                asset.AddActionMap(map);
                var point=map.AddAction("Point",InputActionType.PassThrough,"<Mouse>/position");
                point.AddBinding("<Touchscreen>/primaryTouch/position");
                var click=map.AddAction("Click",InputActionType.PassThrough,"<Mouse>/leftButton");
                click.AddBinding("<Touchscreen>/primaryTouch/press");
                var delta=map.AddAction("WrongPoint",InputActionType.PassThrough,"<Mouse>/delta");
                var right=map.AddAction("WrongClick",InputActionType.PassThrough,"<Mouse>/rightButton");
                var touchOnly=map.AddAction("TouchOnly",InputActionType.PassThrough,"<Touchscreen>/primaryTouch/press");
                rp=InputActionReference.Create(point);rc=InputActionReference.Create(click);
                rd=InputActionReference.Create(delta);rr=InputActionReference.Create(right);
                rt=InputActionReference.Create(touchOnly);
                Check(run,"MISSING_REFERENCE",RaftProofInputSystemActionAudit.Describe(null,mouse,true),"NO_REFERENCE",false,0,0,true);
                Check(run,"MISSING_SOURCE",RaftProofInputSystemActionAudit.Describe(rp,null,true),"SOURCE_UNAVAILABLE",false,0,0,true);
                Check(run,"MISSING_MODULE",RaftProofInputSystemActionAudit.DescribeModule(null,mouse,true),"NO_MODULE",false,0,0,true);
                Check(run,"DISABLED_POINT",RaftProofInputSystemActionAudit.Describe(rp,mouse,true),"OBSERVED",false,1,1,false);
                map.Enable();
                Check(run,"MOUSE_POINT",RaftProofInputSystemActionAudit.Describe(rp,mouse,true),"OBSERVED",true,1,1,false);
                Check(run,"MOUSE_CLICK",RaftProofInputSystemActionAudit.Describe(rc,mouse,false),"OBSERVED",true,1,1,false);
                Check(run,"TOUCH_POINT",RaftProofInputSystemActionAudit.Describe(rp,touch,true),"OBSERVED",true,1,1,false);
                Check(run,"TOUCH_CLICK",RaftProofInputSystemActionAudit.Describe(rc,touch,false),"OBSERVED",true,1,1,false);
                Check(run,"WRONG_DELTA",RaftProofInputSystemActionAudit.Describe(rd,mouse,true),"OBSERVED",true,0,1,true);
                Check(run,"WRONG_RIGHT",RaftProofInputSystemActionAudit.Describe(rr,mouse,false),"OBSERVED",true,0,1,true);
                var other=RaftProofInputSystemActionAudit.Describe(rt,mouse,false);
                Need(other.sourceControls==0);
                Check(run,"OTHER_DEVICE",other,"OBSERVED",true,0,0,true);
                map.Disable();
                Check(run,"DISABLED_CLICK",RaftProofInputSystemActionAudit.Describe(rc,touch,false),"OBSERVED",false,1,1,false);
            }
            finally
            {
                if(asset)asset.Disable();
                foreach(var r in new[]{rp,rc,rd,rr,rt})if(r)UnityEngine.Object.DestroyImmediate(r);
                if(asset)UnityEngine.Object.DestroyImmediate(asset);
                if(mouse!=null && mouse.added)InputSystem.RemoveDevice(mouse);
                if(touch!=null && touch.added)InputSystem.RemoveDevice(touch);
            }
            Debug.Log("RAFT_INPUT_ACTION_COMPLETE run="+run+" cases=12 authored_devices=true event_injected=false process_invoked=false original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
