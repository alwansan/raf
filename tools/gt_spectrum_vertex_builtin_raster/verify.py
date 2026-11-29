"""Independent exact-color/mask observations, never original water pixels."""
import argparse,base64,hashlib,json,math,struct
from pathlib import Path
SEED=(.125,-.25,.75,.5)
SIGNAL=(1.5,.5,-.5,1.)
ARMS=("authored_control","default","semantic_only","builtin_columns","builtin_rows","semantic_builtin_columns","semantic_builtin_rows")
SIZES=((8,8),(13,7))
def req(ok,why):
    if not ok:raise ValueError(why)
def decode(v,n):
    b=base64.b64decode(v,validate=True);req(len(b)==n*16,"bytes")
    data=list(struct.iter_unpack("<4f",b));req(all(math.isfinite(x) for p in data for x in p),"nonfinite");return data
def eq(x,y):return all(abs(a-b)<=1e-5 for a,b in zip(x,y))
def verify(raw,stage,run,variant,ok):
    req(ok and raw["completed"] is True,"editor")
    req(raw["run_id"]==run and raw["variant"]==variant==stage["variant"],"binding")
    req(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and raw["renderer"],"backend")
    req(stage["status"]=="PRIVATE_BUILTIN_VERTEX_CANDIDATES_STAGED" and stage["source_slot_name_registry_joined"] is True,"stage")
    req([p["pass"] for p in stage["passes"]]==[2,5] and all(p["source_input_semantics_joined"]==2 for p in stage["passes"]),"signature")
    expected={(p,w,h,a) for p in (2,5) for w,h in SIZES for a in ARMS}
    observed={};count=0
    for r in raw["rows"]:
        key=r["pass"],r["width"],r["height"],r["arm"];req(key in expected and key not in observed,"row_identity")
        p,w,h,a=key
        if not r["supported"]:observed[key]={"pass":p,"width":w,"height":h,"arm":a,"status":"SHADER_ERROR"};continue
        pre,post=decode(r["pre"],w*h),decode(r["post"],w*h);count+=2*w*h
        req(all(eq(x,SEED) for x in pre),"seed")
        exact=sum(eq(x,SIGNAL) for x in post);changed=sum(not eq(x,SEED) for x in post)
        observed[key]={"pass":p,"width":w,"height":h,"arm":a,"status":"OBSERVED","changed_pixels":changed,"constant_pixels":exact,"other_pixels":changed-exact}
    req(set(observed)==expected,"missing_rows")
    req(all(observed[p,w,h,"authored_control"].get("constant_pixels")==w*h for p in (2,5) for w,h in SIZES),"positive_control")
    full=[k for k in ARMS if k.startswith("builtin") or k.startswith("semantic_builtin") if all(observed[p,w,h,k].get("constant_pixels")==w*h for p in (2,5) for w,h in SIZES)]
    return {"status":"PRIVATE_BUILTIN_VERTEX_RASTER_OBSERVATION","run_id":run,"variant":variant,
        "row_count":len(observed),"pixel_reads":count,"rows":[observed[k] for k in sorted(observed)],
        "full_coverage_arms":full,"authored_constant_fragment_only":True,"original_fragment_executed":False,
        "original_game_runtime_verified":False,"water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path)
    p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path);p.add_argument("--run-id");p.add_argument("--variant",type=int)
    p.add_argument("--outcome");a=p.parse_args()
    if a.selftest:
        req(eq(SEED,SEED) and not eq(SEED,SIGNAL),"signal")
        req(len(decode(base64.b64encode(struct.pack("<4f",*SIGNAL)*91).decode(),91))==91,"decode")
        try:decode("AA==",64)
        except ValueError:pass
        else:raise ValueError("size")
        print("GT_BUILTIN_3_AUTHORED_CONTROLS_PASS");return
    try:
        req(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<512*1024,"raw")
        data=a.raw.read_bytes();r=verify(json.loads(data),json.loads(a.stage.read_text()),a.run_id,a.variant,a.outcome=="success")
        r["private_raw_sha256"]=hashlib.sha256(data).hexdigest()
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        r={"status":"INCONCLUSIVE_BUILTIN_RASTER","run_id":a.run_id,"variant":a.variant,
           "failure_category":str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<64 else "receipt_rejected",
           "original_game_runtime_verified":False,"water_rendering_verified":False}
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n");print("GT_BUILTIN_SAFE",json.dumps(r,separators=(",",":")))
    if r["status"]!="PRIVATE_BUILTIN_VERTEX_RASTER_OBSERVATION":raise SystemExit(1)
if __name__=="__main__":main()
