#!/usr/bin/env python3
"""Bounded same-PID lineage receipt; no runtime type names or pointer IDs."""
import re
import sys
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN

PREFIX="RAFT_PROOF_INPUT_LINEAGE_"
STAGES=("PRE_BEGIN","POST_BEGIN","PRE_END","POST_END")
LINEAGES=("EXACT_STANDALONE","DERIVED_STANDALONE","EXACT_TOUCH","DERIVED_TOUCH","DERIVED_POINTER","OTHER_BASE")
ORIGINS=("UGUI","PLAYER_SCRIPT","OTHER_ASSEMBLY","UNKNOWN")
CACHES=("UNSUPPORTED","FIELD_UNAVAILABLE","READ_FAILED","NULL","BOUND","READABLE")
FIELDS=("present","left","eligible","dragging","press_exact","raw_exact","hit_exact","enter_exact","drag_target","selected_exact")
PATTERN=re.compile(PREFIX+r"STATE run=([0-9]+-[0-9]+) stage=("+"|".join(STAGES)+") lineage=("+"|".join(LINEAGES)+") origin=("+"|".join(ORIGINS)+") process_origin=("+"|".join(ORIGINS)+") cache_state=("+"|".join(CACHES)+r") count=([0-9]{1,2})"+"".join(" "+k+r"=(true|false)" for k in FIELDS))
FATAL=re.compile(r"\b(?:FATAL EXCEPTION|Fatal signal [0-9]+)\b")

def classify(log,run,before,after):
    if not RUN.fullmatch(run):raise ValueError("run_identity")
    stable=type(before) is int and before>0 and type(after) is int and before==after
    rows=[];bad=wrong=unavailable=fatal=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not stable or int(m[1])!=before:continue
        v=m[3].strip()
        if FATAL.search(v):fatal+=1
        if m[2].strip()!="Unity" or not v.startswith(PREFIX):continue
        if len(v.split())<2 or v.split()[1]!="run="+run:
            wrong+=1;continue
        if re.fullmatch(PREFIX+r"UNAVAILABLE run="+re.escape(run)+r" stage=("+"|".join(STAGES)+")",v):
            unavailable+=1;continue
        x=PATTERN.fullmatch(v)
        if not x or len(rows)>=4 or x[2]!=STAGES[len(rows)]:
            bad+=1;continue
        q=dict(stage=x[2],lineage=x[3],origin=x[4],process_origin=x[5],cache_state=x[6],count=int(x[7]))
        q.update(zip(FIELDS,(a=="true" for a in x.groups()[7:])))
        readable=q["cache_state"]=="READABLE"
        if ((q["lineage"]=="OTHER_BASE")!=(q["cache_state"]=="UNSUPPORTED") or
            q["count"]>64 or (not readable and (q["count"] or q["present"])) or
            (q["present"] and q["count"]==0) or
            (not q["present"] and any(q[k] for k in FIELDS[1:-1])) or
            (q["lineage"] in ("EXACT_STANDALONE","EXACT_TOUCH") and q["origin"]!="UGUI") or
            (rows and any(q[k]!=rows[0][k] for k in ("lineage","origin","process_origin")))):
            bad+=1;continue
        rows.append(q)
    admitted=bool(stable and len(rows)==4 and not(bad or wrong or unavailable or fatal))
    cached=admitted and all(q["cache_state"]=="READABLE" for q in rows)
    pressed=bool(cached and rows[1]["present"] and rows[1]["press_exact"])
    eligible=bool(cached and all(rows[2][k] for k in ("present","left","eligible","press_exact","hit_exact")) and not rows[2]["dragging"])
    released=bool(cached and not rows[3]["present"])
    if not admitted:status="NO_ADMITTED_LINEAGE"
    elif not cached:status="LINEAGE_OBSERVED_CACHE_UNAVAILABLE"
    elif not pressed:status="NO_EXACT_INHERITED_PRESS"
    elif not eligible:status="INHERITED_PRE_RELEASE_NOT_ELIGIBLE"
    elif not released:status="INHERITED_CACHE_RETAINED"
    else:status="EXACT_INHERITED_PRESS_ELIGIBLE_RELEASED"
    return dict(run_id=run,admitted=admitted,pid_stable=stable,status=status,
        row_count=len(rows),malformed_count=bad,wrong_run_count=wrong,unavailable_count=unavailable,fatal_count=fatal,
        states=rows if admitted else [],cache_readable=bool(cached),exact_press_after_begin=pressed,
        pre_release_click_conditions_observed=eligible,cache_removed_after_release=released,
        click_dispatch_verified=False,original_menu_handler_executed=False,world_entry_verified=False,
        actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)

def self_test():
    def state(stage,**over):
        q=dict(lineage="DERIVED_STANDALONE",origin="PLAYER_SCRIPT",process_origin="UGUI",cache_state="READABLE",count=0)
        q.update(dict.fromkeys(FIELDS,False))
        if stage in ("POST_BEGIN","PRE_END"):
            q["count"]=1
            for k in ("present","left","eligible","press_exact","raw_exact","hit_exact","enter_exact"):q[k]=True
        q.update(over)
        def val(v):return str(v).lower() if type(v) is bool else str(v)
        return "12-11 00:00:00.001 321 322 I Unity : "+PREFIX+"STATE run=123-1 stage="+stage+" "+" ".join(k+"="+val(v) for k,v in q.items())+"\n"
    def seq(**over):return "".join(state(s,**over) for s in STAGES)
    def audit(log,after=321):return classify(log,"123-1",321,after)
    good=seq()
    assert audit(good)["status"]=="EXACT_INHERITED_PRESS_ELIGIBLE_RELEASED"
    assert audit(seq(lineage="EXACT_STANDALONE",origin="UGUI"))["admitted"]
    assert audit(seq(lineage="OTHER_BASE",cache_state="UNSUPPORTED",count=0,**dict.fromkeys(FIELDS,False)))["status"]=="LINEAGE_OBSERVED_CACHE_UNAVAILABLE"
    assert audit(seq(cache_state="READ_FAILED",count=0,**dict.fromkeys(FIELDS,False)))["admitted"]
    assert not audit(seq(cache_state="UNSUPPORTED",count=0,**dict.fromkeys(FIELDS,False)))["admitted"]
    assert not audit(seq(count=65))["admitted"]
    assert not audit(seq(count=0))["admitted"]
    assert not audit(good.replace("stage=POST_BEGIN","stage=PRE_END"))["admitted"]
    assert not audit(good.replace("run=123-1","run=123-2"))["admitted"] and not audit(good,322)["admitted"]
    assert not audit(good+state("POST_END"))["admitted"]
    assert not audit(good+"12-11 00:00:00.001 321 322 E AndroidRuntime : FATAL EXCEPTION: main\n")["admitted"]
    assert audit(seq(eligible=False))["status"]=="INHERITED_PRE_RELEASE_NOT_ELIGIBLE"
    print("RAFT_INPUT_LINEAGE_SELF_TEST cases=12")

if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:self_test()
    else:raise SystemExit(2)
