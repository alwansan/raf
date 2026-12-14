// Authored editor-only metadata controls; never runs original game.
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;

namespace RaftIndependentProof
{
    public static class RaftProofBuildEntry
    {
        static void Need(bool ok){if(!ok)throw new InvalidOperationException("mask contrast control");}
        static void Check(string run,string label,RaftProofInputMaskContrast.Result r,bool admitted,int a,int b,int c)
        {
            Debug.Log("RAFT_MASK_DETAIL run="+run+" case="+label+" status="+r.status+
                " admitted="+r.admitted.ToString().ToLowerInvariant()+
                " baseline="+r.cloneBaselineExact.ToString().ToLowerInvariant()+
                " restored="+r.restoredExact.ToString().ToLowerInvariant()+
                " original_unchanged="+r.originalUnchanged.ToString().ToLowerInvariant()+
                " disabled_clone="+r.cloneDisabled.ToString().ToLowerInvariant()+
                " no_loss="+r.noControlLoss.ToString().ToLowerInvariant()+
                " point="+r.pointA+","+r.pointB+","+r.pointC+" click="+r.clickA+","+r.clickB+","+r.clickC+
                " total_point="+r.pointTotalA+","+r.pointTotalB+","+r.pointTotalC+
                " total_click="+r.clickTotalA+","+r.clickTotalB+","+r.clickTotalC);
            Need(r.admitted==admitted);
            if(!admitted)Need(r.status==(label=="NO_ASSET_MASK"?"NO_ASSET_MASK":"NOT_EXACT_SOURCE"));
            if(admitted)
            {
                Need(r.status=="OBSERVED"&&r.originalUnchanged&&r.cloneDisabled&&r.cloneBaselineExact&&r.restoredExact&&r.noControlLoss&&r.maskPresent);
                Need(r.pointA==a&&r.clickA==a&&r.pointB==b&&r.clickB==b&&r.pointC==c&&r.clickC==c);
            }
            Debug.Log("RAFT_MASK_CONTROL run="+run+" case="+label+" admitted=true");
        }
        public static void Build()
        {
            var run=Environment.GetEnvironmentVariable("RAFT_INDEPENDENT_PROOF_RUN");
            Need(!String.IsNullOrEmpty(run)&&Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android);
            Debug.Log("RAFT_PROOF_CHECKPOINT_ENTRY run="+run);
            var pkg=UnityEditor.PackageManager.PackageInfo.FindForAssembly(typeof(InputSystemUIInputModule).Assembly);
            Need(pkg!=null&&pkg.name=="com.unity.inputsystem"&&pkg.version=="1.7.0");
            Debug.Log("RAFT_MASK_PACKAGE run="+run+" exact_package=true");
            Touchscreen touch=null,other=null;
            Mouse mouse=null;
            InputActionAsset asset=null;
            try
            {
                touch=InputSystem.AddDevice<Touchscreen>();other=InputSystem.AddDevice<Touchscreen>();mouse=InputSystem.AddDevice<Mouse>();
                asset=ScriptableObject.CreateInstance<InputActionAsset>();
                var map=new InputActionMap("AuthoredUI");asset.AddActionMap(map);
                var p=map.AddAction("Point",InputActionType.PassThrough);
                p.AddBinding("<Touchscreen>/primaryTouch/position",groups:"Touch");
                p.AddBinding("<Mouse>/position",groups:"Desktop");
                var c=map.AddAction("Click",InputActionType.PassThrough);
                c.AddBinding("<Touchscreen>/primaryTouch/press",groups:"Touch");
                c.AddBinding("<Mouse>/leftButton",groups:"Desktop");
                asset.devices=new InputDevice[]{touch,mouse};map.devices=new InputDevice[]{touch,mouse};
                asset.bindingMask=InputBinding.MaskByGroup("Missing");map.Enable();
                Check(run,"MASK_EXCLUDES_BOTH",RaftProofInputMaskContrast.Describe(p,c,touch),true,0,1,0);
                asset.bindingMask=InputBinding.MaskByGroup("Desktop");
                Check(run,"MASK_PRESERVES_MOUSE",RaftProofInputMaskContrast.Describe(p,c,touch),true,0,1,0);
                Check(run,"MOUSE_UNCHANGED",RaftProofInputMaskContrast.Describe(p,c,mouse),true,1,1,1);
                asset.bindingMask=InputBinding.MaskByGroup("Touch");
                Check(run,"MASK_ALREADY_TOUCH",RaftProofInputMaskContrast.Describe(p,c,touch),true,1,1,1);
                Check(run,"EXACT_DEVICE_EXCLUDED",RaftProofInputMaskContrast.Describe(p,c,other),true,0,0,0);
                asset.bindingMask=InputBinding.MaskByGroup("Desktop");p.bindingMask=InputBinding.MaskByGroup("Desktop");c.bindingMask=InputBinding.MaskByGroup("Desktop");
                Check(run,"ACTION_MASK_REMAINS",RaftProofInputMaskContrast.Describe(p,c,touch),true,0,0,0);
                p.bindingMask=null;c.bindingMask=null;map.bindingMask=InputBinding.MaskByGroup("Desktop");
                Check(run,"MAP_MASK_REMAINS",RaftProofInputMaskContrast.Describe(p,c,touch),true,0,0,0);
                map.bindingMask=null;
                p.ApplyBindingOverride(0,"<Touchscreen>/primaryTouch/delta");c.ApplyBindingOverride(0,"<Mouse>/rightButton");
                Check(run,"OVERRIDE_PRESERVED",RaftProofInputMaskContrast.Describe(p,c,touch),true,0,0,0);
                p.RemoveBindingOverride(0);c.RemoveBindingOverride(0);
                asset.bindingMask=null;
                Check(run,"NO_ASSET_MASK",RaftProofInputMaskContrast.Describe(p,c,touch),false,0,0,0);
                asset.bindingMask=InputBinding.MaskByGroup("Desktop");p.Disable();
                Check(run,"DISABLED_ORIGINAL",RaftProofInputMaskContrast.Describe(p,c,touch),false,0,0,0);
            }
            finally
            {
                if(asset){asset.Disable();UnityEngine.Object.DestroyImmediate(asset);}
                foreach(var d in new InputDevice[]{touch,other,mouse})if(d!=null&&d.added)InputSystem.RemoveDevice(d);
            }
            Debug.Log("RAFT_MASK_COMPLETE run="+run+" cases=10 authored_devices=true clone_only=true original_game=false");
            EditorApplication.Exit(0);
        }
    }
}
