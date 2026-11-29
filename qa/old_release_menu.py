#!/usr/bin/env python3
"""Discover a visible menu action from two screens in one local OCR pass.
No guessing coordinates, creating worlds, uploading screenshots or raw OCR text.
"""
import csv
import io
import json
import os
import re
import subprocess
import time

from PIL import Image, ImageChops, ImageOps
import old_obb_audit as audit
import old_release_startup as startup
import old_release_visual as visual
import old_release_lifecycle as lifecycle

TARGET = "new world"
LABELS = {TARGET, "load world", "join world", "settings", "options", "credits",
          "exit", "quit", "play", "new game", "continue", "create world",
          "world name", "game mode", "difficulty", "allow friends to join",
          "friendly fire", "create", "start", "cancel", "back", "normal",
          "easy", "hard", "peaceful", "creative"}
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
            word=r["text"].strip().casefold().removesuffix(":")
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
    interaction_self_test()
    stationary_touch_self_test()
    capture_context_self_test()


def capture_context(expected,status,current,state):
    if status=="running" and current!=expected:
        return "pid_changed"
    if status!="running":
        return status
    if not state["window_focused"]:
        return "focus_unverified"
    if not state["activity_resumed"]:
        return "activity_not_resumed"
    if state["app_surfaceview_layer_count"]<1:
        return "surface_missing"
    return "verified"


def probe_context(expected):
    status,current=lifecycle.pid_probe()
    if status!="running" or current!=expected:
        return capture_context(expected,status,current,{}),dict(pid_status=status,same_pid=current==expected)
    state=visual.surface_state()
    # Check the process after the window queries as well.
    status,current=lifecycle.pid_probe()
    reason=capture_context(expected,status,current,state)
    return reason,dict(pid_status=status,same_pid=current==expected,
                       window_focused=state["window_focused"],
                       activity_resumed=state["activity_resumed"],
                       surface_count=state["app_surfaceview_layer_count"],
                       focus_evidence=state["focus_evidence"],
                       focus_details=state["focus_details"],
                       focus_command_rc=state["focus_command_rc"])


def capture_context_self_test():
    good=dict(window_focused=True,activity_resumed=True,app_surfaceview_layer_count=2)
    expected={"123"}
    cases=[
        ("verified","running",{"123"},good),
        ("pid_changed","running",{"124"},good),
        ("transport_unavailable","transport_unavailable",set(),{}),
        ("query_unavailable","query_unavailable",set(),{}),
        ("not_running","not_running",set(),{}),
        ("focus_unverified","running",{"123"},dict(good,window_focused=False)),
        ("activity_not_resumed","running",{"123"},dict(good,activity_resumed=False)),
        ("surface_missing","running",{"123"},dict(good,app_surfaceview_layer_count=0)),
    ]
    for reason,status,current,state in cases:
        audit.require(capture_context(expected,status,current,state)==reason,
                      "Capture context control failed: "+reason)
    print("MENU_CAPTURE_CONTEXT_CONTROLS_PASS count="+str(len(cases)),flush=True)


