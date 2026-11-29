"""Classify private clip-position outputs, independently checking every authored CB witness."""
import argparse,base64,copy,hashlib,json,math,struct
from pathlib import Path
SEED=(-11.,-12.,-13.,-14.)
def req(ok,why):
    if not ok:raise ValueError(why)
def pixels(v):
    data=base64.b64decode(v,validate=True);req(len(data)==64*16,"size")
    return list(struct.iter_unpack("<4f",data))
def close(a,b):return math.isfinite(a) and math.isfinite(b) and abs(a-b)<=1e-5
def equal(a,b):return all(close(x,y) for x,y in zip(a,b))
def pattern(b,k):
    v=1+b*2+k*.25
    return (v,v+.0625,v+.125,v+.1875)
def verify(raw,stage,run,variant,editor_ok):
    req(editor_ok and raw["completed"] is True,"editor")
    req(raw["run_id"]==run and raw["variant"]==variant and variant in (0,1),"binding")
    req(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and raw["renderer"],"backend")
    req(stage["status"]=="PRIVATE_VERTEX_CLIP_PROBE_STAGED" and stage["source_body_retained"] is True,"stage")
    specs=stage["passes"];req([p["pass"] for p in specs]==[2,5],"pass_spec")
    req(raw["witness_counts"]==[p["witness_slots"] for p in specs],"witness_count")
    observed={};detail=[];positions={};counts={}
    for row in raw["rows"]:
        p=row["pass"];kind=row["kind"];mode=row["mode"];b=row["bank"];k=row["offset"];i=row["input"]
        req(p in (2,5) and kind in ("bank","position"),"case")
        key=(p,kind,mode,b,k,i);req(key not in observed,"duplicate");observed[key]=True
        if kind=="bank":
            sizes=specs[0 if p==2 else 1]["bank_vector_counts"]
            req(mode=="bound" and 0<=b<len(sizes) and 0<=k<sizes[b] and i==0,"bank_identity")
        else:req(mode in ("default","bound") and b==k==-1 and i in (0,1),"position_identity")
        if not row["supported"]:
            detail.append({"pass":p,"kind":kind,"mode":mode,"bank":b,"offset":k,"input":i,"status":"SHADER_ERROR"})
            continue
        pre,post=pixels(row["pre"]),pixels(row["post"])
        req(all(equal(x,SEED) for x in pre),"seed")
        changed=sum(not equal(x,SEED) for x in post)
        if kind=="bank":
            good=sum(equal(x,pattern(b,k)) for x in post)
            detail.append({"pass":p,"kind":kind,"bank":b,"offset":k,"status":"OBSERVED","expected_pixels":good,"changed_pixels":changed})
        else:
            finite=[x for x in post if all(math.isfinite(v) for v in x)]
            valid=[x for x in finite if not equal(x,SEED)]
            # Do not publish original output vectors. These are categories only.
            detail.append({"pass":p,"kind":kind,"mode":mode,"input":i,"status":"OBSERVED",
                "changed_pixels":changed,"finite_nonseed_pixels":len(valid),
                "zero_w_pixels":sum(abs(x[3])<=1e-6 for x in valid),
                "clip_inside_pixels":sum(x[3]>0 and abs(x[0])<=x[3] and abs(x[1])<=x[3] and 0<=x[2]<=x[3] for x in valid)})
            positions[p,i,mode]=post
    for p in (2,5):
        spec=specs[0 if p==2 else 1]
        banks=[k for k in observed if k[0]==p and k[1]=="bank"]
        req(len(banks)==spec["witness_slots"],"bank_rows")
        req(all((p,"position",mode,-1,-1,i) in observed for i in (0,1) for mode in ("default","bound")),"position_rows")
        rows=[d for d in detail if d["pass"]==p and d["kind"]=="bank"]
        counts[p]={"expected_slots":len(rows),"verified_slots":sum(d.get("expected_pixels")==64 for d in rows)}
    comparisons=[]
    for p in (2,5):
        for i in (0,1):
            a=positions.get((p,i,"default"));b=positions.get((p,i,"bound"))
            comparisons.append({"pass":p,"input":i,"both_observed":a is not None and b is not None,
                "different_pixels":None if a is None or b is None else sum(not equal(x,y) for x,y in zip(a,b))})
    return {"status":"PRIVATE_VERTEX_CLIP_OBSERVATION","run_id":run,"variant":variant,"bank_counts":counts,"rows":detail,
        "default_vs_bound":comparisons,"authored_buffer_pattern_only":True,"original_runtime_cb_binding_proven":False,
        "original_game_runtime_verified":False,"water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path)
    p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path);p.add_argument("--run-id")
    p.add_argument("--variant",type=int);p.add_argument("--outcome");a=p.parse_args()
    if a.selftest:
        req(equal(pattern(1,2),(3.5,3.5625,3.625,3.6875)),"pattern")
        req(not equal((math.nan,0.,0.,0.),(0.,0.,0.,0.)),"nan")
        req(len(pixels(base64.b64encode(struct.pack("<4f",*SEED)*64).decode()))==64,"decode")
        try:pixels("AA==")
        except ValueError:pass
        else:raise ValueError("size_control")
        print("GT_CLIP_4_AUTHORED_CONTROLS_PASS");return
    try:
        req(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<4*1024*1024,"raw")
        data=a.raw.read_bytes();stage=json.loads(a.stage.read_text())
        r=verify(json.loads(data),stage,a.run_id,a.variant,a.outcome=="success")
        r["private_raw_sha256"]=hashlib.sha256(data).hexdigest()
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        r={"status":"INCONCLUSIVE_VERTEX_CLIP","run_id":a.run_id,"variant":a.variant,
           "failure_category":str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<64 else "receipt_rejected",
           "original_game_runtime_verified":False,"water_rendering_verified":False}
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n")
    print("GT_CLIP_SAFE",json.dumps(r,separators=(",",":")))
    if r["status"]!="PRIVATE_VERTEX_CLIP_OBSERVATION":raise SystemExit(1)
if __name__=="__main__":main()
