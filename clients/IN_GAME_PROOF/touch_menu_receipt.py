#!/usr/bin/env python3
"""Strict private tap-point admission; never runs adb or claims a click/repair.

Only aggregate gate results are printed. An admitted coordinate is written
separately, under the private test directory, for a one-shot caller.
"""
import argparse
import json
import re
import struct
import unittest
from decimal import Decimal
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
from clients.IN_GAME_PROOF.menu_route_receipt import guest_receipt

PREFIX="RAFT_PRIVATE_TOUCH_SAMPLE"
BASE=PREFIX+r" run=([0-9]+-[0-9]+) seq=([1-9][0-9]{0,2}) state="
READY=re.compile(BASE+r"READY x=([0-9]{1,4}) y=([0-9]{1,4}) w=([0-9]{1,4}) h=([0-9]{1,4}) rot=([0-3]) elapsed_ms=([1-9][0-9]{0,12}) binding=true top_hit=true fullscreen=true no_input=true")
BLOCKED=re.compile(BASE+r"BLOCKED")
PKG=re.compile(r"com\.alwansan\.raft\.(?:androidtest|proofcanary)")
FOCUS=re.compile(r"(?m)^\s*mCurrentFocus=Window\{[^{}\r\n]*\bu0 ([A-Za-z0-9_.]+)/[^{}\r\n ]+\}\s*$")

def focus_exact(text,pkg):
    if not PKG.fullmatch(pkg):return False
    fields=[x for x in text.splitlines() if x.strip().startswith("mCurrentFocus=")]
    rows=FOCUS.findall(text)
    return len(fields)==1 and rows==[pkg]

def png_size(path):
    with path.open("rb") as f:header=f.read(24)
    if len(header)!=24 or header[:16]!=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":return None
    w,h=struct.unpack(">II",header[16:24])
    return (w,h) if 64<=w<=8192 and 64<=h<=8192 else None

def uptime_ms(text):
    m=re.fullmatch(r"([0-9]{1,12}\.[0-9]{1,3}) [0-9]{1,15}\.[0-9]{1,3}\s*",text)
    if not m:return None
    return int(Decimal(m[1])*1000)

def classify(log,run,pid_before,pid_after,build,screen,now,focused):
    if not RUN.fullmatch(run):raise ValueError("invalid run")
    menu=guest_receipt(log,run,pid_before,pid_after,build)
    pid_ok=menu["pid_stable"]
    rows=[];bad=wrong=0
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m or not pid_ok or int(m[1])!=pid_before or m[2].strip()!="Unity":continue
        msg=m[3].strip()
        if not msg.startswith(PREFIX):continue
        r=READY.fullmatch(msg);b=BLOCKED.fullmatch(msg)
        if not(r or b):bad+=1;continue
        if (r or b)[1]!=run:wrong+=1;continue
        seq=int((r or b)[2])
        if not 1<=seq<=600 or (rows and seq!=rows[-1][0]+1):
            bad+=1;continue
        if b:rows.append((seq,None));continue
        x,y,w,h,rot,elapsed=map(int,r.groups()[2:])
        if not (64<=w<=8192 and 64<=h<=8192 and 2<=x<w-2 and 2<=y<h-2):
            bad+=1;continue
        rows.append((seq,(x,y,w,h,rot,elapsed)))
    latest=rows[-2:]
    same=False;fresh=False;dimensions=False
    if len(latest)==2 and all(row[1] is not None for row in latest):
        a,b=(row[1] for row in latest)
        same=a[:5]==b[:5] and 200<=b[5]-a[5]<=4000
        dimensions=screen==(b[2],b[3])
        fresh=type(now) is int and 0<=now-b[5]<=2500
    accepted=bool(menu["menu_route_ready_admitted"] and focused is True and not(bad or wrong) and same and dimensions and fresh)
    q=dict(run_id=run,status="TOUCH_POINT_ADMITTED" if accepted else "NO_ADMITTED_TOUCH_POINT",
           menu_route_ready=menu["menu_route_ready_admitted"],pid_stable=pid_ok,foreground_exact=focused is True,
           sample_count=len(rows),blocked_count=sum(row[1] is None for row in rows),malformed_count=bad,wrong_run_count=wrong,
           stable_two_samples=same,dimensions_exact=dimensions,fresh=fresh,touch_point_admitted=accepted,
           input_injected=False,original_menu_handler_executed=False,world_entry_verified=False,
           actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)
    point=(latest[-1][1][0],latest[-1][1][1]) if accepted else None
    return q,point

