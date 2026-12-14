// Original diagnostic build copy only. Passive, no input/backend changes.
// Exact module and action references are sampled, not assumed from static census.
// Raw-event counts at this subscriber are not proof of final event handling.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.InputSystem.UI;

namespace RaftIndependentProof
{
    public sealed class RaftProofOriginalTraffic : IDisposable
    {
        sealed class RawRow
        {
            public int count,handled;
        }
        sealed class Counts
        {
            public int devices,raw,handled,rows,point,down,up,other,positive;
            public void Add(RaftProofInputSystemTraffic.Row r)
            {
                if(r==null)return;
                rows++;point+=r.pointPerformed;down+=r.clickNonzero;up+=r.clickZero+r.clickCanceled;
                other+=r.otherControls;
                if(r.rawState>=2 && r.pointPerformed>0 && r.clickNonzero>0 &&
                    r.clickZero+r.clickCanceled>0 && r.otherControls==0)positive++;
            }
            public string Format(string prefix)
            {
                return " "+prefix+"_devices="+devices+" "+prefix+"_raw="+raw+
                    " "+prefix+"_handled="+handled+" "+prefix+"_rows="+rows+
                    " "+prefix+"_point="+point+" "+prefix+"_down="+down+
                    " "+prefix+"_up="+up+" "+prefix+"_other="+other+" "+prefix+"_positive="+positive;
            }
        }
        readonly string run;
        readonly int scene;
        readonly Dictionary<InputDevice,RawRow> raw=new Dictionary<InputDevice,RawRow>();
        EventSystem firstSystem;
        BaseInputModule firstModule;
        RaftProofInputSystemTraffic observer;
        bool identitySeen,identityChanged,observerInvalid,rawSubscribed,rawInvalid,disposed;
        int emitted;
        static string B(bool b){return b?"true":"false";}
        public RaftProofOriginalTraffic(string runId,int menuScene)
        {
            run=runId;scene=menuScene;
            try
            {
                rawSubscribed=true;InputSystem.onEvent+=Raw;
            }
            catch(Exception){rawInvalid=true;}
        }
        void Raw(InputEventPtr e,InputDevice d)
        {
            try
            {
                if(disposed || rawInvalid || !(d is Mouse || d is Touchscreen) ||
                    (!e.IsA<StateEvent>() && !e.IsA<DeltaStateEvent>()))return;
                RawRow r;
                if(!raw.TryGetValue(d,out r))
                {
                    if(raw.Count>=8){rawInvalid=true;return;}
                    r=new RawRow();raw.Add(d,r);
                }
                if(r.count>=65535){rawInvalid=true;return;}
                r.count++;if(e.handled)r.handled++;
            }
            catch(Exception){rawInvalid=true;}
        }
        // Called before the existing source witness records edges.
        // No action is enabled, rebound, replaced, or manually evaluated.
        public void Tick(bool menuReady)
        {
            if(disposed || !menuReady)return;
            try
            {
                var es=EventSystem.current;
                var m=es?es.currentInputModule:null;
                if(!identitySeen)
                {
                    if(!RaftProofModuleProcessAudit.CurrentExact(es,m))return;
                    identitySeen=true;firstSystem=es;firstModule=m;
                    if(m.GetType()==typeof(InputSystemUIInputModule))
                        observer=new RaftProofInputSystemTraffic(es,m);
                }
                else if(!RaftProofModuleProcessAudit.CurrentExact(es,m) ||
                    es!=firstSystem || m!=firstModule)identityChanged=true;
                if(observer!=null && !observer.Valid)observerInvalid=true;
            }
            catch(Exception){identityChanged=true;}
        }
        static string RefState(InputActionReference r)
        {
            if(!r)return "NO_REFERENCE";
            var a=r.action;
            return a==null?"NO_ACTION":a.enabled?"ENABLED":"DISABLED";
        }
        public void Sample(string stage,int seq)
        {
            if(disposed || emitted>=240)return;
            emitted++;
            try
            {
                var es=EventSystem.current;
                var m=es?es.currentInputModule:null;
                bool current=RaftProofModuleProcessAudit.CurrentExact(es,m);
                bool stable=identitySeen && !identityChanged && es==firstSystem && m==firstModule && current;
                bool candidate=m && m.GetType()==typeof(InputSystemUIInputModule);
                var meta=RaftProofModuleProcessAudit.Describe(m?m.GetType():null);
                var ui=candidate?(InputSystemUIInputModule)m:null;
                string p=ui?RefState(ui.point):"NA",c=ui?RefState(ui.leftClick):"NA";
                bool tracking=observer!=null && !observerInvalid && observer.Valid && stable;
                var mouse=new Counts();var touch=new Counts();
                foreach(var d in InputSystem.devices)
                {
                    var q=d is Mouse?mouse:d is Touchscreen?touch:null;
                    if(q==null)continue;
                    q.devices++;
                    if(tracking)q.Add(observer.Snapshot(d));
                }
                foreach(var item in raw)
                {
                    var q=item.Key is Mouse?mouse:touch;
                    q.raw+=item.Value.count;q.handled+=item.Value.handled;
                }
                string association=!m?"NONE":m.gameObject.scene.buildIndex==scene?"MENU_SCENE":"OTHER_SCENE";
                Debug.Log("RAFT_PROOF_TRAFFIC_SAMPLE run="+run+" stage="+stage+" seq="+seq+
                    " frame="+Time.frameCount+" current="+B(current)+" stable="+B(stable)+
                    " candidate="+B(candidate)+" association="+association+" slot="+meta.status+
                    " lineage="+meta.lineage+" module_origin="+meta.moduleOrigin+
                    " process_origin="+meta.processOrigin+" declaration="+meta.declaration+
                    " point_ref="+p+" click_ref="+c+" tracking="+B(tracking)+
                    " raw_valid="+B(rawSubscribed&&!rawInvalid)+mouse.Format("mouse")+touch.Format("touch"));
                // Inspect resolved controls only after the last existing
                // after-input state sample, never before the admitted gesture.
                if(stage=="AFTER" && seq==6 && tracking && rawSubscribed && !rawInvalid)
                {
                    int ordinal=0;
                    foreach(var item in raw)
                        RaftProofOriginalBindingAudit.Sample(run,++ordinal,ui,item.Key,
                            item.Value.count,item.Value.handled,observer.Snapshot(item.Key));
                    Debug.Log("RAFT_PROOF_BINDING_COMPLETE run="+run+" devices="+ordinal);
                    ordinal=0;
                    foreach(var item in raw)
                    {
                        ordinal++;
                        Eligibility(run,ordinal,ui.point?ui.point.action:null,item.Key,true);
                        Eligibility(run,ordinal,ui.leftClick?ui.leftClick.action:null,item.Key,false);
                    }
                    Debug.Log("RAFT_PROOF_ELIGIBILITY_COMPLETE run="+run+" devices="+ordinal);
                    ordinal=0;
                    foreach(var item in raw)
                    {
                        ordinal++;
                        PathResolution(run,ordinal,ui.point?ui.point.action:null,item.Key,true);
                        PathResolution(run,ordinal,ui.leftClick?ui.leftClick.action:null,item.Key,false);
                    }
                    Debug.Log("RAFT_PROOF_PATH_RESOLUTION_COMPLETE run="+run+" devices="+ordinal);
                }
            }
            catch(Exception){Debug.Log("RAFT_PROOF_TRAFFIC_UNAVAILABLE run="+run+" stage="+stage+" seq="+seq);}
        }
        static void Eligibility(string run,int ordinal,InputAction action,InputDevice d,bool point)
        {
            var q=RaftProofMaskEligibility.Describe(action,d,point);
            Debug.Log("RAFT_PROOF_ELIGIBILITY_DEVICE run="+run+" ordinal="+ordinal+" source="+(d is Touchscreen?"TOUCHSCREEN":"MOUSE")+" action="+(point?"POINT":"CLICK")+" status="+q.status+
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
        }
        static void PathResolution(string run,int ordinal,InputAction action,InputDevice d,bool point)
        {
            var q=RaftProofPathResolution.Describe(action,d,point);
            Debug.Log("RAFT_PROOF_PATH_RESOLUTION_DEVICE run="+run+" ordinal="+ordinal+" source="+(d is Touchscreen?"TOUCHSCREEN":"MOUSE")+" action="+(point?"POINT":"CLICK")+" status="+q.status+
                " admitted="+B(q.admitted)+" find_matches_same="+B(q.findMatchesSame)+" find_live_same="+B(q.findLiveSame)+
                " bindings="+q.bindings+" empty="+q.emptyPaths+" overrides="+q.overrides+
                " find_bindings="+q.findBindings+" match_bindings="+q.matchBindings+" find_all="+q.findAll+
                " match_all="+q.matchAll+" find_role="+q.findRole+" match_role="+q.matchRole+
                " find_legacy="+q.findLegacyRole+" match_legacy="+q.matchLegacyRole+
                " find_top="+q.findTopLevelRole+" match_top="+q.matchTopLevelRole+" live_all="+q.liveAll+" live_role="+q.liveRole);
        }
        public void Dispose()
        {
            if(disposed)return;disposed=true;
            if(rawSubscribed)InputSystem.onEvent-=Raw;
            if(observer!=null)observer.Dispose();
            raw.Clear();
        }
    }
}
