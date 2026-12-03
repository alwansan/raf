"""Bounded private original Depth Copy export/install/rollback audit, no Player."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import w1_install_depth_copy as installer
from scripts.w1_stage_zip2_owners import ZIP2_SHA, PINS, fingerprint, safe, stage

SELECTED = {k: PINS[k] for k in ("Raft_Data/resources.assets",
                                 "Raft_Data/sharedassets0.assets")}
BYTES = 227511628


def need(ok, code):
    if not ok:
        raise ValueError(code)


def original_unchanged(root):
    return all(fingerprint(root / name) == pin for name, pin in SELECTED.items())


def stage_source(checkout, root):
    actual = subprocess.check_output(["git","-C",str(checkout),"rev-parse","HEAD"],
                                     text=True).strip()
    need(actual == ZIP2_SHA, "source_commit")
    need(not root.exists(), "private_root_exists")
    result = stage(checkout,root,SELECTED)
    need(len(result["owners"]) == 2 and result["verified_bytes"] == BYTES
         and not result["lfs_used"] and original_unchanged(root), "source_contract")
    return {"status":"PASS_DEPTH_TWO_OWNER_AUTHENTICATION","owners":2,
            "verified_bytes":BYTES,"source_sha_verified":True,"lfs_used":False}


def snapshot(assets):
    safe(assets)
    need(assets.is_dir(), "assets_missing")
    files = sorted(assets.rglob("*.shader"))
    need(0 < len(files) <= 512,"shader_population_bound")
    result = {}
    target = []
    total = 0
    for p in files:
        m = Path(str(p)+".meta")
        for f in (p,m):
            safe(f)
            need(f.is_file() and 0 < f.stat().st_size <= 16*1024**2,"shader_file_bound")
            total += f.stat().st_size
            need(total <= 128*1024**2,"shader_total_bound")
            result[f.relative_to(assets).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
        if installer.exported_shader_identity(p.read_text(encoding="utf-8-sig")) == installer.TARGET:
            target.append(p)
    need(len(target)==1,"exact_target_population")
    return result,target[0]


def check_wrapper(summary, shader):
    safe(summary)
    safe(shader)
    need(summary.is_file() and 0 < summary.stat().st_size <= 256*1024,"wrapper_receipt_bound")
    row = json.loads(summary.read_text())
    need(row.get("subshader_pass_counts")==[6,3] and row.get("preserved_pass_count")==9
         and row.get("preserved_subshader_count")==2 and len(row.get("stages",[]))==18
         and row.get("all_wrapped_stages_valid") is True
         and row.get("shaderlab_sha256")==installer.WRAPPER_SHA256
         and hashlib.sha256(shader.read_bytes()).hexdigest()==installer.WRAPPER_SHA256,
         "wrapper_contract")


def install_trial(project, shader, trace, backup):
    assets=project/"Assets"
    before,target=snapshot(assets)
    relative=target.relative_to(assets).as_posix()
    meta=Path(str(target)+".meta")
    old=target.read_bytes()
    metadata=meta.read_bytes()
    need(hashlib.sha256(old).hexdigest()!=installer.WRAPPER_SHA256,
         "already_installed")
    # The unchanged production installer requires exact source identity, unique
    # trace GUID, exact shader name, matching .meta, and external backup.
    report=installer.install(project,shader,backup,trace)
    try:
        after,actual=snapshot(assets)
        need(actual==target and set(before)==set(after),"export_population_changed")
        need({k for k in before if before[k]!=after[k]}=={relative},
             "unexpected_shader_or_meta_change")
        need(report["installed_targets"]==1 and
             report["source_shader_guid_matches_same_instance_trace"] is True and
             report["exported_meta_unchanged"] is True and
             after[relative]==installer.WRAPPER_SHA256 and
             (backup/"original.shader").read_bytes()==old and
             (backup/"original.shader.meta").read_bytes()==metadata,
             "installation_contract")
    finally:
        # Only the disposable export is modified. Restore selected bytes and
        # verify all shader and adjacent meta hashes before claiming rollback.
        target.write_bytes(old)
    restored,actual=snapshot(assets)
    need(actual==target and restored==before,"rollback_contract")
    return {"status":"PASS_DEPTH_SAME_EXPORT_PRIVATE_INSTALL_ROLLBACK",
            "shader_documents_observed":len(before)//2,
            "installed_targets":1,"same_instance_trace_guid_matches":True,
            "source_wrapper_fingerprint_matches":True,"shader_meta_unchanged":True,
            "other_shader_and_adjacent_meta_unchanged":True,"rollback_verified":True,
            "production_integration":False,"unity":False,"device":False,"XAPK":False}


class Controls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.project=self.root/"project"
        self.assets=self.project/"Assets"
        self.assets.mkdir(parents=True)
        self.target=self.assets/"target.shader"
        self.old=('Shader "'+installer.TARGET+'" { SubShader {} }\n').encode()
        self.target.write_bytes(self.old)
        self.meta=Path(str(self.target)+".meta")
        self.metadata=b"fileFormatVersion: 2\nguid: 1234567890abcdef1234567890abcdef\n"
        self.meta.write_bytes(self.metadata)
        self.shader=self.root/"wrapper.shader"
        self.shader.write_bytes(self.old+b"// authored fixture\n")
        self.trace=self.root/"trace.json"
        self.trace.write_text(json.dumps({"schema_version":1,"export_instance":"a"*32,
            "objects":[{"class_id":48,"source":{"owner":installer.SOURCE_IDENTITY[0],
            "path_id":installer.SOURCE_IDENTITY[1]},"exportable":True,
            "export":{"file_id":4800000,"guid":"1234567890abcdef1234567890abcdef","type":3}}]}))
        self.backup=self.root/"backup"
        p=patch.object(installer,"WRAPPER_SHA256",hashlib.sha256(self.shader.read_bytes()).hexdigest())
        p.start()
        self.addCleanup(p.stop)

    def trial(self):
        return install_trial(self.project,self.shader,self.trace,self.backup)

    def test_private_install_and_rollback(self):
        other=self.assets/"other.shader"
        other.write_text('Shader "AuthoredOther" {}')
        Path(str(other)+".meta").write_text("guid: "+"b"*32+"\n")
        before,_=snapshot(self.assets)
        result=self.trial()
        self.assertTrue(result["rollback_verified"])
        self.assertEqual(snapshot(self.assets)[0],before)
        self.assertEqual(result["shader_documents_observed"],2)

    def test_wrong_trace_rejected(self):
        row=json.loads(self.trace.read_text())
        row["objects"][0]["export"]["guid"]="b"*32
        self.trace.write_text(json.dumps(row))
        with self.assertRaises(ValueError):
            self.trial()
        self.assertEqual(self.target.read_bytes(),self.old)
        self.assertFalse(self.backup.exists())

    def test_already_installed_not_fresh(self):
        self.target.write_bytes(self.shader.read_bytes())
        with self.assertRaisesRegex(ValueError,"already_installed"):
            self.trial()

    def test_unexpected_adjacent_meta_mutation_detected(self):
        original=installer.install
        def change(*args):
            report=original(*args)
            self.meta.write_bytes(b"changed")
            return report
        with patch.object(installer,"install",change):
            with self.assertRaisesRegex(ValueError,"unexpected_shader_or_meta_change"):
                self.trial()
        self.assertEqual(self.target.read_bytes(),self.old)

    def test_missing_other_meta_rejected(self):
        (self.assets/"other.shader").write_text('Shader "AuthoredOther" {}')
        with self.assertRaisesRegex(ValueError,"shader_file_bound"):
            self.trial()
        self.assertFalse(self.backup.exists())

    def test_duplicate_target_rejected(self):
        second=self.assets/"second.shader"
        second.write_bytes(self.old)
        Path(str(second)+".meta").write_bytes(self.metadata)
        with self.assertRaisesRegex(ValueError,"exact_target_population"):
            self.trial()

    def test_wrapper_topology_and_fingerprint(self):
        receipt=self.root/"wrapper.json"
        data={"subshader_pass_counts":[6,3],"preserved_pass_count":9,
              "preserved_subshader_count":2,"stages":[{}]*18,
              "all_wrapped_stages_valid":True,"shaderlab_sha256":installer.WRAPPER_SHA256}
        receipt.write_text(json.dumps(data))
        check_wrapper(receipt,self.shader)
        data["subshader_pass_counts"]=[9]
        receipt.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,"wrapper_contract"):
            check_wrapper(receipt,self.shader)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","compare"))
    p.add_argument("--checkout",type=Path)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--project",type=Path)
    p.add_argument("--shader",type=Path)
    p.add_argument("--trace",type=Path)
    p.add_argument("--backup",type=Path)
    p.add_argument("--wrapper-summary",type=Path)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    phase="stage" if a.mode=="stage" else "wrapper"
    try:
        if a.mode=="stage":
            report=stage_source(a.checkout,a.source)
        else:
            check_wrapper(a.wrapper_summary,a.shader)
            phase="private_install"
            report=install_trial(a.project,a.shader,a.trace,a.backup)
            phase="source_recheck"
            need(original_unchanged(a.source),"source_drift")
            report.update(source_unchanged=True,authenticated_owners=2,
                          authenticated_bytes=BYTES,source_export_scope_reduced=True)
    except Exception:
        report={"status":"INCONCLUSIVE_DEPTH_SAME_EXPORT","phase":phase,
                "production_integration":False,"unity":False,"device":False,"XAPK":False}
    a.report.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("GT_DEPTH_SAME_EXPORT "+json.dumps(report,sort_keys=True))
    return 0 if report["status"].startswith("PASS_") else 2


if __name__=="__main__":
    raise SystemExit(main())
