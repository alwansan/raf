#!/usr/bin/env python3
"""Read only the bounded fresh owner startup JSONL, never publish its contents.

A session is admitted only with a unique run-bound watch marker also observed
in a stable package PID's logcat, an exact package logger.ready, monotonic
sequence and a fresh directory/one file attestation from the same guest.
Absence of an operation is not proof that it never happened: startup retention
is only 256 KiB and the running logger may have unflushed records.
"""
import argparse
import collections
import json
import re
import unittest
from pathlib import Path

MAX_BYTES=256*1024
SESSION=re.compile(r"[0-9]{8}T[0-9]{9}-[0-9a-f]{8}")
RUN=re.compile(r"[0-9]+-[0-9]+")
READY=re.compile(r"RAFT_PROOF_SCENE_WATCH_READY run=([0-9]+-[0-9]+) android=true vulkan=(true|false)")
OPS=frozenset(("scene.loaded","scene.unloaded","scene.active_changed","lifecycle.focus","lifecycle.pause",
    "session.HostGame.enter","session.HostGame.exit","session.HostGame.exception",
    "session.Platform_HostGame.enter","session.Platform_HostGame.exit","session.Platform_HostGame.exception",
    "session.LoadScene.enter","session.LoadScene.exit","session.LoadScene.exception",
    "session.OnSceneLoaded.enter","session.OnSceneLoaded.exit",
    "session.InternalAddPlayer.enter","session.InternalAddPlayer.exit",
    "world.OnWorldRecieved.enter","world.OnWorldRecieved.exit","world.OnWorldRecieved.exception",
    "world.WorldHasBeenLoaded.originalCompletionAssigned","performance.sample",
    "storage.obb.unity_zip_read_sample","storage.obb.unity_zip_read_probe_unavailable"))
def classify(raw,run_id,watch,fresh,single,pid_stable):
    if not RUN.fullmatch(run_id):raise ValueError("owner_startup_run")
    bad=ready=wrong=package=overflow=gap=menu=0
    records=last=0
    session=None
    counts=collections.Counter()
    graphics=None
    watch_api=None
    focus=pause=None
    too_large=len(raw)>MAX_BYTES
    if not too_large:
        # A concurrent append may leave a final incomplete line. Do not admit
        # that record, and never classify the unparsed bytes as absence proof.
        lines=raw.splitlines(keepends=True)
        for line in lines:
            if not line.endswith(b"\n"):bad+=1;continue
            try:q=json.loads(line)
            except (ValueError,UnicodeError):bad+=1;continue
            if not isinstance(q,dict):bad+=1;continue
            if q.get("area")=="logging" and q.get("operation")=="queue_overflow":
                n=q.get("dropped")
                if type(n) is int and 0<n<=2147483647:overflow+=n
                else:bad+=1
                continue
            sid,seq,area,op,detail=(q.get(k) for k in ("session","sequence","area","operation","detail"))
            if not(isinstance(sid,str) and SESSION.fullmatch(sid) and
                   type(seq) is int and last<seq<=9223372036854775807 and
                   all(isinstance(x,str) for x in (area,op,detail)) and
                   type(q.get("thread")) is int and q["thread"]>0 and isinstance(q.get("utc"),str)):
                bad+=1;continue
            if session is None:session=sid
            if sid!=session:bad+=1;continue
            gap+=seq-last-1
            last=seq;records+=1
            if area=="startup" and op=="logger.ready":
                if "; package=com.alwansan.raft.androidtest; " not in detail:
                    bad+=1;continue
                package+=1
                m=re.search(r"; graphics=(Vulkan|OpenGLES3|OpenGLES2|Null|OpenGLCore|Direct3D11|Direct3D12);",detail)
                graphics=m[1] if m else None
            if area=="unity" and op=="Log" and detail.startswith("RAFT_PROOF_SCENE_WATCH_READY "):
                r=READY.fullmatch(detail.split("\n",1)[0])
                if not r:bad+=1
                elif r[1]!=run_id:wrong+=1
                else:
                    ready+=1
                    watch_api=r[2]=="true"
            key=area+"."+op
            if key in OPS:counts[key]+=1
            if key=="scene.loaded" and re.match(r"^MainMenuScene; mode=(?:Single|Additive); ",detail):menu+=1
            if key=="lifecycle.focus" and detail in ("True","False"):focus=detail=="True"
            if key=="lifecycle.pause" and detail in ("True","False"):pause=detail=="True"
    watch_ok=(isinstance(watch,dict) and watch.get("admitted") is True and
              watch.get("pid_stable") is True and watch.get("android_observed") is True and
              watch.get("ready_count")==1 and
              type(watch.get("vulkan_observed")) is bool and watch.get("vulkan_observed")==watch_api)
    api_agrees=(graphics=="Vulkan") == watch_api if graphics is not None and watch_api is not None else False
    admitted=bool(fresh and single and pid_stable and watch_ok and package==ready==1 and
                  records>0 and api_agrees and not (bad or wrong or too_large))
    return dict(status="OBSERVED_FRESH_BOUND_OWNER_STARTUP" if admitted else "NO_ADMITTED_OWNER_STARTUP",
                admitted=admitted,fresh_directory=fresh,single_startup_file=single,pid_stable=pid_stable,
                run_marker_count=ready,wrong_run_count=wrong,package_logger_ready_count=package,
                malformed_count=bad,oversized=too_large,records=records if admitted else None,
                sequence_gaps=gap if admitted else None,reported_overflow=overflow if admitted else None,
                graphics=graphics if admitted else None,main_menu_scene_loaded_count=menu if admitted else None,
                operation_counts=dict(counts) if admitted else {},latest_focus=focus if admitted else None,
                latest_pause=pause if admitted else None,complete_runtime_history=False,
                world_entry_verified=False,actual_gpu_draw_verified=False,pixel_proof=False,white_mesh_repair_verified=False)

