"""Source-authenticated member perturbation and same-envelope CB witness."""
import argparse,base64,hashlib,json,math,struct
from pathlib import Path
SEED=(-11.,-12.,-13.,-14.)
def req(ok,why):
    if not ok:raise ValueError(why)
def finite(p):return all(math.isfinite(x) for x in p)
def eq(a,b):return finite(a) and finite(b) and all(abs(x-y)<=1e-5 for x,y in zip(a,b))
def decode(v):
    b=base64.b64decode(v,validate=True);req(len(b)==1024,"readback_size")
    return list(struct.iter_unpack("<4f",b))
def pattern(k):
    v=.25+k*.015625;return (v,v+.03125,v+.0625,v+.09375)
def diff(a,b):return sum(not eq(x,y) for x,y in zip(a,b))
def validate_target_scope(raw,spec):
    req(raw.get("color_attachment_count")==1 and spec.get("color_attachment_count")==1
        and spec.get("readback_target_index")==0 and spec.get("full_mrt_binding_proven") is False
        and spec.get("other_fragment_outputs_preserved") is True,"target_scope")
    req([(p["pass"],p.get("authenticated_output_targets")) for p in spec["passes"]]
        ==[(2,[0,1,2]),(5,[0,1])],"authenticated_mrt_targets")
    req(all(type(row.get("target_index")) is int and row["target_index"]==0 for row in raw["rows"]),"measured_target")
def verify(raw,stage,run,variant,ok):
    req(ok and raw["completed"] is True and raw["run_id"]==run and raw["variant"]==variant==stage["variant"],"binding")
    req(raw["unity"]=="2021.3.45f2" and raw["backend"]=="Vulkan" and raw["renderer"],"backend")
    req(stage["status"]=="PRIVATE_FRAGMENT_MEMBER_RASTER_STAGED" and stage["candidate_matches_prior_verified_SHA"] is True,"stage")
    spec=stage["fragment_member_raster"];req([p["pass"] for p in spec["passes"]]==[2,5],"pass")
    req(spec["same_vertex_and_render_state"] and spec["original_numeric_output_candidate_unchanged"],"scope")
    validate_target_scope(raw,spec)
    expected=set()
    for p in spec["passes"]:
        n=p["member_count"];count=p["declared_used_vectors"]
        req(0<=n<=32 and 0<count<=64 and p["witness_count"]==count,"geometry")
        expected|={("context_witness",p["pass"],k,-1,3) for k in range(count)}
        expected|={("source_draw",p["pass"],-1,m,mode) for m in range(4) for mode in range(4+n)}
    observed={};data={};witness=[];source=[];pixels=0
    for r in raw["rows"]:
        key=(r["kind"],r["pass"],r["offset"],r["mask"],int(r["mode"]))
        req(key in expected and key not in observed,"row")
        observed[key]=True
        kind,p,k,m,mode=key
        detail={"kind":kind,"pass":p,"offset":k,"mask":m,"mode":mode,"status":"SHADER_ERROR"}
        if r["supported"]:
            pre,post=decode(r["pre"]),decode(r["post"]);pixels+=128
            req(all(eq(x,SEED) for x in pre),"seed")
            detail.update(status="OBSERVED",changed_pixels=sum(finite(x) and not eq(x,SEED) for x in post),
                nonfinite_pixels=sum(not finite(x) for x in post))
            if kind=="context_witness":detail["expected_pixels"]=sum(eq(x,pattern(k)) for x in post)
            else:data[p,mode,m]=post
        (witness if kind=="context_witness" else source).append(detail)
    req(set(observed)==expected,"missing_rows")
    sensitivity=[];mode_deltas=[]
    for p in spec["passes"]:
        pi=p["pass"]
        for mode in range(4+p["member_count"]):
            pairs=[(0,1),(2,3),(0,2),(1,3)]
            changes=[diff(data[pi,mode,a],data[pi,mode,b]) if (pi,mode,a) in data and (pi,mode,b) in data else None for a,b in pairs]
            sensitivity.append({"pass":pi,"mode":mode,"texture_factor_different_pixels":changes})
            baseline=2 if mode>=4 else 0
            if mode!=0:mode_deltas.append({"pass":pi,"mode":mode,"baseline":baseline,"different_pixels":[
                diff(data[pi,baseline,m],data[pi,mode,m]) if (pi,baseline,m) in data and (pi,mode,m) in data else None for m in range(4)]})
    accepted=all(r.get("expected_pixels")==64 for r in witness) and all(r.get("changed_pixels")==64 and r.get("nonfinite_pixels")==0 for r in source)
    return {"status":"PRIVATE_FRAGMENT_MEMBER_RASTER_OBSERVATION" if accepted else "INCONCLUSIVE_FRAGMENT_MEMBER_RASTER",
        "accepted_observation":accepted,"run_id":run,"variant":variant,"pixel_reads":pixels,"source_rows":source,
        "readback_target_index":0,"color_attachment_count":1,"full_mrt_binding_proven":False,
        "other_fragment_outputs_preserved":True,
        "context_witnesses":witness,"verified_context_witnesses":sum(r.get("expected_pixels")==64 for r in witness),
        "texture_sensitivity":sensitivity,"mode_deltas":mode_deltas,
        "mode_0_unbound_1_zero_2_source_declared_defaults_3_all_pattern_4_plus_single_member":True,
        "source_index_byte_interpretation_diagnostic":True,"instrumented_fragment_not_same_executable":True,
        "original_game_runtime_verified":False,"water_rendering_verified":False,"android_device":False,"production":False,"XAPK":False}
