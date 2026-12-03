#!/usr/bin/env python3
"""Independent screenshot sampling; do not infer full frame or game parity."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image

ROOT=Path("evidence")
NAMES=("baseline","flipped","restored")
def need(ok,why):
    if not ok: raise ValueError(why)
def sample(path,phase):
    with Image.open(path) as raw:
        img=raw.convert("RGB")
    w,h=img.size
    need(w>=64 and h>=64,"screenshot dimensions")
    out=[]
    for y in (h*3//8,h//2,h*5//8):
        for frac in (2,3,4,6,7,8):
            x=w*frac//10
            rgb=img.getpixel((x,y))
            want_red=(frac<5) != bool(phase&1)
            target=(255,0,0) if want_red else (0,255,0)
            out.append({"x":x,"y":y,"rgb":list(rgb),"expected":list(target),
                        "pass":max(abs(a-b) for a,b in zip(rgb,target))<=32})
    return {"width":w,"height":h,"points":out,"pass":all(x["pass"] for x in out)}
def capture(phase):
    name=NAMES[phase]
    for attempt in range(1,7):
        path=ROOT/f"vwp-{name}.png"
        result=subprocess.run(["adb","-s","emulator-5554","exec-out","screencap","-p"],check=True,stdout=subprocess.PIPE,timeout=8)
        path.write_bytes(result.stdout)
        reading=sample(path,phase)
        with (ROOT/f"vwp-{name}-attempts.jsonl").open("a") as f:
            f.write(json.dumps({"attempt":attempt,**reading})+"\n")
        if reading["pass"]:
            print(f"VWP_CAPTURE_PASS frame={phase} points=18 attempt={attempt}",flush=True)
            return
        if attempt==1:(ROOT/f"vwp-{name}-first-mismatch.png").write_bytes(result.stdout)
        time.sleep(1)
    raise ValueError("screenshot samples not matched")
def check(mode):
    lines=(ROOT/"vwp-runtime.txt").read_text().splitlines()
    logs=[line.split("RaftQaPresent: ",1)[1] for line in lines if "RaftQaPresent: " in line]
    need(not any("VWP_FAIL" in line or "VWP_JNI_FAIL" in line for line in logs),"native failure")
    b=[x for x in logs if x.startswith("VWP_BACKEND ")]
    need(len(b)==1 and b[0].endswith("abi=x86_64"),"backend census")
    need(("SwiftShader" in b[0]) if mode=="swiftshader" else ("llvmpipe" in b[0]),"backend identity")
    sc=[x for x in logs if x.startswith("VWP_SWAPCHAIN ")]
    need(len(sc)==1 and "present=FIFO" in sc[0],"swapchain census")
    frames=[x for x in logs if x.startswith("VWP_FRAME ")]
    need(len(frames)==3,"present census")
    for i,frame in enumerate(frames):
        need(re.fullmatch(rf"VWP_FRAME frame={i} image=\d+ draw=3 present=0 fence=0 phase={i&1}",frame) is not None,"frame marker")
    need([x for x in logs if x.startswith("VWP_TOUCH ")]==["VWP_TOUCH frame=1","VWP_TOUCH frame=2"],"touch census")
    results=[sample(ROOT/f"vwp-{name}.png",i) for i,name in enumerate(NAMES)]
    need(all(x["pass"] for x in results),"screenshot sample gate")
    need(len({(x["width"],x["height"]) for x in results})==1,"screen size changed")
    (ROOT/"vwp-pixel-receipt.json").write_text(json.dumps({"mode":mode,"frames":results,"sampled_points":54,"draws":3,"presents":3,"game":False},indent=2)+"\n")
    print("VWP_VALIDATE_PASS frames=3 presents=3 draws=3 touches=2 screenshot_points=54 admission=false")
if __name__=="__main__":
    if sys.argv[1]=="capture":capture(int(sys.argv[2]))
    else:
        need(sys.argv[1]=="check" and sys.argv[2] in ("lavapipe","swiftshader"),"argument")
        check(sys.argv[2])