def capture(expected,stage):
    # Retry only observation, never interaction. Each accepted screenshot
    # has its own independently verified pre/post context. An interrupted
    # attempt cannot be used for OCR or for a tap.
    failures=[]
    for attempt in range(1,7):
        pre,detail=probe_context(expected)
        if pre=="pid_changed":
            print("MENU_CAPTURE_CONTEXT "+json.dumps(dict(stage=stage,attempt=attempt,
                  phase="before",reason=pre,**detail),sort_keys=True),flush=True)
            raise ValueError("Game process changed before capture")
        if pre!="verified":
            failures.append(pre)
            print("MENU_CAPTURE_CONTEXT "+json.dumps(dict(stage=stage,attempt=attempt,
                  phase="before",reason=pre,**detail),sort_keys=True),flush=True)
            time.sleep(4)
            continue
        try:
            p=subprocess.run(["adb","exec-out","screencap","-p"],capture_output=True,check=True,timeout=45)
            audit.require(p.stdout.startswith(b"\x89PNG\r\n\x1a\n") and len(p.stdout)<32*1024**2,"Bad PNG")
            with Image.open(io.BytesIO(p.stdout)) as source:
                audit.require(source.format=="PNG" and source.width*source.height<=8_000_000,"Bad PNG dimensions")
                source.load()
                image=source.convert("RGB")
        except (subprocess.SubprocessError,ValueError,OSError) as exc:
            reason=type(exc).__name__+":"+str(getattr(exc,"returncode","unavailable"))
            failures.append(reason)
            print("MENU_CAPTURE_ERROR "+json.dumps(dict(stage=stage,attempt=attempt,
                  reason=reason)),flush=True)
            time.sleep(4)
            continue
        post,detail=probe_context(expected)
        if post=="pid_changed":
            print("MENU_CAPTURE_CONTEXT "+json.dumps(dict(stage=stage,attempt=attempt,
                  phase="after",reason=post,**detail),sort_keys=True),flush=True)
            raise ValueError("Game process changed after capture")
        if post!="verified":
            failures.append(post)
            print("MENU_CAPTURE_CONTEXT "+json.dumps(dict(stage=stage,attempt=attempt,
                  phase="after",reason=post,**detail),sort_keys=True),flush=True)
            time.sleep(4)
            continue
        print("MENU_CAPTURE_VERIFIED "+json.dumps(dict(stage=stage,attempt=attempt,
              rejected_attempts=failures,width=image.width,height=image.height)),flush=True)
        return image
    print("MENU_CAPTURE_EXHAUSTED "+json.dumps(dict(stage=stage,failures=failures,
          health=lifecycle.emulator_health()),sort_keys=True),flush=True)
    raise ValueError("No independently verified foreground capture: "+stage)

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



FORM_ACTIONS = {"create world", "create", "start"}
FORM_FIELDS = {"world name", "game mode", "difficulty", "allow friends to join", "friendly fire"}
FORM_MODES = {"normal", "easy", "hard", "peaceful", "creative"}


