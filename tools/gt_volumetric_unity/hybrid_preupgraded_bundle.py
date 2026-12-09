"""Exact original-derived ordinal12 preservation under the verified public vendor rewrite."""
import argparse,json,unittest
from pathlib import Path
from scripts.restore_volumetric_shaders import PASS12
from scripts.b49_shaderlab_pass_contract import pass_coverage
from tools.gt_volumetric_unity.audit import need,read
from tools.gt_volumetric_unity.byte_provenance import CAP,capture
from tools.gt_volumetric_unity.diagnose import observe as observe_bundle
from tools.gt_volumetric_unity.import_upgrade import OLD,NEW,NOTE,prediction
from tools.gt_volumetric_unity.vendor_preupgraded_bundle import digest,verify_pair,stable_stages,accept

def split_hybrid(vendor,hybrid,boundary):
    need(vendor.count(boundary)==1,"vendor_boundary")
    prefix,suffix=vendor.split(boundary)
    need(bool(prefix) and bool(suffix) and hybrid.startswith(prefix) and hybrid.endswith(suffix)
         and len(hybrid)>len(prefix)+len(suffix),"outside_boundary")
    selected=hybrid[len(prefix):-len(suffix)]
    need(selected!=boundary and OLD not in selected and NOTE not in selected,"selected_scope")
    need(prefix.count(OLD)+suffix.count(OLD)==3 and vendor.count(OLD)==3,"public_legacy_population")
    return prefix,selected,suffix

def transform(vendor,hybrid,boundary=PASS12.encode("utf-8")):
    pre,selected,post=split_hybrid(vendor,hybrid,boundary)
    new_pre=NOTE+pre.replace(OLD,NEW)
    new_post=post.replace(OLD,NEW)
    candidate=new_pre+selected+new_post
    need(candidate==prediction(hybrid) and len(candidate)-len(hybrid)==81,"exact_upgrade")
    need(candidate[len(new_pre):-len(new_post)]==selected,"selected_bytes")
    return candidate

def verify(vendor,hybrid,candidate,record,run,boundary=PASS12.encode("utf-8")):
    need(set(record)=={"run","original_digest","candidate_digest","vendor_digest"} and
         digest(vendor)==record["vendor_digest"],"vendor_digest")
    verify_pair(hybrid,candidate,{k:record[k] for k in ("run","original_digest","candidate_digest")},run)
    need(candidate==transform(vendor,hybrid,boundary),"hybrid_transform")
    return True

def check_topology(data):
    q=pass_coverage(data.decode("utf-8"))
    need(q["subshader_pass_counts"]==[13] and q["all_subshaders_programmed"],"pass_topology")

def observe(a):
    vendor=read(a.private/"vendor-reference.private.shader",CAP)
    hybrid=read(a.private/"hybrid-before-upgrade.private.shader",CAP)
    candidate=read(a.private/"input-private.shader",CAP)
    record=json.loads(read(a.private/"upgrade-pair-private.json",4096))
    verify(vendor,hybrid,candidate,record,a.run)
    need(len(vendor)==17364 and len(prediction(vendor))==17445,"vendor_extent")
    for data in (vendor,hybrid,candidate):check_topology(data)
    q=observe_bundle(a)
    need(q["arm"]=="hybrid","arm")
    stages=capture(a.private)
    accepted=accept(q,stages)
    return dict(status="OBSERVED_HYBRID_PREUPGRADED_BUNDLE",run=a.run,hybrid_raw_bytes=len(hybrid),
                candidate_bytes=len(candidate),vendor_raw_bytes=len(vendor),upgrade_delta_bytes=81,
                original_hybrid_input_preserved=True,exact_derived_transform=True,
                public_legacy_replacements=3,selected_ordinal=12,selected_original_derived_bytes_unchanged=True,
                original_candidate_raw_equal=False,stable_all_stages=stable_stages(stages),byte_provenance=stages,
                observation=q,candidate_accepted=accepted,strict_gate_unchanged=True,
                original_numeric_visual_verified=False,runtime_parameter_semantics_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def setUp(self):
        self.pre=b"header\n"+OLD+b"\n"+OLD+b"\n"
        self.post=b"\n"+OLD+b"\nend"
        self.bound=b"vendor pass";self.selected=b"original selected pass"
        self.v=self.pre+self.bound+self.post;self.h=self.pre+self.selected+self.post
        self.c=transform(self.v,self.h,self.bound)
    def record(self,c=None):
        return dict(run="r",original_digest=digest(self.h),candidate_digest=digest(self.c if c is None else c),vendor_digest=digest(self.v))
    def test_exact(self):
        self.assertTrue(verify(self.v,self.h,self.c,self.record(),"r",self.bound))
        self.assertIn(self.selected,self.c);self.assertEqual(len(self.c)-len(self.h),81)
    def test_selected_has_legacy(self):
        with self.assertRaises(ValueError):transform(self.v,self.pre+OLD+self.post,self.bound)
    def test_prefix_drift(self):
        with self.assertRaises(ValueError):transform(self.v,b"x"+self.h,self.bound)
    def test_suffix_drift(self):
        with self.assertRaises(ValueError):transform(self.v,self.h+b"x",self.bound)
    def test_duplicate_boundary(self):
        with self.assertRaises(ValueError):transform(self.v+self.bound,self.h,self.bound)
    def test_no_replacement(self):
        with self.assertRaises(ValueError):transform(self.v,self.v,self.bound)
    def test_selected_drift_same_size(self):
        changed=self.c.replace(self.selected,b"X"+self.selected[1:])
        with self.assertRaises(ValueError):verify(self.v,self.h,changed,self.record(changed),"r",self.bound)
    def test_wrong_vendor_digest(self):
        r=self.record();r["vendor_digest"]="0"*64
        with self.assertRaises(ValueError):verify(self.v,self.h,self.c,r,"r",self.bound)
    def test_wrong_population(self):
        with self.assertRaises(ValueError):transform(self.v.replace(OLD,NEW,1),self.h.replace(OLD,NEW,1),self.bound)
    def test_empty_selected(self):
        with self.assertRaises(ValueError):transform(self.v,self.pre+self.post,self.bound)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private","project","decoder","output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--arm",choices=("hybrid",));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_HYBRID_PREUPGRADED_CONTROLS_PASS="+str(r.testsRun));return
    try:q=observe(a)
    except Exception:q=dict(status="INCONCLUSIVE_HYBRID_PREUPGRADED_BUNDLE",production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_HYBRID_PREUPGRADED_BUNDLE "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()