class Controls(unittest.TestCase):
    run_id="123-1"
    sid="20261209T110203001-0123abcd"
    watch=dict(admitted=True,pid_stable=True,android_observed=True,vulkan_observed=True,ready_count=1)
    def row(self,i,area,op,detail="",session=None):
        return (json.dumps(dict(utc="2026-12-09T11:02:03Z",session=session or self.sid,sequence=i,thread=1,area=area,operation=op,detail=detail))+"\n").encode()
    def base(self):
        return self.row(1,"startup","logger.ready","version=private; package=com.alwansan.raft.androidtest; graphics=Vulkan; gpu=private")+self.row(2,"unity","Log","RAFT_PROOF_SCENE_WATCH_READY run=123-1 android=true vulkan=true\nprivate stack")
    def result(self,extra=b"",raw=None,watch=None,fresh=True,single=True,pid=True):
        return classify(self.base()+extra if raw is None else raw,self.run_id,self.watch if watch is None else watch,fresh,single,pid)
    def test_menu_and_operation_positive_only(self):
        q=self.result(self.row(3,"scene","loaded","MainMenuScene; mode=Single; private")+self.row(4,"session","HostGame.enter","secret"))
        self.assertTrue(q["admitted"])
        self.assertEqual(q["main_menu_scene_loaded_count"],1)
        self.assertEqual(q["operation_counts"],{"scene.loaded":1,"session.HostGame.enter":1})
        self.assertFalse(q["world_entry_verified"] or q["complete_runtime_history"])
        self.assertNotIn("secret",json.dumps(q))
        self.assertNotIn("private",json.dumps(q))
    def test_unbound(self):
        for q in [self.result(fresh=False),self.result(single=False),self.result(pid=False),self.result(watch={}),self.result(raw=self.base().replace(b"123-1",b"123-2"))]:
            self.assertFalse(q["admitted"])
    def test_api_disagreement(self):
        self.assertFalse(self.result(raw=self.base().replace(b"graphics=Vulkan",b"graphics=OpenGLES3"))["admitted"])
    def test_bad_package(self):
        self.assertFalse(self.result(raw=self.base().replace(b"com.alwansan.raft.androidtest",b"other"))["admitted"])
    def test_other_session(self):
        self.assertFalse(self.result(self.row(3,"scene","loaded","secret",session="20261209T110203001-1111abcd"))["admitted"])
    def test_repeated_or_regressed_sequence(self):
        self.assertFalse(self.result(self.row(2,"scene","loaded"))["admitted"])
    def test_missing_ready(self):
        self.assertFalse(self.result(raw=self.base().splitlines(keepends=True)[0])["admitted"])
    def test_duplicate_marker(self):
        self.assertFalse(self.result(self.row(3,"unity","Log","RAFT_PROOF_SCENE_WATCH_READY run=123-1 android=true vulkan=true"))["admitted"])
    def test_gaps_no_completeness(self):
        q=self.result(self.row(5,"lifecycle","pause","False")+b'{"area":"logging","operation":"queue_overflow","dropped":2}\n')
        self.assertTrue(q["admitted"])
        self.assertEqual((q["sequence_gaps"],q["reported_overflow"],q["latest_pause"]),(2,2,False))
        self.assertFalse(q["complete_runtime_history"])
    def test_truncated_or_oversized(self):
        self.assertFalse(self.result(b'{"area":')["admitted"])
        self.assertFalse(self.result(raw=b"x"*(MAX_BYTES+1))["admitted"])
    def test_no_promotion(self):
        q=self.result(self.row(3,"world","WorldHasBeenLoaded.originalCompletionAssigned","secret"))
        self.assertEqual(q["operation_counts"],{"world.WorldHasBeenLoaded.originalCompletionAssigned":1})
        self.assertFalse(q["world_entry_verified"] or q["actual_gpu_draw_verified"] or q["pixel_proof"])
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--log",type=Path)
    p.add_argument("--watch",type=Path)
    p.add_argument("--run-id")
    p.add_argument("--fresh",action="store_true")
    p.add_argument("--single",action="store_true")
    p.add_argument("--pid-stable",action="store_true")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=[__file__],verbosity=2)
        return
    if not(a.log and a.watch and a.run_id and a.out):p.error("log, watch, run-id, out required")
    with a.log.open("rb") as f:raw=f.read(MAX_BYTES+1)
    q=classify(raw,a.run_id,json.loads(a.watch.read_text()),a.fresh,a.single,a.pid_stable)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_OWNER_STARTUP "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
