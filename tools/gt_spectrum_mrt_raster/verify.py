"""Private explicit MRT finite-domain diagnostic; never publish raw pixels, names or values."""
import argparse,base64,hashlib,json,math,struct
from pathlib import Path
CAL=((.25,-.5,1.5,2.),(3.,.75,-1.,.125),(-2.,4.,.5,-.25))
CANDIDATE=("ba799db4f131ab0b9fdc790f85e8671a44768be58a9e34a65ac04fdc1640adbb",
           "a55a291cd8d860e2f72e852f9c09b2195c864058b9bebb960dc44743f31acdc5")
ANCHORS=(2,3,6)
MASKS=(0,3)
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
def decode(v):
    b=base64.b64decode(v,validate=True);req(len(b)==1024,"readback_size")
    return list(struct.iter_unpack("<4f",b))
def target(p,order,physical):
    ids=binding(p,order)
    return ids.index(physical) if physical in ids else -1
def category(x):
    return 0 if math.isfinite(x) else 1 if math.isnan(x) else 2 if x>0 else 3
def classify(data):
    counts=[[0]*4 for _ in range(4)]
    for pixel in data:
        for lane,x in enumerate(pixel):counts[lane][category(x)]+=1
    return counts
def compare(a,b):
    # Never treat NaN-vs-NaN as a finite difference or a numeric match.
    f=d=s=c=0
    for pa,pb in zip(a,b):
        for x,y in zip(pa,pb):
            cx,cy=category(x),category(y)
            if cx!=cy:c+=1
            elif cx==0:
                f+=1
                if abs(x-y)>1e-5:d+=1
            else:s+=1
    req(f+s+c==256,"comparison_size")
    return {"finite_lane_pairs":f,"finite_different_lanes":d,"same_nonfinite_class_lanes":s,
            "class_mismatch_lanes":c,"all_finite_equal":f==256 and d==0}
def sweep_modes(n):
    req(type(n) is int and 1<=n<=16,"selected_member_width")
    return ANCHORS+tuple(1000+bg*100+lane*3+v for bg in (0,1) for lane in range(n) for v in range(3))
def geometry(stage,private):
    sp=stage["fragment_member_raster"]
    req([(p["pass"],p["authenticated_output_targets"]) for p in sp["passes"]]==[(2,[0,1,2]),(5,[0,1])],"source_mrt_geometry")
    req(len(private["properties"])==2 and len(set(private["properties"]))==2,"private_properties")
    req([p["pass"] for p in private["passes"]]==[2,5],"private_passes")
    result={}
    for s,p in zip(sp["passes"],private["passes"]):
        req(s["member_count"]==4 and len(p["banks"])==1,"member_count")
        bank=p["banks"][0]
        req(type(bank["count"]) is int and bank["count"]==s["declared_used_vectors"] and 0<bank["count"]<=64
            and len(bank["members"])==4,"bank_geometry")
        m=bank["members"][2];n=m["count"];off=m["offset"]
        sweep_modes(n)
        req(type(off) is int and 0<=off and off+n<=bank["count"]*4,"member_offset")
        # Only numeric geometry of the empirically selected ordinal is retained.
        result[p["pass"]]={"member_ordinal":2,"member_offset":off,"member_lane_count":n}
    return result
