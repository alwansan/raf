"""Bounded source matrix raster observations; no original pixels or names leave runner."""
import argparse,base64,hashlib,json,math,struct
from pathlib import Path
SEED=(.125,-.25,.75,.5)
SIGNAL=(1.5,.5,-.5,1.)
MODES=("authored_control","default","zero","all_identity","builtin_identity")
def req(ok,why):
    if not ok:raise ValueError(why)
def decode(v):
    b=base64.b64decode(v,validate=True);req(len(b)==1024,"bytes")
    data=list(struct.iter_unpack("<4f",b));req(all(math.isfinite(x) for p in data for x in p),"nonfinite");return data
def eq(x,y):return all(abs(a-b)<=1e-5 for a,b in zip(x,y))
def verify(raw,stage,run,variant,ok):
    req(ok and raw["completed"] is True,"editor")
    req(raw["run_id"]==run and raw["variant"]==variant==stage["variant"],"binding")
    req(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and raw["renderer"],"backend")
    req(stage["status"]=="PRIVATE_SOURCE_MATRIX_LAYOUT_STAGED" and stage["source_slot_name_registry_joined"] is True,"stage")
    expected=set()
    for p in stage["passes"]:
        req(p["pass"] in (2,5) and len(p["bank_counts"])==len(p["eligible_matrix_counts"]),"stage_shape")
        expected.update((p["pass"],m,-1) for m in MODES)
        expected.update((p["pass"],"omit_bank",b) for b in range(len(p["bank_counts"])))
    observed={};count=0
    for r in raw["rows"]:
        key=r["pass"],r["mode"],r["omitted_bank"];req(key in expected and key not in observed,"row_identity")
        if not r["supported"]:observed[key]={"pass":key[0],"mode":key[1],"omitted_bank":key[2],"status":"SHADER_ERROR"};continue
        pre,post=decode(r["pre"]),decode(r["post"]);count+=128
        req(all(eq(x,SEED) for x in pre),"seed")
        exact=sum(eq(x,SIGNAL) for x in post);changed=sum(not eq(x,SEED) for x in post)
        observed[key]={"pass":key[0],"mode":key[1],"omitted_bank":key[2],"status":"OBSERVED","changed_pixels":changed,"constant_pixels":exact,
            "other_pixels":changed-exact}
    req(set(observed)==expected,"missing_rows")
    req(all(observed[p,"authored_control",-1].get("constant_pixels")==64 for p in (2,5)),"positive_control")
    return {"status":"PRIVATE_SOURCE_MATRIX_RASTER_OBSERVATION","run_id":run,"variant":variant,
        "row_count":len(observed),"pixel_reads":count,"rows":[observed[k] for k in sorted(observed)],
        "authored_identity_matrices_only":True,"original_runtime_cb_binding_proven":False,
        "original_fragment_executed":False,"original_game_runtime_verified":False,
        "water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path)
    p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path);p.add_argument("--run-id");p.add_argument("--variant",type=int)
    p.add_argument("--outcome");a=p.parse_args()
    if a.selftest:
        req(eq(SEED,SEED) and not eq(SEED,SIGNAL),"signal")
        req(len(decode(base64.b64encode(struct.pack("<4f",*SIGNAL)*64).decode()))==64,"decode")
        try:decode("AA==")
        except ValueError:pass
        else:raise ValueError("size")
        print("GT_MATRIX_3_AUTHORED_CONTROLS_PASS");return
    try:
        req(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<512*1024,"raw")
        data=a.raw.read_bytes();r=verify(json.loads(data),json.loads(a.stage.read_text()),a.run_id,a.variant,a.outcome=="success")
        r["private_raw_sha256"]=hashlib.sha256(data).hexdigest()
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        r={"status":"INCONCLUSIVE_MATRIX_RASTER","run_id":a.run_id,"variant":a.variant,
           "failure_category":str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<64 else "receipt_rejected",
           "original_game_runtime_verified":False,"water_rendering_verified":False}
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n");print("GT_MATRIX_SAFE",json.dumps(r,separators=(",",":")))
    if r["status"]!="PRIVATE_SOURCE_MATRIX_RASTER_OBSERVATION":raise SystemExit(1)
if __name__=="__main__":main()
