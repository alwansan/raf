"""Independent authored mesh/material/UV screenshot and framebuffer oracle."""
import argparse, hashlib, json, pathlib, re, struct
from PIL import Image

OBJECT=((192,64,32),(32,160,64),(48,96,224),(224,192,48))
GROUND=((48,96,64),(112,144,80),(144,112,64),(64,80,112))
WHITE=(255,255,255)
PANELS=("target_binding","reference","flip_u","flip_v","object_tint","white_tint","ground_repeat","ground_single")
N=128
POINTS=[(((i%2)+(x+.5)/4)/2,((i//2)+(y+.5)/4)/4)
        for i in range(8) for y in range(4) for x in range(4)]
def digest(data):return hashlib.sha256(data).hexdigest()
def tex_bytes(palette):return bytes(v for pixel in palette for v in (*pixel,255))
def hashes():
    vertices=bytearray();indices=bytearray()
    for i in range(8):
        l=-1+i%2;r=l+1;t=1-(i//2)/2;b=t-.5
        u0,u1=(1,0) if i==2 else (0,2) if i==6 else (0,1)
        v0,v1=(1,0) if i==3 else (0,2) if i==6 else (0,1)
        for xyuv in ((l,t,u0,v0),(r,t,u1,v0),(l,b,u0,v1),(r,b,u1,v1)):
            vertices.extend(struct.pack("<4f",*xyuv))
        indices.extend(struct.pack("<6H",*(i*4+j for j in (0,2,1,1,2,3))))
    assert len(vertices)==512 and len(indices)==96
    return {"vertex":digest(vertices),"index":digest(indices),"object":digest(tex_bytes(OBJECT)),
            "ground":digest(tex_bytes(GROUND)),"white":digest(tex_bytes((WHITE,)))}
def expected(stage):
    data=[]
    for i in range(8):
        for y in range(4):
            for x in range(4):
                a,b=x//2,y//2
                if i==0:rgb=OBJECT[a+2*b] if stage==1 else WHITE
                elif i==1:rgb=OBJECT[a+2*b]
                elif i==2:rgb=OBJECT[1-a+2*b]
                elif i==3:rgb=OBJECT[a+2*(1-b)]
                elif i==4:rgb=tuple(round(v*k) for v,k in zip(OBJECT[a+2*b],(.5,1,.25)))
                elif i==5:rgb=tuple(round(v*k) for v,k in zip(WHITE,(.25,.5,.75)))
                elif i==6:rgb=GROUND[x%2+2*(y%2)]
                else:rgb=GROUND[a+2*b]
                data.append(rgb)
    return data
def close(a,b,t):return len(a)==len(b) and all(abs(x-y)<=t for x,y in zip(a,b))
def changed(a,b,t):return [i for i,(x,y) in enumerate(zip(a,b)) if not close(x,y,t)]
def controls():
    a,b=expected(0),expected(1)
    assert len(a)==len(b)==N and changed(a,b,8)==list(range(16))
    assert b[:16]==a[16:32]
    for panel in (2,3,4):
        assert changed(a[16:32],a[16*panel:16*(panel+1)],8)
    assert changed(a[96:112],a[112:128],8)
    assert len(set(a[96:112]))==4 and len(set(a[112:128]))==4
    for panel in (0,2,3,4,5,6,7):
        bad=b.copy();start=panel*16
        bad[start:start+16]=([WHITE]*16 if panel!=5 else [OBJECT[0]]*16)
        assert changed(b,bad,8),f"negative control escaped: {PANELS[panel]}"
    # Distinct expected patterns for missing texture, both UV reversals, tint and repeat.
    assert len({tuple(b[i*16:(i+1)*16]) for i in (1,2,3,4,5,6,7)})==7
    print("MESH_REFERENCE_CONTROLS_PASS authored oracle only")
def verify(p):
    pattern=re.compile(r"FRAME stage=(\d+) width=(\d+) height=(\d+) rgba=([0-9,;]+)")
    hash_pattern=r"ASSETS vertex=([0-9a-f]{64}) index=([0-9a-f]{64}) object=([0-9a-f]{64}) ground=([0-9a-f]{64}) white=([0-9a-f]{64})"
    expect_hash=tuple(hashes().values())
    errors=[];records={}
    def near(label,a,b,t):
        if not close(a,b,t):errors.append(f"{label}: got {a}, expected {b}, tolerance {t}")
    for rep in (1,2):
        log=(p/f"r{rep}-fixture.log").read_text()
        if "BACKEND GLES_DRAW GL_RENDERER=" not in log or "GL_VERSION=OpenGL ES" not in log:
            errors.append(f"r{rep}: missing actual GLES")
        if not re.search(r"PROCESS pid=\d+ os.arch=(?:x86_64|amd64) is64Bit=true",log):
            errors.append(f"r{rep}: process architecture")
        if re.findall(hash_pattern,log)!=[expect_hash]:
            errors.append(f"r{rep}: authored uploaded payload SHA mismatch")
        if "MESH_LAYOUT vertices=32 indices=48 stride=16 pos_offset=0 uv_offset=8" not in log:
            errors.append(f"r{rep}: mesh layout")
        if re.findall(r"TOUCH stage=(\d+)",log)!=["1","2"]:
            errors.append(f"r{rep}: touch order")
        bindings=re.findall(r"BIND stage=(\d+) target=(white|object) other_panels=invariant",log)
        if list(dict.fromkeys(bindings))!=[("0","white"),("1","object"),("2","white")]:
            errors.append(f"r{rep}: target binding sequence")
        frames=pattern.findall(log)
        if list(dict.fromkeys(int(f[0]) for f in frames))!=[0,1,2]:
            errors.append(f"r{rep}: stage order")
        for stage in (0,1,2):
            label=f"r{rep}-s{stage}";es=expected(stage)
            entries=[f for f in frames if int(f[0])==stage]
            if not entries:
                errors.append(label+" missing frame");continue
            w,h=map(int,entries[-1][1:3])
            gl=[]
            for entry in entries:
                if tuple(map(int,entry[1:3]))!=(w,h):errors.append(label+" viewport changed")
                gl=[tuple(map(int,v.split(","))) for v in entry[3].split(";")]
                if len(gl)!=N:errors.append(label+" GL sample count")
                for i,(a,b) in enumerate(zip(gl,es)):near(label+f" GL {i}",a,b+(255,),4)
            with Image.open(p/f"{label}.png") as im:
                img=im.convert("RGB")
                if img.size!=(w,h):errors.append(label+" viewport mismatch")
                ss=[]
                for i,(x,y) in enumerate(POINTS):
                    cx,cy=int(x*img.width),int(y*img.height)
                    for dy in range(-3,4):
                        for dx in range(-3,4):
                            px=img.getpixel((cx+dx,cy+dy));ss.append(px)
                            near(label+f" ROI {i}",px,es[i],8)
            records[label]={"viewport":[w,h],"gl_rgba":gl,"screenshot_roi_rgb":ss,"expected_rgb":es}
        a,b,c=(records.get(f"r{rep}-s{i}") for i in (0,1,2))
        if not all((a,b,c)):continue
        if not a["viewport"]==b["viewport"]==c["viewport"]:errors.append(f"r{rep}: viewport drift")
        for key,n in (("gl_rgba",1),("screenshot_roi_rgb",49)):
            aa,bb,cc=a[key],b[key],c[key]
            if not len(aa)==len(bb)==len(cc)==N*n:errors.append(f"r{rep} {key}: size");continue
            if changed(aa,cc,2):errors.append(f"r{rep} {key}: rollback")
            if changed(aa,bb,8)!=list(range(16*n)):errors.append(f"r{rep} {key}: target/controls")
            if changed(bb[:16*n],bb[16*n:32*n],2):errors.append(f"r{rep} {key}: target/reference parity")
            for panel in (2,3,4):
                if not changed(aa[16*n:32*n],aa[16*panel*n:16*(panel+1)*n],8):
                    errors.append(f"r{rep} {key}: invisible {PANELS[panel]} control")
            if not changed(aa[96*n:112*n],aa[112*n:128*n],8):
                errors.append(f"r{rep} {key}: invisible ground repeat control")
    for stage in (0,1,2):
        a,b=(records.get(f"r{i}-s{stage}") for i in (1,2))
        if a and b:
            if a["viewport"]!=b["viewport"]:errors.append(f"relaunch stage {stage} viewport")
            for key in ("gl_rgba","screenshot_roi_rgb"):
                if len(a[key])!=len(b[key]) or changed(a[key],b[key],2):
                    errors.append(f"relaunch stage {stage} {key}")
    result={"classification":"AUTHORED_INDEXED_MESH_MATERIAL_VISUAL_ONLY",
        "pass":len(records)==6 and not errors,"frames":records,"errors":errors,"panels":PANELS,
        "expected_payload_sha256":hashes(),"target_changed_regions":list(range(16)),
        "gl_tolerance":4,"screenshot_tolerance":8,"repeat_tolerance":2,"roi_pixels_per_frame":6272}
    (p/"pixel-check.json").write_text(json.dumps(result,indent=2)+"\n")
    if not result["pass"]:
        print("\n".join(errors[:20]));raise SystemExit("Mesh material visual measurement failed")
    print("PASS: indexed mesh material binding A/B/A x2, 768 GL samples, 37632 screenshot samples; authored GLES only")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=pathlib.Path,nargs="?")
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    controls()
    if not args.self_test:
        if args.directory is None:parser.error("directory required")
        verify(args.directory)
