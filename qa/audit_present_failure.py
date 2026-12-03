#!/usr/bin/env python3
"""Forensic audit of the two fixed failed authored presentation archives.
No guest run or new screenshots; audit completion never means presentation PASS.
"""
import collections
import io
import json
import os
import re
import sys
import zipfile
from pathlib import Path
from PIL import Image
from audit_compute_archives import need, sha, get_json, get_api, zip_members, selftest

RUN=47137679359
COMMIT="2a94bacabd73e43dec1f331a9bb35f9b1640d5c2"
COHORT={
    "lavapipe": (15738164429,43033,"sha256:77bb70005ea37e38fe8eb7906350ef0a007a3f2c3e7affc7fc71fb0d5ac68312",1),
    "swiftshader": (15738114374,43849,"sha256:cf496442e23d7d26b506cfc76b23dd2b3306a3a35028356c16a83fcc2c08029f",3),
}
NAMES=("baseline","flipped","restored")
Image.MAX_IMAGE_PIXELS=4096*4096

def match(rgb,target):
    return max(abs(a-b) for a,b in zip(rgb,target))<=32

def color(rgb):
    for name,target in (("red",(255,0,0)),("green",(0,255,0)),("blue",(0,0,255)),("black",(0,0,0)),("white",(255,255,255))):
        if match(rgb,target): return name
    return "other"

