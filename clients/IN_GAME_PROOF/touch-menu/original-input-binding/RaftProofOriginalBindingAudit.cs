// Final post-input metadata only. Do not force binding resolution before the
// ordinary gesture; action.controls may lazily resolve bindings.
using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;

namespace RaftIndependentProof
{
    public static class RaftProofOriginalBindingAudit
    {
        static string B(bool v){return v?"true":"false";}
        static string DeviceScope(UnityEngine.InputSystem.Utilities.ReadOnlyArray<InputDevice>? scope,InputDevice d)
        {
            if(!scope.HasValue)return "UNRESTRICTED";
            foreach(var x in scope.Value)if(ReferenceEquals(x,d))return "INCLUDED";
            return "EXCLUDED";
        }
        internal static string Scope(InputActionReference r,InputDevice d)
        {
            if(!r || r.action==null)return " map=NA asset=NA action_mask=false map_mask=false asset_mask=false";
            var a=r.action;var m=a.actionMap;var asset=m==null?null:m.asset;
            return " map="+(m==null?"NA":DeviceScope(m.devices,d))+
                " asset="+(asset==null?"NA":DeviceScope(asset.devices,d))+
                " action_mask="+B(a.bindingMask.HasValue)+
                " map_mask="+B(m!=null && m.bindingMask.HasValue)+
                " asset_mask="+B(asset && asset.bindingMask.HasValue);
        }
        public static void Sample(string run,int ordinal,InputSystemUIInputModule ui,InputDevice device,
            int earlyRaw,int earlyHandled,RaftProofInputSystemTraffic.Row late)
        {
            // The caller admits an exact live module and the same event-device
            // object. No names, IDs, values, paths, positions or masks exported.
            try
            {
                string source=device is Mouse?"MOUSE":device is Touchscreen?"TOUCHSCREEN":"UNKNOWN";
                if(ordinal<1 || ordinal>8 || earlyRaw<1 || source=="UNKNOWN")throw new InvalidOperationException();
                foreach(bool point in new[]{true,false})
                {
                    var r=point?ui.point:ui.leftClick;
                    var q=RaftProofInputSystemActionAudit.Describe(r,device,point);
                    Debug.Log("RAFT_PROOF_BINDING_DEVICE run="+run+" ordinal="+ordinal+
                        " source="+source+" action="+(point?"POINT":"CLICK")+
                        " added="+B(device.added)+" enabled="+B(device.enabled)+
                        " native="+B(device.native)+" early_raw="+earlyRaw+
                        " early_handled="+earlyHandled+" late_row="+B(late!=null)+
                        " late_raw="+(late==null?0:late.rawState)+
                        " late_handled="+(late==null?0:late.rawHandledAtObservation)+
                        " status="+q.status+" kind="+q.kind+" action_enabled="+B(q.enabled)+
                        " bindings="+q.bindings+" controls="+q.controls+
                        " source_controls="+q.sourceControls+" exact_controls="+q.exactControls+
                        " active_exact="+B(q.activeExact)+Scope(r,device));
                }
            }
            catch(Exception){Debug.Log("RAFT_PROOF_BINDING_UNAVAILABLE run="+run+" ordinal="+ordinal);}
        }
    }
}
