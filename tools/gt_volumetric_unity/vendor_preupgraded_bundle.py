"""Vendor-only exact pre-upgraded candidate, strict staged-source acceptance unchanged."""
import argparse,hashlib,json,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read
from tools.gt_volumetric_unity.byte_provenance import CAP,STAGES,capture
from tools.gt_volumetric_unity.diagnose import observe as observe_bundle
from tools.gt_volumetric_unity.import_upgrade import OLD,NEW,prediction

def digest(raw):return hashlib.sha256(raw).hexdigest()

def verify_pair(original,candidate,record,run):
    need(set(record)=={"run","original_digest","candidate_digest"} and record["run"]==run,"pair_schema")
    need(digest(original)==record["original_digest"] and digest(candidate)==record["candidate_digest"],"pair_digests")
    need(original!=candidate and candidate==prediction(original),"exact_transform")
    return True

def stable_stages(q):
    rows=q["stages"]
    need(tuple(r["stage"] for r in rows)==STAGES and all(r["input_exact"] is True for r in rows),"stage_population")
    stable=all(r["asset_relation"]=="exact" for r in rows)
    need(q["final_asset_exact"]==(rows[-1]["asset_relation"]=="exact"),"final_consistency")
    need(q["first_asset_divergence"]==next((r["stage"] for r in rows if r["asset_relation"]!="exact"),None),"first_consistency")
    return stable

def accept(observed,stages):
    stable=stable_stages(stages)
    need(observed["source_unchanged"]==stages["final_asset_exact"],"unchanged_crosscheck")
    return stable and observed["accepted"] is True and observed["editor_bundle_built"] is True and observed["editor_exit"]==0

def observe(a):
    original=read(a.private/"vendor-before-upgrade.private.shader",CAP)
    candidate=read(a.private/"input-private.shader",CAP)
    rec=json.loads(read(a.private/"upgrade-pair-private.json",4096))
    verify_pair(original,candidate,rec,a.run)
    need(len(original)==17364 and len(candidate)==17445,"prior_extent")
    q=observe_bundle(a)
    stages=capture(a.private)
    accepted=accept(q,stages)
    return dict(status="OBSERVED_VENDOR_PREUPGRADED_BUNDLE",run=a.run,original_bytes=len(original),
                candidate_bytes=len(candidate),original_input_preserved=True,exact_derived_transform=True,
                original_candidate_raw_equal=False,stable_all_stages=stable_stages(stages),byte_provenance=stages,
                observation=q,candidate_accepted=accepted,strict_gate_unchanged=True,
                original_numeric_visual_verified=False,runtime_parameter_semantics_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def setUp(self):
        self.a=b"\n".join([OLD]*3);self.b=prediction(self.a)
        self.r=dict(run="r",original_digest=digest(self.a),candidate_digest=digest(self.b))
    def test_exact_pair(self):self.assertTrue(verify_pair(self.a,self.b,self.r,"r"))
    def test_original_drift(self):
        with self.assertRaises(ValueError):verify_pair(self.a+b"x",self.b,self.r,"r")
    def test_same_size_wrong_candidate(self):
        b=self.b[:-1]+b"x";r=dict(self.r,candidate_digest=digest(b))
        with self.assertRaises(ValueError):verify_pair(self.a,b,r,"r")
    def test_untransformed(self):
        with self.assertRaises(ValueError):verify_pair(self.a,self.a,dict(self.r,candidate_digest=digest(self.a)),"r")
    def test_wrong_run(self):
        with self.assertRaises(ValueError):verify_pair(self.a,self.b,self.r,"other")
    def stages(self):
        return dict(stages=[dict(stage=s,input_exact=True,asset_relation="exact") for s in STAGES],
                    first_asset_divergence=None,final_asset_exact=True)
    def obs(self):return dict(source_unchanged=True,accepted=True,editor_bundle_built=True,editor_exit=0)
    def test_stable_accept(self):self.assertTrue(accept(self.obs(),self.stages()))
    def test_transient_drift(self):
        s=self.stages();s["stages"][1]["asset_relation"]="text_changed";s["first_asset_divergence"]=STAGES[1]
        self.assertFalse(accept(self.obs(),s))
    def test_decoder_reject(self):self.assertFalse(accept(dict(self.obs(),accepted=False),self.stages()))
    def test_final_disagreement(self):
        with self.assertRaises(ValueError):accept(dict(self.obs(),source_unchanged=False),self.stages())

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","project","decoder","output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--arm",choices=("vendor",));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_PREUPGRADED_BUNDLE_CONTROLS_PASS="+str(r.testsRun));return
    try:q=observe(a)
    except Exception:q=dict(status="INCONCLUSIVE_VENDOR_PREUPGRADED_BUNDLE",production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_VENDOR_PREUPGRADED_BUNDLE "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()
