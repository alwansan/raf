"""Independent numerical oracle and screenshot gate for the authored fixture."""
import argparse,json,math,pathlib,re
from PIL import Image
PANELS=("target_intensity","reference_light","reverse_direction","flat_normal","code_half","linear_half_explicit_srgb","depth_on","depth_off")
BASE=(160,112,64)
NORMALS=((128,128,255),(205,128,230),(128,128,0),(255,128,128))
POINTS=[(((i%2)+(x+.5)/2)/2,((i//2)+(y+.5)/2)/4)
        for i in range(8) for y in range(2) for x in range(2)]
def lit(rgb,sign,scale):
    v=[2*c/255-1 for c in rgb]
    nz=v[2]/math.sqrt(sum(x*x for x in v))
    return tuple(round(c*(.25+.75*scale*max(0,sign*nz))) for c in BASE)
def decode(x):
    x=x/255
    return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def encode(x):
    return round(255*(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055))
def expected(stage):
    out=[lit(n,1,int(stage==1)) for n in NORMALS]
    out.extend(lit(n,1,1) for n in NORMALS)
    out.extend(lit(n,-1,1) for n in NORMALS)
    out.extend([lit(NORMALS[0],1,1)]*4)
    out.extend([tuple(round(x*.5) for x in BASE)]*4)
    out.extend([tuple(encode(decode(x)*.5) for x in BASE)]*4)
    out.extend([(32,192,80)]*4+[(224,80,32)]*4)
    return out
def close(a,b,t):
    return len(a)==len(b) and all(abs(x-y)<=t for x,y in zip(a,b))
def changed(a,b,t):
    return [i for i,(x,y) in enumerate(zip(a,b)) if not close(x,y,t)]
def controls():
    a,b=expected(0),expected(1)
    assert len(a)==len(b)==32 and changed(a,b,8)==[0,1]
    assert b[:4]==a[4:8] and a[:4]!=b[:4]
    assert changed(a[4:8],a[8:12],8)
    assert changed(a[4:8],a[12:16],8)
    assert len(changed(a[16:20],a[20:24],8))==4
    assert len(changed(a[24:28],a[28:32],8))==4
    print("LIGHT_REFERENCE_CONTROLS_PASS authored CPU oracle only")
def verify(p):
    records={};errors=[]
    def near(label,a,b,t):
        if not close(a,b,t):errors.append(f"{label}: {a} expected {b} tolerance {t}")
    pattern=re.compile(r"FRAME stage=(\d+) width=(\d+) height=(\d+) rgba=([0-9,;]+)")
    for rep in (1,2):
        log=(p/f"r{rep}-fixture.log").read_text()
        if "BACKEND GLES_DRAW GL_RENDERER=" not in log or "GL_VERSION=OpenGL ES" not in log:
            errors.append(f"r{rep}: GLES execution missing")
        if not re.search(r"PROCESS pid=\d+ os.arch=(?:x86_64|amd64) is64Bit=true",log):
            errors.append(f"r{rep}: process ABI")
        depths=[int(v) for v in re.findall(r"DEPTH_BITS=(\d+)",log)]
        if not depths or min(depths)<16:errors.append(f"r{rep}: depth bits")
        if re.findall(r"TOUCH stage=(\d+)",log)!=["1","2"]:errors.append(f"r{rep}: touch order")
        bindings=re.findall(r"LIGHT stage=(\d+) targetIntensity=(\d+) controls=invariant",log)
        if list(dict.fromkeys(bindings))!=[("0","0"),("1","1"),("2","0")]:
            errors.append(f"r{rep}: intensity sequence")
        frames=pattern.findall(log)
        if list(dict.fromkeys(int(v[0]) for v in frames))!=[0,1,2]:
            errors.append(f"r{rep}: frame sequence")
        for stage in (0,1,2):
            label=f"r{rep}-s{stage}";es=expected(stage)
            entries=[v for v in frames if int(v[0])==stage]
            if not entries:errors.append(label+" missing frame");continue
            w,h=map(int,entries[-1][1:3]);gl=[]
            for entry in entries:
                if tuple(map(int,entry[1:3]))!=(w,h):errors.append(label+" viewport drift")
                gl=[tuple(map(int,v.split(","))) for v in entry[3].split(";")]
                if len(gl)!=32:errors.append(label+" GL count")
                for i,(a,b) in enumerate(zip(gl,es)):near(label+f" GL {i}",a,b+(255,),4)
            with Image.open(p/f"{label}.png") as im:
                img=im.convert("RGB")
                if img.size!=(w,h):errors.append(label+" screenshot viewport")
                ss=[]
                for i,(x,y) in enumerate(POINTS):
                    cx,cy=int(img.width*x),int(img.height*y)
                    for dy in range(-3,4):
                        for dx in range(-3,4):
                            rgb=img.getpixel((cx+dx,cy+dy));ss.append(rgb)
                            near(label+f" ROI {i}",rgb,es[i],8)
            records[label]={"viewport":[w,h],"depth_bits":depths,"gl_rgba":gl,"screenshot_roi_rgb":ss,"expected_rgb":es}
        a,b,c=(records.get(f"r{rep}-s{i}") for i in (0,1,2))
        if not all((a,b,c)):continue
        if not a["viewport"]==b["viewport"]==c["viewport"]:errors.append(f"r{rep}: viewport drift")
        for key,n in (("gl_rgba",1),("screenshot_roi_rgb",49)):
            aa,bb,cc=a[key],b[key],c[key]
            if not len(aa)==len(bb)==len(cc)==32*n:errors.append(f"r{rep} {key}: sample count");continue
            if changed(aa,cc,2):errors.append(f"r{rep} {key}: rollback")
            if changed(aa,bb,8)!=list(range(2*n)):errors.append(f"r{rep} {key}: target causal change")
            if changed(aa[2*n:],bb[2*n:],2):errors.append(f"r{rep} {key}: invariant controls")
            if changed(bb[:4*n],bb[4*n:8*n],2):errors.append(f"r{rep} {key}: target/reference parity")
            for l,r in ((1,2),(1,3),(4,5),(6,7)):
                if not changed(aa[4*l*n:4*(l+1)*n],aa[4*r*n:4*(r+1)*n],8):
                    errors.append(f"r{rep} {key}: {PANELS[l]} versus {PANELS[r]} not detected")
    for stage in (0,1,2):
        a,b=(records.get(f"r{i}-s{stage}") for i in (1,2))
        if a and b:
            if a["viewport"]!=b["viewport"]:errors.append(f"stage {stage}: relaunch viewport")
            for key in ("gl_rgba","screenshot_roi_rgb"):
                if len(a[key])!=len(b[key]) or changed(a[key],b[key],2):
                    errors.append(f"stage {stage}: relaunch {key}")
    result={"classification":"AUTHORED_GLES_LIGHT_NORMAL_EXPLICIT_SRGB_DEPTH_ONLY",
        "pass":len(records)==6 and not errors,"frames":records,"errors":errors,"panels":PANELS,
        "target_changed_regions":[0,1],"gl_tolerance":4,"screenshot_tolerance":8,"repeat_tolerance":2,
        "roi_pixels_per_frame":1568}
    (p/"pixel-check.json").write_text(json.dumps(result,indent=2)+"\n")
    if not result["pass"]:
        print("\n".join(errors[:20]));raise SystemExit("Lighting visual measurement failed")
    print("PASS: light intensity A/B/A x2, normal/color/depth controls, 192 GL samples, 9408 screenshot ROI samples; authored GLES only")
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=pathlib.Path,nargs="?")
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args();controls()
    if not args.self_test:
        if args.directory is None:parser.error("directory required")
        verify(args.directory)
