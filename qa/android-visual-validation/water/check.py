"""Check independent GLES and display samples for the actual readback bridge."""
import json,pathlib,re,sys
from PIL import Image
p=pathlib.Path(sys.argv[1])
data=json.loads((p/"bridge.json").read_text())
assert data["changed_texels"]==[6]
XS=(.125,.375,.625,.875)
YS=(.0625,.1875,.3125,.4375,.5625,.6875,.8125,.9375)
points=[(x,y) for y in YS for x in XS]
pattern=re.compile(r"FRAME stage=(\d+) width=(\d+) height=(\d+) rgba=([0-9,;]+)")
records={}
errors=[]
def near(label,a,b,t):
    if len(a)!=len(b) or any(abs(x-y)>t for x,y in zip(a,b)):
        errors.append(f"{label}: got {a} expected {b} tolerance {t}")
def close(a,b,t=2):
    return len(a)==len(b) and all(abs(x-y)<=t for x,y in zip(a,b))
def expected(key):
    # Independent visual oracle from numerical reference, not the actual texture bytes.
    grid=json.loads((p/"fft-reference.json").read_text())["grids"]["second" if key=="normal" else "sentinel"]
    water=[]; foam=[]
    for a,b in grid:
        sentinel=(a,b)==(-99,-99)
        r,g=(0,0) if sentinel else (int(2*a+128),int(2*b+128))
        base=(r,g,192)
        opacity=0 if sentinel else (.5 if a>=0 else .25)
        water.append(base)
        foam.append(tuple(round((1-opacity)*v+opacity*w) for v,w in zip(base,(240,248,255))))
    return water+foam
for rep in (1,2):
    log=(p/f"r{rep}-fixture.log").read_text()
    if "BACKEND GLES_DRAW GL_RENDERER=" not in log or "GL_VERSION=OpenGL ES" not in log:
        errors.append(f"r{rep}: missing executed GLES")
    if not re.search(r"PROCESS pid=\d+ os.arch=(?:x86_64|amd64) is64Bit=true",log):
        errors.append(f"r{rep}: no x86_64 process")
    if re.findall(r"TOUCH stage=(\d+)",log)!=["1","2"]:
        errors.append(f"r{rep}: wrong touch sequence")
    inputs=re.findall(r"INPUTS normal=([0-9a-f]+) sentinel=([0-9a-f]+)",log)
    if inputs!=[(data["normal"]["rgba8_hex"],data["sentinel"]["rgba8_hex"])]:
        errors.append(f"r{rep}: uploaded payload mismatch")
    frames=pattern.findall(log)
    if list(dict.fromkeys(int(f[0]) for f in frames))!=[0,1,2]:
        errors.append(f"r{rep}: wrong stage sequence")
    for stage in (0,1,2):
        label=f"r{rep}-s{stage}"
        es=expected("sentinel" if stage==1 else "normal")
        entries=[v for v in frames if int(v[0])==stage]
        if not entries:
            errors.append(label+" missing frame");continue
        w,h=map(int,entries[-1][1:3])
        gl=[]
        for entry in entries:
            if tuple(map(int,entry[1:3]))!=(w,h): errors.append(label+" viewport drift")
            gl=[tuple(map(int,v.split(","))) for v in entry[3].split(";")]
            if len(gl)!=32: errors.append(label+" GL count mismatch")
            for i,(a,b) in enumerate(zip(gl,es)):near(label+f" GL {i}",a,b+(255,),4)
        with Image.open(p/f"{label}.png") as raw:
            im=raw.convert("RGB")
            if im.size!=(w,h):errors.append(label+" screenshot viewport mismatch")
            shot=[]
            for i,(x,y) in enumerate(points):
                cx,cy=int(x*im.width),int(y*im.height)
                for dy in range(-3,4):
                    for dx in range(-3,4):
                        a=im.getpixel((cx+dx,cy+dy));shot.append(a)
                        near(label+f" ROI {i}",a,es[i],8)
        records[label]={"viewport":[w,h],"gl_rgba":gl,"screenshot_roi_rgb":shot,"expected_rgb":es}
    a,b,c=(records.get(f"r{rep}-s{i}") for i in (0,1,2))
    if not all((a,b,c)):continue
    if not a["viewport"]==b["viewport"]==c["viewport"]:errors.append(f"r{rep}: viewport drift")
    for key,count in (("gl_rgba",1),("screenshot_roi_rgb",49)):
        if not len(a[key])==len(b[key])==len(c[key])==32*count:
            errors.append(f"r{rep} {key}: length");continue
        changed=[]
        for i in range(32):
            aa=a[key][i*count:(i+1)*count];bb=b[key][i*count:(i+1)*count];cc=c[key][i*count:(i+1)*count]
            if not all(close(x,y) for x,y in zip(aa,cc)):errors.append(f"r{rep} {key} rollback {i}")
            flags=[not close(x,y) for x,y in zip(aa,bb)]
            if any(flags):changed.append(i)
            if i in (6,22) and not all(flags):errors.append(f"r{rep} {key} partial changed ROI {i}")
        if changed!=[6,22]:errors.append(f"r{rep} {key} changed regions {changed}")
        # In normal A the bottom foam must differ from no-foam top for all 16 texels.
        for i in range(16*count):
            if close(a[key][i],a[key][i+16*count],8):errors.append(f"r{rep} {key} foam control {i}")
        # Sentinel B has no foam at the affected texel; top/bottom must agree.
        for i in range(6*count,7*count):
            if not close(b[key][i],b[key][i+16*count]):errors.append(f"r{rep} {key} sentinel foam {i}")
for stage in (0,1,2):
    a,b=(records.get(f"r{i}-s{stage}") for i in (1,2))
    if a and b:
        for key in ("gl_rgba","screenshot_roi_rgb"):
            if len(a[key])!=len(b[key]) or not all(close(x,y) for x,y in zip(a[key],b[key])):
                errors.append(f"relaunch stage {stage} {key}")
result={"classification":"AUTHORED_FFT_READBACK_TO_GLES_VISUAL_NOT_GPU_INTEROP",
        "pass":len(records)==6 and not errors,"frames":records,"errors":errors,
        "target_changed_regions":[6,22],"gl_tolerance":4,"screenshot_tolerance":8,"repeat_tolerance":2,
        "roi_pixels_per_frame":1568}
(p/"pixel-check.json").write_text(json.dumps(result,indent=2)+"\n")
if not result["pass"]:
    print("\n".join(errors[:20]));raise SystemExit("Water visual bridge failed")
print("PASS: Vulkan RG32F readback to GLES upload, A/B/A x2, 192 GL samples, 9408 screenshot samples; authored only")
