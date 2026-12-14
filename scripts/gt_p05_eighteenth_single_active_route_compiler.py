#!/usr/bin/env python3
"""Exact rank18 route-isolation replay with one source shader and material in Assets.
Prior project-wide failure was inconclusive; never infer success from zero errors.
"""
import argparse,contextlib,json,shutil,traceback
from pathlib import Path
from scripts import gt_p05_eighteenth_route_compiler_isolation as old
need=old.need
sha=old.sha
BASE=old.PROOF.parent
PROOF=BASE/"p05-eighteenth-route-compiler-isolation-negative-49209460441.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05EighteenthSingleActiveRouteProbe.cs")

def previous():
    old.previous();r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49209460441 and r["head"]=="148c83a3f0c98371f612d18c423ba2d927cdb6e0" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and not r["compiler_isolation_verified"] and r["shared_project_contamination_suspected"],"prior_receipt")
    need(q["verified_by_arm"]==[0,0] and len(q["rows"])==42 and all(not x["editor_compiled"] and x["errors"]==0 and x["checkpoint"]=="check" for x in q["rows"]),"prior_scope")
    need(r["diagnostic"]["cube_dref_explicit_lod_routes"]==[[1,9],[1,10],[1,11],[1,12]] and r["diagnostic"]["matching_cube_shadow_texturelod_overload_log_occurrences"]==880,"log_scope")
    return q

def stage(a):
    q=previous();s=old.stage(a);need(s==q["source_stage"],"exact_prior_route_stage_replay")
    folder=a.project/"PrivateRouteSources";folder.mkdir(mode=0o700)
    for r in s["specs"]:
        label=old.stem(r["pass"],r["route"],r["arm"])+".shader";src=a.project/"Assets"/label
        need(sha(src.read_bytes())==r["sha256"] and not (folder/label).exists(),"source_identity")
        src.rename(folder/label)
    need(len(list(folder.glob("*.shader")))==42 and not list((a.project/"Assets").rglob("*.shader")) and not list((a.project/"Assets").rglob("*.mat")),"single_active_staging")
    (a.project/"Assets/Editor/P05EighteenthRouteCompilerProbe.cs").unlink()
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05EighteenthSingleActiveRouteProbe.cs")
    return dict(s,status="STAGED_P05_EIGHTEENTH_SINGLE_ACTIVE_ROUTE_COMPILER",prior_inconclusive_run=49209460441,exact_prior_route_stage_replay=True,private_source_count=42,initial_asset_shader_count=0,initial_asset_material_count=0)

