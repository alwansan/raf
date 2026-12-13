#!/usr/bin/env python3
"""Original passive source contrast. An observed negative is not a repair."""
import re
from collections import Counter
import sys
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from menu_progression_receipt import FIELDS,COUNTS,state_valid
P="RAFT_PROOF_SOURCE_"
R="RAFT_PROOF_RECEIVER_"
STATE=re.compile(P+r"STATE run=([0-9]+-[0-9]+) kind=(IDLE|BASE|AFTER) seq=([0-9]{1,4})"+
    "".join(" "+k+r"=(true|false)" for k in FIELDS)+"".join(" "+k+r"=([0-9]{1,4})" for k in COUNTS))
EDGE=re.compile(P+r"EDGE mode=(TOUCH|MOUSE) phase=(DOWN|UP) hit=(true|false) touches=([01]) frame=([0-9]{1,9}) run=([0-9]+-[0-9]+)")
ENTRY=re.compile(R+r"ENTRY run=([0-9]+-[0-9]+) count=([0-9]{1,2}) exact_argument=(true|false) phase=([012])")
OTHER=re.compile(R+r"OTHER run=([0-9]+-[0-9]+) count=([0-9]{1,2})")
FATAL=re.compile(r"\b(?:FATAL EXCEPTION|Fatal signal [0-9]+)\b")

def parse(log,run,pid):
    ready=receiver_ready=fatal=0
    rejects=Counter()
    idle=[];base=None;after=[];edges=[];entries=[];others=[]
    def reject(reason):rejects[reason]+=1
    for i,l in enumerate(log.splitlines()):
        m=LINE.fullmatch(l)
        if not m or type(pid) is not int or pid<=0 or int(m[1])!=pid:continue
        v=m[3].strip()
        if FATAL.search(v):fatal+=1
        if m[2].strip()!="Unity":continue
        if v.startswith(P):
            if v==P+"READY run="+run:
                if ready or idle or base or edges or after:reject("source_ready_order")
                ready+=1;continue
            if ready!=1:reject("source_not_ready");continue
            if v==P+"UNAVAILABLE run="+run:reject("source_unavailable");continue
            a=STATE.fullmatch(v);e=EDGE.fullmatch(v)
            if a and a[1]==run:
                _,kind,seq,*values=a.groups();seq=int(seq)
                q=dict(zip(FIELDS,(x=="true" for x in values[:len(FIELDS)])))
                q.update(zip(COUNTS,map(int,values[len(FIELDS):])))
                if not state_valid(q):reject("state_values");continue
                if kind=="IDLE":
                    if seq==0 and base is None and not edges and not after and q["added"]==q["removed"]==0 and len(idle)<211:
                        idle.append(q)
                    else:reject("idle_order_or_bound")
                elif kind=="BASE":
                    if seq==0 and base is None and not edges and not after and q["added"]==q["removed"]==0:
                        base=q
                    else:reject("baseline_order_or_counts")
                elif base is None:reject("after_without_baseline")
                elif not any(x["phase"]=="UP" for x in edges):reject("after_without_admitted_up")
                elif seq!=len(after)+1 or seq>6:reject("after_sequence")
                elif q["removed"]>base["selectable"] or q["added"]>q["selectable"] or base["selectable"]-q["removed"]+q["added"]!=q["selectable"]:
                    reject("after_counts")
                else:after.append(q)
            elif e and e[6]==run:
                mode,phase,hit,touches,frame,_=e.groups()
                prev=[x for x in edges if x["mode"]==mode]
                frame=int(frame)
                if base is None:reject("edge_without_baseline");continue
                if len(edges)>=4:reject("edge_bound");continue
                if phase=="DOWN" and prev:reject("duplicate_down");continue
                if phase=="UP":
                    if len(prev)!=1 or prev[0]["phase"]!="DOWN":
                        reject("up_without_unique_down");continue
                    if frame<prev[0]["frame"]:
                        reject("up_frame_regression");continue
                    # Legacy Input can report GetMouseButtonDown and Up in a
                    # single Update. The witness reads DOWN then UP in fixed
                    # code order, not chronological OS delivery order.
                    # Retain both flags but never promote co-observation to
                    # distinct-frame phase or after-release proof.
                    if frame==prev[0]["frame"] and mode=="TOUCH":
                        reject("touch_same_frame");continue
                if edges and frame<edges[-1]["frame"]:
                    reject("global_frame_regression");continue
                edges.append(dict(mode=mode,phase=phase,hit=hit=="true",touches=int(touches),frame=frame,index=i))
            elif a or e:reject("source_wrong_run")
            else:reject("source_unknown_shape")
        elif v.startswith(R):
            if v==R+"READY run="+run:
                receiver_ready+=1
                if receiver_ready!=1 or entries or others:reject("receiver_ready_order")
            elif v in (R+"BEGIN run="+run,R+"END run="+run):
                if receiver_ready!=1:reject("receiver_phase_without_ready")
            elif (e:=ENTRY.fullmatch(v)) and e[1]==run and receiver_ready==1 and int(e[2])==len(entries)+1 and len(entries)<8:
                entries.append(dict(count=int(e[2]),exact=e[3]=="true",phase=int(e[4]),index=i))
            elif (e:=OTHER.fullmatch(v)) and e[1]==run and receiver_ready==1 and int(e[2])==len(others)+1 and len(others)<8:
                others.append(i)
            else:reject("receiver_shape_or_sequence")
    return dict(ready=ready,receiver_ready=receiver_ready,bad=sum(rejects.values()),rejection_counts=dict(sorted(rejects.items())),
        fatal=fatal,idle=idle,base=base,after=after,edges=edges,entries=entries,others=others)

