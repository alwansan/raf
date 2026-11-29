"""Strict independent verifier for authored candidate-format destination probes."""
import argparse,base64,copy,hashlib,json,math,struct
from pathlib import Path
SIZE=8
INPUT=(.375,-.5,2.,.625)
SEEDS=((-0.125,.25,.5,.75),(.75,-.25,1.25,.5),(1.5,.125,-.75,.25))
SIGNALS={2:(-.5,2.,.625,.375),5:(2.,.375,-.5,.625)}
FORMATS={"RGFloat":"R32G32_SFloat","RGHalf":"R16G16_SFloat",
         "ARGBHalf":"R16G16B16A16_SFloat","ARGBFloat":"R32G32B32A32_SFloat"}
MODES=("explicit_active","implicit")
CTX="authored_outside_camera_render_float_sample_witness"
TOL=1e-5

def require(ok,why):
    if not ok: raise ValueError(why)

def read(encoded):
    raw=base64.b64decode(encoded,validate=True)
    require(len(raw)==SIZE*SIZE*16,"byte_count")
    pixels=list(struct.iter_unpack("<4f",raw))
    require(all(math.isfinite(v) for p in pixels for v in p),"nonfinite")
    return pixels

def expect(encoded,color,why):
    pixels=read(encoded)
    maxerr=max(abs(a-b) for p in pixels for a,b in zip(p,color))
    require(maxerr<=TOL,why+":"+str(maxerr))
    return maxerr

def channel_value(color,fmt):
    return (color[0],color[1],0.,1.) if fmt.startswith("RG") else color

def verify(raw,run_id,fmt,exit_code):
    require(exit_code==0,"editor_exit")
    require(raw["run_id"]==run_id and raw["format"]==fmt and fmt in FORMATS,"binding")
    require(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and bool(raw["renderer"]),"backend")
    require(raw["context"]==CTX and raw["authored_only"] is True and raw["completed"] is True
            and raw["linear"] is True and raw["size"]==SIZE and raw["depth"]==0,"context")
    require(raw["source_format"]=="RGBAFloat" and raw["source_linear"] is True
            and raw["source_no_mips"] is True and raw["source_mips"]==1,"source_format")
    require(raw["target_graphics_formats"]==[FORMATS[fmt]]*3
            and raw["witness_format"]==FORMATS["ARGBFloat"],"graphics_format")
    maxerr=expect(raw["source_sample"],INPUT,"source_sample")
    expected={(s,p,m) for s in (0,1) for p in (2,5) for m in MODES}
    observed={}
    for row in raw["rows"]:
        s,p,m=row["swap"],row["pass"],row["mode"]
        key=(s,p,m)
        require(key in expected and key not in observed,"case_identity")
        require(row["before_active"]==row["after_active"]==s
                and row["camera_before"]==row["camera_after"]==1-s
                and row["main_camera_before"] is True and row["main_camera_after"] is True,"roles")
        require(len(row["pre"])==len(row["post"])==3,"target_count")
        for i in range(3):
            pre=channel_value(SEEDS[i],fmt)
            post=channel_value(SIGNALS[p],fmt) if i==s else pre
            maxerr=max(maxerr,expect(row["pre"][i],pre,"pre_seed"),expect(row["post"][i],post,"post_value"))
        observed[key]=[read(x) for x in row["post"]]
    require(set(observed)==expected,"missing_cases")
    pairs=0
    for s in (0,1):
        for p in (2,5):
            a=observed[s,p,"explicit_active"];b=observed[s,p,"implicit"]
            require(a==b,"implicit_explicit_exact_parity")
            pairs+=1
    return {"status":"PASS_AUTHORED_FLOAT_FORMAT_BLIT_ONLY","run_id":run_id,"format":fmt,
            "graphics_format":FORMATS[fmt],"renderer":raw["renderer"],"case_count":len(observed),
            "exact_mode_pairs":pairs,"pre_post_pixels":len(observed)*3*SIZE*SIZE*2,
            "source_sample_pixels":SIZE*SIZE,"max_abs_error":maxerr,"negative_and_hdr_rg_values_verified":True,
            "camera_and_third_target_unchanged":True,"source_allocation_format_selected_in_game":False,
            "original_shader_executed":False,"original_game_runtime_verified":False,
            "water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}

def enc(color):
    return base64.b64encode(struct.pack("<4f",*color)*(SIZE*SIZE)).decode()

def fixture(fmt):
    rows=[]
    for s in (0,1):
        for p in (2,5):
            for m in MODES:
                pre=[enc(channel_value(x,fmt)) for x in SEEDS]
                post=pre[:];post[s]=enc(channel_value(SIGNALS[p],fmt))
                rows.append({"swap":s,"pass":p,"mode":m,"before_active":s,"after_active":s,
                    "camera_before":1-s,"camera_after":1-s,"main_camera_before":True,
                    "main_camera_after":True,"pre":pre,"post":post})
    return {"run_id":"control","format":fmt,"unity":"2021.3.45f2","backend":"Vulkan","renderer":"fixture",
        "context":CTX,"authored_only":True,"completed":True,"linear":True,"size":SIZE,"depth":0,
        "source_format":"RGBAFloat","source_linear":True,"source_no_mips":True,"source_mips":1,
        "target_graphics_formats":[FORMATS[fmt]]*3,"witness_format":FORMATS["ARGBFloat"],
        "source_sample":enc(INPUT),"rows":rows}

def selftest():
    for fmt in FORMATS:
        raw=fixture(fmt)
        require(verify(raw,"control",fmt,0)["exact_mode_pairs"]==4,"positive")
        bad=[]
        f=copy.deepcopy(raw);f["rows"][0]["post"][0]=f["rows"][0]["pre"][0];bad.append(f)
        f=copy.deepcopy(raw);f["rows"][0]["post"][1]=enc(channel_value(SIGNALS[2],fmt));bad.append(f)
        f=copy.deepcopy(raw);f["target_graphics_formats"][0]="wrong";bad.append(f)
        f=copy.deepcopy(raw);f["source_sample"]=enc((0,0,0,0));bad.append(f)
        f=copy.deepcopy(raw);f["rows"].pop();bad.append(f)
        f=copy.deepcopy(raw);f["rows"][0]["post"][0]=enc((math.nan,0,0,0));bad.append(f)
        for f in bad:
            try: verify(f,"control",fmt,0)
            except ValueError: pass
            else: raise ValueError("bad_fixture_accepted")
        try: verify(raw,"control",fmt,1)
        except ValueError: pass
        else: raise ValueError("failed_editor_accepted")
    print("GT_SPECTRUM_FLOAT_32_AUTHORED_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path);p.add_argument("--out",type=Path)
    p.add_argument("--run-id");p.add_argument("--format",choices=FORMATS);p.add_argument("--exit-code",type=int)
    a=p.parse_args()
    if a.selftest: selftest();return
    require(a.raw is not None and a.out is not None and a.run_id and a.format is not None and a.exit_code is not None,"args")
    require(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<=256*1024,"raw_receipt")
    payload=a.raw.read_bytes();result=verify(json.loads(payload),a.run_id,a.format,a.exit_code)
    result["raw_sha256"]=hashlib.sha256(payload).hexdigest()
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("GT_SPECTRUM_FLOAT_SAFE",json.dumps(result,separators=(",",":")))

if __name__=="__main__": main()
