"""Pre-editor pinned toolchain for the original isolated BC1 matrix.

Historical admission verifier remains unchanged. Only the authored manifest is
changed before editor launch; a copy of the old stage pins remains immutable.
"""
import argparse
import json
import re
import tempfile
import unittest
from pathlib import Path
from scripts import gt_gradient_texture_pointer_matrix_admission as admission
from scripts import gt_gradient_texture_toolchain_preseed as toolchain
from scripts import gt_gradient_texture_native_roundtrip as old
from scripts.gt_zip2_payloads import fingerprint

need=old.need
MANIFEST=toolchain.MANIFEST
LOCK_SHA="6131062e5e0247bf30cc9e16174cca8cdc6e184a72a6b6a05cc3232fb2bc7d59"
LOCK_BYTES=720
MANIFEST_NAME=admission.CONFIG[0]
STATE="matrix-stage-state.json"
BASE_STATE="matrix-stage-state-empty-manifest.json"
EXPECTED_PACKAGES={
    "com.unity.sysroot":{"dependencies":{},"depth":1,"source":"registry","version":"2.0.10"},
    "com.unity.sysroot.linux-x86_64":{"dependencies":{"com.unity.sysroot":"2.0.10"},"depth":1,"source":"registry","version":"2.0.9"},
    "com.unity.toolchain.linux-x86_64":{"dependencies":{"com.unity.sysroot":"2.0.10","com.unity.sysroot.linux-x86_64":"2.0.9"},"depth":0,"source":"registry","version":"2.0.11"}}

def pin(b):return [len(b),old.sha(b)]

def authenticate_prior(path):
    r=old.jread(path,1048576)
    need(r["run"]==48055627704 and r["conclusion"]=="success" and r["controls_passed"]==13 and r["cleanup_pass"],"toolchain_prior")
    q=r["observed"]["config"]
    need(q["manifest_exact"] and q["code_exact"] and q["fixtures_exact"] and not q["original_inputs_acquired"],"toolchain_prior_scope")
    need(q["manifest_bytes"]==len(MANIFEST)==77 and q["manifest_sha256"]==old.sha(MANIFEST)==toolchain.MANIFEST_SHA,"toolchain_manifest_pin")
    need(q["lock_bytes"]==LOCK_BYTES and q["lock_sha256"]==LOCK_SHA and q["packages"]==EXPECTED_PACKAGES and q["package_count"]==3,"toolchain_lock_pin")
    return r

def transformed_state(s):
    need(set(s)=={"run","original","inputs","private"} and set(s["inputs"])==set(admission.CODE+admission.CONFIG),"stage_population")
    need(s["inputs"][MANIFEST_NAME]==pin(admission.MANIFEST),"empty_manifest_pin")
    return dict(s,inputs=dict(s["inputs"],**{MANIFEST_NAME:pin(MANIFEST)}))

def stage(a):
    authenticate_prior(a.toolchain_prior)
    root,proj=a.native_private,a.stage
    raw=old.read(root/STATE,65536)
    s=old.jread(root/STATE)
    t=transformed_state(s)
    need(s["run"]==a.run and old.jread(root/"texture-query.json")["runId"]==a.run,"run_identity")
    need(all(admission.pins_exact(proj/k,v) for k,v in s["inputs"].items()),"before_project_drift")
    need(all(admission.pins_exact(root/k,v) for k,v in s["private"].items()),"before_private_drift")
    need(all(admission.pins_exact(v,s["original"][k]) for k,v in (("asset",a.asset),("meta",a.meta),("query",a.query))),"before_original_drift")
    need(not (proj/"Packages/packages-lock.json").exists() and not (root/BASE_STATE).exists(),"preexisting_lock_or_state")
    old.write(root/BASE_STATE,raw)
    (proj/MANIFEST_NAME).write_bytes(MANIFEST)
    (root/STATE).write_text(json.dumps(t,sort_keys=True)+"\n")
    old.dump(root/"toolchain-stage-pin.json",{"run":a.run,"base_state":pin(raw),"pinned_state":list(fingerprint(root/STATE))})
    print("GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_STAGED")

def exact_lock(raw):
    need(len(raw)==LOCK_BYTES and old.sha(raw)==LOCK_SHA,"lock_bytes_drift")
    need(toolchain.lock_graph(raw)==EXPECTED_PACKAGES,"lock_graph_drift")
    return True

