#!/usr/bin/env python3
"""Prove observed repeated swapchain image use with unique frame colors."""
import collections
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image
from present_validate import need
ROOT=Path("evidence")
COLORS={"r":(255,0,0),"g":(0,255,0),"b":(0,0,255),"y":(255,255,0),"c":(0,255,255),"m":(255,0,255)}
PAIRS=("rg","gr","by","yb","cm","mc","rb","br","gm","mg","yc","cy")
def sample(path,frame):
    with Image.open(path) as raw:img=raw.convert("RGB")
    w,h=img.size
    need(64<=w<=4096 and 64<=h<=4096,"screen bounds")
    result=[]
    for y in (h*3//8,h//2,h*5//8):
        for frac in (2,3,4,6,7,8):
            x=w*frac//10
            rgb=img.getpixel((x,y))
            expected=COLORS[PAIRS[frame][int(frac>=5)]]
            error=max(abs(a-b) for a,b in zip(rgb,expected))
            result.append({"x":x,"y":y,"rgb":list(rgb),"expected":list(expected),"error":error,"pass":error<=32})
    return {"width":w,"height":h,"points":result,"pass":all(p["pass"] for p in result)}
def capture(frame):
    path=ROOT/f"vwr-frame{frame:02}.png"
    for attempt in range(1,7):
        path.write_bytes(subprocess.run(["adb","-s","emulator-5554","exec-out","screencap","-p"],check=True,stdout=subprocess.PIPE,timeout=8).stdout)
        row=sample(path,frame)
        with (ROOT/f"vwr-frame{frame:02}-attempts.jsonl").open("a") as f:f.write(json.dumps({"attempt":attempt,**row})+"\n")
        if row["pass"]:
            print(f"VWR_CAPTURE_PASS frame={frame} points=18 attempt={attempt}",flush=True);return
        if attempt==1:(ROOT/f"vwr-frame{frame:02}-first-mismatch.png").write_bytes(path.read_bytes())
        time.sleep(1)
    raise ValueError("unique frame colors not matched")
def markers(logs,mode):
    need(not any("VWP_FAIL" in l or "VWP_JNI_FAIL" in l for l in logs),"native failure")
    backend=[l for l in logs if l.startswith("VWP_BACKEND ")]
    swap=[l for l in logs if l.startswith("VWP_SWAPCHAIN ")]
    need(len(backend)==len(swap)==1,"single swapchain/backend")
    need(("llvmpipe" if mode=="lavapipe" else "SwiftShader") in backend[0] and backend[0].endswith("abi=x86_64"),"backend")
    m=re.search(r" images=(\d+) .*present=FIFO ",swap[0])
    need(m is not None and 1<=int(m[1])<12,"image population")
    count=int(m[1])
    frames=[l for l in logs if l.startswith("VWP_FRAME ")]
    need(len(frames)==12,"frame count")
    indices=[]
    for i,l in enumerate(frames):
        f=re.fullmatch(r"VWP_FRAME frame=(\d+) image=(\d+) draw=3 present=0 fence=0 phase=(\d+)",l)
        need(f is not None and int(f[1])==i and int(f[2])<count and int(f[3])==i,"frame identity")
        indices.append(int(f[2]))
        if i:
            touch=f"VWP_TOUCH frame={i}"
            need(touch in logs and logs.index(frames[i-1])<logs.index(touch)<logs.index(l),"ordered touch")
    need([l for l in logs if l.startswith("VWP_TOUCH ")]==[f"VWP_TOUCH frame={i}" for i in range(1,12)],"touch census")
    seen={}
    reuses=[]
    for f,image in enumerate(indices):
        if image in seen:reuses.append({"image":image,"prior":seen[image],"current":f})
        seen[image]=f
    need(len(reuses)>=12-count and all(PAIRS[r["prior"]]!=PAIRS[r["current"]] for r in reuses),"actual changed-image reuse")
    return {"backend":backend[0],"swapchain":swap[0],"image_count":count,"indices":indices,"reuses":reuses}
def selftest():
    need(len(set(PAIRS))==12 and all(len(set(x))==2 for x in PAIRS),"unique ordered pairs")
    # Every incorrect prior frame is separated by at least nine of the 18 sample positions.
    need(all(sum(a!=b for a,b in zip(x,y))*9>=9 for i,x in enumerate(PAIRS) for j,y in enumerate(PAIRS) if i!=j),"stale discriminator")
    good=["VWP_BACKEND device=SwiftShader abi=x86_64","VWP_SWAPCHAIN width=320 height=592 images=4 format=37 colorspace=0 present=FIFO transform=1 alpha=8"]
    for i in range(12):
        if i:good.append(f"VWP_TOUCH frame={i}")
        good.append(f"VWP_FRAME frame={i} image={i%4} draw=3 present=0 fence=0 phase={i}")
    need(len(markers(good,"swiftshader")["reuses"])==8,"positive marker control")
    negatives=[good[:-1],good+["VWP_BACKEND device=SwiftShader abi=x86_64"],
        [l.replace("images=4","images=12") for l in good],
        [l.replace("phase=11","phase=3") for l in good],
        [l.replace("image=3","image=4") for l in good],
        [l for l in good if l!="VWP_TOUCH frame=4"]]
    for x in negatives:
        try:markers(x,"swiftshader")
        except ValueError:continue
        raise ValueError("negative marker accepted")
    print("VWR_CONTROLS_PASS marker_controls=7 distinct_frame_pairs=12 stale_pair_discriminators=132")
def check(mode,pid):
    raw=(ROOT/"vwp-runtime.txt").read_text().splitlines()
    rows=[re.search(r"\s+(\d+)\s+\d+\s+[IEWD]\s+RaftQaPresent:\s+(.*)$",l) for l in raw if "RaftQaPresent:" in l]
    need(rows and all(m is not None and m[1]==pid for m in rows),"same process")
    result=markers([m[2] for m in rows],mode)
    readings=[]
    for f in range(12):
        reading=sample(ROOT/f"vwr-frame{f:02}.png",f)
        need(reading["pass"],"frame screenshot")
        attempts=[json.loads(l) for l in (ROOT/f"vwr-frame{f:02}-attempts.jsonl").read_text().splitlines()]
        need(1<=len(attempts)<=6 and attempts[-1]=={"attempt":len(attempts),**reading} and all(not a["pass"] for a in attempts[:-1]),"capture receipt")
        for suffix in ("before","after"):
            focus=(ROOT/f"vwp-focus-frame{f}-{suffix}.txt").read_text().splitlines()
            need(len(focus)==1 and re.search(r"org\.raft\.qa\.present/(?:org\.raft\.qa\.present\.)?PresentProbe(?:[\s}]|$)",focus[0]),"fixture focus")
        readings.append({"frame":f,"attempts":len(attempts),**reading})
    need(len({(r["width"],r["height"]) for r in readings})==1,"screen size")
    result.update({"pid":pid,"captures":readings,"sampled_points":216,"max_error":max(p["error"] for r in readings for p in r["points"]),"game":False})
    (ROOT/"vwr-receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print("VWR_PASS frames=12 presents=12 touches=11 screenshot_points=216 focus=24 image_count=%d observed_reuses=%d max_error=%d admission=false"%(result["image_count"],len(result["reuses"]),result["max_error"]))
if __name__=="__main__":
    if sys.argv[1]=="capture":capture(int(sys.argv[2]))
    elif sys.argv[1]=="check":check(sys.argv[2],sys.argv[3])
    else:
        need(sys.argv[1]=="selftest","argument");selftest()
