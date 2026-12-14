#!/usr/bin/env python3
"""Rank18 sample operand discriminator; exact private source replay, no Unity retry."""
import argparse,contextlib,json,re,tempfile
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from scripts import gt_p05_eighteenth_route_compiler_isolation as route

need=route.need
BASE=route.PROOF.parent
PROOF=BASE/"p05-eighteenth-single-active-manifest-repair-actual-49212922973.json"
FOCUS=(3,8,9,10,11,12)
REGULAR="OpImageSampleImplicitLod:Cube:depth0:array0:ms0:float32"
COMPARE="OpImageSampleDrefExplicitLod:Cube:depth1:array0:ms0:float32"

def previous():
    r=json.loads(PROOF.read_text());q=r["observed"];s=q["source_stage"]
    need(r["run"]==49212922973 and r["head"]=="4d846dbc930698af406e0bc67aae2a91f4a81284" and r["manifest_repair_verified"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and q["verified_by_arm"]==[18,17],"prior_proof")
    need(len(s["host_rows"])==21 and len(q["rows"])==42 and len(s["specs"])==42 and all(x["build_manifest_present"] for x in q["rows"]),"prior_population")
    seen=[];regular=[];compare=[];dxc=[];default=[]
    for h in s["host_rows"]:
        p,i=h["pass_ordinal"],h["route_ordinal"];seen.append((p,i))
        f=h["stages"][1]["sample_image_shapes"]
        if f.get(REGULAR,0):regular.append((p,i))
        if f.get(COMPARE,0):compare.append((p,i))
        arms=[x for x in q["rows"] if x["pass_ordinal"]==p and x["route_ordinal"]==i]
        need([x["arm"] for x in arms]==[0,1],"prior_pair")
        if not arms[0]["verified_both_modules"]:
            need(arms[0]["coordinate_errors"]==1,"prior_error");dxc.append((p,i))
        if not arms[1]["verified_both_modules"]:
            need(arms[1]["texture_lod_errors"]==1,"prior_error");default.append((p,i))
    need(seen==[(p,i) for p,n in enumerate((8,13)) for i in range(n)] and regular==dxc==[(1,i) for i in (3,11,12)] and compare==default==[(1,i) for i in (9,10,11,12)],"prior_partition")
    return q

def operands(text):
    defs={};samples=[]
    for line in text.splitlines():
        m=re.match(r"^\s*(?:(%\d+)\s*=\s*)?(Op[A-Za-z0-9_]+)(?:\s+(.*))?$",line)
        if not m:continue
        k,op,tail=m.groups();a=(tail or "").split()
        if k:
            need(k not in defs,"duplicate_definition");defs[k]=(op,a)
        if op.startswith("OpImageSample"):samples.append((op,a))
    def value(k):
        op,a=defs[k];need(a and a[0] in defs,"value_type")
        t,b=defs[a[0]]
        if t=="OpTypeVector":
            t,v=defs[b[0]];lanes=int(b[1]);width=int(v[0])
        else:lanes=1;width=int(b[0])
        need(t in ("OpTypeFloat","OpTypeInt") and 1<=lanes<=4 and width in (16,32,64),"numeric_type")
        return dict(type="float" if t=="OpTypeFloat" else "int",width=width,lanes=lanes,producer=op,constant_zero=op=="OpConstantNull" or (op=="OpConstant" and len(a)==2 and a[1] in ("0","0.0","-0","-0.0")))
    rows=[]
    for op,a in samples:
        need(len(a)>=3 and a[1] in defs,"sample_operand")
        _,v=defs[a[1]];t,b=defs[v[0]]
        if t=="OpTypeSampledImage":t,b=defs[b[0]]
        need(t=="OpTypeImage" and len(b)>=7 and b[1] in ("1D","2D","3D","Cube","Rect","Buffer","SubpassData") and b[2] in ("0","1","2"),"image_type")
        if b[1]!="Cube":continue
        c=value(a[2]);need(c["type"]=="float","cube_coordinate")
        row=dict(operation=op,depth=int(b[2]),coordinate=c)
        if "Dref" in op:
            need(len(a)>=4,"dref_operand");row["compare"]=value(a[3])
            if op=="OpImageSampleDrefExplicitLod":
                need(len(a)==6 and a[4]=="Lod","lod_operand");row["lod"]=value(a[5])
        rows.append(row)
    return rows

def selftest():
    previous();route.selftest()
    fixture="\n".join(["%1 = OpTypeFloat 32","%2 = OpTypeVector %1 4","%3 = OpTypeImage %1 Cube 1 0 0 1 Unknown","%4 = OpTypeSampledImage %3","%5 = OpUndef %4","%6 = OpUndef %2","%7 = OpConstant %1 0","%8 = OpImageSampleDrefExplicitLod %1 %5 %6 %7 Lod %7"])
    x=operands(fixture);need(len(x)==1 and x[0]["coordinate"]["lanes"]==4 and x[0]["lod"]["constant_zero"] and x[0]["compare"]["constant_zero"],"fixture")
    try:operands(fixture.replace(" Lod %7"," Bias %7"))
    except ValueError:pass
    else:raise AssertionError("bad operand admitted")
    print("GT_P05_RANK18_SAMPLE_OPERAND_CONTROLS_PASS")

def actual(a):
    prior=previous();expected=route.previous()["source_stage"];saved=[];wrap=route.old.wrappers
    def capture(layout,parsed,exact,orphans,bodies,private):
        x=wrap(layout,parsed,exact,orphans,bodies,private);saved.append((layout,bodies));return x
    with patch.object(route.old,"wrappers",side_effect=capture):stage=route.retry.stage(a)
    need(stage==expected and len(saved)==1,"source_replay")
    layout,bodies=saved[0];need([len(x) for x in bodies]==[8,13],"body_population")
    prior_stage=prior["source_stage"];rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-rank18-operands-",dir=a.work) as td:
        root=Path(td)
        for i in FOCUS:
            body=bodies[1][i];specs=[x for x in prior_stage["specs"] if x["pass"]==1 and x["route"]==i]
            need([x["arm"] for x in specs]==[0,1] and all(route.sha(route.fixed(layout,body,1,i,x["arm"]))==x["sha256"] for x in specs),"source_identity")
            host=route.host_module(body,[],root,1)
            baseline=next(x["stages"][1] for x in prior_stage["host_rows"] if x["pass_ordinal"]==1 and x["route_ordinal"]==i)
            need(dict((k,v) for k,v in host.items() if k!="hash")==baseline,"host_signature")
            text=route.host.command(["spirv-dis","--raw-id",str(root/"route.spv")]).decode()
            obs=operands(text)
            need(len(obs)==sum(v for k,v in baseline["sample_image_shapes"].items() if ":Cube:" in k),"sample_population")
            rows.append(dict(pass_ordinal=1,route_ordinal=i,cube_samples=obs,exact_two_private_shader_hashes_verified=True,host_signature_replayed=True))
    return dict(status="OBSERVED_P05_RANK18_SAMPLE_OPERAND_AUDIT",prior_run=49212922973,source_stage_replayed=True,source_only=True,focus_routes=list(FOCUS),rows=rows,regular_implicit_cube_matches_dxc_blocked_prior=True,explicit_cube_dref_matches_default_blocked_prior=True,actual_compiler_failure_operation_proven=False,semantic_or_visual_repair_verified=False,production=False,game=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","project","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.project,a.out)) and not a.out.exists(),"paths")
        with (a.out.parent/"gt-p05-rank18-sample-operand-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK18_SAMPLE_OPERAND_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"prior_proof","prior_population","prior_pair","prior_error","prior_partition","source_replay","body_population","source_identity","host_signature","sample_population","duplicate_definition","value_type","numeric_type","sample_operand","image_type","cube_coordinate","dref_operand","lod_operand","paths"}
        print("GT_P05_RANK18_SAMPLE_OPERAND_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
