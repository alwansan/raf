"""Numerical acceptance of private source-derived draw differential; only aggregate leaves runner."""
import argparse,base64,copy,hashlib,json,math,struct
from pathlib import Path
SIZE=8
SEED=(.125,-.25,.75,.5)
CAM=(-.75,.5,.25,1.)
CAL=(.375,-.5,2.,.625)
FORMATS=("RGFloat","ARGBFloat")
MODES=("explicit","implicit")
CONTEXT="private_fixed_variant_builtin_vertex_authored_inputs"

def req(ok,reason):
    if not ok: raise ValueError(reason)

def pixels(value):
    data=base64.b64decode(value,validate=True)
    req(len(data)==SIZE*SIZE*16,"readback_size")
    return list(struct.iter_unpack("<4f",data))

def finite(p): return all(math.isfinite(v) for v in p)
def color(c,f): return (c[0],c[1],0.,1.) if f=="RGFloat" else c
def matches(a,b): return finite(a) and all(abs(x-y)<=1e-5 for x,y in zip(a,b))

def verify(raw,run_id,variant,editor_ok):
    req(raw["run_id"]==run_id and raw["variant"]==variant and variant in (0,1),"run_binding")
    req(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and raw["context"]==CONTEXT,"context")
    req(raw["completed"] is True and editor_ok and raw["source_candidate_supported"] is True
        and raw["shader_pass_count"]==7 and raw["shader_errors"]==0,"editor_or_shader_gate")
    req(raw["declared_texture_properties"]==raw["bound_texture_properties"]==2,"texture_properties")
    req(all(matches(p,CAL) for p in pixels(raw["calibration"])),"calibration")
    expected={(f,p,i,m) for f in FORMATS for p in (2,5) for i in (0,1) for m in MODES}
    observed={}
    summary=[]
    for row in raw["rows"]:
        key=(row["format"],row["pass"],row["input"],row["mode"])
        req(key in expected and key not in observed,"row_identity")
        f,p,i,m=key
        req(row["active_before"]==row["active_after"]=="active"
            and row["camera_before"]==row["camera_after"]=="camera","target_roles")
        req(len(row["pre"])==len(row["post"])==2,"target_count")
        pre,cam_pre=map(pixels,row["pre"])
        post,cam_post=map(pixels,row["post"])
        req(all(matches(x,color(SEED,f)) for x in pre),"pre_active_calibration")
        req(all(matches(x,color(CAM,f)) for x in cam_pre),"pre_camera_calibration")
        nonfinite=sum(not finite(x) for x in post)
        changed=sum(finite(x) and not matches(x,y) for x,y in zip(post,pre))
        cam_changes=sum(not matches(x,y) for x,y in zip(cam_post,cam_pre))
        observed[key]=post
        summary.append({"format":f,"pass":p,"input":i,"mode":m,"changed_active_pixels":changed,
                        "nonfinite_active_pixels":nonfinite,"changed_camera_pixels":cam_changes})
    req(set(observed)==expected,"missing_rows")
    pairs=[]
    for f in FORMATS:
        for p in (2,5):
            for i in (0,1):
                a=observed[f,p,i,"explicit"];b=observed[f,p,i,"implicit"]
                diff=sum(not matches(x,y) for x,y in zip(a,b))
                pairs.append({"format":f,"pass":p,"input":i,"different_pixels":diff})
    sensitivity=[]
    for f in FORMATS:
        for p in (2,5):
            a=observed[f,p,0,"implicit"];b=observed[f,p,1,"implicit"]
            sensitivity.append({"format":f,"pass":p,"input_changed_pixels":sum(not matches(x,y) for x,y in zip(a,b))})
    ok=all(x["changed_active_pixels"]>0 and x["nonfinite_active_pixels"]==x["changed_camera_pixels"]==0 for x in summary) and all(x["different_pixels"]==0 for x in pairs)
    return {"status":"PASS_PRIVATE_FIXED_VARIANT_DESTINATION_DIFFERENTIAL" if ok else "INCONCLUSIVE_PRIVATE_SOURCE_DRAW",
        "variant":variant,"run_id":run_id,"accepted_destination_differential":ok,"rows":summary,"pairs":pairs,
        "input_sensitivity":sensitivity,"pixel_reads":len(summary)*SIZE*SIZE*4+SIZE*SIZE,
        "authored_input_only":True,"original_program_derived_fixed_variant":True,
        "original_material_CB_sampler_runtime_binding_proven":False,"original_keyword_runtime_selection_proven":False,
        "original_game_runtime_verified":False,"water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}

def enc(c): return base64.b64encode(struct.pack("<4f",*c)*(SIZE*SIZE)).decode()
def fixture():
    rows=[]
    for f in FORMATS:
        for p in (2,5):
            for i in (0,1):
                for m in MODES:
                    rows.append(dict(format=f,pass_=p,input=i,mode=m,active_before="active",active_after="active",
                        camera_before="camera",camera_after="camera",pre=[enc(color(SEED,f)),enc(color(CAM,f))],
                        post=[enc(color((2.,1.+i,.25,.75),f)),enc(color(CAM,f))]))
                    rows[-1]["pass"]=rows[-1].pop("pass_")
    return dict(run_id="test",variant=0,unity="2021.3.45f2",backend="Vulkan",context=CONTEXT,completed=True,
        source_candidate_supported=True,shader_pass_count=7,shader_errors=0,declared_texture_properties=2,
        bound_texture_properties=2,calibration=enc(CAL),rows=rows)
def selftest():
    raw=fixture()
    req(verify(raw,"test",0,True)["accepted_destination_differential"],"positive")
    for field,value in [("shader_errors",1),("variant",1),("bound_texture_properties",1)]:
        f=copy.deepcopy(raw);f[field]=value
        try: verify(f,"test",0,True)
        except ValueError: pass
        else: raise ValueError("invalid_fixture")
    for which in ("no_write","camera_write","mismatch","nonfinite"):
        f=copy.deepcopy(raw);r=f["rows"][0]
        if which=="no_write":r["post"][0]=r["pre"][0]
        if which=="camera_write":r["post"][1]=r["pre"][0]
        if which=="mismatch":r["post"][0]=enc((3.,4.,0.,1.))
        if which=="nonfinite":r["post"][0]=enc((math.nan,0.,0.,1.))
        req(not verify(f,"test",0,True)["accepted_destination_differential"],"invalid_differential")
    print("GT_BUILTIN_SOURCE_DRAW_8_AUTHORED_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path)
    p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path);p.add_argument("--run-id");p.add_argument("--variant",type=int);p.add_argument("--outcome")
    a=p.parse_args()
    if a.selftest:selftest();return
    result={"status":"INCONCLUSIVE_PRIVATE_SOURCE_DRAW","variant":a.variant,"run_id":a.run_id,
        "accepted_destination_differential":False,"editor_outcome":a.outcome,"original_game_runtime_verified":False,
        "water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}
    try:
        req(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<512*1024,"missing_raw")
        stage=json.loads(a.stage.read_text())
        req(stage["status"]=="PRIVATE_BUILTIN_SOURCE_DRAW_STAGED" and stage["variant"]==a.variant
            and stage["only_vertex_passes_changed"]==[2,5] and stage["original_fragment_bodies_retained"]==7
            and stage["verified_builtin_column_orientation"] is True and stage["original_render_states_retained"] is True
            and [p["pass"] for p in stage["passes"]]==[2,5]
            and all(p["source_fragment_retranslation_exact"] is True and p["source_fragment_body_unchanged"] is True
                    and p["matrix_read_counts"]==[4,4] and p["input_semantics"]==2 for p in stage["passes"]),"stage_binding")
        data=a.raw.read_bytes();result=verify(json.loads(data),a.run_id,a.variant,a.outcome=="success")
        result["candidate_sha256"]=stage["candidate_sha256"]
        result["original_fragment_retained_in_candidate"]=True
        result["builtin_column_vertex_candidate"]=True
        result["full_changed_rows"]=sum(r["changed_active_pixels"]==64 for r in result["rows"])
        result["private_raw_sha256"]=hashlib.sha256(data).hexdigest()
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        # Do not echo arbitrary source or private log text.
        result["failure_category"]=str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<64 else "receipt_rejected"
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("GT_BUILTIN_SOURCE_DRAW_SAFE",json.dumps(result,separators=(",",":")))
    if not result["accepted_destination_differential"]:raise SystemExit(1)
if __name__=="__main__":main()