def sample(data,phase):
    with Image.open(io.BytesIO(data),formats=["PNG"]) as im:
        w,h=im.size
        need(64<=w<=4096 and 64<=h<=4096,"PNG dimension bound")
        img=im.convert("RGB")
    points=[]
    for y in (h*3//8,h//2,h*5//8):
        for f in (2,3,4,6,7,8):
            x=w*f//10
            rgb=list(img.getpixel((x,y)))
            target=[255,0,0] if (f<5)!=bool(phase&1) else [0,255,0]
            points.append({"x":x,"y":y,"rgb":rgb,"expected":target,"pass":match(rgb,target)})
    # Sample a bounded, evenly spaced grid across the screen, not just the acceptance points.
    grid={}
    for side in (0,1):
        bins=collections.Counter()
        for yi in range(1,20):
            for xi in range(1,10):
                x=w*(xi+10*side)//20
                y=h*yi//20
                bins[color(img.getpixel((x,y)))]+=1
        grid["left" if side==0 else "right"]=dict(sorted(bins.items()))
    return {"width":w,"height":h,"points":points,"pass":all(p["pass"] for p in points)},grid

def describe(points):
    labels=[color(p["rgb"]) for p in points]
    return {"matched":sum(p["pass"] for p in points),
            "opposite":sum(match(p["rgb"],[p["expected"][1],p["expected"][0],0]) for p in points),
            "labels":labels,"rgb":[p["rgb"] for p in points],
            "left":dict(collections.Counter(labels[i] for i in range(18) if i%6<3)),
            "right":dict(collections.Counter(labels[i] for i in range(18) if i%6>=3))}

def inspect(files,mode,stages):
    lines=files["vwp-runtime.txt"].decode("utf-8").splitlines()
    logs=[l.split("RaftQaPresent: ",1)[1] for l in lines if "RaftQaPresent: " in l]
    backend=[l for l in logs if l.startswith("VWP_BACKEND ")]
    swap=[l for l in logs if l.startswith("VWP_SWAPCHAIN ")]
    frames=[l for l in logs if l.startswith("VWP_FRAME ")]
    touches=[l for l in logs if l.startswith("VWP_TOUCH ")]
    failures=[l for l in logs if "VWP_FAIL" in l or "VWP_JNI_FAIL" in l]
    need(len(backend)==len(swap)==1 and len(frames)==stages and not failures,"native marker census")
    need(("llvmpipe" if mode=="lavapipe" else "SwiftShader") in backend[0],"backend identity")
    m=re.fullmatch(r"VWP_SWAPCHAIN width=(\d+) height=(\d+) images=(\d+) format=(\d+) colorspace=(\d+) present=FIFO transform=(\d+) alpha=(\d+)",swap[0])
    need(m is not None,"swapchain marker")
    width,height,nimages,fmt,colorspace,transform,alpha=map(int,m.groups())
    need(1<=nimages<=16,"image census")
    for i,l in enumerate(frames):
        p=re.fullmatch(r"VWP_FRAME frame=(\d+) image=(\d+) draw=3 present=0 fence=0 phase=(\d+)",l)
        need(p is not None and int(p[1])==i and int(p[2])<nimages and int(p[3])==i%2,"frame marker")
    need(touches==["VWP_TOUCH frame="+str(i) for i in range(1,stages)],"touch marker census")
    out=[]
    for phase in range(stages):
        name=NAMES[phase]
        rows=[json.loads(l) for l in files[f"vwp-{name}-attempts.jsonl"].decode().splitlines()]
        need(1<=len(rows)<=6 and [r["attempt"] for r in rows]==list(range(1,len(rows)+1)),"attempt census")
        need(all(len(r["points"])==18 and r["pass"]==all(p["pass"] for p in r["points"]) for r in rows),"attempt point census")
        need(all(not r["pass"] for r in rows[:-1]),"unexpected prior success")
        need(rows[-1]["pass"]==(phase<stages-1),"expected observed stage boundary")
        need(rows[-1]["pass"] or len(rows)==6,"failed capture attempt bound")
        raw=files[f"vwp-{name}.png"]
        last,grid=sample(raw,phase)
        need(last=={k:v for k,v in rows[-1].items() if k!="attempt"},"last PNG independent replay")
        first_digest=None
        if not rows[0]["pass"]:
            first=files[f"vwp-{name}-first-mismatch.png"]
            observed,_=sample(first,phase)
            need(observed=={k:v for k,v in rows[0].items() if k!="attempt"},"first PNG independent replay")
            first_digest=sha(first)
        descriptions=[]
        for row in rows:
            for p in row["points"]:
                need(p["pass"]==match(p["rgb"],p["expected"]),"reported point threshold")
            descriptions.append({"attempt":row["attempt"],**describe(row["points"])})
        result={"phase":phase,"name":name,"attempts":descriptions,"passed":last["pass"],"width":last["width"],"height":last["height"],
                "last_png_sha256":sha(raw),"first_mismatch_sha256":first_digest,"last_grid":grid}
        out.append(result)
        print("VWP_FORENSIC_FRAME "+json.dumps({"backend":mode,"phase":phase,"size":[last["width"],last["height"]],
              "attempts":len(rows),"last":describe(last["points"]),"last_grid":grid},separators=(",",":")),flush=True)
    return {"backend":backend[0],"swapchain":{"width":width,"height":height,"images":nimages,"format":fmt,
             "colorspace":colorspace,"transform":transform,"alpha":alpha},
            "frames":frames,"touches":touches,"captures":out,"observed_successful_screenshots":stages-1,
            "presentation_acceptance":False}

def audit():
    need(os.environ.get("GITHUB_REPOSITORY")=="alwansan/raf" and
         os.environ.get("GITHUB_REF")=="refs/heads/qa/android-emulator","branch scope")
    token=os.environ["GITHUB_TOKEN"]
    run=get_json("/actions/runs/%d"%RUN,token)
    need(run["id"]==RUN and run["head_sha"]==COMMIT and run["head_branch"]=="qa/android-emulator" and
         run["status"]=="completed" and run["conclusion"]=="failure","historical failed run identity")
    results={}
    for mode,(aid,size,digest,stages) in COHORT.items():
        meta=get_json("/actions/artifacts/%d"%aid,token)
        need(meta["id"]==aid and meta["workflow_run"]["id"]==RUN and meta["expired"] is False and
             meta["size_in_bytes"]==size and meta["digest"]==digest,"artifact identity")
        data=get_api("/actions/artifacts/%d/zip"%aid,token,archive=True)
        files=zip_members(data,size,digest)
        result=inspect(files,mode,stages)
        result.update({"artifact_id":aid,"zip_sha256":sha(data),"zip_bytes":len(data),"members":len(files)})
        results[mode]=result
        print("VWP_FORENSIC_NATIVE "+json.dumps({"backend":mode,"device":result["backend"],"swapchain":result["swapchain"],
            "frames":result["frames"],"touches":result["touches"]},separators=(",",":")),flush=True)
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/vwp-forensic-audit.json").write_text(json.dumps({"schema":1,"status":"AUDIT_COMPLETE",
        "source_run":RUN,"source_commit":COMMIT,"source_conclusion":"failure","new_guest_runs":0,
        "presentation_acceptance":False,"game":False,"backends":results},indent=2)+"\n")
    print("VWP_FORENSIC_AUDIT_PASS archives=2 presentation_acceptance=false new_guest_runs=0",flush=True)

if __name__=="__main__":
    try:
        selftest()
        audit()
    except (ValueError,KeyError,OSError,zipfile.BadZipFile) as exc:
        print("VWP_FORENSIC_AUDIT_FAIL type="+type(exc).__name__,file=sys.stderr,flush=True)
        if isinstance(exc,ValueError) and not isinstance(exc,json.JSONDecodeError):
            print("VWP_FORENSIC_CATEGORY "+str(exc),file=sys.stderr,flush=True)
        sys.exit(1)
