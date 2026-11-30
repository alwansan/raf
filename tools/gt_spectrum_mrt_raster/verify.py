"""Verify explicit MRT physical attachment isolation. No raw shader or pixel data published."""
import argparse,base64,hashlib,json,math,struct
from pathlib import Path
CAL=((.25,-.5,1.5,2.),(3.,.75,-1.,.125),(-2.,4.,.5,-.25))
CANDIDATE=("ba799db4f131ab0b9fdc790f85e8671a44768be58a9e34a65ac04fdc1640adbb",
           "a55a291cd8d860e2f72e852f9c09b2195c864058b9bebb960dc44743f31acdc5")
def req(ok,why):
    if not ok:raise ValueError(why)
def binding(p,order):
    req(p in (2,5) and order in (0,1),"binding")
    return ((0,1,2) if order==0 else (2,0,1)) if p==2 else ((0,1) if order==0 else (1,0))
def seed(i):
    x=-11-4*i
    return (x,x-1,x-2,x-3)
def finite(p):return all(math.isfinite(x) for x in p)
def eq(a,b):return finite(a) and finite(b) and all(abs(x-y)<=1e-5 for x,y in zip(a,b))
def diff(a,b):return sum(not eq(x,y) for x,y in zip(a,b))
def decode(v):
    b=base64.b64decode(v,validate=True);req(len(b)==1024,"readback_size")
    return list(struct.iter_unpack("<4f",b))
def target(p,order,physical):
    ids=binding(p,order)
    return ids.index(physical) if physical in ids else -1
