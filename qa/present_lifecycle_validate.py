#!/usr/bin/env python3
"""Check two real Vulkan surface generations, using the unchanged pixel oracle."""
import json
import re
import sys
from pathlib import Path
from present_validate import sample, NAMES, need

ROOT=Path("evidence")
def marker_check(logs,mode):
    need(not any("VWL_FAIL" in l or "VWP_FAIL" in l or "VWP_JNI_FAIL" in l for l in logs),"native or lifecycle failure")
    need(sum(l.startswith("VWL_ACTIVITY instance=") for l in logs)==1,"activity instance census")
    need(not any(l.startswith("VWL_ACTIVITY_DESTROYED") for l in logs),"activity replaced")
    def select(prefix):return [l for l in logs if l.startswith(prefix)]
    need(select("VWL_READY ")==[f"VWL_READY gen={g} frame={f}" for g in (1,2) for f in range(3)],"ready generation census")
    need(select("VWL_TOUCH ")==[f"VWL_TOUCH gen={g} frame={f}" for g in (1,2) for f in (1,2)],"touch generation census")
    creates=select("VWL_CREATE ")
    need(len(creates)==2 and all(re.fullmatch(rf"VWL_CREATE gen={g} width=\d+ height=\d+",l) for g,l in enumerate(creates,1)),"surface creation census")
    need(select("VWL_DESTROY ")==["VWL_DESTROY gen=1"],"surface destruction census")
    need(select("VWL_RELEASE_COMPLETE ")==["VWL_RELEASE_COMPLETE gen=1"] and select("VWP_RELEASED")==["VWP_RELEASED"],"native release census")
    need(select("VWL_STOP ")==["VWL_STOP gen=1"],"background census")
    begin1=logs.index(creates[0]);begin2=logs.index(creates[1])
    end1=logs.index("VWL_READY gen=1 frame=2")
    destroy=logs.index("VWL_DESTROY gen=1");release=logs.index("VWP_RELEASED");done=logs.index("VWL_RELEASE_COMPLETE gen=1")
    stop=logs.index("VWL_STOP gen=1")
    need(begin1<end1<destroy<release<done<begin2 and end1<stop<begin2,"release ordering")
    summaries=[]
    for gen,part in ((1,logs[begin1:begin2]),(2,logs[begin2:])):
        backends=[l for l in part if l.startswith("VWP_BACKEND ")]
        swaps=[l for l in part if l.startswith("VWP_SWAPCHAIN ")]
        frames=[l for l in part if l.startswith("VWP_FRAME ")]
        need(len(backends)==len(swaps)==1 and len(frames)==3,"native generation census")
        need(("llvmpipe" if mode=="lavapipe" else "SwiftShader") in backends[0] and backends[0].endswith("abi=x86_64"),"backend identity")
        m=re.fullmatch(r"VWP_SWAPCHAIN width=(\d+) height=(\d+) images=(\d+) format=(\d+) colorspace=(\d+) present=FIFO transform=(\d+) alpha=(\d+)",swaps[0])
        need(m is not None and 1<=int(m[3])<=16,"swapchain marker")
        for i,line in enumerate(frames):
            f=re.fullmatch(r"VWP_FRAME frame=(\d+) image=(\d+) draw=3 present=0 fence=0 phase=(\d+)",line)
            need(f is not None and int(f[1])==i and int(f[2])<int(m[3]) and int(f[3])==i%2,"frame marker")
            need(part.index(line)<part.index(f"VWL_READY gen={gen} frame={i}"),"native frame before ready")
        summaries.append({"generation":gen,"backend":backends[0],"swapchain":swaps[0],"frames":frames})
    return summaries

def selftest():
    def gen(g):
        a=[f"VWL_CREATE gen={g} width=320 height=592","VWP_BACKEND device=SwiftShader Device (Subzero) api=1.3.0 graphics_present_family=0 abi=x86_64","VWP_SWAPCHAIN width=320 height=592 images=4 format=37 colorspace=0 present=FIFO transform=1 alpha=8"]
        for f in range(3):
            if f:a.append(f"VWL_TOUCH gen={g} frame={f}")
            a.extend([f"VWP_FRAME frame={f} image={f} draw=3 present=0 fence=0 phase={f%2}",f"VWL_READY gen={g} frame={f}"])
        return a
    good=["VWL_ACTIVITY instance=1"]+gen(1)+["VWL_STOP gen=1","VWL_DESTROY gen=1","VWP_RELEASED","VWL_RELEASE_COMPLETE gen=1"]+gen(2)
    need(len(marker_check(good,"swiftshader"))==2,"valid control")
    variants=[
        [l for l in good if l!="VWP_RELEASED"],
        [l for l in good if l!="VWL_STOP gen=1"],
        [l if l!="VWL_READY gen=2 frame=0" else "VWL_READY gen=1 frame=0" for l in good],
        good+["VWL_ACTIVITY instance=2"],
        [l if l!="VWL_RELEASE_COMPLETE gen=1" else "VWL_FAIL release" for l in good],
        [l if l!="VWL_CREATE gen=2 width=320 height=592" else "VWL_CREATE gen=1 width=320 height=592" for l in good],
    ]
    for x in variants:
        try:marker_check(x,"swiftshader")
        except ValueError:continue
        raise ValueError("negative control accepted")
    print("VWL_CONTROLS_PASS controls=7")

def check(mode,pid):
    raw=(ROOT/"vwp-runtime.txt").read_text().splitlines()
    rows=[re.search(r"\s+(\d+)\s+\d+\s+[IEWD]\s+RaftQaPresent:\s+(.*)$",l) for l in raw if "RaftQaPresent:" in l]
    need(rows and all(m is not None and m[1]==pid for m in rows),"same process log census")
    summaries=marker_check([m[2] for m in rows],mode)
    results=[]
    for g in (1,2):
        for i,name in enumerate(NAMES):
            result=sample(ROOT/f"vwp-g{g}-{name}.png",i)
            need(result["pass"],"actual screenshot gate")
            attempts=[json.loads(l) for l in (ROOT/f"vwp-g{g}-{name}-attempts.jsonl").read_text().splitlines()]
            need(1<=len(attempts)<=6 and attempts[-1]=={"attempt":len(attempts),**result},"capture receipt")
            need(all(not row["pass"] for row in attempts[:-1]),"earlier capture status")
            for suffix in ("before","after"):
                focus=(ROOT/f"vwp-focus-g{g}-frame{i}-{suffix}.txt").read_text().splitlines()
                need(len(focus)==1 and re.search(r"org\.raft\.qa\.present/(?:org\.raft\.qa\.present\.)?PresentProbe(?:[\s}]|$)",focus[0]),"fixture focus")
            results.append({"generation":g,"frame":i,**result})
    need(len({(x["width"],x["height"]) for x in results})==1,"screen size changed")
    need(all(a["swapchain"]==summaries[0]["swapchain"] and a["backend"]==summaries[0]["backend"] for a in summaries),"swapchain or backend changed")
    (ROOT/"vwl-receipt.json").write_text(json.dumps({"mode":mode,"pid":pid,"generations":summaries,"captures":results,
        "sampled_points":108,"surface_recreated":True,"same_process":True,"game":False},indent=2)+"\n")
    print("VWL_PASS generations=2 releases=1 presents=6 draws=6 touches=4 screenshot_points=108 same_process=true admission=false")

if __name__=="__main__":
    selftest()
    if sys.argv[1]=="check":check(sys.argv[2],sys.argv[3])
    else:need(sys.argv[1]=="selftest","argument")
