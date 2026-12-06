"""Bounded fresh-guest retry, only for an authenticated pre-input app_ready failure.

Never retry a guest that received original assets, a failed shader/raster
observation, or an unknown crash. Keep the first attempt in a separate
private directory. No source acquisition or emulator is used by unit tests.
"""
import argparse,hashlib,json,os,shutil,subprocess,tempfile,unittest
from pathlib import Path

INPUTS=("bundle","integrated-bundle","mesh-bundle","input.json")
FORBIDDEN=("ready","input-published","bundle-guest-exact","integrated-guest-exact",
           "mesh-guest-exact","input-guest-exact","receipt.json","guest-safe.json",
           "traced-raster.rgba","trace.tar")
FALSE_FIELDS=("ready_pulled","receipt_pulled","actual_runtime_receipt_pulled",
              "input_published","original_assets_loaded","original_mesh_bundle_loaded",
              "global_fatal_exception_seen","global_native_signal_seen")
TRUE_FIELDS=("process_alive","app_process_observed","run_as_admitted","launcher_resolved")

def need(ok):
    if not ok:raise ValueError("preinput_retry_contract")

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def manifest(root):
    need(root.is_dir() and not root.is_symlink())
    result={}
    for n in INPUTS:
        p=root/n
        need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=256*1024*1024)
        result[n]=(p.stat().st_size,digest(p))
    return result

def eligible(q,rc,apk_sha):
    """A strict subset of failures: ready never appeared; no input or crash."""
    if type(q) is not dict or type(rc) is not int or rc!=1:return False
    if q.get("exit")!=rc or q.get("phase")!="app_ready" or q.get("transport_mode")!="actual":return False
    if q.get("apk_sha256")!=apk_sha or q.get("requested_android_api")!=30 or q.get("observed_android_api")!=30 or q.get("requested_emulator_gpu")!="lavapipe":return False
    if q.get("markers")!=[] or q.get("app_exit_records")!=[] or q.get("categories")!=[]:return False
    return all(q.get(k) is False for k in FALSE_FIELDS) and all(q.get(k) is True for k in TRUE_FIELDS)

def fresh_retry(root,rc,apk_sha,expected):
    """Rotate failed attempt aside, install four unchanged inputs only.

    Returns None when not eligible. Never overwrites an earlier attempt or
    carries any previous guest marker into the retry directory.
    """
    saved=root.with_name(root.name+"-preinput-attempt1")
    if saved.exists() or saved.is_symlink():return None
    p=root/"boot-diagnostic-safe.json"
    try:
        if not p.is_file() or p.is_symlink() or not 0<p.stat().st_size<=65536:return None
        q=json.loads(p.read_text())
    except (OSError,ValueError):return None
    if not eligible(q,rc,apk_sha) or any((root/n).exists() or (root/n).is_symlink() for n in FORBIDDEN):return None
    need(manifest(root)==expected)
    stage=Path(tempfile.mkdtemp(prefix=".wm01-preinput-retry-",dir=root.parent))
    try:
        for n in INPUTS:shutil.copyfile(root/n,stage/n)
        need(manifest(stage)==expected and set(x.name for x in stage.iterdir())==set(INPUTS))
        need(not saved.exists() and not saved.is_symlink())
        root.rename(saved)
        try:stage.rename(root)
        except OSError:
            saved.rename(root);raise
    finally:
        if stage.exists():shutil.rmtree(stage)
    return saved