def selftest():
    req(eq(pattern(2),(.28125,.3125,.34375,.375)),"pattern")
    a=base64.b64encode(struct.pack("<4f",*SEED)*64).decode()
    req(len(decode(a))==64 and diff(decode(a),decode(a))==0,"decode")
    req(not eq((math.nan,0,0,0),(0,0,0,0)),"nan")
    try:decode("AA==")
    except ValueError:pass
    else:raise ValueError("size")
    print("GT_MEMBER_4_AUTHORED_CONTROLS_PASS")
    raw={"color_attachment_count":1,"rows":[{"target_index":0}]}
    spec={"color_attachment_count":1,"readback_target_index":0,"full_mrt_binding_proven":False,
          "other_fragment_outputs_preserved":True,
          "passes":[{"pass":2,"authenticated_output_targets":[0,1,2]},{"pass":5,"authenticated_output_targets":[0,1]}]}
    validate_target_scope(raw,spec)
    for badraw,badspec in ((dict(raw,color_attachment_count=2),spec),
        (dict(raw,rows=[{"target_index":1}]),spec),(raw,dict(spec,full_mrt_binding_proven=True)),
        (raw,dict(spec,other_fragment_outputs_preserved=False)),
        (raw,dict(spec,passes=[{"pass":2,"authenticated_output_targets":[0]},{"pass":5,"authenticated_output_targets":[0,1]}]))):
        try:validate_target_scope(badraw,badspec)
        except ValueError:pass
        else:raise ValueError("target_scope_negative")
    print("GT_MEMBER_TARGET_SCOPE_6_CONTROLS_PASS")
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
        r={"status":"INCONCLUSIVE_FRAGMENT_MEMBER_RASTER","accepted_observation":False,"run_id":a.run_id,"variant":a.variant,
           "failure_category":str(e) if type(e) is ValueError and str(e).replace("_","").isalnum() and len(str(e))<64 else "receipt_rejected",
           "original_game_runtime_verified":False,"water_rendering_verified":False}
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n");print("GT_MEMBER_SAFE",json.dumps(r,separators=(",",":")))
    if not r["accepted_observation"]:raise SystemExit(1)
if __name__=="__main__":main()
