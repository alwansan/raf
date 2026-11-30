"""Validate authored GLES readbacks and actual ADB screenshots independently."""
import json
import pathlib
import re
import sys
from PIL import Image

p = pathlib.Path(sys.argv[1])
XS, YS = (0.25, 0.75), (0.25, 0.50, 0.74, 0.90)
BG = [(32,64,96), (160,192,224)]
POS = [(128,80,64), (192,144,128)]
points = [(x,y) for y in YS for x in XS]
pattern = re.compile(r"FRAME stage=(\d+) width=(\d+) height=(\d+) rgba=([0-9,;]+)")
records = {}
errors = []

def near(label, actual, expected, tolerance):
    if len(actual) != len(expected) or any(abs(a-b)>tolerance for a,b in zip(actual,expected)):
        errors.append(f"{label}: got {actual}, expected {expected}, tolerance {tolerance}")

def compare_frames(label, first, second, tolerance):
    if len(first) != len(second):
        errors.append(f"{label}: count mismatch")
        return
    for i,(a,b) in enumerate(zip(first,second)):
        near(f"{label} point {i}",a,b,tolerance)

for repetition in (1,2):
    logfile=(p/f"r{repetition}-fixture.log").read_text()
    if "BACKEND GLES_DRAW GL_RENDERER=" not in logfile or "GL_VERSION=OpenGL ES" not in logfile:
        errors.append(f"repeat {repetition}: no actual GLES backend")
    if not re.search(r"PROCESS pid=\d+ os.arch=(?:x86_64|amd64) is64Bit=true",logfile):
        errors.append(f"repeat {repetition}: x86_64 64-bit process not established")
    if re.findall(r"TOUCH stage=(\d+)",logfile) != ["1","2"]:
        errors.append(f"repeat {repetition}: unexpected touch sequence")
    frames=pattern.findall(logfile)
    unique_stages=list(dict.fromkeys(int(f[0]) for f in frames))
    if unique_stages != [0,1,2]:
        errors.append(f"repeat {repetition}: unexpected frame sequence {unique_stages}")
    for stage in range(3):
        label=f"r{repetition}-s{stage}"
        entries=[f for f in frames if int(f[0])==stage]
        if not entries:
            errors.append(f"{label}: missing GL frame")
            continue
        _,w,h,rgba=entries[-1]
        w,h=int(w),int(h)
        expected=(POS if stage==1 else BG)+POS+BG+BG
        raw=[tuple(map(int,v.split(","))) for v in rgba.split(";")]
        if len(raw)!=8:
            errors.append(f"{label}: expected eight GL samples")
            continue
        for entry in entries:
            if entry[1:3] != (str(w),str(h)):
                errors.append(f"{label}: viewport changed within stage")
            samples=[tuple(map(int,v.split(","))) for v in entry[3].split(";")]
            compare_frames(label+" GL RGBA",samples,[v+(255,) for v in expected],4)
        with Image.open(p/f"{label}.png") as image:
            img=image.convert("RGB")
            if img.size!=(w,h):
                errors.append(f"{label}: screenshot {img.size} != viewport {(w,h)}")
            shot=[]
            for i,(x,y) in enumerate(points):
                cx,cy=int(img.width*x),int(img.height*y)
                for dy in range(-3,4):
                    for dx in range(-3,4):
                        actual=img.getpixel((cx+dx,cy+dy))
                        near(f"{label} screenshot ROI {i}/{dx}/{dy}",actual,expected[i],8)
                        shot.append(actual)
        records[label]={"viewport":[w,h],"gl_rgba":raw,"screenshot_roi_rgb":shot,
                        "expected_rgb":expected}
    a,b,c=(records.get(f"r{repetition}-s{i}") for i in range(3))
    if all((a,b,c)):
        if not a["viewport"]==b["viewport"]==c["viewport"]:
            errors.append(f"repeat {repetition}: viewport changed")
        for key in ("gl_rgba","screenshot_roi_rgb"):
            compare_frames(f"repeat {repetition} rollback {key}",a[key],c[key],2)
            # Target is first two of eight regions; remaining six must not change.
            cut=2 if key=="gl_rgba" else 2*49
            compare_frames(f"repeat {repetition} controls {key}",a[key][cut:],b[key][cut:],2)
            for i,(v,w) in enumerate(zip(a[key][:cut],b[key][:cut])):
                if max(abs(x-y) for x,y in zip(v,w))<40:
                    errors.append(f"repeat {repetition} target {key} {i}: change too small")
for stage in range(3):
    a,b=(records.get(f"r{i}-s{stage}") for i in (1,2))
    if a and b:
        for key in ("gl_rgba","screenshot_roi_rgb"):
            compare_frames(f"independent relaunch stage {stage} {key}",a[key],b[key],2)
        if a["viewport"]!=b["viewport"]:
            errors.append(f"stage {stage}: repeated viewport mismatch")
result={"classification":"AUTHORED_GLES_ALPHA_MEASUREMENT_ONLY","pass":not errors and len(records)==6,
        "gl_tolerance":4,"screenshot_tolerance":8,"rollback_tolerance":2,
        "roi_pixels_per_frame":392,"regions":["target-dark","target-light","positive-dark","positive-light",
        "negative-dark","negative-light","background-dark","background-light"],
        "frames":records,"errors":errors}
(p/"pixel-check.json").write_text(json.dumps(result,indent=2)+"\n")
if not result["pass"]:
    print("\n".join(errors[:20]))
    raise SystemExit("Authored Fire34 A/B/A measurement failed")
print("PASS: 6 frames, 48 GL samples, 2352 screenshot ROI samples, A/B/A x2; authored GLES only")
