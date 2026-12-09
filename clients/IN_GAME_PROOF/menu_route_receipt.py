#!/usr/bin/env python3
"""Strict run-bound menu-build and guest route evidence, never click/world/GPU proof.

Only fixed counts are public. No raw log lines, screen coordinates, method or
scene identifiers. The original UI receiver is observationally admitted only
when precisely one annotation was built and one same-run/PID marker is seen.
"""
import argparse
import json
import re
import unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE, RUN
from clients.IN_GAME_PROOF.editor_diagnostics import bounded_lines

PREFIX="RAFT_PROOF_MENU_ROUTE_"
BUILD=re.compile(PREFIX+r"BUILD run=([0-9]+-[0-9]+) matching_buttons=([0-9]{1,7}) admitted_receivers=([01]) annotated=([01])")
AUDIT_UNAVAILABLE=re.compile(PREFIX+r"AUDIT_UNAVAILABLE run=([0-9]+-[0-9]+)")
READY=re.compile(PREFIX+r"READY run=([0-9]+-[0-9]+) original_button=true persistent_receiver=true label_exact=true top_hit_exact=true event_system_ready=true interactable=true input_injected=false")
RUNTIME_UNAVAILABLE=re.compile(PREFIX+r"RUNTIME_UNAVAILABLE run=([0-9]+-[0-9]+)")

def build_receipt(lines,run_id):
    if not RUN.fullmatch(run_id):raise ValueError("menu_route_run")
    rows=matches=admitted=annotations=unavailable=wrong=bad=0
    for line in lines:
        msg=line.strip()
        if not msg.startswith(PREFIX):continue
        # Ignore actual runtime-only messages in editor output, not malformed build markers.
        if not (msg.startswith(PREFIX+"BUILD") or msg.startswith(PREFIX+"AUDIT_UNAVAILABLE")):continue
        r=BUILD.fullmatch(msg)
        u=AUDIT_UNAVAILABLE.fullmatch(msg)
        if not (r or u):
            bad+=1
            continue
        if (r or u)[1]!=run_id:
            wrong+=1
            continue
        if u:
            unavailable+=1
            continue
        rows+=1
        n,a,b=map(int,r.groups()[1:])
        if not (1<=n<=100000 and 0<=b<=a<=1 and (not a or n==1) and rows<=40):
            bad+=1
            continue
        matches+=n
        admitted+=a
        annotations+=b
    unique=bool(rows==matches==admitted==annotations==1 and not(unavailable or wrong or bad))
    status=("UNIQUE_SERIALIZED_ROUTE_ANNOTATED" if unique else
            "NO_ADMITTED_BUILD_ROUTE" if not (wrong or bad or unavailable or annotations>1 or matches>1) else
            "AMBIGUOUS_OR_UNAVAILABLE_BUILD_ROUTE")
    return dict(run_id=run_id,status=status,build_marker_count=rows,matching_buttons=matches,
                admitted_receivers=admitted,annotations=annotations,audit_unavailable_count=unavailable,
                wrong_run_count=wrong,malformed_count=bad,unique_build_route_admitted=unique,
                original_menu_handler_executed=False,world_entry_verified=False)

def valid_build(q,run_id):
    return (isinstance(q,dict) and q.get("run_id")==run_id and
            q.get("unique_build_route_admitted") is True and
            q.get("status")=="UNIQUE_SERIALIZED_ROUTE_ANNOTATED" and
            all(type(q.get(k)) is int and q[k]==1 for k in
                ("build_marker_count","matching_buttons","admitted_receivers","annotations")) and
            all(type(q.get(k)) is int and q[k]==0 for k in
                ("audit_unavailable_count","wrong_run_count","malformed_count")))

def guest_receipt(log,run_id,pid_before,pid_after,build):
    if not RUN.fullmatch(run_id):raise ValueError("menu_route_run")
    pid_ok=type(pid_before) is int and type(pid_after) is int and pid_before>0 and pid_before==pid_after
    ready=unavailable=wrong=bad=fatal=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not pid_ok or int(m[1])!=pid_before:continue
        msg=m[3].strip()
        if re.search(r"\b(?:FATAL EXCEPTION|Fatal signal [0-9]+)\b",msg):fatal+=1
        if m[2].strip()!="Unity" or not msg.startswith(PREFIX):continue
        r=READY.fullmatch(msg)
        u=RUNTIME_UNAVAILABLE.fullmatch(msg)
        if not(r or u):
            bad+=1
            continue
        if (r or u)[1]!=run_id:
            wrong+=1
            continue
        if r:ready+=1
        else:unavailable+=1
    build_ok=valid_build(build,run_id)
    ok=bool(pid_ok and build_ok and ready==1 and not(unavailable or wrong or bad or fatal))
    status=("ORIGINAL_MENU_ROUTE_READY_OBSERVED" if ok else
            "NO_ADMITTED_BUILD_ROUTE" if not build_ok else
            "NO_ADMITTED_RUNTIME_MENU_ROUTE")
    return dict(status=status,run_id=run_id,pid_stable=pid_ok,build_route_admitted=build_ok,
                ready_count=ready,runtime_unavailable_count=unavailable,wrong_run_count=wrong,
                malformed_count=bad,fatal_count=fatal,menu_route_ready_admitted=ok,
                input_injected=False,original_menu_handler_executed=False,world_entry_verified=False,
                actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)