def pre_gate(log,run,pid):
    q=parse(log,run,pid)
    idle=q["idle"][-1] if q["idle"] else None
    return bool(q["ready"]==q["receiver_ready"]==1 and not(q["bad"] or q["fatal"] or q["base"] or q["edges"] or q["entries"] or q["others"] or q["after"])
        and idle and all(idle[k] for k in ("menu_loaded","menu_active","route_alive","route_active","route_interactable","receiver_active","argument_alive")))

def audit(full,prefix,run,pid,case,history,dispatch,source,scene):
    pre=parse(prefix,run,pid)
    q=parse(full,run,pid)
    prefix_ok=bool(full.startswith(prefix) and pre_gate(prefix,run,pid))
    history_ok=bool(history.get("original_history_admitted") and history.get("pre_dispatch_collector_bytes_exact") and history.get("pre_dispatch_admitted_prefix_exact"))
    transport=bool(dispatch.get("dispatch_attempts")==1 and dispatch.get("tap_transport_success") and source.get("instrumentation_transport_verified") and source.get("android_recent_source_exact") and source.get("trial")==case)
    admitted=bool(history_ok and prefix_ok and transport and q["ready"]==q["receiver_ready"]==1 and not(q["bad"] or q["fatal"]))
    e=q["edges"];mode=case.upper()
    exact=[x for x in e if x["mode"]==mode]
    touch=[x for x in e if x["mode"]=="TOUCH"]
    mouse=[x for x in e if x["mode"]=="MOUSE"]
    paired=bool(admitted and len(exact)==2 and [x["phase"] for x in exact]==["DOWN","UP"] and all(x["hit"] and x["touches"]==(1 if case=="touch" else 0) for x in exact) and (case!="mouse" or not touch))
    coobserved=bool(paired and case=="mouse" and exact[0]["frame"]==exact[1]["frame"])
    phases=bool(paired and exact[1]["frame"]>exact[0]["frame"])
    entries=q["entries"]
    exact_entries=[x for x in entries if x["exact"]]
    after_flags=bool(paired and len(entries)==len(exact_entries)==1 and exact_entries[0]["index"]>exact[1]["index"] and exact_entries[0]["phase"]==(2 if case=="touch" else 0))
    after_release=bool(phases and after_flags)
    base=q["base"];after=q["after"]
    changed=bool(admitted and base and any(x!=base for x in after))
    scene_changed=bool(admitted and base and any(x["menu_loaded"]!=base["menu_loaded"] or x["menu_active"]!=base["menu_active"] for x in after))
    return dict(run_id=run,trial=case,original_game=True,fixture_only=False,source_witness_admitted=admitted,
        pre_source_prefix_admitted=prefix_ok,continuous_history_admitted=history_ok,android_source_transport_admitted=transport,
        ready_count=q["ready"],receiver_ready_count=q["receiver_ready"],malformed_count=q["bad"],fatal_count=q["fatal"],
        rejection_counts=q["rejection_counts"],pre_rejection_counts=pre["rejection_counts"],
        expected_unity_phases=phases,exact_unity_edge_pair_observed=paired,
        unity_mouse_same_frame_edges=coobserved,unity_mouse_distinct_frame_edges=bool(case=="mouse" and phases),
        unity_touch_edges=len(touch),unity_mouse_edges=len(mouse),
        unity_mouse_without_touch=bool(case=="mouse" and phases),
        edges=[{k:v for k,v in x.items() if k!="index"} for x in e] if admitted else [],
        receiver_entries=len(entries),exact_receiver_entries=len(exact_entries),other_receiver_entries=len(q["others"]),
        exact_receiver_entry_observed=bool(admitted and exact_entries),exact_receiver_after_release=after_release,
        exact_receiver_after_observed_edge_flags=after_flags,
        baseline=base if admitted else None,pre_idle=pre["idle"][-1] if history_ok and prefix_ok and pre["idle"] else None,
        after=after if admitted else [],after_samples=len(after) if admitted else 0,
        ui_state_changed=changed,menu_scene_state_changed=scene_changed,
        target_scene_observed=bool(admitted and scene.get("admitted") and scene.get("target_scene_seen")),
        target_vulkan_observed=bool(admitted and scene.get("vulkan_observed")),
        world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False,
        physical_device_tested=False,original_menu_handler_executed=bool(admitted and exact_entries))

