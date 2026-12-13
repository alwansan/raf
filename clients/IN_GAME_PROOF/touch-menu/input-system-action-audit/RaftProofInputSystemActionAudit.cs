// Read-only action metadata for the exact Input System UI module candidate.
// Resolved control identity is NOT event delivery, action actuation, or dispatch.
// Reading controls can resolve bindings lazily. Validate in authored fixtures first.
using System;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.InputSystem.UI;

namespace RaftIndependentProof
{
    public static class RaftProofInputSystemActionAudit
    {
        public sealed class Result
        {
            public string status="UNAVAILABLE",source="UNKNOWN",kind="UNKNOWN";
            public bool enabled,activeExact;
            public int bindings,controls,sourceControls,exactControls;
        }
        static bool Exact(InputControl c,InputDevice device,bool point)
        {
            if(c==null || c.device!=device)return false;
            var mouse=device as Mouse;
            if(mouse!=null)return point?c==mouse.position:c==mouse.leftButton;
            var screen=device as Touchscreen;
            if(screen==null)return false;
            var primary=screen.primaryTouch;
            if(primary!=null && (point?c==primary.position:c==primary.press))return true;
            foreach(var touch in screen.touches)
                if(touch!=null && (point?c==touch.position:c==touch.press))return true;
            return false;
        }
        public static Result Describe(InputActionReference reference,InputDevice source,bool point)
        {
            var q=new Result();
            try
            {
                q.source=source is Mouse?"MOUSE":source is Touchscreen?"TOUCHSCREEN":"UNKNOWN";
                if(source==null || !source.added || q.source=="UNKNOWN")
                {q.status="SOURCE_UNAVAILABLE";return q;}
                if(!reference){q.status="NO_REFERENCE";return q;}
                var a=reference.action;
                if(a==null){q.status="NO_ACTION";return q;}
                q.kind=a.type==InputActionType.Button?"BUTTON":a.type==InputActionType.Value?"VALUE":
                    a.type==InputActionType.PassThrough?"PASS_THROUGH":"UNKNOWN";
                q.enabled=a.enabled;
                q.bindings=a.bindings.Count;
                var controls=a.controls;
                q.controls=controls.Count;
                if(q.bindings>256 || q.controls>256)
                {q.bindings=q.controls=0;q.status="BOUND";return q;}
                foreach(var c in controls)
                {
                    if(c==null || c.device!=source)continue;
                    q.sourceControls++;
                    if(Exact(c,source,point))q.exactControls++;
                }
                q.activeExact=Exact(a.activeControl,source,point);
                q.status="OBSERVED";return q;
            }
            catch(Exception){q.status="UNAVAILABLE";return q;}
        }
        public static Result DescribeModule(InputSystemUIInputModule module,InputDevice source,bool point)
        {
            if(!module)return new Result{status="NO_MODULE"};
            return Describe(point?module.point:module.leftClick,source,point);
        }
    }
}
