#!/usr/bin/env python3
"""Discover a visible menu action from two screens in one local OCR pass.
No guessing coordinates, creating worlds, uploading screenshots or raw OCR text.
"""
import csv
import io
import json
import re
import subprocess
import time

from PIL import Image, ImageOps
import old_obb_audit as audit
import old_release_startup as startup
import old_release_visual as visual
import old_release_lifecycle as lifecycle

TARGET = "new world"
LABELS = {TARGET, "load world", "join world", "settings", "options", "credits",
          "exit", "quit", "play", "new game", "continue", "create world"}
ANCHORS = {"load world", "join world", "settings", "options", "credits", "exit", "quit"}
SCALE = 3
GAP = 100


def boxes(tsv, width, height):
    """Return only allowlisted exact phrases confined to either source screen."""
    rows = csv.DictReader(io.StringIO(tsv),delimiter="\t")
    lines = {}
    for r in rows:
        try:
            if r["level"] != "5":
                continue
            conf=float(r["conf"])
            x,y,w,h=(int(r[k]) for k in ("left","top","width","height"))
            word=r["text"].strip().casefold()
            if not (0<=x<x+w<=width*SCALE and w>0 and h>0):
                continue
            offset=height*SCALE+GAP
            screen=0 if 0<=y<y+h<=height*SCALE else (1 if offset<=y<y+h<=offset+height*SCALE else None)
            if screen is None:
                continue
            # Low confidence and nonalphabetic tokens remain in their
            # original positions so a phrase cannot bridge a rejected word.
            token=word if conf>=65 and re.fullmatch(r"[a-z]+",word) else None
            key=(screen,r["page_num"],r["block_num"],r["par_num"],r["line_num"])
            lines.setdefault(key,[]).append((x,y-screen*offset,w,h,token))
        except (KeyError,ValueError,TypeError):
            continue
    found=[{},{}]
    for key,words in lines.items():
        words.sort()
        # Exact complete line, not a fragment embedded in a longer sentence.
        if any(w[4] is None for w in words):
            continue
        label=" ".join(w[4] for w in words)
        if label not in LABELS:
            continue
        x1=min(w[0] for w in words); y1=min(w[1] for w in words)
        x2=max(w[0]+w[2] for w in words); y2=max(w[1]+w[3] for w in words)
        found[key[0]].setdefault(label,[]).append((x1//SCALE,y1//SCALE,
                      (x2+SCALE-1)//SCALE,(y2+SCALE-1)//SCALE))
    return found


def candidate(found,width,height):
    if len(found)!=2:
        return None
    if not (set(found[0]) & set(found[1]) & ANCHORS):
        return None
    if any(len(f.get(TARGET,[]))!=1 for f in found):
        return None
    a,b=(f[TARGET][0] for f in found)
    if any(abs(x-y)>max(4,min(width,height)//40) for x,y in zip(a,b)):
        return None
    # Tap within the intersection, not an extrapolated UI coordinate.
    x1,y1=max(a[0],b[0]),max(a[1],b[1])
    x2,y2=min(a[2],b[2]),min(a[3],b[3])
    if not (0<=x1<x2<=width and 0<=y1<y2<=height and x2-x1>=8 and y2-y1>=4):
        return None
    return ((x1+x2)//2,(y1+y2)//2)


def self_test():
    header="level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
    def fixture(duplicate=False, bad=False, shift=0, anchor=True, extra=False):
        rows=[]
        for i in range(2):
            offset=i*(320*SCALE+GAP)
            def word(block,idx,x,y,w,text,conf=90):
                rows.append("\t".join(map(str,(5,1,block,1,1,idx,x,y+offset,w,24,conf,text))))
            delta=shift if i else 0
            word(1,1,90+delta,120,48,"NEW")
            word(1,2,145+delta,120,75,"WORLD",30 if bad and i else 90)
            if extra and i:
                word(1,3,230,120,60,"NOW")
            if anchor:
                word(2,1,90,180,115,"SETTINGS")
            if duplicate and i:
                word(3,1,360,300,48,"NEW");word(3,2,415,300,75,"WORLD")
        return header+"\n".join(rows)
    yes=boxes(fixture(),640,320)
    audit.require(candidate(yes,640,320)==(52,44),"Positive OCR layout fixture")
    for label,opts in [("duplicate",{"duplicate":True}),("low_confidence",{"bad":True}),
                       ("moving_target",{"shift":90}),("no_anchor",{"anchor":False}),
                       ("longer_line",{"extra":True})]:
        audit.require(candidate(boxes(fixture(**opts),640,320),640,320) is None,
                      "False positive: "+label)
    print("MENU_OCR_LAYOUT_CONTROLS_PASS positive=1 negative=5",flush=True)


def capture(expected):
    pre=visual.surface_state()
    audit.require(startup.pids()==expected and pre["window_focused"] and
                  pre["activity_resumed"] and pre["app_surfaceview_layer_count"]>0,
                  "No verified foreground before capture")
    p=subprocess.run(["adb","exec-out","screencap","-p"],capture_output=True,check=True,timeout=45)
    audit.require(p.stdout.startswith(b"\x89PNG\r\n\x1a\n") and len(p.stdout)<32*1024**2,"Bad PNG")
    with Image.open(io.BytesIO(p.stdout)) as source:
        audit.require(source.format=="PNG" and source.width*source.height<=8_000_000,"Bad PNG dimensions")
        source.load()
        image=source.convert("RGB")
    post=visual.surface_state()
    audit.require(startup.pids()==expected and post["window_focused"] and
                  post["activity_resumed"] and post["app_surfaceview_layer_count"]>0,
                  "No verified foreground after capture")
    return image


def recognize_pair(images):
    w,h=images[0].size
    audit.require(images[1].size==(w,h) and 320<=w<=1920 and 200<=h<=1080 and w>h,
                  "Inconsistent or excessive screen dimensions")
    batch=Image.new("L",(w*SCALE,2*h*SCALE+GAP),255)
    for i,image in enumerate(images):
        prepared=ImageOps.autocontrast(image.convert("L")).resize((w*SCALE,h*SCALE),Image.Resampling.LANCZOS)
        batch.paste(prepared,(0,i*(h*SCALE+GAP)))
    stream=io.BytesIO()
    batch.save(stream,format="PNG")
    # One local recognition call for both screenshots. Nothing is persisted or
    # sent to an external service. Do not emit OCR output or source pixels.
    p=subprocess.run(["tesseract","stdin","stdout","-l","eng","--psm","11","tsv"],
                     input=stream.getvalue(),capture_output=True,timeout=90,check=True)
    audit.require(len(p.stdout)<=2*1024**2,"Excessive OCR output")
    return boxes(p.stdout.decode("utf-8",errors="replace"),w,h)


def observe():
    expected=startup.pids()
    audit.require(len(expected)==1,"No unique game PID")
    records,access=startup.get_records()
    session=lifecycle.admitted_session(records)
    audit.require(access=="readable" and session and lifecycle.main_frames(
                  lifecycle.event_window(records,session,0)),"No admitted stable menu scene")
    a=capture(expected)
    time.sleep(6)
    b=capture(expected)
    found=recognize_pair([a,b])
    w,h=a.size
    point=candidate(found,w,h)
    print("MENU_VISIBLE_ACTION_DISCOVERY "+json.dumps(dict(
          screen_size=[w,h],first=found[0],second=found[1],
          stable_new_world_point=point,recognition_calls=1),sort_keys=True),flush=True)
    # This discovery stage intentionally does not click. A later interaction
    # must independently verify the target and the resulting UI state.
    print("HISTORICAL_MENU_DISCOVERY_GATES build=112 "
          f"new_world_target_discovered={str(point is not None).lower()} "
          "menu_click_requested=false world_entry_verified=false "
          "screenshots_published=false raw_ocr_published=false",flush=True)
    audit.require(point is not None,"No independently stable New World label in the two screens")
