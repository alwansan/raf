#!/usr/bin/env python3
"""Rank18 complete two-pass original-name compiler proof after narrow cast repair."""
import argparse,contextlib,json,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_cube_coordinate_cast as cast
from scripts import gt_p05_eighteenth_weighted_residual_native_original_name as old

need=old.need
route=cast.route
PROOF=cast.BASE/"p05-cube-coordinate-cast-actual-49217586497.json"

def previous():
    cast.previous()
    r=json.loads(PROOF.read_text());q=r["observed"];s=q["source_stage"]
    need(r["run"]==49217586497 and r["head"]=="a2bb1a871efb55d7240f400a58fd666661127307" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and q["verified"]==3 and q["all_asset_isolation_checks_passed"],"cast_receipt")
    need(s["exact_source_replay"] and s["host_canonical_identity"] and s["focus_routes"]==[3,11,12] and [x["route_ordinal"] for x in q["rows"]]==[3,11,12] and all(x["verified_both_modules"] and x["errors"]==0 for x in q["rows"]),"cast_scope")
    return s

def stage(a):
    admitted=previous();failed=route.retry.previous()["source_stage"];captured=[];wrap=old.wrappers
    def repaired(layout,parsed,exact,orphans,bodies,private):
        original,keys=wrap(layout,parsed,exact,orphans,bodies,private)
        need([old.sha(s) for s in original]==failed["shader_sha256"],"failed_wrapper_identity")
        rows=[list(b) for b in bodies]
        need([len(b) for b in rows]==old.COUNTS,"route_population")
        with tempfile.TemporaryDirectory(prefix="gt-rank18-multipass-cast-",dir=a.work) as td:
            root=Path(td)
            for receipt in admitted["rows"]:
                i=receipt["route_ordinal"];body=rows[1][i]
                need(route.sha(route.fixed(layout,body,1,i,0))==receipt["source_sha256"],"old_route_identity")
                edited=cast.cast_coordinate(body)
                need(route.sha(route.fixed(layout,edited,1,i,0))==receipt["candidate_sha256"],"repaired_route_identity")
                before=[route.host_module(body,[],root,j) for j in (0,1)]
                after=[route.host_module(edited,[],root,j) for j in (0,1)]
                need(before==after,"canonical_module_delta");rows[1][i]=edited
        changed=[(p,i) for p,b in enumerate(bodies) for i,v in enumerate(b) if rows[p][i]!=v]
        need(changed==[(1,i) for i in cast.FOCUS],"repair_delta")
        shaders,newkeys=wrap(layout,parsed,exact,orphans,rows,private)
        need(newkeys==keys and all(old.sha(s)!=old.sha(o) for s,o in zip(shaders,original,strict=True)),"wrapper_delta")
        captured.append(dict(changed_routes=[list(x) for x in changed],prior_failed_shader_sha256=[old.sha(s) for s in original],cast_candidate_sha256=[r["candidate_sha256"] for r in admitted["rows"]],both_host_canonical_modules_equal_each=True,other_route_bodies_unchanged=18,original_keyword_routes_unchanged=True))
        return shaders,keys
    with patch.object(old,"wrappers",side_effect=repaired):s=old.stage(a)
    need(len(captured)==1 and {k:v for k,v in s.items() if k!="shader_sha256"}=={k:v for k,v in failed.items() if k!="shader_sha256"},"original_stage_metadata")
    return dict(s,cast_repair=captured[0],prior_cast_run=49217586497)

def verify(a):
    admitted=previous();s=json.loads(a.staged.read_text());repair=s["cast_repair"]
    need(s["prior_cast_run"]==49217586497 and repair["changed_routes"]==[[1,3],[1,11],[1,12]] and repair["cast_candidate_sha256"]==[r["candidate_sha256"] for r in admitted["rows"]] and repair["both_host_canonical_modules_equal_each"] and repair["other_route_bodies_unchanged"]==18 and repair["original_keyword_routes_unchanged"],"repair_receipt")
    q=old.verify(a)
    return dict(q,status="OBSERVED_P05_EIGHTEENTH_NATIVE_CUBE_CAST_REPAIR",full_two_pass_compile_repair_verified=q["all_two_native_passes_module_parity"],original_numeric_or_visual_equivalence=False)

def selftest():
    previous();cast.selftest();old.selftest()
    print("GT_P05_RANK18_NATIVE_CAST_REPAIR_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-rank18-native-cast-repair-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK18_NATIVE_CAST_REPAIR_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"cast_receipt","cast_scope","failed_wrapper_identity","route_population","old_route_identity","repaired_route_identity","canonical_module_delta","repair_delta","wrapper_delta","original_stage_metadata","repair_receipt","paths"}
        print("GT_P05_RANK18_NATIVE_CAST_REPAIR_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