def verify(a):
    prior=previous();s=json.loads(a.staged.read_text());base=prior["source_stage"]
    need(s["status"]=="STAGED_P05_EIGHTEENTH_SINGLE_ACTIVE_ROUTE_COMPILER" and s["prior_inconclusive_run"]==49209460441 and s["exact_prior_route_stage_replay"] and s["private_source_count"]==42 and s["initial_asset_shader_count"]==s["initial_asset_material_count"]==0,"stage_receipt")
    need(dict({k:s[k] for k in base},status=base["status"])==base,"stage_replay")
    u=json.loads((a.project/"ProbeResults/gt-route-compiler-editor.json").read_text());need(u["initialProjectEmpty"] and u["finalProjectEmpty"] and u["complete"] and len(u["rows"])==42,"editor_isolation")
    folder=a.project/"PrivateRouteSources"
    need(len(list(folder.glob("*.shader")))==42 and not list((a.project/"Assets").rglob("*.shader")) and not list((a.project/"Assets").rglob("*.mat")),"final_asset_scope")
    evidence=[]
    # Old verified bundle parser expects source files at the former Assets paths.
    # Restore exact private copies only after Unity exits, never during any build.
    with contextlib.ExitStack() as stack:
        for spec,r in zip(s["specs"],u["rows"],strict=True):
            need(all(r[k]==spec[k] for k in ("pass","route","arm")) and r["emptyBefore"] and r["emptyAfter"],"row_isolation")
            need(not r["compiled"] or r["oneShaderBeforeBuild"] and r["buildManifestPresent"] and not r["shaderErrorAfterBuild"],"compiled_scope")
            label=old.stem(spec["pass"],spec["route"],spec["arm"])+".shader";src=folder/label;dst=a.project/"Assets"/label
            need(src.is_file() and not src.is_symlink() and sha(src.read_bytes())==spec["sha256"]==r["shaderSha256"] and not dst.exists(),"source_identity")
            shutil.copyfile(src,dst);stack.callback(dst.unlink)
            kind=r.get("failureType");known={None,"","InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException"}
            evidence.append(dict(pass_ordinal=spec["pass"],route_ordinal=spec["route"],arm=spec["arm"],empty_before=r["emptyBefore"],empty_after=r["emptyAfter"],one_shader_before_build=r["oneShaderBeforeBuild"],build_manifest_present=r["buildManifestPresent"],shader_error_after_build=r["shaderErrorAfterBuild"],failure_type=kind if kind in known else "other"))
        stagefile=a.out.parent/"gt-rank18-single-active-legacy-stage-private.json"
        need(not stagefile.exists(),"private_stage")
        stagefile.write_text(json.dumps(base));stack.callback(stagefile.unlink)
        from types import SimpleNamespace
        q=old.verify(SimpleNamespace(project=a.project,staged=stagefile,decoder=a.decoder,out=a.out))
    need(not list((a.project/"Assets").rglob("*.shader")),"verification_cleanup")
    rows=[]
    for r,e in zip(q["rows"],evidence,strict=True):
        need(all(r[k]==e[k] for k in ("pass_ordinal","route_ordinal","arm")),"row_join")
        rows.append(dict(r,**e))
    focus={(1,i) for i in range(9,13)}
    groups=[]
    for arm in (0,1):
        sub=[r for r in rows if r["arm"]==arm]
        groups.append(dict(arm=arm,cube_shadow_verified=sum(r["verified_both_modules"] and (r["pass_ordinal"],r["route_ordinal"]) in focus for r in sub),other_routes_verified=sum(r["verified_both_modules"] and (r["pass_ordinal"],r["route_ordinal"]) not in focus for r in sub),cube_shadow_total=4,other_routes_total=17))
    return dict(q,status="OBSERVED_P05_EIGHTEENTH_SINGLE_ACTIVE_ROUTE_COMPILER",source_stage=s,rows=rows,prior_inconclusive_run=49209460441,all_initial_final_asset_isolation_checks_passed=True,private_sources_unchanged=True,grouped_results=groups,actual_native_multi_pass_repair_verified=False)

def selftest():
    old.selftest();previous()
    need(EDITOR.is_file(),"editor")
    print("GT_P05_EIGHTEENTH_SINGLE_ACTIVE_ROUTE_COMPILER_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-eighteenth-single-active-route-compiler-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_EIGHTEENTH_SINGLE_ACTIVE_ROUTE_COMPILER_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","log_scope","exact_prior_route_stage_replay","source_identity","single_active_staging","stage_receipt","stage_replay","editor_isolation","final_asset_scope","row_isolation","compiled_scope","private_stage","verification_cleanup","row_join","paths"}
        print("GT_P05_EIGHTEENTH_SINGLE_ACTIVE_ROUTE_COMPILER_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        frames=[(Path(t.filename).name,t.lineno) for t in traceback.extract_tb(e.__traceback__) if Path(t.filename).name in {"gt_p05_eighteenth_single_active_route_compiler.py","gt_p05_eighteenth_route_compiler_isolation.py"}]
        print("GT_P05_EIGHTEENTH_SINGLE_ACTIVE_ROUTE_COMPILER_FAILURE_FRAMES "+json.dumps(frames[-8:],separators=(",",":")))
        raise SystemExit(2)
if __name__=="__main__":main()
