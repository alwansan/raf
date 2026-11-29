"""Private input isolation: verify authored readbacks and report per-factor sensitivity."""
import argparse,base64,copy,hashlib,json,math,struct
from pathlib import Path
SEED=(-11.,-12.,-13.,-14.)
INPUT=((.375,-.5,2.,.625),(1.25,.75,-.25,.5))
def req(ok,why):
    if not ok:raise ValueError(why)
def finite(x):return all(math.isfinite(v) for v in x)
def eq(a,b):return finite(a) and finite(b) and all(abs(x-y)<=1e-5 for x,y in zip(a,b))
def decode(v):
    b=base64.b64decode(v,validate=True);req(len(b)==1024,"readback_size")
    return list(struct.iter_unpack("<4f",b))
def pattern(b,k):
    v=.25+b*.25+k*.015625
    return (v,v+.03125,v+.0625,v+.09375)
def diff(a,b):return sum(not eq(x,y) for x,y in zip(a,b))
def verify(raw,stage,run,variant,ok):
    req(ok and raw["completed"] is True and raw["run_id"]==run and raw["variant"]==variant==stage["variant"],"editor_binding")
    req(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and raw["renderer"],"backend")
    req(stage["status"]=="PRIVATE_FRAGMENT_INPUT_ISOLATION_STAGED" and stage["candidate_matches_prior_verified_SHA"] is True
        and stage["original_fragment_bodies_retained"]==7 and stage["only_vertex_passes_changed"]==[2,5],"stage")
    spec=stage["fragment_input_isolation"];main=spec["blit_maintex_property_ordinal"];req(main in (-1,0,1),"maintex")
    req([p["pass"] for p in spec["passes"]]==[2,5],"passes")
    bypass={p["pass"]:p for p in spec["passes"]}
    expected={("texture_witness",-1,-1,-1,q,m,"default") for q in range(2) for m in range(8)}
    expected|={("source_draw",p,-1,-1,-1,m,mode) for p in (2,5) for m in range(8) for mode in ("default","bound")}
    witness_expected=sum(sum(p["witness_counts"]) for p in spec["passes"])
    observed={};sources={};witness_rows=[];source_rows=[];cb_count={};pixels=0
    for r in raw["rows"]:
        kind,p,b,k,q,m,mode=(r[x] for x in ("kind","pass","bank","offset","property","mask","mode"))
        key=(kind,p,b,k,q,m,mode);req(key not in observed,"duplicate")
        if kind=="cb_witness":
            req(p in bypass and 0<=b<len(bypass[p]["bank_counts"]) and 0<=k<bypass[p]["bank_counts"][b]
                and q==m==-1 and mode=="bound","cb_identity")
            cb_count[p,b]=cb_count.get((p,b),0)+1
        else:req(key in expected,"row_identity")
        observed[key]=True
        if not r["supported"]:
            detail={"kind":kind,"pass":p,"bank":b,"offset":k,"property":q,"mask":m,"mode":mode,"status":"SHADER_ERROR"}
            if kind=="source_draw":source_rows.append(detail)
            else:witness_rows.append(detail)
            continue
        pre,post=decode(r["pre"]),decode(r["post"]);pixels+=128
        req(all(eq(x,SEED) for x in pre),"seed")
        changed=sum(finite(x) and not eq(x,SEED) for x in post);nonfinite=sum(not finite(x) for x in post)
        if kind=="source_draw":
            sources[p,mode,m]=post
            source_rows.append({"pass":p,"mode":mode,"mask":m,"status":"OBSERVED","changed_pixels":changed,"nonfinite_pixels":nonfinite})
        else:
            target=pattern(b,k) if kind=="cb_witness" else INPUT[(m&1) if q==main else ((m>>(q+1))&1)]
            witness_rows.append({"kind":kind,"pass":p,"bank":b,"offset":k,"property":q,"mask":m,"status":"OBSERVED",
                "expected_pixels":sum(eq(x,target) for x in post),"changed_pixels":changed,"nonfinite_pixels":nonfinite})
    req(expected=={k for k in observed if k[0]!="cb_witness"},"missing_rows")
    for p in spec["passes"]:
        for b,n in enumerate(p["witness_counts"]):req(cb_count.get((p["pass"],b),0)==n,"missing_cb_witness")
    texture_good=sum(r["kind"]=="texture_witness" and r.get("expected_pixels")==64 for r in witness_rows)
    cb_good=sum(r["kind"]=="cb_witness" and r.get("expected_pixels")==64 for r in witness_rows)
    sensitivity=[]
    for p in (2,5):
        for mode in ("default","bound"):
            for bit in range(3):
                edges=[(m,m|(1<<bit)) for m in range(8) if not m&(1<<bit)]
                pairs=[diff(sources[p,mode,a],sources[p,mode,b]) for a,b in edges if (p,mode,a) in sources and (p,mode,b) in sources]
                sensitivity.append({"pass":p,"mode":mode,"factor":("blit_source","property_0","property_1")[bit],
                    "observed_edges":len(pairs),"changed_edges":sum(n>0 for n in pairs),"changed_pixels_per_edge":pairs})
    cb_delta=[{"pass":p,"mask":m,"different_pixels":diff(sources[p,"default",m],sources[p,"bound",m])}
        for p in (2,5) for m in range(8) if (p,"default",m) in sources and (p,"bound",m) in sources]
    accepted=(texture_good==16 and cb_good==witness_expected and len(source_rows)==32
              and all(r.get("changed_pixels",0)>0 and r.get("nonfinite_pixels")==0 for r in source_rows))
    return {"status":"PRIVATE_FRAGMENT_INPUT_OBSERVATION" if accepted else "INCONCLUSIVE_FRAGMENT_INPUT_OBSERVATION",
        "accepted_observation":accepted,"run_id":run,"variant":variant,"pixel_reads":pixels,
        "texture_witnesses_verified":texture_good,"texture_witnesses_expected":16,
        "cb_witnesses_verified":cb_good,"cb_witnesses_expected":witness_expected,
        "rows":source_rows,"witness_rows":witness_rows,"factor_sensitivity":sensitivity,"default_vs_bound":cb_delta,
        "shared_bank_name_counts":[p["shared_vertex_fragment_block_names"] for p in spec["passes"]],
        "authored_CB_and_texture_patterns_only":True,"actual_game_CB_upload_proven":False,
        "original_game_runtime_verified":False,"water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}
def enc(c):return base64.b64encode(struct.pack("<4f",*c)*64).decode()
def selftest():
    req(eq(pattern(1,2),(.53125,.5625,.59375,.625)),"pattern")
    req(diff(decode(enc(INPUT[0])),decode(enc(INPUT[1])))==64,"difference")
    req(diff(decode(enc(INPUT[0])),decode(enc(INPUT[0])))==0,"equal")
    req(not eq((math.nan,0,0,0),(0,0,0,0)),"nan")
    try:decode("AA==")
    except ValueError:pass
    else:raise ValueError("bad_decode")
    print("GT_FRAGMENT_5_AUTHORED_CONTROLS_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--raw",type=Path)
    p.add_argument("--stage",type=Path);p.add_argument("--out",type=Path);p.add_argument("--run-id");p.add_argument("--variant",type=int);p.add_argument("--outcome")
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        req(a.raw.is_file() and not a.raw.is_symlink() and a.raw.stat().st_size<4*1024*1024,"raw")
        data=a.raw.read_bytes();r=verify(json.loads(data),json.loads(a.stage.read_text()),a.run_id,a.variant,a.outcome=="success")
        r["private_raw_sha256"]=hashlib.sha256(data).hexdigest()
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:
        r={"status":"INCONCLUSIVE_FRAGMENT_INPUT_OBSERVATION","accepted_observation":False,"run_id":a.run_id,"variant":a.variant,
           "failure_category":str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<64 else "receipt_rejected",
           "original_game_runtime_verified":False,"water_rendering_verified":False}
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n");print("GT_FRAGMENT_SAFE",json.dumps(r,separators=(",",":")))
    if not r["accepted_observation"]:raise SystemExit(1)
if __name__=="__main__":main()