def verify(a):
    authenticate_prior(a.toolchain_prior)
    root,proj=a.native_private,a.stage
    p=old.jread(root/"toolchain-stage-pin.json")
    need(p["run"]==a.run and admission.pins_exact(root/BASE_STATE,p["base_state"]) and admission.pins_exact(root/STATE,p["pinned_state"]),"staged_state_drift")
    need(old.jread(root/STATE)==transformed_state(old.jread(root/BASE_STATE)),"stage_change_scope")
    need(old.read(proj/MANIFEST_NAME,65536)==MANIFEST,"manifest_drift")
    lock=old.read(proj/"Packages/packages-lock.json",262144)
    exact_lock(lock)
    print("GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_EXACT")
    q=admission.verify(a)
    q.update(pinned_manifest_exact=True,package_lock_bytes_exact=True,package_lock_graph_exact=True,package_count=3,
             pre_editor_manifest_change_only=True,source_free_toolchain_prior_run=48055627704)
    return q

class Controls(unittest.TestCase):
    def fixture(self):
        return {"run":"fixture","original":{"asset":[1,"x"]},"private":{"raw":[2,"y"]},"inputs":{k:pin(admission.MANIFEST if k==MANIFEST_NAME else admission.VERSION if k==admission.CONFIG[1] else b"fixture") for k in admission.CODE+admission.CONFIG}}
    def test_manifest(self):self.assertEqual(pin(MANIFEST),[77,toolchain.MANIFEST_SHA])
    def test_only_manifest_change(self):
        s=self.fixture();t=transformed_state(s)
        self.assertEqual(t["inputs"][MANIFEST_NAME],pin(MANIFEST))
        self.assertEqual({k:v for k,v in t["inputs"].items() if k!=MANIFEST_NAME},{k:v for k,v in s["inputs"].items() if k!=MANIFEST_NAME})
        self.assertEqual({k:v for k,v in s.items() if k!="inputs"},{k:v for k,v in t.items() if k!="inputs"})
    def test_already_changed(self):
        s=self.fixture();s["inputs"][MANIFEST_NAME]=pin(MANIFEST)
        with self.assertRaises(ValueError):transformed_state(s)
    def test_added_input(self):
        s=self.fixture();s["inputs"]["extra"]=pin(b"x")
        with self.assertRaises(ValueError):transformed_state(s)
    def test_lock_unknown(self):
        with self.assertRaises(ValueError):exact_lock(b"x"*720)
    def test_pinned_config(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);s=self.fixture();t=transformed_state(s)
            for k in admission.CODE+admission.CONFIG:
                f=p/k;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(MANIFEST if k==MANIFEST_NAME else admission.VERSION if k==admission.CONFIG[1] else b"fixture")
            q=admission.classify_inputs(p,t)
            self.assertTrue(q["all_original_staging_bytes_exact"])
            (p/admission.CODE[0]).write_bytes(b"changed")
            self.assertFalse(admission.classify_inputs(p,t)["all_immutable_code_exact"])
    def test_graph(self):
        d={"dependencies":{k:dict(v,url="https://packages.unity.com") for k,v in EXPECTED_PACKAGES.items()}}
        self.assertEqual(toolchain.lock_graph(json.dumps(d).encode()),EXPECTED_PACKAGES)
    def test_graph_extra(self):
        d={"dependencies":{k:dict(v,url="https://packages.unity.com") for k,v in EXPECTED_PACKAGES.items()}}
        d["dependencies"]["com.unity.extra"]={"version":"1.0.0","depth":0,"source":"registry","dependencies":{},"url":"https://packages.unity.com"}
        with self.assertRaises(ValueError):toolchain.lock_graph(json.dumps(d).encode())

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("query","asset","meta","stage","native-private","matrix-prior","toolchain-prior","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        if a.mode=="stage":stage(a)
        else:
            q=verify(a);old.dump(a.out,q)
            print("GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        code=str(e);print("GT_ORIGINAL_MATRIX_PINNED_TOOLCHAIN_INCONCLUSIVE="+(code if re.fullmatch(r"[a-z0-9_]{1,80}",code) else "other"))
        raise SystemExit(2) from None
if __name__=="__main__":main()
