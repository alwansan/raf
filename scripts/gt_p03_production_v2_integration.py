#!/usr/bin/env python3
"""Wire the admitted P03 V2 array guard only into the private native delivery project.

The tracked shared Editor entry and legacy V1 remain untouched for other lanes.
This module does not launch Unity or create a player.
"""
import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-production-shaped-array-policy-bundle-actual-49064482259.json")
GRAPH=Path("clients/GT/sessions/20261129-top-material-engine-context/p03-original-shader-supplemental-provider-boundary-actual-49066220336.json")
BUILD=Path("android-port/Editor/AndroidNativeBuild.cs")
GUARD=Path("android-port/Experiments/GT/Editor/OriginalTextureArrayImportGuardV2.cs")
BRIDGE=Path("scripts/gt_p03_split_source_bridge.py")
WORKFLOW=Path(".github/workflows/raft-unity-editor-android-import.yml")
REL=Path("Assets/Editor/RaftAndroid")
CONTRACT=REL/"GTOriginalArrayImportContract.json"
PINS={PROOF:"4a951bf2392961c800fe6a8c6c5f912b3d7c2c0d",GRAPH:"c7163b323f26dbf26070a364244e073197f1301e",BUILD:"81300694f0efadc1c224ce15962df743d7de0d26",GUARD:"14a55f068622b836f74ec769d508b0398696b824",BRIDGE:"13c8e28d197d5427231e37cb1436f051da64bbbb"}
OLD=b"OriginalTextureArrayImportGuard.Validate();"
NEW=b"OriginalTextureArrayImportGuardV2.Validate();"
SAVE=b"            AssetDatabase.SaveAssets();"
FINAL=SAVE+b"\n            OriginalTextureArrayImportGuardV2.Validate();"

def need(ok,code):
    if not ok:raise ValueError(code)
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
def canonical(q):
    return "sha256:"+digest(json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode())
def regular(p):
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,"unsafe_file")
    return p.read_bytes()
def read(p):
    return json.loads(regular(p))