def run(transport,apk,root,run_id,build,arm,layer):
    need(arm in ("baseline","observed") and root.is_dir() and not root.is_symlink())
    need(os.environ.get("GITHUB_REPOSITORY")=="alwansan/raf" and os.environ.get("GITHUB_REF")=="refs/heads/experiment/white-mesh-batch")
    for p in (transport,apk,build,layer):need(p.is_file() and not p.is_symlink())
    need(set(x.name for x in root.iterdir())==set(INPUTS))
    expected=manifest(root);apk_sha=digest(apk);build_sha=digest(build);layer_sha=digest(layer);script_sha=digest(transport)
    saved=root.with_name(root.name+"-preinput-attempt1")
    need(not saved.exists() and not saved.is_symlink())
    args=["bash",str(transport),str(apk),str(root),run_id,str(build),"actual",arm,str(layer)]
    rc=subprocess.run(args,check=False).returncode
    if rc==0:return 0
    if fresh_retry(root,rc,apk_sha,expected) is None:return rc
    need(manifest(root)==expected and digest(apk)==apk_sha and digest(build)==build_sha and digest(layer)==layer_sha and digest(transport)==script_sha)
    print("WM01_PREINPUT_RETRY=AUTHORIZED one_fresh_guest=true original_inputs_unchanged=true",flush=True)
    rc=subprocess.run(args,check=False).returncode
    print("WM01_PREINPUT_RETRY_EXIT="+str(rc),flush=True)
    return rc

class Controls(unittest.TestCase):
    def sample(self):
        return dict(exit=1,phase="app_ready",transport_mode="actual",apk_sha256="a"*64,requested_android_api=30,observed_android_api=30,requested_emulator_gpu="lavapipe",markers=[],app_exit_records=[],categories=[],**{k:False for k in FALSE_FIELDS},**{k:True for k in TRUE_FIELDS})
    def test_gate(self):
        q=self.sample();self.assertTrue(eligible(q,1,"a"*64))
        for k in FALSE_FIELDS:
            self.assertFalse(eligible(dict(q,**{k:True}),1,"a"*64))
            self.assertFalse(eligible(dict(q,**{k:None}),1,"a"*64))
        for k in TRUE_FIELDS:self.assertFalse(eligible(dict(q,**{k:False}),1,"a"*64))
        for bad in (dict(q,phase="receipt_wait"),dict(q,categories=["native_signal"]),dict(q,markers=["ready_written"]),dict(q,app_exit_records=[{}])):
            self.assertFalse(eligible(bad,1,"a"*64))
        self.assertFalse(eligible(q,2,"a"*64));self.assertFalse(eligible(q,1,"b"*64))
    def test_rotate_and_no_second_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"guest";root.mkdir()
            for i,n in enumerate(INPUTS):(root/n).write_bytes(bytes([i+1]))
            expected=manifest(root);q=self.sample()
            (root/"boot-diagnostic-safe.json").write_text(json.dumps(q))
            (root/"ready-candidate").write_bytes(b"")
            saved=fresh_retry(root,1,"a"*64,expected)
            self.assertIsNotNone(saved);self.assertTrue((saved/"ready-candidate").is_file());self.assertEqual(manifest(root),expected)
            self.assertEqual(set(x.name for x in root.iterdir()),set(INPUTS))
            (root/"boot-diagnostic-safe.json").write_text(json.dumps(q))
            self.assertIsNone(fresh_retry(root,1,"a"*64,expected))
    def test_reject_postinput_or_changed_payload(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"guest";root.mkdir()
            for n in INPUTS:(root/n).write_bytes(b"original")
            expected=manifest(root);(root/"boot-diagnostic-safe.json").write_text(json.dumps(self.sample()))
            (root/"input-published").touch()
            self.assertIsNone(fresh_retry(root,1,"a"*64,expected))
            (root/"input-published").unlink()
            (root/"mesh-bundle").write_bytes(b"changed")
            with self.assertRaises(ValueError):fresh_retry(root,1,"a"*64,expected)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    for k in ("transport","apk","root","build","layer"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--arm",choices=("baseline","observed"))
    a=p.parse_args()
    if a.self_test:
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(Controls)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 2
    if not all((a.transport,a.apk,a.root,a.run_id,a.build,a.arm,a.layer)):p.error("all transport arguments required")
    return run(a.transport,a.apk,a.root,a.run_id,a.build,a.arm,a.layer)
if __name__=="__main__":raise SystemExit(main())