def verify(raw,stage,run,variant,ok):
    req(ok and raw["completed"] is True and raw["run_id"]==run and raw["variant"]==variant==stage["variant"],"binding")
    req(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and raw["renderer"]
        and type(raw["supported_target_count"]) is int and raw["supported_target_count"]>=3,"backend")
    req(variant in (0,1) and stage["candidate_sha256"]==CANDIDATE[variant]
        and stage["candidate_matches_prior_verified_SHA"] is True
        and stage["original_fragment_bodies_retained"]==7 and stage["original_render_states_retained"] is True
        and stage["status"]=="PRIVATE_FRAGMENT_MEMBER_RASTER_STAGED","stage")
    spec=stage["fragment_member_raster"]
    req([(p["pass"],p["authenticated_output_targets"]) for p in spec["passes"]]==[(2,[0,1,2]),(5,[0,1])],"source_mrt_geometry")
    modes={}
    expected=set()
    for p in spec["passes"]:
        pi=p["pass"];n=p["member_count"];req(type(n) is int and 0<=n<=32,"geometry");modes[pi]=4+n
        expected|={(kind,pi,-1,-1,o,i) for kind in ("negative","calibration") for o in (0,1) for i in range(3)}
        expected|={("source",pi,mode,mask,o,i) for mode in range(4+n) for mask in range(4) for o in (0,1) for i in range(3)}
    seen=set();data={};rows=[];pixels=0
    for r in raw["rows"]:
        key=tuple(r[k] for k in ("kind","pass","mode","mask","order","physical"))
        req(key in expected and key not in seen,"row");seen.add(key)
        kind,p,mode,mask,order,i=key
        req(r["attachment_count"]==len(binding(p,order)) and r["supported"] is True,"attachment")
        pre,post=decode(r["pre"]),decode(r["post"]);pixels+=128
        req(all(eq(x,seed(i)) for x in pre),"seed")
        t=target(p,order,i)
        changed=sum(finite(x) and not eq(x,seed(i)) for x in post)
        nonfinite=sum(not finite(x) for x in post)
        expected_value=seed(i) if kind=="negative" or t<0 else CAL[t] if kind=="calibration" else None
        exact=sum(eq(x,expected_value) for x in post) if expected_value is not None else None
        passed=nonfinite==0 and (exact==64 if exact is not None else changed==64)
        rows.append({"kind":kind,"pass":p,"mode":mode,"mask":mask,"order":order,"physical":i,
                     "target":t,"changed_pixels":changed,"nonfinite_pixels":nonfinite,"expected_pixels":exact,"passed":passed})
        if kind=="source" and t>=0:data[p,mode,mask,order,t]=post
    req(seen==expected,"missing_rows")
    permutations=[];sensitivity=[];deltas=[]
    for p,n in modes.items():
        for t in range(len(binding(p,0))):
            for mode in range(n):
                for mask in range(4):
                    a,b=data[p,mode,mask,0,t],data[p,mode,mask,1,t]
                    permutations.append({"pass":p,"target":t,"mode":mode,"mask":mask,"different_pixels":diff(a,b)})
                pairs=((0,1),(2,3),(0,2),(1,3))
                sensitivity.append({"pass":p,"target":t,"mode":mode,"different_pixels":[
                    diff(data[p,mode,a,0,t],data[p,mode,b,0,t]) for a,b in pairs]})
                if mode!=0:
                    baseline=2 if mode>=4 else 0
                    deltas.append({"pass":p,"target":t,"mode":mode,"baseline":baseline,"different_pixels":[
                        diff(data[p,baseline,m,0,t],data[p,mode,m,0,t]) for m in range(4)]})
    accepted=all(r["passed"] for r in rows) and all(r["different_pixels"]==0 for r in permutations)
    return {"status":"PRIVATE_EXPLICIT_MRT_OBSERVATION" if accepted else "INCONCLUSIVE_EXPLICIT_MRT",
        "accepted_observation":accepted,"run_id":run,"variant":variant,"pixel_reads":pixels,
        "authored_calibration_rows":sum(r["kind"]=="calibration" and r["passed"] for r in rows),
        "negative_control_rows":sum(r["kind"]=="negative" and r["passed"] for r in rows),
        "source_bound_rows":sum(r["kind"]=="source" and r["target"]>=0 and r["passed"] for r in rows),
        "source_unbound_rows":sum(r["kind"]=="source" and r["target"]<0 and r["passed"] for r in rows),
        "rows":rows,"permutation_comparisons":permutations,"texture_sensitivity":sensitivity,"mode_deltas":deltas,
        "explicit_mrt_mesh_draw_not_original_blit":True,"original_candidate_unchanged":True,
        "original_runtime_mrt_binding_proven":False,"original_game_runtime_verified":False,
        "water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}
def selftest():
    def encoded(p):return base64.b64encode(struct.pack("<4f",*p)*64).decode()
    def fixture():
        run="authored-control";v=0
        stage={"variant":v,"candidate_sha256":CANDIDATE[v],"candidate_matches_prior_verified_SHA":True,
            "original_fragment_bodies_retained":7,"original_render_states_retained":True,"status":"PRIVATE_FRAGMENT_MEMBER_RASTER_STAGED",
            "fragment_member_raster":{"passes":[{"pass":2,"member_count":0,"authenticated_output_targets":[0,1,2]},
                                               {"pass":5,"member_count":0,"authenticated_output_targets":[0,1]}]}}
        raw={"run_id":run,"variant":v,"completed":True,"unity":"2021.3.45f2","backend":"Vulkan","renderer":"authored",
             "supported_target_count":3,"rows":[]}
        for p in (2,5):
            for order in (0,1):
                for i in range(3):
                    t=target(p,order,i)
                    for kind,mode,mask in [("negative",-1,-1),("calibration",-1,-1)]+[("source",mode,mask) for mode in range(4) for mask in range(4)]:
                        value=seed(i) if kind=="negative" or t<0 else CAL[t]
                        raw["rows"].append({"kind":kind,"pass":p,"mode":mode,"mask":mask,"order":order,"physical":i,
                            "attachment_count":len(binding(p,order)),"supported":True,"pre":encoded(seed(i)),"post":encoded(value)})
        return raw,stage,run,v
    raw,stage,run,v=fixture();req(verify(raw,stage,run,v,True)["accepted_observation"],"positive")
    for name in ("missing","duplicate","seed","wrong_count","unsupported","wrong_sha","wrong_geometry","backend"):
        raw,stage,run,v=fixture()
        if name=="missing":raw["rows"].pop()
        elif name=="duplicate":raw["rows"].append(raw["rows"][0])
        elif name=="seed":raw["rows"][0]["pre"]=encoded((0,0,0,0))
        elif name=="wrong_count":raw["rows"][0]["attachment_count"]=1
        elif name=="unsupported":raw["rows"][0]["supported"]=False
        elif name=="wrong_sha":stage["candidate_sha256"]="wrong"
        elif name=="wrong_geometry":stage["fragment_member_raster"]["passes"][0]["authenticated_output_targets"]=[0,1]
        else:raw["backend"]="OpenGL"
        try:verify(raw,stage,run,v,True)
        except ValueError:pass
        else:raise ValueError("negative_control")
    for name in ("calibration","negative","unbound","nowrite","nonfinite","permutation"):
        raw,stage,run,v=fixture()
        for row in raw["rows"]:
            t=target(row["pass"],row["order"],row["physical"])
            if name=="calibration" and row["kind"]=="calibration" and t>=0:row["post"]=encoded(CAL[(t+1)%3]);break
            if name=="negative" and row["kind"]=="negative":row["post"]=encoded(CAL[0]);break
            if name=="unbound" and row["kind"]=="source" and t<0:row["post"]=encoded(CAL[0]);break
            if name=="nowrite" and row["kind"]=="source" and t>=0:row["post"]=row["pre"];break
            if name=="nonfinite" and row["kind"]=="source" and t>=0:row["post"]=encoded((math.nan,0,0,0));break
            if name=="permutation" and row["kind"]=="source" and row["order"]==1 and t>=0:row["post"]=encoded((99,98,97,96));break
        req(not verify(raw,stage,run,v,True)["accepted_observation"],"negative_acceptance")
    print("GT_MRT_15_AUTHORED_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path)
    p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path);p.add_argument("--run-id");p.add_argument("--variant",type=int);p.add_argument("--outcome")
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        req(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<16*1024*1024,"raw")
        data=a.raw.read_bytes();r=verify(json.loads(data),json.loads(a.stage.read_text()),a.run_id,a.variant,a.outcome=="success")
        r["private_raw_sha256"]=hashlib.sha256(data).hexdigest()
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        r={"status":"INCONCLUSIVE_EXPLICIT_MRT","accepted_observation":False,"run_id":a.run_id,"variant":a.variant,
           "failure_category":str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<64 else "receipt_rejected",
           "original_game_runtime_verified":False,"water_rendering_verified":False}
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n")
    print("GT_MRT_SAFE",json.dumps({k:v for k,v in r.items() if k not in ("rows","permutation_comparisons","texture_sensitivity","mode_deltas")},sort_keys=True))
    if not r["accepted_observation"]:raise SystemExit(1)
if __name__=="__main__":main()
