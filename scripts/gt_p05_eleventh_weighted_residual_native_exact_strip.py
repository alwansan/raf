#!/usr/bin/env python3
"""Exact rank11 ForwardBase mask stripping witness. Original shader bytes unchanged."""
import argparse,contextlib,json,shutil,tempfile
from pathlib import Path
from scripts import gt_p05_eleventh_weighted_residual_native_lattice as lattice
from scripts import gt_p05_eleventh_weighted_residual_native_original_name as native
need=native.need
sha=native.sha
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-eleventh-weighted-residual-native-lattice-actual-49169703704.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05EleventhExactStrip.cs")
EXPECTED=[1,3,5,7,13,15]
EXCLUDED=[9,11]
COUNTS=[6,5]

def previous():
    blocked=lattice.previous()
    r=json.loads(PROOF.read_text());q=r["observed"];s=q["source_stage"]
    need(r["run"]==49169703704 and r["head"]=="07a9e87fe837dd6961cf784c453e332e7befaa5e" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    need(q["both_marker_arms_compiled"] and q["explicit_marker_control_exact"] and q["native_marker_extra_routes_observed"] and s["exact_prior_blocked_candidate_replay"] and s["source_candidate_sha256"]==blocked["shader_sha256"] and s["request_sha256"]==blocked["request_sha256"] and s["exact_pragmas_preserved"],"prior_scope")
    fb,fa=q["arms"][0]["passes"]
    need(fb["anonymous_expected_masks"]==EXPECTED and fb["anonymous_extra_inside_universe_masks"]==EXCLUDED and fb["expected_both"]==6 and fb["extra_vertex"]==fb["extra_fragment"]==fb["extra_both"]==2 and fb["expected_missing"]==fb["unexpected_outside_universe"]==0 and fa["expected_both"]==5 and fa["extra_vertex"]==fa["extra_fragment"]==fa["expected_missing"]==0,"mask_scope")
    return blocked

def scope(keys):
    universe=sorted(set().union(*(set(k) for k in keys)))
    need(len(universe)==4 and set(universe)<=native.public.PUBLIC and len(keys)==6 and all(len(k)==len(set(k)) for k in keys),"key_scope")
    masks=sorted(sum(1<<i for i,n in enumerate(universe) if n in k) for k in keys)
    need(masks==EXPECTED and not set(masks)&set(EXCLUDED),"mask_scope")
    return universe

def stage(a):
    expected=previous();s=native.stage(a);need(s==expected,"exact_candidate_replay")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==s["request_sha256"],"request_sha")
    req=json.loads(raw);need(req["counts"]==COUNTS and req["modes"]==native.MODES,"request_scope")
    shaders=[(a.project/("Assets/GTNative%d.shader"%i)).read_bytes() for i in range(2)]
    need([sha(x) for x in shaders]==s["shader_sha256"] and all(x.count(b"#error Unmapped_original_keyword_set")==2 for x in shaders),"shader_sha")
    config=dict(shaderName=native.exported_shader_identity(shaders[0].decode()),shaderSha256=s["shader_sha256"][0],requestSha256=s["request_sha256"],universe=scope(req["keys"][0]),expected=EXPECTED,excluded=EXCLUDED)
    need(bool(config["shaderName"]) and config["shaderName"]!=native.CONTROL,"source_name")
    data=json.dumps(config,sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTRank11ExactStrip.json").write_bytes(data)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05EleventhExactStrip.cs")
    return dict(status="STAGED_P05_ELEVENTH_NATIVE_EXACT_STRIP",prior_lattice_run=49169703704,original_stage=s,config_sha256=sha(data),expected_masks=EXPECTED,excluded_masks=EXCLUDED,source_guard_and_shader_bytes_unchanged=True,only_forwardbase_vulkan_candidate_filter=True,production=False,game=False,device=False,XAPK=False)

