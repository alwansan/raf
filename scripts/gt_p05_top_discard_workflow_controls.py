#!/usr/bin/env python3
"""Authored regression controls for the exact committed discard workflow guards.
Use only synthetic files/readbacks and the bounded failed-run stage metadata.
Run before original source checkout or full export. Never claim visual proof.
"""
import copy, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
import yaml
from scripts import gt_p05_top_mesh_discard_diagnostic as diagnostic

WORKFLOW = ".github/workflows/raft-gt-p05-top-mesh-discard-diagnostic.yml"
RECEIPT = Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-mesh-discard-diagnostic-failed-49147432493.json")
STAGED = "STAGED_P05_TOP_MESH_DISCARD_DIAGNOSTIC"
OBSERVED = "OBSERVED_P05_TOP_MESH_DISCARD_DIAGNOSTIC"
ARMS = diagnostic.ARMS

def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")

def run_guard(code, args, env, expected, marker):
    p = subprocess.run([sys.executable, "-B", "-", *map(str,args)], input=code,
                       text=True, capture_output=True, env=env, timeout=30)
    assert (p.returncode == 0) == expected, "guard_exit_mismatch"
    if marker:
        assert marker in p.stdout, "guard_marker_missing"

def report(stage):
    bg = bytes((0,0,0,255)) * (192*192)
    def paint(n, rgba):
        return bytes(rgba) * n + bg[n*4:]
    views = []
    for i, n in enumerate((197,198,102)):
        white = paint(n,(255,255,255,255))
        marker = paint(64,(32,191,64,255))
        bypass = paint((64,0,10)[i],(80,120,160,255))
        reads = {k:bg for k in ARMS}
        for k in ("a","a2","direct-a"): reads[k]=white
        for k in ("vertex-marker","vertex-marker2","reference-marker","reference-marker2"): reads[k]=marker
        for k in ("discard-bypass","discard-bypass2"): reads[k]=bypass
        arms={k:diagnostic.split.measure(reads[k],bg) for k in ARMS[1:]}
        repeats={k:reads[k]==reads[k2] for k,k2 in (("a","a2"),("direct-b","direct-b2"),("direct-state","direct-state2"),("vertex-marker","vertex-marker2"),("reference-marker","reference-marker2"),("discard-bypass","discard-bypass2"))}
        comparisons={k:diagnostic.old.compare(bg,reads["a"],reads[k],reads["a2"]) for k in ("b","state","direct-a","direct-b","direct-state","vertex-marker","reference-marker","discard-bypass")}
        views.append(dict(view_ordinal=i,arms=arms,repeats_byte_exact=repeats,baseline_comparisons=comparisons,classification=("discard_bypass_restores_coverage","discard_bypass_no_coverage","inconclusive_low_coverage")[i],positive_control_valid=True,prior_invisibility_reproduced=True))
    return dict(status=OBSERVED,source_stage=stage,software_vulkan_editor=True,linux_editor_not_android=True,original_mesh_material_object_identity_verified=True,diagnostic_only=True,compiler_optimization_may_change=True,forwardbase_zero_three_lanes_verified=True,draw_count=48,views=views,staged_files_compared=23,all_staged_files_unchanged=True,discard_bypass_coverage_views=1,original_runtime_cause_verified=False,original_pc_pixel_equivalence_verified=False,restored_original_shader_visibility_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)

def main():
    raw=subprocess.check_output(["git","show","HEAD:"+WORKFLOW],text=True)
    steps=yaml.safe_load(raw)["jobs"]["full-native-export"]["steps"]
    step=next(s for s in steps if s.get("id")=="import_verify")
    blocks=re.findall(r"<<'PY'\n(.*?)\nPY(?:\n|$)",step["run"],re.S)
    assert len(blocks)==2, "guard_population"
    handoff,aggregate=blocks
    assert len(ARMS)==16 and len(set(ARMS))==16
    prior=json.loads(RECEIPT.read_text())
    assert prior["run"]==49147432493 and prior["conclusion"]=="failure" and prior["editor_phase"]["draws"]==48 and prior["blocker"]["cause_confirmed_by_source"]
    stage=copy.deepcopy(prior["source_stage"])
    assert stage["status"]==STAGED
    with tempfile.TemporaryDirectory(prefix="gt-discard-workflow-control-") as td:
        tmp=Path(td).resolve()
        env=dict(os.environ,RUNNER_TEMP=str(tmp))
        root=tmp/"gt-p05-mesh-draw-project";root.mkdir()
        (root/"Assets").mkdir();(root/"ProbeResults").mkdir()
        paths=["Assets/control-%02d.bin"%i for i in range(23)]
        for path in paths:(root/path).write_bytes(b"authored fixture")
        request=dict(width=192,height=192,files=[dict(path=p) for p in paths])
        req=root/"GTMeshDrawRequest.json";write_json(req,request)
        stage["request_sha256"]=hashlib.sha256(req.read_bytes()).hexdigest()
        (root/"ProbeResults/gt-mesh-draw.json").write_bytes(b"{}")
        for i in range(3):
            for arm in ARMS:(root/"ProbeResults"/("view-%d-%s.rgba"%(i,arm))).write_bytes(bytes(192*192*4))
        staged=tmp/"gt-p05-mesh-draw-stage-safe.json"
        args=[root,os.getuid(),os.getgid(),staged]
        stale=dict(stage,status="STAGED_P05_TOP_MESH_STAGE_SPLIT")
        write_json(staged,stale);run_guard(handoff,args,env,False,"phase=request type=AssertionError")
        write_json(staged,dict(stage,request_sha256="0"*64));run_guard(handoff,args,env,False,"phase=request type=AssertionError")
        write_json(staged,stage);run_guard(handoff,args,env,True,"GT_P05_MESH_DRAW_PRIVATE_HANDOFF_PASS readbacks=48")
        final=tmp/"gt-p05-mesh-draw-safe.json";q=report(stage)
        write_json(final,dict(q,status="OBSERVED_P05_TOP_MESH_STAGE_SPLIT"));run_guard(aggregate,[],env,False,None)
        wrong=copy.deepcopy(q);wrong["views"][0]["classification"]="discard_bypass_no_coverage"
        write_json(final,wrong);run_guard(aggregate,[],env,False,None)
        write_json(final,q);run_guard(aggregate,[],env,True,"GT_P05_TOP_MESH_DISCARD_DIAGNOSTIC_INDEPENDENT_PASS")
    print("GT_P05_DISCARD_WORKFLOW_AUTHORED_GUARDS_PASS positive=2 negative=4")

if __name__=="__main__":main()
