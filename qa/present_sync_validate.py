#!/usr/bin/env python3
"""Extend the already accepted unique-frame oracle with actual synchronization reuse markers."""
import json
import re
import sys
from pathlib import Path
import present_reuse_validate as base
from present_validate import need

ROOT=Path("evidence")

def sync_check(logs,mode):
    result=base.markers(logs,mode)
    n=result["image_count"]
    config=[l for l in logs if l.startswith("VWS_CONFIG ")]
    need(config==[f"VWS_CONFIG slots=2 acquire_semaphores=2 present_semaphores={n} fences=2 commands=2"],"sync allocation")
    sync=[l for l in logs if l.startswith("VWS_SYNC ")]
    need(len(sync)==12,"sync frame count")
    slot_uses=[0,0];image_uses=[0]*n
    records=[]
    frames=[l for l in logs if l.startswith("VWP_FRAME ")]
    for f,index in enumerate(result["indices"]):
        slot=f%2
        row=f"VWS_SYNC frame={f} slot={slot} image={index} prior_slot_uses={slot_uses[slot]} prior_image_uses={image_uses[index]} wait=0 reset_cmd=0 reset_fence=0"
        need(sync[f]==row and logs.index(row)<logs.index(frames[f]),"sync reuse identity or ordering")
        if f:need(logs.index(frames[f-1])<logs.index(row),"stale sync marker")
        records.append({"frame":f,"slot":slot,"image":index,"prior_slot_uses":slot_uses[slot],"prior_image_uses":image_uses[index]})
        slot_uses[slot]+=1;image_uses[index]+=1
    need(slot_uses==[6,6],"slot reuse")
    need(sum(x>0 for x in image_uses)==len(set(result["indices"])),"image use census")
    return {"slots":2,"acquire_semaphores":2,"fences":2,"commands":2,"present_semaphores":n,"slot_uses":slot_uses,"image_uses":image_uses,"records":records,"slot_reuses":10,"present_semaphore_reuses":len(result["reuses"])}

def selftest():
    base.selftest()
    good=["VWP_BACKEND device=SwiftShader abi=x86_64","VWP_SWAPCHAIN width=320 height=592 images=4 format=37 colorspace=0 present=FIFO transform=1 alpha=8","VWS_CONFIG slots=2 acquire_semaphores=2 present_semaphores=4 fences=2 commands=2"]
    for i in range(12):
        if i:good.append(f"VWP_TOUCH frame={i}")
        good.extend([f"VWS_SYNC frame={i} slot={i%2} image={i%4} prior_slot_uses={i//2} prior_image_uses={i//4} wait=0 reset_cmd=0 reset_fence=0",f"VWP_FRAME frame={i} image={i%4} draw=3 present=0 fence=0 phase={i}"])
    need(sync_check(good,"swiftshader")["slot_reuses"]==10,"positive control")
    negatives=[
        [x for x in good if not x.startswith("VWS_SYNC frame=5 ")],
        [x.replace("present_semaphores=4","present_semaphores=2") for x in good],
        [x.replace("frame=3 slot=1","frame=3 slot=0") for x in good],
        [x.replace("frame=4 slot=0 image=0","frame=4 slot=0 image=1") for x in good],
        [x.replace("prior_slot_uses=5","prior_slot_uses=4") for x in good],
        [x.replace("prior_image_uses=2","prior_image_uses=1") for x in good],
        [x.replace("reset_fence=0","reset_fence=1") for x in good],
    ]
    for n in negatives:
        try:sync_check(n,"swiftshader")
        except ValueError:continue
        raise ValueError("negative sync control accepted")
    print("VWS_CONTROLS_PASS sync_controls=8")

def check(mode,pid):
    rows=(ROOT/"vwp-runtime.txt").read_text().splitlines()
    logs=[re.search(r"\s+(\d+)\s+\d+\s+[IEWD]\s+RaftQaPresent:\s+(.*)$",line) for line in rows if "RaftQaPresent:" in line]
    need(logs and all(m is not None and m[1]==pid for m in logs),"same process")
    result=sync_check([m[2] for m in logs],mode)
    base.check(mode,pid)
    data=json.loads((ROOT/"vwr-receipt.json").read_text())
    data["synchronization"]=result
    data["concurrent_frames_tested"]=False
    (ROOT/"vws-receipt.json").write_text(json.dumps(data,indent=2)+"\n")
    print("VWS_PASS slots=2 slot_reuses=10 present_semaphore_reuses=%d presents=12 screenshot_points=216 concurrent_frames=false admission=false"%result["present_semaphore_reuses"])

if __name__=="__main__":
    if sys.argv[1]=="selftest":selftest()
    else:
        need(sys.argv[1]=="check","argument")
        check(sys.argv[2],sys.argv[3])