def self_test():
    run="123-1";p=321
    def row(v):return "12-11 00:00:00.001 321 322 I Unity : "+v+"\n"
    def state(kind,n=0,active=False,count=12,added=0):
        return row(P+"STATE run="+run+" kind="+kind+" seq="+str(n)+
            " menu_loaded=true menu_active=true route_alive=true route_active=true route_interactable=true argument_alive=true argument_active="+str(active).lower()+" receiver_active=true selectable="+str(count)+" buttons="+str(count)+" input_fields=0 added="+str(added)+" removed=0")
    def edge(mode,phase,frame,touches):
        return row(P+"EDGE mode="+mode+" phase="+phase+" hit=true touches="+str(touches)+" frame="+str(frame)+" run="+run)
    pre=row(P+"READY run="+run)+row(R+"READY run="+run)+state("IDLE")
    touch=pre+state("BASE")+edge("TOUCH","DOWN",20,1)+edge("MOUSE","DOWN",20,1)+edge("TOUCH","UP",23,1)+edge("MOUSE","UP",23,1)+state("AFTER",1)
    mouse=pre+state("BASE")+edge("MOUSE","DOWN",20,0)+edge("MOUSE","UP",23,0)+row(R+"ENTRY run="+run+" count=1 exact_argument=true phase=0")+state("AFTER",1,True,14,2)
    history=dict(original_history_admitted=True,pre_dispatch_collector_bytes_exact=True,pre_dispatch_admitted_prefix_exact=True)
    disp=dict(dispatch_attempts=1,tap_transport_success=True)
    def check(log,case="mouse",prefix=pre,h=history,d=disp,s=None):
        return audit(log,prefix,run,p,case,h,d,s or dict(trial=case,instrumentation_transport_verified=True,android_recent_source_exact=True),dict(admitted=True,vulkan_observed=True,target_scene_seen=False))
    t=check(touch,"touch");m=check(mouse)
    assert t["source_witness_admitted"] and t["expected_unity_phases"] and not t["exact_receiver_entry_observed"] and not t["ui_state_changed"]
    assert m["source_witness_admitted"] and m["unity_mouse_without_touch"] and m["exact_receiver_after_release"] and m["ui_state_changed"]
    assert not check(mouse.replace("touches=0","touches=1"))["expected_unity_phases"]
    same=check(mouse.replace("frame=23","frame=20"))
    assert same["source_witness_admitted"] and same["unity_mouse_same_frame_edges"] and same["exact_unity_edge_pair_observed"]
    assert not same["expected_unity_phases"] and not same["unity_mouse_without_touch"] and not same["exact_receiver_after_release"]
    assert same["exact_receiver_after_observed_edge_flags"] and same["ui_state_changed"]
    # Recreate the old parser's 1 rejected UP + 6 rejected AFTER pattern
    # with entirely authored logs; never claim that the original did this.
    coalesced=pre+state("BASE")+edge("MOUSE","DOWN",20,0)+edge("MOUSE","UP",20,0)+"".join(state("AFTER",i) for i in range(1,7))
    cq=check(coalesced)
    assert cq["source_witness_admitted"] and cq["unity_mouse_same_frame_edges"] and cq["after_samples"]==6 and not cq["ui_state_changed"] and not cq["exact_receiver_entry_observed"]
    assert not cq["rejection_counts"] and not cq["expected_unity_phases"]
    reg=check(mouse.replace("frame=23","frame=19"))
    assert not reg["source_witness_admitted"] and reg["rejection_counts"]=={"after_without_admitted_up":1,"up_frame_regression":1}
    tsame=check(touch.replace("frame=23","frame=20"),"touch")
    assert not tsame["source_witness_admitted"] and tsame["rejection_counts"]["touch_same_frame"]==1
    missing=check(coalesced.replace(edge("MOUSE","UP",20,0),""))
    assert not missing["source_witness_admitted"] and missing["rejection_counts"]=={"after_without_admitted_up":6}
    assert missing["pre_idle"] is not None and missing["baseline"] is None and not missing["edges"]
    dupe=check(mouse.replace(edge("MOUSE","DOWN",20,0),edge("MOUSE","DOWN",20,0)*2))
    assert not dupe["source_witness_admitted"] and dupe["rejection_counts"]["duplicate_down"]==1
    assert not check(mouse.replace("seq=1","seq=2"))["source_witness_admitted"]
    assert check(mouse.replace("seq=1","seq=2"))["rejection_counts"]["after_sequence"]==1
    assert not check(mouse.replace("hit=true","hit=false"))["expected_unity_phases"]
    assert not check(mouse.replace("phase=0\n","phase=2\n"))["exact_receiver_after_release"]
    assert not check(mouse.replace("exact_argument=true","exact_argument=false"))["exact_receiver_entry_observed"]
    assert not check(mouse,prefix=pre+state("BASE"))["source_witness_admitted"]
    assert not check(mouse,h=dict(history,original_history_admitted=False))["source_witness_admitted"]
    assert not check(mouse,d=dict(disp,dispatch_attempts=2))["source_witness_admitted"]
    assert not check(mouse,s=dict(trial="touch",instrumentation_transport_verified=True,android_recent_source_exact=True))["source_witness_admitted"]
    assert not check(mouse+row(P+"UNAVAILABLE run="+run))["source_witness_admitted"]
    assert not check(mouse.replace("run=123-1","run=123-2"))["source_witness_admitted"]
    assert not check(mouse.replace("selectable=14","selectable=13"))["source_witness_admitted"]
    assert not check(mouse.replace("321 322","322 322"))["source_witness_admitted"]
    assert check(pre)["source_witness_admitted"] and not check(pre)["expected_unity_phases"]
    assert not check(mouse)["white_mesh_repair_verified"]
    print("RAFT_ORIGINAL_SOURCE_GATE_SELF_TEST cases=23")

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