def verify(raw,stage,private,run,variant,ok):
    req(ok and raw["completed"] is True and raw["run_id"]==run and raw["variant"]==variant==stage["variant"],"binding")
    req(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and raw["renderer"]
        and type(raw["supported_target_count"]) is int and raw["supported_target_count"]>=3,"backend")
    req(variant in (0,1) and stage["candidate_sha256"]==CANDIDATE[variant]
        and stage["candidate_matches_prior_verified_SHA"] is True
        and stage["original_fragment_bodies_retained"]==7 and stage["original_render_states_retained"] is True
        and stage["status"]=="PRIVATE_FRAGMENT_MEMBER_RASTER_STAGED","stage")
    g=geometry(stage,private);expected=set()
    for p,m in g.items():
        expected|={(kind,p,-1,-1,o,i) for kind in ("negative","calibration") for o in (0,1) for i in range(3)}
        expected|={("source",p,mode,mask,o,i) for mode in sweep_modes(m["member_lane_count"]) for mask in MASKS for o in (0,1) for i in range(3)}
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
        counts=classify(post)
        expected_value=seed(i) if kind=="negative" or t<0 else CAL[t] if kind=="calibration" else None
        exact=sum(eq(x,expected_value) for x in post) if expected_value is not None else None
        last=t==len(binding(p,order))-1
        # All ordinary targets and both previously finite anchors must write finite pixels.
        # Last-target baseline2 must reproduce the observed nonfinite failure.
        # Sweep failures are diagnostic observations only, not finite-output passes.
        if exact is not None:contract=exact==64
        elif not last or mode in (3,6):contract=nonfinite==0 and changed==64
        elif mode==2:contract=nonfinite==64
        else:contract=changed+nonfinite==64
        rows.append({"kind":kind,"pass":p,"mode":mode,"mask":mask,"order":order,"physical":i,
                     "target":t,"changed_finite_pixels":changed,"nonfinite_pixels":nonfinite,
                     "lane_class_counts_finite_nan_posinf_neginf":counts,
                     "expected_pixels":exact,"diagnostic_contract_met":contract,
                     "finite_write_verified":expected_value is None and changed==64 and nonfinite==0})
        if kind=="source" and t>=0:data[p,mode,mask,order,t]=post
    req(seen==expected,"missing_rows")
    permutations=[];contrasts=[]
    for p,m in g.items():
        for t in range(len(binding(p,0))):
            for mode in sweep_modes(m["member_lane_count"]):
                for mask in MASKS:
                    a,b=data[p,mode,mask,0,t],data[p,mode,mask,1,t]
                    permutations.append({"pass":p,"target":t,"mode":mode,"mask":mask,**compare(a,b)})
                    if mode>=1000:
                        background=2 if (mode-1000)//100==0 else 3
                        contrasts.append({"pass":p,"target":t,"mode":mode,"mask":mask,"baseline":background,
                                          **compare(data[p,background,mask,0,t],a)})
    accepted=all(r["diagnostic_contract_met"] for r in rows) and all(
        r["class_mismatch_lanes"]==0 and r["finite_different_lanes"]==0 for r in permutations)
    return {"status":"OBSERVED_PRIVATE_MRT_FINITE_DOMAIN" if accepted else "INCONCLUSIVE_PRIVATE_MRT_FINITE_DOMAIN",
        "accepted_observation":accepted,"run_id":run,"variant":variant,"pixel_reads":pixels,
        "selected_geometry":g,"mode_encoding":"1000 + background_ordinal*100 + member_lane*3 + choice_ordinal; backgrounds defaults/pattern; choices zero/positive/negative",
        "source_bound_rows":sum(r["kind"]=="source" and r["target"]>=0 for r in rows),
        "finite_source_bound_rows":sum(r["finite_write_verified"] for r in rows),
        "nonfinite_source_bound_rows":sum(r["kind"]=="source" and r["target"]>=0 and r["nonfinite_pixels"]>0 for r in rows),
        "authored_calibration_rows":sum(r["kind"]=="calibration" and r["diagnostic_contract_met"] for r in rows),
        "negative_control_rows":sum(r["kind"]=="negative" and r["diagnostic_contract_met"] for r in rows),
        "rows":rows,"permutation_comparisons":permutations,"sweep_contrasts":contrasts,
        "all_source_outputs_finite":all(r["nonfinite_pixels"]==0 for r in rows if r["kind"]=="source"),
        "nonfinite_class_match_not_numeric_equivalence":True,"explicit_mrt_mesh_draw_not_original_blit":True,
        "original_candidate_unchanged":True,"original_runtime_mrt_binding_proven":False,
        "original_live_material_values_used":False,"original_game_runtime_verified":False,
        "water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}
def selftest():
    def encoded(p):return base64.b64encode(struct.pack("<4f",*p)*64).decode()
    def fixture():
        run="authored-control";v=0
        stage={"variant":v,"candidate_sha256":CANDIDATE[v],"candidate_matches_prior_verified_SHA":True,
            "original_fragment_bodies_retained":7,"original_render_states_retained":True,"status":"PRIVATE_FRAGMENT_MEMBER_RASTER_STAGED",
            "fragment_member_raster":{"passes":[{"pass":p,"member_count":4,"declared_used_vectors":2,
                "authenticated_output_targets":list(range(len(binding(p,0))))} for p in (2,5)]}}
        private={"properties":["authored_a","authored_b"],"passes":[{"pass":p,"banks":[{"count":2,"members":[
            {"offset":i,"count":1} for i in range(4)]}]} for p in (2,5)]}
        raw={"run_id":run,"variant":v,"completed":True,"unity":"2021.3.45f2","backend":"Vulkan","renderer":"authored",
             "supported_target_count":3,"rows":[]}
        for p in (2,5):
            for order in (0,1):
                for i in range(3):
                    t=target(p,order,i)
                    for kind,mode,mask in [("negative",-1,-1),("calibration",-1,-1)]+[("source",mode,mask) for mode in sweep_modes(1) for mask in MASKS]:
                        val=seed(i) if kind=="negative" or t<0 else CAL[t]
                        if kind=="source" and t==len(binding(p,order))-1 and mode==2:val=(math.nan,1.,math.inf,-math.inf)
                        raw["rows"].append({"kind":kind,"pass":p,"mode":mode,"mask":mask,"order":order,"physical":i,
                            "attachment_count":len(binding(p,order)),"supported":True,"pre":encoded(seed(i)),"post":encoded(val)})
        return raw,stage,private,run,v
    raw,stage,private,run,v=fixture()
    a=verify(raw,stage,private,run,v,True)
    req(a["accepted_observation"] and not a["all_source_outputs_finite"],"positive_diagnostic_not_finite")
    nan=[(math.nan,1.,math.inf,-math.inf)]*64
    c=compare(nan,nan)
    req(c["finite_lane_pairs"]==64 and c["same_nonfinite_class_lanes"]==192
        and c["finite_different_lanes"]==0 and not c["all_finite_equal"],"nan_not_numeric_equal")
    c=compare(nan,[(math.inf,2.,math.inf,-math.inf)]*64)
    req(c["class_mismatch_lanes"]==64 and c["finite_different_lanes"]==64,"mixed_compare")
    req(classify(nan)==[[0,64,0,0],[64,0,0,0],[0,0,64,0],[0,0,0,64]],"class_counts")
    for name in ("missing","duplicate","seed","wrong_count","unsupported","wrong_sha","wrong_geometry","member_offset","backend"):
        raw,stage,private,run,v=fixture()
        if name=="missing":raw["rows"].pop()
        elif name=="duplicate":raw["rows"].append(raw["rows"][0])
        elif name=="seed":raw["rows"][0]["pre"]=encoded((0,0,0,0))
        elif name=="wrong_count":raw["rows"][0]["attachment_count"]=1
        elif name=="unsupported":raw["rows"][0]["supported"]=False
        elif name=="wrong_sha":stage["candidate_sha256"]="wrong"
        elif name=="wrong_geometry":stage["fragment_member_raster"]["passes"][0]["authenticated_output_targets"]=[0,1]
        elif name=="member_offset":private["passes"][0]["banks"][0]["members"][2]["offset"]=9
        else:raw["backend"]="OpenGL"
        try:verify(raw,stage,private,run,v,True)
        except ValueError:pass
        else:raise ValueError("negative_control")
    for name in ("calibration","negative","unbound","nowrite","ordinary_nonfinite","anchor_nonfinite","baseline_finite","class_mismatch","finite_mismatch"):
        raw,stage,private,run,v=fixture()
        for row in raw["rows"]:
            t=target(row["pass"],row["order"],row["physical"]);last=t==len(binding(row["pass"],row["order"]))-1
            kind,mode=row["kind"],row["mode"]
            if name=="calibration" and kind=="calibration" and t>=0:row["post"]=encoded(CAL[(t+1)%3]);break
            if name=="negative" and kind=="negative":row["post"]=encoded(CAL[0]);break
            if name=="unbound" and kind=="source" and t<0:row["post"]=encoded(CAL[0]);break
            if name=="nowrite" and kind=="source" and t>=0 and mode==1000:row["post"]=row["pre"];break
            if name=="ordinary_nonfinite" and kind=="source" and t==0 and mode==1000:row["post"]=encoded(nan[0]);break
            if name=="anchor_nonfinite" and kind=="source" and last and mode==3:row["post"]=encoded(nan[0]);break
            if name=="baseline_finite" and kind=="source" and last and mode==2:row["post"]=encoded(CAL[t]);break
            if name=="class_mismatch" and kind=="source" and last and mode==2 and row["order"]==1:row["post"]=encoded((math.inf,1.,math.inf,-math.inf));break
            if name=="finite_mismatch" and kind=="source" and t>=0 and mode==3 and row["order"]==1:row["post"]=encoded((99,98,97,96));break
        else:raise ValueError("missing_negative_fixture")
        req(not verify(raw,stage,private,run,v,True)["accepted_observation"],"negative_acceptance")
    print("GT_MRT_FINITE_DOMAIN_22_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path)
    p.add_argument("--stage",type=Path);p.add_argument("--private-spec",type=Path);p.add_argument("--out",type=Path)
    p.add_argument("--run-id");p.add_argument("--variant",type=int);p.add_argument("--outcome")
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        req(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<16*1024*1024,"raw")
        req(a.private_spec.is_file() and not a.private_spec.is_symlink() and a.private_spec.stat().st_size<256*1024,"private_spec")
        data=a.raw.read_bytes()
        r=verify(json.loads(data),json.loads(a.stage.read_text()),json.loads(a.private_spec.read_text()),a.run_id,a.variant,a.outcome=="success")
        r["private_raw_sha256"]=hashlib.sha256(data).hexdigest()
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        r={"status":"INCONCLUSIVE_PRIVATE_MRT_FINITE_DOMAIN","accepted_observation":False,"run_id":a.run_id,"variant":a.variant,
           "failure_category":str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<64 else "receipt_rejected",
           "original_game_runtime_verified":False,"water_rendering_verified":False}
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n")
    print("GT_MRT_DOMAIN_SAFE",json.dumps({k:v for k,v in r.items() if k not in ("rows","permutation_comparisons","sweep_contrasts")},sort_keys=True))
    if not r["accepted_observation"]:raise SystemExit(1)
if __name__=="__main__":main()
