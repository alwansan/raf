// Read-only input-module lineage and inherited pointer-cache observation.
// No module changes, input injection, handler invocation or pointer mutation.
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;
using UnityEngine.EventSystems;

namespace RaftIndependentProof
{
    public static class RaftProofPointerLineage
    {
        static string B(bool v) { return v?"true":"false"; }
        static bool IsTouch(Type t)
        {
            return t!=null && t.FullName=="UnityEngine.EventSystems.TouchInputModule" &&
                t.Assembly==typeof(PointerInputModule).Assembly;
        }
        static string Kind(Type t)
        {
            if(t==typeof(StandaloneInputModule))return "EXACT_STANDALONE";
            if(typeof(StandaloneInputModule).IsAssignableFrom(t))return "DERIVED_STANDALONE";
            if(IsTouch(t))return "EXACT_TOUCH";
            for(var parent=t.BaseType;parent!=null;parent=parent.BaseType)
                if(IsTouch(parent))return "DERIVED_TOUCH";
            return typeof(PointerInputModule).IsAssignableFrom(t)?"DERIVED_POINTER":"OTHER_BASE";
        }
        static string Origin(Type t)
        {
            if(t==null)return "UNKNOWN";
            if(t.Assembly==typeof(PointerInputModule).Assembly)return "UGUI";
            if(t.Assembly==typeof(RaftProofPointerLineage).Assembly)return "PLAYER_SCRIPT";
            return "OTHER_ASSEMBLY";
        }
        static bool ExactHandler(GameObject g,GameObject target)
        {
            return g && target &&
                ExecuteEvents.GetEventHandler<IPointerClickHandler>(g)==target &&
                ExecuteEvents.GetEventHandler<IPointerDownHandler>(g)==target;
        }
        public static void Observe(string run,string stage,EventSystem system,
            BaseInputModule module,int finger,GameObject target)
        {
            try
            {
                if(!system || !module || !target || EventSystem.current!=system ||
                    system.currentInputModule!=module || !module.isActiveAndEnabled ||
                    !system.isActiveAndEnabled)throw new InvalidOperationException();
                var t=module.GetType();
                string kind=Kind(t),origin=Origin(t),implementation="UNKNOWN";
                try
                {
                    var process=t.GetMethod("Process",BindingFlags.Instance|BindingFlags.Public,
                        null,Type.EmptyTypes,null);
                    if(process!=null && process.ReturnType==typeof(void))
                        implementation=Origin(process.DeclaringType);
                }
                catch(Exception) {}
                string cache="UNSUPPORTED";
                int count=0;
                bool present=false,left=false,eligible=false,dragging=false,
                    press=false,raw=false,hit=false,enter=false,drag=false;
                if(typeof(PointerInputModule).IsAssignableFrom(t))
                {
                    cache="FIELD_UNAVAILABLE";
                    var field=typeof(PointerInputModule).GetField("m_PointerData",
                        BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.DeclaredOnly);
                    if(field!=null && field.DeclaringType==typeof(PointerInputModule) &&
                        field.FieldType==typeof(Dictionary<int,PointerEventData>))
                    {
                        cache="READ_FAILED";
                        Dictionary<int,PointerEventData> data=null;
                        bool read=false;
                        try { data=field.GetValue(module) as Dictionary<int,PointerEventData>;read=true; }
                        catch(Exception) {}
                        if(read)
                        {
                            cache=data==null?"NULL":data.Count>64?"BOUND":"READABLE";
                            if(cache=="READABLE")
                            {
                                count=data.Count;
                                PointerEventData p;
                                if(data.TryGetValue(finger,out p))
                                {
                                    if(p==null || p.pointerId!=finger)throw new InvalidOperationException();
                                    present=true;left=p.button==PointerEventData.InputButton.Left;
                                    eligible=p.eligibleForClick;dragging=p.dragging;
                                    press=p.pointerPress==target;
                                    raw=ExactHandler(p.rawPointerPress,target);
                                    hit=ExactHandler(p.pointerCurrentRaycast.gameObject,target);
                                    enter=ExactHandler(p.pointerEnter,target);
                                    drag=p.pointerDrag!=null;
                                }
                            }
                        }
                    }
                }
                Debug.Log("RAFT_PROOF_POINTER_LINEAGE_STATE run="+run+" stage="+stage+
                    " lineage="+kind+" origin="+origin+" process_origin="+implementation+
                    " cache_state="+cache+" count="+count+" present="+B(present)+
                    " left="+B(left)+" eligible="+B(eligible)+" dragging="+B(dragging)+
                    " press_exact="+B(press)+" raw_exact="+B(raw)+" hit_exact="+B(hit)+
                    " enter_exact="+B(enter)+" drag_target="+B(drag)+
                    " selected_exact="+B(system.currentSelectedGameObject==target));
            }
            catch(Exception)
            {
                Debug.Log("RAFT_PROOF_POINTER_LINEAGE_UNAVAILABLE run="+run+" stage="+stage);
            }
        }
    }
}
