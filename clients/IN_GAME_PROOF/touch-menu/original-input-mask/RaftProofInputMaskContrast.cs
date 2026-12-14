// Final-only causal contrast on an independent disabled clone.
// Never changes live asset, action masks, routing, controls or scene.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace RaftIndependentProof
{
    public static class RaftProofInputMaskContrast
    {
        public sealed class Result
        {
            public string status="UNAVAILABLE";
            public bool admitted, originalUnchanged, cloneDisabled, cloneBaselineExact, restoredExact, maskPresent, noControlLoss;
            public int pointA,clickA,pointB,clickB,pointC,clickC;
            public int pointTotalA,clickTotalA,pointTotalB,clickTotalB,pointTotalC,clickTotalC;
        }
        static void Need(bool ok){if(!ok)throw new InvalidOperationException();}
        static bool Eq(string x,string y){return String.Equals(x,y,StringComparison.Ordinal);}
        static bool Contains(List<InputControl> a,InputControl c)
        {
            foreach(var x in a)if(ReferenceEquals(x,c))return true;
            return false;
        }
        static bool Subset(List<InputControl> a,List<InputControl> b)
        {
            foreach(var x in a)if(!Contains(b,x))return false;
            return true;
        }
        static bool Same(List<InputControl> a,List<InputControl> b)
        {return a.Count==b.Count && Subset(a,b)&&Subset(b,a);}
        static List<InputControl> Controls(InputAction a)
        {
            var controls=a.controls;Need(controls.Count<=512);
            var r=new List<InputControl>(controls.Count);
            foreach(var c in controls){Need(c!=null && !Contains(r,c));r.Add(c);}
            return r;
        }
        static int Exact(List<InputControl> controls,InputDevice d,bool point)
        {
            int count=0;
            foreach(var c in controls)
            {
                if(!ReferenceEquals(c.device,d))continue;
                bool ok=false;
                var m=d as Mouse;var t=d as Touchscreen;
                if(m!=null)ok=point?c==m.position:c==m.leftButton;
                if(t!=null)
                {
                    var primary=t.primaryTouch;
                    ok=primary!=null && (point?c==primary.position:c==primary.press);
                    foreach(var touch in t.touches)
                        if(touch!=null && (point?c==touch.position:c==touch.press))ok=true;
                }
                if(ok)count++;
            }
            return count;
        }
        static bool Disabled(InputActionAsset asset)
        {
            foreach(var map in asset.actionMaps)
                foreach(var a in map.actions)if(a.enabled)return false;
            return true;
        }
        static bool SameDevices(UnityEngine.InputSystem.Utilities.ReadOnlyArray<InputDevice>? a,
            UnityEngine.InputSystem.Utilities.ReadOnlyArray<InputDevice>? b)
        {
            if(a.HasValue!=b.HasValue)return false;
            if(!a.HasValue)return true;
            if(a.Value.Count!=b.Value.Count)return false;
            for(int i=0;i<a.Value.Count;i++)if(!ReferenceEquals(a.Value[i],b.Value[i]))return false;
            return true;
        }
        static bool BindingEqual(InputBinding a,InputBinding b)
        {
            return a.id==b.id && Eq(a.name,b.name) && Eq(a.action,b.action) &&
                Eq(a.path,b.path) && Eq(a.groups,b.groups) && Eq(a.interactions,b.interactions) &&
                Eq(a.processors,b.processors) && a.isComposite==b.isComposite &&
                a.isPartOfComposite==b.isPartOfComposite &&
                Eq(a.overridePath,b.overridePath) && Eq(a.overrideInteractions,b.overrideInteractions) &&
                Eq(a.overrideProcessors,b.overrideProcessors) &&
                Eq(a.effectivePath,b.effectivePath) && Eq(a.effectiveInteractions,b.effectiveInteractions) &&
                Eq(a.effectiveProcessors,b.effectiveProcessors);
        }
        static bool CopyRuntime(InputActionAsset source,InputActionAsset copy,InputAction point,InputAction click,
            out InputAction cp,out InputAction cc)
        {
            cp=cc=null;
            if(ReferenceEquals(source,copy)||!Disabled(copy)||source.actionMaps.Count!=copy.actionMaps.Count)return false;
            copy.bindingMask=source.bindingMask;copy.devices=source.devices;
            if(!Nullable.Equals(copy.bindingMask,source.bindingMask)||!SameDevices(copy.devices,source.devices))return false;
            int count=0,bindings=0;
            for(int i=0;i<source.actionMaps.Count;i++)
            {
                var sm=source.actionMaps[i];var cm=copy.actionMaps[i];
                if(sm.id!=cm.id||!Eq(sm.name,cm.name)||sm.actions.Count!=cm.actions.Count)return false;
                cm.bindingMask=sm.bindingMask;cm.devices=sm.devices;
                if(!Nullable.Equals(cm.bindingMask,sm.bindingMask)||!SameDevices(cm.devices,sm.devices))return false;
                for(int j=0;j<sm.actions.Count;j++)
                {
                    var sa=sm.actions[j];var ca=cm.actions[j];
                    if(++count>512||sa.id!=ca.id||!Eq(sa.name,ca.name)||sa.type!=ca.type||
                        sa.bindings.Count!=ca.bindings.Count||ca.enabled)return false;
                    if(ReferenceEquals(sa,point))cp=ca;
                    if(ReferenceEquals(sa,click))cc=ca;
                    ca.bindingMask=sa.bindingMask;
                    if(!Nullable.Equals(ca.bindingMask,sa.bindingMask))return false;
                    for(int k=0;k<sa.bindings.Count;k++)
                    {
                        if(++bindings>4096)return false;
                        var b=sa.bindings[k];
                        if(b.overridePath!=null||b.overrideInteractions!=null||b.overrideProcessors!=null)
                            ca.ApplyBindingOverride(k,new InputBinding{overridePath=b.overridePath,
                                overrideInteractions=b.overrideInteractions,overrideProcessors=b.overrideProcessors});
                        if(!BindingEqual(b,ca.bindings[k]))return false;
                    }
                }
            }
            return cp!=null&&cc!=null&&Disabled(copy);
        }
        public static Result Describe(InputAction point,InputAction click,InputDevice device)
        {
            var q=new Result();InputActionAsset clone=null;
            try
            {
                var asset=point?.actionMap?.asset;
                if(!asset||click==null||ReferenceEquals(point,click)||click.actionMap?.asset!=asset||
                    !point.enabled||!click.enabled||device==null||!device.added||!device.enabled||
                    !(device is Touchscreen||device is Mouse))
                {q.status="NOT_EXACT_SOURCE";return q;}
                var mask=asset.bindingMask;q.maskPresent=mask.HasValue;
                if(!mask.HasValue){q.status="NO_ASSET_MASK";return q;}
                if(asset.actionMaps.Count>64){q.status="BOUND";return q;}
                string json=asset.ToJson();
                if(String.IsNullOrEmpty(json)||json.Length>2097152){q.status="BOUND";return q;}
                var liveP=Controls(point);var liveC=Controls(click);
                clone=InputActionAsset.FromJson(json);
                InputAction cp,cc;
                if(!clone||ReferenceEquals(clone,asset)||!Eq(clone.ToJson(),json)||
                    !CopyRuntime(asset,clone,point,click,out cp,out cc))
                {q.status="CLONE_NOT_EQUIVALENT";return q;}
                var pa=Controls(cp);var ca=Controls(cc);
                q.cloneBaselineExact=Same(pa,liveP)&&Same(ca,liveC);
                if(!q.cloneBaselineExact){q.status="BASELINE_MISMATCH";return q;}
                q.pointA=Exact(pa,device,true);q.clickA=Exact(ca,device,false);
                q.pointTotalA=pa.Count;q.clickTotalA=ca.Count;
                clone.bindingMask=null;
                var pb=Controls(cp);var cb=Controls(cc);
                q.pointB=Exact(pb,device,true);q.clickB=Exact(cb,device,false);
                q.pointTotalB=pb.Count;q.clickTotalB=cb.Count;
                q.noControlLoss=Subset(pa,pb)&&Subset(ca,cb);
                clone.bindingMask=mask;
                var pc=Controls(cp);var c=Controls(cc);
                q.pointC=Exact(pc,device,true);q.clickC=Exact(c,device,false);
                q.pointTotalC=pc.Count;q.clickTotalC=c.Count;
                q.restoredExact=Same(pa,pc)&&Same(ca,c);
                q.cloneDisabled=Disabled(clone);
                q.originalUnchanged=point.enabled&&click.enabled&&point.actionMap.asset==asset&&click.actionMap.asset==asset&&
                    Nullable.Equals(asset.bindingMask,mask)&&Eq(asset.ToJson(),json)&&
                    Same(liveP,Controls(point))&&Same(liveC,Controls(click));
                q.admitted=q.cloneDisabled&&q.cloneBaselineExact&&q.restoredExact&&q.originalUnchanged;
                q.status=q.admitted?"OBSERVED":"CONTRAST_UNADMITTED";
                return q;
            }
            catch(Exception){q.status="UNAVAILABLE";q.admitted=false;return q;}
            finally{if(clone)UnityEngine.Object.DestroyImmediate(clone);}
        }
    }
}