def admission():
    for p,h in PINS.items():need(blob(regular(p))==h,"evidence_or_source_pin")
    q=read(PROOF);g=read(GRAPH)
    need(q["run"]==49064482259 and q["artifact"]==16656307085 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["artifact_crc_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"policy_evidence")
    for k,h in q["canonical_digests"].items():need(canonical(q[k])==h,"policy_digest")
    o=q["observed"];e=o["editor"]
    need(o["exact_bundle_shape_format_payload_sampler_multiset"] and o["source_array_assets_metas_contract_exact_after_editor"] and o["original_bundle_arrays"]==9 and o["original_bundle_bytes"]==72702656 and o["original_bundle_subresources"]==572,"policy_bundle")
    need(e["guardPasses"]==e["unchangedSnapshots"]==5 and e["readableArrays"]==1 and e["unreadableArrays"]==8 and e["androidTarget"] and e["androidVulkanOnly"] and e["linear"] and e["phase"]=="complete" and e["largeControlChanged"] and e["smallControlChanged"],"policy_editor")
    need(not o["production"] and not o["game"] and not o["device"] and not o["XAPK"] and not q["split"]["full_bound_guard"]["ready_for_build"],"policy_scope")
    need(g["run"]==49066220336 and g["artifact_digest_locally_verified"] and g["artifact_crc_verified"] and canonical(g["observed"])==g["canonical_observed_json_digest"],"graph_evidence")
    return q
def transform(raw):
    need(blob(raw)==PINS[BUILD] and raw.count(OLD)==1 and raw.count(SAVE)==1 and NEW not in raw,"entry_source_drift")
    out=raw.replace(OLD,NEW).replace(SAVE,FINAL)
    need(out.count(NEW)==2 and out.count(FINAL)==1 and OLD not in out,"entry_call_count")
    need(out.replace(FINAL,SAVE).replace(NEW,OLD)==raw,"entry_reverse")
    need(out.index(FINAL)<out.index(b"BuildPipeline.BuildPlayer("),"entry_final_order")
    need(out.index(FINAL)<out.index(b"playerOptions.subtarget = (int)EditorUserBuildSettings.androidBuildSubtarget;")<out.index(b"BuildPipeline.BuildPlayer(playerOptions)"),"private_astc_guard_order")
    return out
def contract_bytes(project):
    need(project.is_absolute() and project.is_dir() and not project.is_symlink(),"project_path")
    p=project/CONTRACT
    need(all(not x.is_symlink() for x in (project/"Assets",project/"Assets/Editor",project/REL)),"unsafe_project")
    raw=regular(p);q=json.loads(raw)
    need(q["schema"]=="GT_ORIGINAL_UNITY_TEXTURE2DARRAY_IMPORT_CONTRACT_V2" and q["source_color_space"]==1 and len(q["arrays"])==9,"contract_schema")
    return raw
def bind(project,report,snapshot):
    q=admission()
    need(report.is_absolute() and snapshot.is_absolute() and not report.is_relative_to(project) and not snapshot.is_relative_to(project),"private_receipt_path")
    need(read(report)==q["split"],"actual_split_replay")
    raw=contract_bytes(project)
    need(not snapshot.exists() and not snapshot.is_symlink(),"snapshot_exists")
    with snapshot.open("x") as f:json.dump({"contract_sha256":digest(raw)},f)
def verify_contract(project,snapshot):
    need(snapshot.is_absolute() and not snapshot.is_relative_to(project),"private_receipt_path")
    need(read(snapshot)=={"contract_sha256":digest(contract_bytes(project))},"contract_drift")
def verify(project,snapshot):
    admission();verify_contract(project,snapshot)
    need(regular(project/REL/BUILD.name)==transform(regular(BUILD)),"staged_entry_drift")
    need(regular(project/REL/GUARD.name)==regular(GUARD),"staged_guard_drift")
def stage(project,snapshot):
    admission();verify_contract(project,snapshot)
    entry=project/REL/BUILD.name;guard=project/REL/GUARD.name
    candidate=transform(regular(entry))
    need(not guard.exists() and not guard.is_symlink(),"guard_collision")
    with guard.open("xb") as f:f.write(regular(GUARD))
    entry.write_bytes(candidate)
    verify(project,snapshot)

def wiring():
    import yaml
    s=regular(WORKFLOW).decode()
    q=yaml.load(s,Loader=yaml.BaseLoader)
    need(q["on"]["push"]["paths"]==[".github/raft-native-build-request.json"],"delivery_request_trigger")
    anchors=(
        'bin/python" -m scripts.gt_p03_production_v2_integration --phase preflight',
        'bin/python" -B -m scripts.gt_p03_split_source_bridge',
        'bin/python" -B -m scripts.gt_p03_production_v2_integration --phase bind',
        'rm -rf -- "$original_owners"',
        'bin/python" -B -m scripts.gt_p03_production_v2_integration --phase stage',
        'bin/python" -B -m scripts.gt_p03_production_v2_integration --phase verify',
        "RaftAndroid.Editor.AndroidNativeBuild.Build",
    )
    for a in anchors[:-1]:need(s.count(a)==1,"workflow_anchor")
    need(all(a in s for a in anchors) and [s.index(a) for a in anchors[:-1]]==sorted(s.index(a) for a in anchors[:-1]) and s.rindex(anchors[-1])>s.index(anchors[-2]),"workflow_order")
    need("python3 -m scripts.gt_write_unity_array_import_contract" not in s,"legacy_contract_invoked")
    need("test \"$NATIVE_REQUESTED\" = \"true\"" in s,"request_gate")
    need("UnityPy==1.23.0 PyYAML==6.0.3 dnfile==0.18.0" in s,"isolated_dependency_pin")
    need("gt-native-p03-v2-private-snapshot.json" not in "\n".join(line for line in s.splitlines() if "${{ runner.temp }}" in line),"private_snapshot_upload")
def reject(f):
    try:f()
    except ValueError:return
    raise AssertionError("invalid staged source admitted")
def selftest():
    q=admission();wiring()
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);p=root/"project";(p/REL).mkdir(parents=True)
        c=p/CONTRACT;c.write_text(json.dumps({"schema":"GT_ORIGINAL_UNITY_TEXTURE2DARRAY_IMPORT_CONTRACT_V2","source_color_space":1,"arrays":[{}]*9}))
        e=p/REL/BUILD.name;e.write_bytes(regular(BUILD));r=root/"report.json";r.write_text(json.dumps(q["split"]));snap=root/"snapshot.json"
        bind(p,r,snap);reject(lambda:bind(p,r,snap))
        before=c.read_bytes();c.write_bytes(before+b" ");reject(lambda:stage(p,snap));c.write_bytes(before)
        e.write_bytes(b"bad");reject(lambda:stage(p,snap));e.write_bytes(regular(BUILD))
        stage(p,snap);verify(p,snap)
        reject(lambda:stage(p,snap))
        e.write_bytes(regular(BUILD));reject(lambda:verify(p,snap));e.write_bytes(transform(regular(BUILD)))
        guard=p/REL/GUARD.name;guard.write_bytes(b"bad");reject(lambda:verify(p,snap));guard.write_bytes(regular(GUARD))
        c.write_bytes(before.replace(b"_V2",b"_V1"));reject(lambda:verify(p,snap));c.write_bytes(before)
        r.write_text("{}");reject(lambda:bind(p,r,root/"other.json"))
        copied=root/"copy";shutil.copytree(p,copied);verify(copied,snap)
    print("GT_P03_PRODUCTION_V2_WIRING_AUTHORED_PASS")
def main():
    a=argparse.ArgumentParser();a.add_argument("--phase",choices=("preflight","bind","stage","verify","selftest"),required=True)
    for k in ("project","report","snapshot"):a.add_argument("--"+k,type=Path)
    a=a.parse_args()
    try:
        if a.phase=="preflight":admission();wiring()
        elif a.phase=="selftest":selftest()
        elif a.phase=="bind":bind(a.project,a.report,a.snapshot)
        elif a.phase=="stage":stage(a.project,a.snapshot)
        else:verify(a.project,a.snapshot)
        print("GT_P03_PRODUCTION_V2_INTEGRATION_PASS phase="+a.phase+" editorExecuted=false playerBuilt=false")
    except Exception as e:
        print("GT_P03_PRODUCTION_V2_INTEGRATION_BLOCKED phase="+a.phase+" type="+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
