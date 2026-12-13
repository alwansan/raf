#!/usr/bin/env python3
"""Original passive source contrast. An observed negative is not a repair."""
import re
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
    ready=receiver_ready=bad=fatal=0
    idle=[];base=None;after=[];edges=[];entries=[];others=[]
    for i,l in enumerate(log.splitlines()):
        m=LINE.fullmatch(l)
        if not m or int(m[1])!=pid:continue
        v=m[3].strip()
        if FATAL.search(v):fatal+=1
        if m[2].strip()!="Unity":continue
        if v.startswith(P):
            if v==P+"READY run="+run:
                if ready or idle or base or edges or after:bad+=1
                ready+=1;continue
            if ready!=1:bad+=1;continue
            a=STATE.fullmatch(v);e=EDGE.fullmatch(v)
            if a and a[1]==run:
                _,kind,seq,*values=a.groups();seq=int(seq)
                q=dict(zip(FIELDS,(x=="true" for x in values[:len(FIELDS)])))
                q.update(zip(COUNTS,map(int,values[len(FIELDS):])))
                if not state_valid(q):bad+=1;continue
                if kind=="IDLE" and seq==0 and base is None and not edges and not after and q["added"]==q["removed"]==0 and len(idle)<211:
                    idle.append(q)
                elif kind=="BASE" and seq==0 and base is None and not edges and not after and q["added"]==q["removed"]==0:
                    base=q
                elif kind=="AFTER" and base is not None and any(x["phase"]=="UP" for x in edges) and seq==len(after)+1 and seq<=6 and q["removed"]<=base["selectable"] and q["added"]<=q["selectable"] and base["selectable"]-q["removed"]+q["added"]==q["selectable"]:
                    after.append(q)
                else:bad+=1
            elif e and e[6]==run:
                mode,phase,hit,touches,frame,_=e.groups()
                prev=[x for x in edges if x["mode"]==mode]
                frame=int(frame)
                if base is None or len(edges)>=4 or (phase=="DOWN" and prev) or (phase=="UP" and (len(prev)!=1 or prev[0]["phase"]!="DOWN" or frame<=prev[0]["frame"])) or (edges and frame<edges[-1]["frame"]):
                    bad+=1;continue
                edges.append(dict(mode=mode,phase=phase,hit=hit=="true",touches=int(touches),frame=frame,index=i))
            else:bad+=1
        elif v.startswith(R):
            if v==R+"READY run="+run:
                receiver_ready+=1
                if receiver_ready!=1 or entries or others:bad+=1
            elif v in (R+"BEGIN run="+run,R+"END run="+run):
                if receiver_ready!=1:bad+=1
            elif (e:=ENTRY.fullmatch(v)) and e[1]==run and receiver_ready==1 and int(e[2])==len(entries)+1 and len(entries)<8:
                entries.append(dict(count=int(e[2]),exact=e[3]=="true",phase=int(e[4]),index=i))
            elif (e:=OTHER.fullmatch(v)) and e[1]==run and receiver_ready==1 and int(e[2])==len(others)+1 and len(others)<8:
                others.append(i)
            else:bad+=1
    return dict(ready=ready,receiver_ready=receiver_ready,bad=bad,fatal=fatal,idle=idle,base=base,after=after,edges=edges,entries=entries,others=others)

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
    phases=bool(admitted and len(exact)==2 and [x["phase"] for x in exact]==["DOWN","UP"] and all(x["hit"] and x["touches"]==(1 if case=="touch" else 0) for x in exact) and (case!="mouse" or not touch))
    entries=q["entries"]
    exact_entries=[x for x in entries if x["exact"]]
    after_release=bool(phases and len(entries)==len(exact_entries)==1 and exact_entries[0]["index"]>exact[1]["index"] and exact_entries[0]["phase"]==(2 if case=="touch" else 0))
    base=q["base"];after=q["after"]
    changed=bool(admitted and base and any(x!=base for x in after))
    scene_changed=bool(admitted and base and any(x["menu_loaded"]!=base["menu_loaded"] or x["menu_active"]!=base["menu_active"] for x in after))
    return dict(run_id=run,trial=case,original_game=True,fixture_only=False,source_witness_admitted=admitted,
        pre_source_prefix_admitted=prefix_ok,continuous_history_admitted=history_ok,android_source_transport_admitted=transport,
        ready_count=q["ready"],receiver_ready_count=q["receiver_ready"],malformed_count=q["bad"],fatal_count=q["fatal"],
        expected_unity_phases=phases,unity_touch_edges=len(touch),unity_mouse_edges=len(mouse),
        unity_mouse_without_touch=bool(case=="mouse" and phases),
        edges=[{k:v for k,v in x.items() if k!="index"} for x in e] if admitted else [],
        receiver_entries=len(entries),exact_receiver_entries=len(exact_entries),other_receiver_entries=len(q["others"]),
        exact_receiver_entry_observed=bool(admitted and exact_entries),exact_receiver_after_release=after_release,
        baseline=base if admitted else None,pre_idle=pre["idle"][-1] if admitted and pre["idle"] else None,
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
    assert not check(mouse.replace("frame=23","frame=20"))["source_witness_admitted"]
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
    print("RAFT_ORIGINAL_SOURCE_GATE_SELF_TEST cases=17")

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