def events(rows,config_sha):
    totals={k:0 for k in ("before","after","removed9","removed11","unknownKept","expectedKept","otherKept")}
    stages={k:dict(calls=0,removed9=0,removed11=0) for k in ("Vertex","Fragment")}
    need(len(rows)<=512,"event_count")
    for r in rows:
        need(r["configSha256"]==config_sha and r["stage"] in stages and all(type(r[k]) is int and 0<=r[k]<=4096 for k in totals),"event_scope")
        need(r["before"]>0 and r["before"]==r["after"]+r["removed9"]+r["removed11"] and r["after"]==r["unknownKept"]+r["expectedKept"]+r["otherKept"],"event_partition")
        for k in totals:totals[k]+=r[k]
        p=stages[r["stage"]];p["calls"]+=1
        for k in ("removed9","removed11"):p[k]+=r[k]
    return totals,stages

def verify(a):
    expected=previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_ELEVENTH_NATIVE_EXACT_STRIP" and s["original_stage"]==expected and s["source_guard_and_shader_bytes_unchanged"] and s["only_forwardbase_vulkan_candidate_filter"],"stage_receipt")
    raw=(a.project/"GTRank11ExactStrip.json").read_bytes();need(sha(raw)==s["config_sha256"],"config_sha")
    req=json.loads((a.project/"GTNativeRequests.json").read_text());config=json.loads(raw)
    need(config["universe"]==scope(req["keys"][0]) and config["expected"]==EXPECTED and config["excluded"]==EXCLUDED and config["shaderSha256"]==expected["shader_sha256"][0] and config["requestSha256"]==expected["request_sha256"],"config_scope")
    with tempfile.TemporaryDirectory(prefix="gt-rank11-exact-strip-verify-",dir=a.out.parent) as td:
        prior=Path(td)/"original-stage.json";prior.write_text(json.dumps(expected))
        b=argparse.Namespace(**vars(a));b.staged=prior
        q=native.verify(b)
    path=a.project/"ProbeResults/gt-rank11-exact-strip-events.jsonl"
    need(not path.exists() or path.stat().st_size<=1024*1024,"event_count")
    rows=[json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    total,stages=events(rows,s["config_sha256"])
    exact_filter_observed=total["removed9"]>0 and total["removed11"]>0 and total["unknownKept"]==total["otherKept"]==0
    compiled_parity=q["all_two_native_passes_module_parity"] and q["original_name_compile_verified"] and q["equal_debug_stripped_module_sets"]==22
    return dict(status="OBSERVED_P05_ELEVENTH_NATIVE_EXACT_STRIP",source_stage=s,native_observed=q,callback_calls=len(rows),callback_totals=total,callback_by_stage=stages,both_excluded_masks_removed=exact_filter_observed,isolated_native_compile_repair_verified=bool(exact_filter_observed and compiled_parity),original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    native.selftest();previous()
    names=["DIRECTIONAL","INSTANCING_ON","LIGHTPROBE_SH","SHADOWS_SCREEN"]
    assert scope([[k for i,k in enumerate(names) if m&(1<<i)] for m in EXPECTED])==names
    for masks in (EXPECTED[:-1]+[9],EXPECTED[:-1]+[1]):
        try:scope([[k for i,k in enumerate(names) if m&(1<<i)] for m in masks])
        except ValueError:pass
        else:raise AssertionError("invalid source masks")
    row=dict(configSha256="fixture",stage="Vertex",before=8,after=6,removed9=1,removed11=1,unknownKept=0,expectedKept=6,otherKept=0)
    t,p=events([row],"fixture");assert t["removed9"]==1 and p["Vertex"]["calls"]==1
    for bad in (dict(row,after=5),dict(row,configSha256="bad"),dict(row,stage="other")):
        try:events([bad],"fixture")
        except ValueError:pass
        else:raise AssertionError("invalid callback receipt")
    need(EDITOR.is_file(),"editor_path")
    print("GT_P05_ELEVENTH_NATIVE_EXACT_STRIP_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-eleventh-native-exact-strip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_ELEVENTH_NATIVE_EXACT_STRIP_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"prior_receipt","prior_scope","mask_scope","key_scope","exact_candidate_replay","request_sha","request_scope","shader_sha","source_name","event_count","event_scope","event_partition","stage_receipt","config_sha","config_scope","editor_path","paths"}
        print("GT_P05_ELEVENTH_NATIVE_EXACT_STRIP_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
