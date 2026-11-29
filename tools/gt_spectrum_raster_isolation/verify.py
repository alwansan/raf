"""Independent raster differential. No proprietary pixels escape the runner."""
import argparse,base64,copy,hashlib,json,math,struct
from pathlib import Path
SIZE=8
SEED=(.125,-.25,.75,.5)
SIGNAL=(1.5,.5,-.5,1.)
ARMS=("authored_neutral","authored_source","source_neutral","source_source")
def req(ok,why):
    if not ok:raise ValueError(why)
def pixels(v):
    b=base64.b64decode(v,validate=True);req(len(b)==SIZE*SIZE*16,"size")
    p=list(struct.iter_unpack("<4f",b));req(all(math.isfinite(v) for x in p for v in x),"finite")
    return p
def match(x,y):return abs(x-y)<=1e-5
def verify(raw,run_id,variant,editor_ok):
    req(editor_ok and raw["completed"] is True,"editor")
    req(raw["run_id"]==run_id and raw["variant"]==variant and variant in (0,1),"binding")
    req(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and raw["renderer"],"backend")
    keys={(p,a) for p in (2,5) for a in ARMS};observed={};count=0
    for r in raw["rows"]:
        k=(r["pass"],r["arm"]);req(k in keys and k not in observed,"row")
        req(type(r["shader_errors"]) is int and r["shader_errors"]>=0 and type(r["supported"]) is bool,"shader_status")
        if not r["supported"] or r["shader_errors"]:
            observed[k]={"pass":k[0],"arm":k[1],"status":"SHADER_UNSUPPORTED_OR_ERROR","shader_errors":r["shader_errors"]}
            continue
        pre,post=pixels(r["pre"]),pixels(r["post"]);count+=len(pre)+len(post)
        req(all(all(match(a,b) for a,b in zip(p,SEED)) for p in pre),"seed")
        changed=[sum(not match(p[i],SEED[i]) for p in post) for i in range(4)]
        signals=[sum(match(p[i],SIGNAL[i]) for p in post) for i in range(4)]
        any_change=sum(any(not match(a,b) for a,b in zip(p,SEED)) for p in post)
        exact=sum(all(match(a,b) for a,b in zip(p,SIGNAL)) for p in post)
        observed[k]={"pass":k[0],"arm":k[1],"status":"OBSERVED","changed_pixels":any_change,
            "exact_constant_pixels":exact,"changed_channels":changed,"constant_channels":signals}
    req(set(observed)==keys,"missing")
    req(all(observed[p,"authored_neutral"].get("exact_constant_pixels")==64 for p in (2,5)),"authored_neutral_control")
    return {"status":"PRIVATE_RASTER_ISOLATION_OBSERVATION","run_id":run_id,"variant":variant,
        "positive_controls":2,"row_count":8,"pixel_reads":count,"rows":[observed[k] for k in sorted(keys)],
        "diagnostic_constant_fragment_only":True,"source_shader_repaired":False,
        "original_game_runtime_verified":False,"water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}
def enc(c):return base64.b64encode(struct.pack("<4f",*c)*64).decode()
def fixture():
    return {"run_id":"test","variant":0,"unity":"2021.3.45f2","backend":"Vulkan","renderer":"fixture","completed":True,
        "rows":[{"pass":p,"arm":a,"supported":True,"shader_errors":0,"pre":enc(SEED),
                 "post":enc(SIGNAL if a.startswith("authored") else SEED)} for p in (2,5) for a in ARMS]}
def selftest():
    raw=fixture();req(verify(raw,"test",0,True)["positive_controls"]==2,"positive")
    f=copy.deepcopy(raw);f["rows"][0]["post"]=enc(SEED)
    g=copy.deepcopy(raw);g["rows"].pop()
    h=copy.deepcopy(raw);h["rows"][0]["pre"]=enc(SIGNAL)
    i=copy.deepcopy(raw);i["rows"][0]["post"]=enc((math.nan,0.,0.,0.))
    for bad in (f,g,h,i):
        try:verify(bad,"test",0,True)
        except ValueError:pass
        else:raise ValueError("negative")
    f=copy.deepcopy(raw);f["rows"][2].update(supported=False,shader_errors=1,pre=None,post=None)
    req(any(r["status"]=="SHADER_UNSUPPORTED_OR_ERROR" for r in verify(f,"test",0,True)["rows"]),"error_observation")
    print("GT_RASTER_6_AUTHORED_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path)
    p.add_argument("--out",type=Path);p.add_argument("--run-id");p.add_argument("--variant",type=int);p.add_argument("--outcome")
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        req(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<256*1024,"raw")
        data=a.raw.read_bytes();r=verify(json.loads(data),a.run_id,a.variant,a.outcome=="success")
        r["private_raw_sha256"]=hashlib.sha256(data).hexdigest()
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        r={"status":"INCONCLUSIVE_RASTER_ISOLATION","variant":a.variant,"run_id":a.run_id,
           "failure_category":str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<64 else "receipt_rejected",
           "original_game_runtime_verified":False,"water_rendering_verified":False}
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n");print("GT_RASTER_SAFE",json.dumps(r,separators=(",",":")))
    if r["status"]!="PRIVATE_RASTER_ISOLATION_OBSERVATION":raise SystemExit(1)
if __name__=="__main__":main()
