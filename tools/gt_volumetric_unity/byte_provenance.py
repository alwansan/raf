"""Vendor-only private byte provenance. Never publish source bytes, names or hashes."""
import argparse,json,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read
from tools.gt_volumetric_unity.diagnose import observe

STAGES=("01-copy","02-import","03-load","04-save","05-build-return","06-final")
CAP=4*1024**2

def relation(original,asset):
    if asset is None:return "missing"
    if asset==original:return "exact"
    try:
        x=original.decode("utf-8-sig")
        y=asset.decode("utf-8-sig")
    except UnicodeDecodeError:return "non_utf8_changed"
    def norm(s):return s.replace("\r\n","\n").replace("\r","\n")
    return "bom_or_line_endings_only" if norm(x)==norm(y) else "text_changed"

def classify(original,rows):
    need(tuple(x[0] for x in rows)==STAGES,"stage_order")
    need(all(x[1]==original for x in rows),"private_input_drift")
    need(rows[0][2]==original,"initial_copy")
    out=[dict(stage=stage,input_exact=True,asset_relation=relation(original,asset),
              asset_bytes=None if asset is None else len(asset)) for stage,_,asset in rows]
    first=next((x["stage"] for x in out if x["asset_relation"]!="exact"),None)
    return dict(stages=out,first_asset_divergence=first,final_asset_exact=out[-1]["asset_relation"]=="exact")

def optional_bytes(path):
    need(not path.is_symlink(),"symlink")
    if not path.exists():return None
    need(path.is_file() and path.stat().st_size<=CAP,"file_bound")
    return path.read_bytes()

def capture(private):
    original=read(private/"input-private.shader",CAP)
    root=private/"byte-snapshots"
    need(root.is_dir() and not root.is_symlink(),"snapshot_root")
    need({p.name for p in root.iterdir()}==set(STAGES),"snapshot_population")
    rows=[]
    for stage in STAGES:
        d=root/stage
        need(d.is_dir() and not d.is_symlink(),"snapshot_dir")
        need({p.name for p in d.iterdir()}<={"input.bytes","asset.bytes","complete"},"snapshot_members")
        need(read(d/"complete",32)==b"complete","snapshot_complete")
        rows.append((stage,optional_bytes(d/"input.bytes"),optional_bytes(d/"asset.bytes")))
    return classify(original,rows)

class Controls(unittest.TestCase):
    def test_exact(self):self.assertEqual(relation(b"a",b"a"),"exact")
    def test_missing(self):self.assertEqual(relation(b"a",None),"missing")
    def test_bom(self):self.assertEqual(relation(b"a",b"\xef\xbb\xbfa"),"bom_or_line_endings_only")
    def test_newline(self):self.assertEqual(relation(b"a\nb\r\n",b"a\r\nb\n"),"bom_or_line_endings_only")
    def test_text_change(self):self.assertEqual(relation(b"a",b"b"),"text_changed")
    def test_invalid_utf8(self):self.assertEqual(relation(b"a",b"\xff"),"non_utf8_changed")
    def fixture(self):return [(x,b"a",b"a") for x in STAGES]
    def test_first_divergence(self):
        rows=self.fixture();rows[2]=(STAGES[2],b"a",b"b")
        q=classify(b"a",rows);self.assertEqual(q["first_asset_divergence"],STAGES[2]);self.assertTrue(q["final_asset_exact"])
    def test_input_drift(self):
        rows=self.fixture();rows[1]=(STAGES[1],b"b",b"a")
        with self.assertRaises(ValueError):classify(b"a",rows)
    def test_bad_initial_copy(self):
        rows=self.fixture();rows[0]=(STAGES[0],b"a",None)
        with self.assertRaises(ValueError):classify(b"a",rows)
    def test_missing_stage(self):
        with self.assertRaises(ValueError):classify(b"a",self.fixture()[:-1])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    for k in ("private","project","decoder","output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--arm",choices=("vendor",));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_BYTE_PROVENANCE_CONTROLS_PASS="+str(r.testsRun));return
    try:
        q=observe(a);e=capture(a.private)
        need(q["arm"]=="vendor" and q["source_unchanged"]==e["final_asset_exact"],"unchanged_crosscheck")
        out=dict(status="OBSERVED_VENDOR_BYTE_PROVENANCE",observation=q,byte_provenance=e,
                 strict_gate_unchanged=True,causal_failure_confirmed=False,private_names_or_payload_exported=False,
                 production=False,device=False,XAPK=False)
    except Exception:
        out=dict(status="INCONCLUSIVE_VENDOR_BYTE_PROVENANCE",production=False,device=False,XAPK=False,private_names_or_payload_exported=False)
    with a.output.open("x") as f:json.dump(out,f,sort_keys=True)
    print("GT_VENDOR_BYTE_PROVENANCE "+json.dumps(out,sort_keys=True))
    raise SystemExit(0 if out["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()
