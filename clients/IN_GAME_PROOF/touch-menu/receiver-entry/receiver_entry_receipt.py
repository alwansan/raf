#!/usr/bin/env python3
"""Strict same-run, same-PID actual method-entry observation; no caller inference."""
import argparse
import json
import re
import unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN

PREFIX="RAFT_PROOF_RECEIVER_"
ENTRY=re.compile(PREFIX+r"ENTRY run=([0-9]+-[0-9]+) count=([1-8]) exact_argument=(true|false) phase=([012])")
OTHER=re.compile(PREFIX+r"OTHER run=([0-9]+-[0-9]+) count=([1-8])")
FATAL=re.compile(r"\b(?:FATAL EXCEPTION|Fatal signal [0-9]+)\b")

def classify(log,run,pid_before,pid_after):
    if not RUN.fullmatch(run):raise ValueError("run_identity")
    stable=type(pid_before) is int and pid_before>0 and type(pid_after) is int and pid_before==pid_after
    ready=phase=bad=wrong=fatal=unavailable=others=0
    entries=[]
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not stable or int(m[1])!=pid_before:continue
        v=m[3].strip()
        if FATAL.search(v):fatal+=1
        if m[2].strip()!="Unity" or not v.startswith(PREFIX):continue
        parts=v.split()
        if len(parts)<2 or parts[1]!="run="+run:wrong+=1;continue
        if v==PREFIX+"READY run="+run:
            ready+=1
            if ready!=1 or phase or entries or others:bad+=1
        elif v==PREFIX+"UNAVAILABLE run="+run:unavailable+=1
        elif ready!=1:bad+=1
        elif v==PREFIX+"BEGIN run="+run:
            if phase!=0:bad+=1
            else:phase=1
        elif v==PREFIX+"END run="+run:
            if phase!=1:bad+=1
            else:phase=2
        else:
            e=ENTRY.fullmatch(v);o=OTHER.fullmatch(v)
            if e and int(e[2])==len(entries)+1 and int(e[4])==phase:
                entries.append(dict(exact_argument=e[3]=="true",phase=phase))
            elif o and int(o[2])==others+1:others+=1
            else:bad+=1
    admitted=bool(stable and ready==1 and phase==2 and not(bad or wrong or fatal or unavailable))
    exact=sum(e["exact_argument"] and e["phase"]==2 for e in entries) if admitted else 0
    if not admitted:status="NO_ADMITTED_RECEIVER_ENTRY_HISTORY"
    elif not entries:status="NO_TARGET_RECEIVER_ENTRY_OBSERVED"
    elif len(entries)==exact==1:status="ONE_EXACT_RECEIVER_ENTRY_AFTER_TOUCH_END"
    else:status="TARGET_ENTRY_HISTORY_NOT_SINGLE_EXACT_AFTER_END"
    return dict(run_id=run,status=status,admitted=admitted,pid_stable=stable,ready_count=ready,
        touch_begin_observed=bool(admitted and phase>=1),touch_end_observed=bool(admitted and phase==2),
        malformed_count=bad,wrong_run_count=wrong,fatal_count=fatal,unavailable_count=unavailable,
        target_entries=len(entries) if admitted else 0,exact_after_end=exact,
        other_receiver_entries=others if admitted else 0,entries=entries if admitted else [],
        caller_identity_verified=False,original_menu_handler_executed=False,world_entry_verified=False,
        actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)

class Controls(unittest.TestCase):
    run_id="123-1"
    def line(self,v,pid=321,tag="Unity"):
        return f"12-11 00:00:00.001 {pid} 322 I {tag} : "+PREFIX+v+"\n"
    def ready(self):return self.line("READY run=123-1")
    def base(self):return self.ready()+self.line("BEGIN run=123-1")+self.line("END run=123-1")
    def entry(self,n=1,exact=True,phase=2):
        return self.line(f"ENTRY run=123-1 count={n} exact_argument={str(exact).lower()} phase={phase}")
    def audit(self,v,after=321):return classify(v,self.run_id,321,after)
    def test_exact(self):
        q=self.audit(self.base()+self.entry())
        self.assertEqual(q["status"],"ONE_EXACT_RECEIVER_ENTRY_AFTER_TOUCH_END")
        self.assertFalse(q["caller_identity_verified"] or q["original_menu_handler_executed"])
    def test_other(self):
        q=self.audit(self.ready()+self.line("OTHER run=123-1 count=1")+self.base()[len(self.ready()):]+self.entry())
        self.assertEqual(q["other_receiver_entries"],1);self.assertEqual(q["exact_after_end"],1)
    def test_absent(self):
        self.assertEqual(self.audit(self.base())["status"],"NO_TARGET_RECEIVER_ENTRY_OBSERVED")
    def test_wrong_argument(self):
        self.assertEqual(self.audit(self.base()+self.entry(exact=False))["status"],"TARGET_ENTRY_HISTORY_NOT_SINGLE_EXACT_AFTER_END")
    def test_early_entry(self):
        q=self.audit(self.ready()+self.entry(phase=0)+self.base()[len(self.ready()):]+self.entry(2))
        self.assertEqual(q["status"],"TARGET_ENTRY_HISTORY_NOT_SINGLE_EXACT_AFTER_END")
    def test_repeated(self):
        self.assertEqual(self.audit(self.base()+self.entry()+self.entry(2))["status"],"TARGET_ENTRY_HISTORY_NOT_SINGLE_EXACT_AFTER_END")
    def test_phase(self):
        self.assertFalse(self.audit(self.base()+self.entry(phase=1))["admitted"])
        self.assertFalse(self.audit(self.ready()+self.line("END run=123-1"))["admitted"])
    def test_counts(self):
        self.assertFalse(self.audit(self.base()+self.entry(2))["admitted"])
        self.assertFalse(self.audit(self.base()+self.line("OTHER run=123-1 count=2"))["admitted"])
    def test_wrong_run_pid_tag(self):
        self.assertFalse(self.audit(self.base()+self.entry().replace("123-1","123-2"))["admitted"])
        self.assertFalse(self.audit(self.base(),after=322)["admitted"])
        self.assertEqual(self.audit(self.base()+self.entry().replace("321 322 I Unity","321 322 I Other"))["target_entries"],0)
    def test_unavailable_fatal(self):
        self.assertFalse(self.audit(self.base()+self.line("UNAVAILABLE run=123-1"))["admitted"])
        self.assertFalse(self.audit(self.base()+"12-11 00:00:00.001 321 322 E AndroidRuntime : FATAL EXCEPTION: main\n")["admitted"])
    def test_duplicate_ready_or_end(self):
        self.assertFalse(self.audit(self.ready()+self.base())["admitted"])
        self.assertFalse(self.audit(self.base()+self.line("END run=123-1"))["admitted"])
    def test_no_end(self):
        self.assertFalse(self.audit(self.ready()+self.line("BEGIN run=123-1"))["admitted"])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--log",type=Path);p.add_argument("--run-id");p.add_argument("--pid-before",type=int);p.add_argument("--pid-after",type=int);p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__],verbosity=2);return
    if not(a.log and a.run_id and a.out):p.error("log/run/out required")
    q=classify(a.log.read_text(errors="replace"),a.run_id,a.pid_before,a.pid_after)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_RECEIVER_ENTRY "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
