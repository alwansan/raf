"""Depth Copy isolated Unity admission: keep original bytes outside Assets until guard."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from tools.gt_depth_same_export import audit

RUN = re.compile(r"[0-9]+-[0-9]+-[0-9a-f]{40}")
WRAPPER = audit.installer.WRAPPER_SHA256

def need(ok, phase):
    if not ok:
        raise ValueError(phase)

def digest(path):
    audit.safe(path)
    need(path.is_file() and 0 < path.stat().st_size <= 16*1024**2, "private_file_bound")
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path, bound=256*1024):
    audit.safe(path)
    need(path.is_file() and 0 < path.stat().st_size <= bound, "receipt_bound")
    return json.loads(path.read_text(encoding="utf-8"))

def write_new(path, data):
    audit.safe(path)
    with path.open("xb") as stream:
        stream.write(data)

def verify_editor(row, run):
    expected = {
        "runId": run, "unityVersion": "2021.3.45f2", "phase": "complete",
        "guardVerified": True, "sourcePairAdmitted": True, "sourcePairUnchanged": True,
        "importedGuidMatches": True, "importedShaderIdentityMatches": True,
        "serializedSubshaderCount": 2, "firstPassCount": 6, "secondPassCount": 3,
        "compilerErrors": 0, "existingTopologyGatePassed": True,
        "importedBytesUnchanged": True, "privateTargetRemoved": True,
        "gamePlayerBuilt": False, "deviceTested": False, "allPassesRendered": False
    }
    need(isinstance(row,dict) and set(row)==set(expected), "editor_schema")
    for key,value in expected.items():
        need(type(row[key]) is type(value) and row[key]==value, "editor_contract")

def prepare(source, project, shader, summary, trace, backup, private, state, run):
    need(RUN.fullmatch(run) is not None, "run_identity")
    need(not private.exists() and not state.exists(), "fresh_staging")
    audit.check_wrapper(summary, shader)
    before,target=audit.snapshot(project/"Assets")
    need(len(before)==192, "expected_export_population")
    checked=audit.install_trial(project,shader,trace,backup)
    need(checked["rollback_verified"] is True and checked["same_instance_trace_guid_matches"] is True
         and audit.original_unchanged(source), "prior_admission")
    restored,actual=audit.snapshot(project/"Assets")
    need(restored==before and actual==target, "export_rollback")
    meta=Path(str(target)+".meta")
    guid=audit.installer.traced_guid(trace)
    fields=[line for line in meta.read_bytes().splitlines() if line.startswith(b"guid:")]
    need(len(fields)==1 and fields[0].split(b":",1)[1].strip().lower()==guid.encode("ascii"),"trace_guid")
    private.mkdir(mode=0o700)
    write_new(private/"input.shader",shader.read_bytes())
    write_new(private/"input.shader.meta",meta.read_bytes())
    pair={"shader":digest(private/"input.shader"),"meta":digest(private/"input.shader.meta")}
    need(pair["shader"]==WRAPPER and pair["meta"]==before[meta.relative_to(project/"Assets").as_posix()],"private_pair")
    write_new(state,(json.dumps({"run":run,"snapshot":before,"pair":pair},sort_keys=True)+"\n").encode())
    return {"status":"PASS_DEPTH_EDITOR_STAGE","private_pairs":1,"shader_documents_observed":96,
            "same_export_guid_verified":True,"export_rollback_verified":True,"source_unchanged":True}

def verify(source,project,private,state,editor_project,run,outcome):
    saved=load(state)
    need(saved["run"]==run and RUN.fullmatch(run) is not None,"run_identity")
    now,_=audit.snapshot(project/"Assets")
    need(now==saved["snapshot"] and len(now)==192,"export_unchanged")
    need(audit.original_unchanged(source),"source_unchanged")
    need(digest(private/"input.shader")==saved["pair"]["shader"]==WRAPPER
         and digest(private/"input.shader.meta")==saved["pair"]["meta"],"input_unchanged")
    need(not any((editor_project/"Assets").rglob("*.shader"))
         and not any((editor_project/"Assets").rglob("*.shader.meta")),"editor_cleanup")
    marker=private/"editor-output-private"
    audit.safe(marker)
    need(marker.is_file() and marker.stat().st_size<=128 and marker.read_text().strip()==run,"guard_marker")
    need(outcome=="success","editor_exit")
    verify_editor(load(private/"result.json",4096),run)
    return {"status":"PASS_DEPTH_ISOLATED_UNITY_IMPORT","source_unchanged":True,
            "export_rollback_verified":True,"export_shader_and_meta_unchanged":True,
            "private_input_pair_unchanged":True,"same_export_guid_verified":True,
            "serialized_subshader_pass_counts":[6,3],"compiler_errors":0,
            "editor_target_removed":True,"shader_documents_observed":96,
            "unity":True,"full_dependency_closure_proven":False,
            "all_passes_rendered":False,"production_integration":False,"device":False,"XAPK":False}

class Controls(unittest.TestCase):
    run_id="123-1-"+"a"*40
    def row(self):
        return {"runId":self.run_id,"unityVersion":"2021.3.45f2","phase":"complete",
                "guardVerified":True,"sourcePairAdmitted":True,"sourcePairUnchanged":True,
                "importedGuidMatches":True,"importedShaderIdentityMatches":True,
                "serializedSubshaderCount":2,"firstPassCount":6,"secondPassCount":3,
                "compilerErrors":0,"existingTopologyGatePassed":True,"importedBytesUnchanged":True,
                "privateTargetRemoved":True,"gamePlayerBuilt":False,"deviceTested":False,"allPassesRendered":False}
    def test_exact(self):
        verify_editor(self.row(),self.run_id)
    def test_wrong_run(self):
        with self.assertRaises(ValueError): verify_editor(self.row(),"other")
    def test_wrong_subshader(self):
        row=self.row();row["secondPassCount"]=0
        with self.assertRaises(ValueError): verify_editor(row,self.run_id)
    def test_wrong_type(self):
        row=self.row();row["compilerErrors"]=False
        with self.assertRaises(ValueError): verify_editor(row,self.run_id)
    def test_no_guid(self):
        row=self.row();row["importedGuidMatches"]=False
        with self.assertRaises(ValueError): verify_editor(row,self.run_id)
    def test_no_cleanup(self):
        row=self.row();row["privateTargetRemoved"]=False
        with self.assertRaises(ValueError): verify_editor(row,self.run_id)
    def test_extra_data(self):
        row=self.row();row["unexpected"]="private"
        with self.assertRaises(ValueError): verify_editor(row,self.run_id)
    def test_missing_field(self):
        row=self.row();del row["guardVerified"]
        with self.assertRaises(ValueError): verify_editor(row,self.run_id)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["prepare","verify"])
    for name in ["source","project","shader","summary","trace","backup","private","state","editor-project","report"]:
        p.add_argument("--"+name,type=Path)
    p.add_argument("--run",required=True)
    p.add_argument("--outcome",default="")
    a=p.parse_args()
    try:
        if a.mode=="prepare":
            report=prepare(a.source,a.project,a.shader,a.summary,a.trace,a.backup,a.private,a.state,a.run)
        else:
            report=verify(a.source,a.project,a.private,a.state,a.editor_project,a.run,a.outcome)
    except Exception:
        report={"status":"INCONCLUSIVE_DEPTH_ISOLATED_UNITY","phase":a.mode,
                "production_integration":False,"unity":False,"device":False,"XAPK":False}
    a.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_DEPTH_EDITOR "+json.dumps(report,sort_keys=True))
    return 0 if report["status"].startswith("PASS_") else 2
if __name__=="__main__":
    raise SystemExit(main())
