"""Exact, predeclared public vendor import rewrite hypothesis; no private text export."""
import argparse,hashlib,json,re,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read
from tools.gt_volumetric_unity.byte_provenance import optional_bytes,relation,CAP

OLD=b"mul(UNITY_MATRIX_MVP, v.vertex)"
NEW=b"UnityObjectToClipPos(v.vertex)"
NOTE=b"// Upgrade NOTE: replaced 'mul(UNITY_MATRIX_MVP,*)' with 'UnityObjectToClipPos(*)'\n\n"
STAGES=("01-copy","02-import","03-reimport")

def prediction(source):
    need(source.count(OLD)==3 and NOTE not in source,"legacy_population")
    return NOTE+source.replace(OLD,NEW)

def classify(source,rows):
    need(tuple(x[0] for x in rows)==STAGES,"stage_order")
    need(all(x[1]==source for x in rows) and rows[0][2]==source,"input_or_copy")
    expected=prediction(source)
    first,second=rows[1][2],rows[2][2]
    return dict(stages=[dict(stage=s,input_exact=True,asset_bytes=None if a is None else len(a),
                             asset_relation=relation(source,a)) for s,_,a in rows],
                predicted_delta_bytes=len(expected)-len(source),legacy_calls=source.count(OLD),
                exact_predicted_import=first==expected,exact_predicted_reimport=second==expected,
                reimport_idempotent=first is not None and first==second,
                old_calls_after=None if first is None else first.count(OLD),
                new_calls_delta=None if first is None else first.count(NEW)-source.count(NEW),
                expected_note_prefix=first is not None and first.startswith(NOTE),
                strict_original_asset_equal=second==source)

def capture(private,source):
    root=private/"byte-snapshots"
    need(root.is_dir() and not root.is_symlink() and {p.name for p in root.iterdir()}==set(STAGES),"snapshot_population")
    rows=[]
    for stage in STAGES:
        d=root/stage
        need(d.is_dir() and not d.is_symlink(),"snapshot_dir")
        need({p.name for p in d.iterdir()}<={"input.bytes","asset.bytes","complete"},"snapshot_members")
        need(read(d/"complete",32)==b"complete","snapshot_complete")
        rows.append((stage,optional_bytes(d/"input.bytes"),optional_bytes(d/"asset.bytes")))
    return classify(source,rows)

def observe(a):
    need(re.fullmatch("[0-9]+-[0-9]+-[0-9a-f]{40}",a.run) is not None,"run")
    need(read(a.private/"editor-output-private",128).decode().strip()==a.run,"marker")
    need(read(a.private/"editor-exit-code",32).decode().strip()=="0","editor_exit")
    r=json.loads(read(a.private/"upgrade-private.json",4096))
    need(set(r)=={"runId","unityVersion","arm","phase","exceptionCategory","guardVerified","androidVulkanOnly",
                 "assetsRemoved","bundleBuilt","gamePlayerBuilt","passCounts","compilerErrors"},"schema")
    need(r["runId"]==a.run and r["unityVersion"]=="2021.3.45f2" and r["arm"]=="vendor" and
         r["phase"]=="complete" and r["exceptionCategory"]=="","identity")
    need(all(r[k] is True for k in ("guardVerified","androidVulkanOnly","assetsRemoved")) and
         r["bundleBuilt"] is False and r["gamePlayerBuilt"] is False,"guard")
    need(r["passCounts"]==[13,13] and all(type(n) is int and 0<=n<=1000000 for n in r["compilerErrors"])
         and len(r["compilerErrors"])==2,"import")
    need(not any((a.project/"Assets").rglob("*.shader")) and not any((a.project/"Assets").rglob("*.mat")),"cleanup")
    need(not (a.private/"bundle").exists(),"no_bundle")
    source=read(a.private/"input-private.shader",CAP)
    saved=json.loads(read(a.private/"source-digests-private.json",4096))
    need(saved["run"]==a.run and saved["arm"]=="vendor" and hashlib.sha256(source).hexdigest()==saved["digest"],"source")
    need(len(source)==17364,"prior_source_size")
    q=capture(a.private,source)
    return dict(status="OBSERVED_VENDOR_IMPORT_UPGRADE",run=a.run,pass_counts=r["passCounts"],
                compiler_errors=r["compilerErrors"],prediction=q,source_digest_matched=True,
                strict_gate_unchanged=True,private_assets_removed=True,unity=True,bundle_built=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def setUp(self):
        self.s=b"\n".join([OLD]*3);self.p=prediction(self.s)
    def fixture(self,a=None,b=None):
        return [(STAGES[0],self.s,self.s),(STAGES[1],self.s,self.p if a is None else a),
                (STAGES[2],self.s,self.p if b is None else b)]
    def test_delta(self):self.assertEqual(len(self.p)-len(self.s),81)
    def test_exact(self):
        q=classify(self.s,self.fixture());self.assertTrue(q["exact_predicted_import"] and q["exact_predicted_reimport"] and q["reimport_idempotent"])
        self.assertFalse(q["strict_original_asset_equal"])
    def test_one_call_missing(self):
        with self.assertRaises(ValueError):prediction(OLD)
    def test_four_calls(self):
        with self.assertRaises(ValueError):prediction(OLD*4)
    def test_wrong_note(self):self.assertFalse(classify(self.s,self.fixture(self.p.replace(b"\n\n",b"\n",1)))["exact_predicted_import"])
    def test_extra_text(self):self.assertFalse(classify(self.s,self.fixture(self.p+b"x"))["exact_predicted_import"])
    def test_same_length_wrong_bytes(self):
        self.assertFalse(classify(self.s,self.fixture(self.p[:-1]+b"x"))["exact_predicted_import"])
    def test_no_upgrade(self):self.assertFalse(classify(self.s,self.fixture(self.s,self.s))["exact_predicted_import"])
    def test_second_diff(self):self.assertFalse(classify(self.s,self.fixture(self.p,self.p+b"x"))["reimport_idempotent"])
    def test_input_drift(self):
        rows=self.fixture();rows[1]=(STAGES[1],b"x",self.p)
        with self.assertRaises(ValueError):classify(self.s,rows)
    def test_wrong_order(self):
        with self.assertRaises(ValueError):classify(self.s,self.fixture()[::-1])

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","project","output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--arm",choices=("vendor",));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_IMPORT_UPGRADE_CONTROLS_PASS="+str(r.testsRun));return
    try:q=observe(a)
    except Exception:q=dict(status="INCONCLUSIVE_VENDOR_IMPORT_UPGRADE",production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_VENDOR_IMPORT_UPGRADE "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()