class Controls(unittest.TestCase):
    run_id="123-1"
    def build(self,n=1,a=1,b=1,run=None):
        return f"{PREFIX}BUILD run={run or self.run_id} matching_buttons={n} admitted_receivers={a} annotated={b}"
    def line(self,msg,pid=321,tag="Unity"):
        return f"12-09 12:00:00.001 {pid} 322 I {tag} : {msg}"
    def ready(self,run=None,pid=321,tag="Unity"):
        return self.line(f"{PREFIX}READY run={run or self.run_id} original_button=true persistent_receiver=true label_exact=true top_hit_exact=true event_system_ready=true interactable=true input_injected=false",pid,tag)
    def receipt(self,*lines,build=None,before=321,after=321):
        if build is None:build=build_receipt([self.build()],self.run_id)
        return guest_receipt("\n".join(lines),self.run_id,before,after,build)
    def test_valid_build_runtime_not_click(self):
        q=self.receipt(self.ready())
        self.assertTrue(q["menu_route_ready_admitted"])
        self.assertFalse(any(q[k] for k in ("input_injected","original_menu_handler_executed","world_entry_verified","actual_gpu_draw_verified","pixel_proof","white_mesh_repair_verified")))
    def test_no_build(self):
        for lines in [[],[self.build(1,0,0)],[self.build(1,1,0)],[self.build(2,0,0)]]:
            self.assertFalse(self.receipt(self.ready(),build=build_receipt(lines,self.run_id))["menu_route_ready_admitted"])
    def test_ambiguous_build(self):
        q=build_receipt([self.build(),self.build()],self.run_id)
        self.assertFalse(q["unique_build_route_admitted"])
        self.assertEqual(q["annotations"],2)
    def test_build_unavailable(self):
        self.assertFalse(build_receipt([self.build(),PREFIX+"AUDIT_UNAVAILABLE run="+self.run_id],self.run_id)["unique_build_route_admitted"])
    def test_build_invalid(self):
        for line in [self.build(0),self.build(2),self.build(1,0,1),self.build(run="123-2"),self.build()+" secret",self.build(100001,0,0)]:
            q=build_receipt([line],self.run_id)
            self.assertFalse(q["unique_build_route_admitted"])
            self.assertNotIn("secret",json.dumps(q))
    def test_forged_build(self):
        self.assertFalse(self.receipt(self.ready(),build={"unique_build_route_admitted":True})["menu_route_ready_admitted"])
    def test_pid(self):
        for q in [self.receipt(self.ready(pid=999)),self.receipt(self.ready(),after=999),self.receipt(self.ready(),before=None,after=None)]:
            self.assertFalse(q["menu_route_ready_admitted"])
    def test_tag_run(self):
        self.assertFalse(self.receipt(self.ready(tag="Other"))["menu_route_ready_admitted"])
        self.assertFalse(self.receipt(self.ready(run="123-2"))["menu_route_ready_admitted"])
    def test_duplicate(self):
        self.assertFalse(self.receipt(self.ready(),self.ready())["menu_route_ready_admitted"])
    def test_malformed(self):
        for line in [self.ready()+" secret",self.ready().replace("input_injected=false","input_injected=true"),self.ready().replace("top_hit_exact=true","top_hit_exact=false")]:
            q=self.receipt(line)
            self.assertFalse(q["menu_route_ready_admitted"])
            self.assertNotIn("secret",json.dumps(q))
    def test_unavailable_fatal(self):
        for line in [self.line(PREFIX+"RUNTIME_UNAVAILABLE run="+self.run_id),self.line("FATAL EXCEPTION: main",tag="AndroidRuntime")]:
            self.assertFalse(self.receipt(self.ready(),line)["menu_route_ready_admitted"])
    def test_missing_is_not_failure_cause(self):
        self.assertEqual(self.receipt()["status"],"NO_ADMITTED_RUNTIME_MENU_ROUTE")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("build","guest","self-test"))
    p.add_argument("--log",type=Path)
    p.add_argument("--run-id")
    p.add_argument("--build",type=Path)
    p.add_argument("--pid-before",type=int)
    p.add_argument("--pid-after",type=int)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.mode=="self-test":
        unittest.main(argv=[__file__],verbosity=2)
        return
    if not (a.log and a.run_id and a.out):p.error("log, run-id and out required")
    if a.mode=="build":
        q=build_receipt(bounded_lines(a.log) if a.log.is_file() else (),a.run_id)
    else:
        if not a.build:p.error("build receipt required")
        build=json.loads(a.build.read_text())
        q=guest_receipt(a.log.read_text(errors="replace"),a.run_id,a.pid_before,a.pid_after,build)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_MENU_"+a.mode.upper()+" "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