class Controls(unittest.TestCase):
    run_id="123-1"
    build=dict(run_id=run_id,status="UNIQUE_SERIALIZED_ROUTE_ANNOTATED",unique_build_route_admitted=True,
        build_marker_count=1,matching_buttons=1,admitted_receivers=1,annotations=1,audit_unavailable_count=0,
        wrong_run_count=0,malformed_count=0)
    def line(self,msg,pid=321,tag="Unity"):
        return f"12-10 15:00:00.001 {pid} 322 I {tag} : {msg}"
    def sample(self,seq,elapsed,x=320,y=100,w=1280,h=720,rot=1,run=None,pid=321,tag="Unity"):
        return self.line(f"{PREFIX} run={run or self.run_id} seq={seq} state=READY x={x} y={y} w={w} h={h} rot={rot} elapsed_ms={elapsed} binding=true top_hit=true fullscreen=true no_input=true",pid,tag)
    def ready(self):
        return self.line("RAFT_PROOF_MENU_ROUTE_READY run="+self.run_id+" original_button=true persistent_receiver=true label_exact=true top_hit_exact=true event_system_ready=true interactable=true input_injected=false")
    def gate(self,rows=None,**kw):
        if rows is None:rows=[self.sample(1,1000),self.sample(2,1600)]
        args=dict(log="\n".join([self.ready()]+rows),run=self.run_id,pid_before=321,pid_after=321,
                  build=self.build,screen=(1280,720),now=1800,focused=True)
        args.update(kw)
        return classify(**args)
    def test_valid(self):
        q,p=self.gate()
        self.assertTrue(q["touch_point_admitted"]);self.assertEqual(p,(320,100))
        self.assertFalse(q["input_injected"]);self.assertNotIn("320",json.dumps(q))
    def test_blocked(self):
        b=self.line(PREFIX+" run=123-1 seq=3 state=BLOCKED")
        self.assertIsNone(self.gate([self.sample(1,1000),self.sample(2,1600),b])[1])
    def test_sequence(self):
        for rows in ([self.sample(1,1000),self.sample(3,1600)],[self.sample(1,1000),self.sample(1,1600)],
                     [self.sample(1,1000),self.sample(2,1000)],[self.sample(1,1000)]):
            self.assertIsNone(self.gate(rows)[1])
    def test_moving(self):
        for opts in (dict(x=321),dict(y=101),dict(rot=2),dict(w=720,h=1280)):
            self.assertIsNone(self.gate([self.sample(1,1000),self.sample(2,1600,**opts)])[1])
    def test_stale(self):
        for now in (1599,4101,None):
            self.assertIsNone(self.gate(now=now)[1])
    def test_identity(self):
        for opts in (dict(pid_after=999),dict(focused=False),dict(build={}),dict(screen=(720,1280)),dict(log="")):
            self.assertIsNone(self.gate(**opts)[1])
    def test_bad_fields(self):
        for row in (self.sample(2,1600,run="123-2"),self.sample(2,1600,x=0),self.sample(2,1600)+" secret",
                    self.sample(2,1600).replace("top_hit=true","top_hit=false")):
            q,p=self.gate([self.sample(1,1000),row]);self.assertIsNone(p);self.assertNotIn("secret",json.dumps(q))
    def test_tag_pid(self):
        for opts in (dict(pid=999),dict(tag="Other")):
            self.assertIsNone(self.gate([self.sample(1,1000),self.sample(2,1600,**opts)])[1])
    def test_fatal(self):
        self.assertIsNone(self.gate([self.sample(1,1000),self.sample(2,1600),self.line("FATAL EXCEPTION: main",tag="AndroidRuntime")])[1])
    def test_focus(self):
        pkg="com.alwansan.raft.androidtest"
        good="  mCurrentFocus=Window{123 u0 "+pkg+"/.MainActivity}"
        self.assertTrue(focus_exact(good,pkg))
        for text in ("mCurrentFocus=null",good+"\n"+good,good.replace(pkg,pkg+"2"),good.replace("u0","u1"),good.replace(pkg,"other.app")):
            self.assertFalse(focus_exact(text,pkg))
    def test_uptime(self):
        self.assertEqual(uptime_ms("12.34 20.00\n"),12340)
        for x in ("12 20","nan 1.00","-1.00 0.00","12.34 20.00 bad"):
            self.assertIsNone(uptime_ms(x))
    def test_png(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"screen.png"
            path.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"+struct.pack(">II",1280,720))
            self.assertEqual(png_size(path),(1280,720))
            path.write_bytes(b"wrong");self.assertIsNone(png_size(path))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--log",type=Path);p.add_argument("--build",type=Path)
    p.add_argument("--focus-before",type=Path);p.add_argument("--focus-after",type=Path)
    p.add_argument("--screen",type=Path);p.add_argument("--uptime",type=Path)
    p.add_argument("--pkg");p.add_argument("--run-id")
    p.add_argument("--pid-before",type=int);p.add_argument("--pid-after",type=int)
    p.add_argument("--out",type=Path);p.add_argument("--private-point",type=Path)
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=[__file__],verbosity=2);return
    if not all((a.log,a.build,a.focus_before,a.focus_after,a.screen,a.uptime,a.pkg,a.run_id,a.out,a.private_point)):
        p.error("all private observation and output paths required")
    a.private_point.unlink(missing_ok=True)
    q,point=classify(a.log.read_text(errors="replace"),a.run_id,a.pid_before,a.pid_after,
        json.loads(a.build.read_text()),png_size(a.screen),uptime_ms(a.uptime.read_text()),
        focus_exact(a.focus_before.read_text(errors="replace"),a.pkg) and focus_exact(a.focus_after.read_text(errors="replace"),a.pkg))
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    if point is not None:
        import os
        fd=os.open(a.private_point,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w") as f:f.write(f"{point[0]} {point[1]}\n")
    print("RAFT_INDEPENDENT_TOUCH_POINT "+json.dumps(q,sort_keys=True))

if __name__=="__main__":main()