def stable_box(found,label,width,height):
    if len(found)!=2 or any(len(f.get(label,[]))!=1 for f in found):
        return None
    a,b=(f[label][0] for f in found)
    if any(abs(x-y)>max(4,min(width,height)//40) for x,y in zip(a,b)):
        return None
    x1,y1=max(a[0],b[0]),max(a[1],b[1])
    x2,y2=min(a[2],b[2]),min(a[3],b[3])
    return (x1,y1,x2,y2) if 0<=x1<x2<=width and 0<=y1<y2<=height and x2-x1>=5 and y2-y1>=4 else None


def form_evidence(before,after,width,height):
    if len(before)!=2 or len(after)!=2:
        return dict(actions=[],fields=[],modes=[],verified=False)
    previous=set(before[0])|set(before[1])
    new={label for label in (FORM_ACTIONS|FORM_FIELDS|FORM_MODES)-previous
         if stable_box(after,label,width,height)}
    actions=sorted(new&FORM_ACTIONS)
    fields=sorted(new&FORM_FIELDS)
    modes=sorted(new&FORM_MODES)
    return dict(actions=actions,fields=fields,modes=modes,
                verified=bool(actions and (fields or len(modes)>=2)))


def interaction_self_test():
    def pair(*labels):
        return [{label:[(20+40*i,20+20*i,55+40*i,32+20*i)]
                 for i,label in enumerate(labels)} for _ in range(2)]
    before=pair("new world","load world")
    good=pair("world name","create world","normal")
    audit.require(form_evidence(before,good,640,320)["verified"],"Positive form control")
    modes=pair("create","normal","hard")
    audit.require(form_evidence(before,modes,640,320)["verified"],"Positive mode control")
    duplicate=pair("create world","world name")
    duplicate[1]["create world"].append((200,200,230,214))
    shifted=pair("create world","world name")
    shifted[1]["world name"]=[(200,200,230,214)]
    missing=pair("create world","world name")
    missing[1].pop("world name")
    for label,prior,post in [
        ("unchanged",before,before),("action_only",before,pair("create world")),
        ("field_only",before,pair("world name")),("duplicate_action",before,duplicate),
        ("shifted_field",before,shifted),("single_frame",before,missing),
        ("old_form",good,good),("one_mode",before,pair("create","normal"))]:
        audit.require(not form_evidence(prior,post,640,320)["verified"],"False form: "+label)
    print("MENU_FORM_CONTROLS_PASS positive=2 negative=8",flush=True)


def crop_difference(a,b,rect):
    hist=ImageChops.difference(a.crop(rect).convert("RGB"),b.crop(rect).convert("RGB")).histogram()
    return sum((i%256)*n for i,n in enumerate(hist))/(3*(rect[2]-rect[0])*(rect[3]-rect[1]))



HOLD_MS = 2400


def stationary_touch_args(point, target):
    x,y=point
    if not (target[0]<=x<target[2] and target[1]<=y<target[3]):
        raise ValueError("Touch point outside verified label")
    return ("shell","input","touchscreen","swipe",str(x),str(y),str(x),str(y),str(HOLD_MS))


def input_path_report(records,session):
    selected=lifecycle.event_window(records,session,0)
    ready=[e for e in selected if (e.get("area"),e.get("operation"))==("input","touch_pointer_ready")]
    focus=[e for e in selected if (e.get("area"),e.get("operation"))==("lifecycle","focus")]
    pause=[e for e in selected if (e.get("area"),e.get("operation"))==("lifecycle","pause")]
    fps=[]
    for e in selected:
        if (e.get("area"),e.get("operation"))==("performance","sample"):
            f=startup.fields(e["detail"])
            if f.get("scene")=="MainMenuScene":
                try:
                    v=float(f.get("fps","nan"))
                    if 0<v<=1000:
                        fps.append(v)
                except ValueError:
                    pass
    return dict(touch_pointer_ready_count=len(ready),
                last_unity_focus=focus[-1]["detail"].strip().lower() if focus else None,
                last_unity_pause=pause[-1]["detail"].strip().lower() if pause else None,
                latest_main_menu_fps=fps[-4:])


def stationary_touch_self_test():
    expected=("shell","input","touchscreen","swipe","38","214","38","214","2400")
    audit.require(stationary_touch_args((38,214),(10,208,66,220))==expected,
                  "Stationary touch command mismatch")
    for point in [(9,214),(66,214),(38,220),(38,207)]:
        try:
            stationary_touch_args(point,(10,208,66,220))
        except ValueError:
            continue
        raise ValueError("Outside-label touch accepted")
    print("MENU_STATIONARY_TOUCH_CONTROLS_PASS positive=1 negative=4",flush=True)


def open_form(expected,session,prior,images,point):
    w,h=images[0].size
    target=stable_box(prior,TARGET,w,h)
    anchor=stable_box(prior,"load world",w,h)
    audit.require(target and anchor and target[3]<anchor[1],"No distinct stable New/Load World controls")
    audit.require(not (set(prior[0])|set(prior[1])) & (FORM_ACTIONS|FORM_FIELDS),
                  "Creation form labels already visible before the tap")
    # OCR can take seconds. Re-read both label regions immediately before
    # the ordinary tap to ensure they have not materially changed.
    fresh=capture(expected,"before_stationary_touch")
    audit.require(fresh.size==(w,h),"Screen changed after menu discovery")
    regions=(target,anchor)
    diffs=[min(crop_difference(fresh,img,rect) for img in images) for rect in regions]
    print("MENU_PRECLICK_REGION_CHECK "+json.dumps(dict(mean_rgb_differences=diffs)),flush=True)
    audit.require(all(d<=18 for d in diffs),"Menu label region changed before input")
    records,access=startup.get_records()
    audit.require(access=="readable" and lifecycle.admitted_session(records)==session,
                  "Application session changed before tap")
    reason,detail=probe_context(expected)
    print("MENU_PRETOUCH_CONTEXT "+json.dumps(dict(reason=reason,**detail),sort_keys=True),flush=True)
    audit.require(reason=="verified","Application focus or PID changed before touch")
    boundary=max(e["sequence"] for e in lifecycle.event_window(records,session,0))
    # Separate stationary-touch experiment. The previous short tap was
    # delivered by ADB but the menu remained unchanged. At around 1 FPS,
    # holding across frames is an independent hypothesis, not a known fix.
    print("MENU_INPUT_PATH_BEFORE "+json.dumps(input_path_report(records,session),sort_keys=True),flush=True)
    args=stationary_touch_args(point,target)
    begun=time.monotonic()
    rc,_=startup.command(*args,timeout=20)
    elapsed=round((time.monotonic()-begun)*1000)
    print("MENU_NEW_WORLD_STATIONARY_TOUCH "+json.dumps(dict(rc=rc,point=point,
          requested_duration_ms=HOLD_MS,command_elapsed_ms=elapsed,
          sequence_boundary=boundary)),flush=True)
    audit.require(rc==0 and elapsed>=HOLD_MS-100,"Stationary touch request failed or returned too soon")
    time.sleep(30)
    a=capture(expected,"after_touch_first")
    time.sleep(8)
    b=capture(expected,"after_touch_second")
    audit.require(a.size==b.size==(w,h),"Screen geometry changed after tap")
    after=recognize_pair([a,b])
    evidence=form_evidence(prior,after,w,h)
    records,access=startup.get_records()
    same_session=access=="readable" and lifecycle.admitted_session(records)==session
    new_frames=len(lifecycle.main_frames(lifecycle.event_window(records,session,boundary))) if same_session else 0
    final_reason,final_context=probe_context(expected)
    foreground=final_reason=="verified"
    label_diffs={label:[round(crop_difference(fresh,img,rect),3) for img in (a,b)]
                 for label,rect in ((TARGET,target),("load world",anchor))}
    report=dict(first=after[0],second=after[1],form=evidence,
                same_session=same_session,new_main_menu_frame_windows=new_frames,
                foreground=foreground,recognition_calls_total=2,
                input_path_after=input_path_report(records,session) if same_session else None,
                original_label_region_differences=label_diffs,
                final_context_reason=final_reason,final_context=final_context,
                gesture="stationary_touchscreen_2400ms")
    print("MENU_NEW_WORLD_FORM_OBSERVATION "+json.dumps(report,sort_keys=True),flush=True)
    passed=bool(evidence["verified"] and same_session and new_frames>0 and foreground)
    print("HISTORICAL_MENU_INTERACTION_GATES build=112 menu_click_requested=true gesture=stationary_touchscreen_2400ms "
          f"creation_form_verified={str(passed).lower()} "
          "create_world_requested=false world_entry_verified=false gameplay_verified=false "
          "screenshots_published=false raw_ocr_published=false",flush=True)
    audit.require(passed,"New World form transition not independently established")


def observe():
    expected=startup.pids()
    audit.require(len(expected)==1,"No unique game PID")
    records,access=startup.get_records()
    session=lifecycle.admitted_session(records)
    audit.require(access=="readable" and session and lifecycle.main_frames(
                  lifecycle.event_window(records,session,0)),"No admitted stable menu scene")
    a=capture(expected,"discovery_first")
    time.sleep(6)
    b=capture(expected,"discovery_second")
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
    if os.environ.get("QA_MENU_OPEN_FORM")=="true":
        open_form(expected,session,found,[a,b],point)
