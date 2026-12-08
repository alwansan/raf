"""Read-only original registration metadata comparison under exact prior isolation.

Preserve historical lookup and compiler-response evidence; only add the same
authored helper proven in the three-arm positive control. Differences are
observations, not a causal diagnosis or a proposed replacement for original DLL.
"""
import argparse
import json
import unittest
from pathlib import Path
from scripts import gt_gradient_original_editor_explicit_reference_actual as old
from scripts import gt_gradient_editor_registration_metadata_canary as metadata
from scripts.gt_zip2_payloads import fingerprint
need=old.need
HELPER=metadata.HELPER
FALSE=("original_metadata_modified","original_method_invoked","attribute_instantiated",
       "causal_original_registration_verified","actual_original_import_verified",
       "production","device","XAPK")
FLAG_KEYS=metadata.FLAGS
TYPE_COUNTS=("modules","baseDepth","scriptableBaseDepth","unityObjectBaseDepth",
             "systemObjectBaseDepth","sameAssemblyBases","otherAssemblyBases")
REF_COUNTS=("referenceCount","coreReferenceNameMatches","coreReferenceIdentityMatches")

def historical(a):
    old.historical(a)
    p=old.aba.read(a.explicit_prior);c=old.aba.read(a.metadata_prior)
    need(p["run"]==47968867857 and p["conclusion"]=="success" and p["cleanup_pass"] is True and
         c["run"]==47980742795 and c["job"]==147189168124 and c["conclusion"]=="success" and
         c["cleanup_pass"] is True and c["independent_aggregate_pass"] is True and c["exact_prior_aggregate_replayed"] is True and
         c["metadata_controls_passed"]==10 and c["registration_controls_passed"]==8 and c["reference_controls_passed"]==32,
         "metadata_historical_receipts")
    q=p["observed"];m=c["observed"];o=q["compatibility_observation"];t=o["target"]
    need(q["isolated_candidate_reference_observed"] and q["probe_compiled_file_present"] and
         q["target_lookup_counts_equal_historical"] and not q["exact_target_monoscript_lookup_with_isolation_observed"] and
         o["original_21_dlls_exact"] and o["other_20_metadata_exact"] and o["clean_compile"] and
         t["targetLoadedBytesExact"]==t["reflectionScriptableMatches"]==1 and
         t["allAssets"]["monoScripts"]==t["allAssets"]["nullClasses"]==1230 and
         t["allAssets"]["validTupleMatches"]==0,"metadata_historical_target")
    need(m["source_free"] and not m["original_source_acquired"] and m["historical_registration_exact_replay"] and
         m["same_compiled_assembly_metadata_exact"] and m["registration_arms"]==["source","explicit","automatic"] and
         m["reference_categories"]==list(metadata.REF_CATEGORIES) and m["attribute_categories"]==list(metadata.ATTR_CATEGORIES),
         "metadata_historical_canary")
    return q,metadata.validate(m["metadata"],positive=True)

def differences(canary,target):
    metadata.validate(canary,positive=True);metadata.validate(target)
    complete=target["state"]==1
    def section(observed,keys):
        return [target[k]-canary[k] for k in keys] if observed else None
    def attrs(k):
        a,b=canary[k],target[k]
        return [y-x for x,y in zip(a["categories"],b["categories"])] if a["state"]==b["state"]==1 else None
    ref=complete and target["referenceState"]==1
    pop=target["population"]
    pop_complete=complete and pop["state"]==1 and pop["classificationErrors"]==0
    result={"type_metadata_complete":complete,"flag_categories":list(FLAG_KEYS),
            "flag_equalities":[target[k]==canary[k] for k in FLAG_KEYS] if complete else None,
            "assembly_flags_equal":target["assemblyFlags"]==canary["assemblyFlags"] if complete else None,
            "type_flags_equal":target["typeFlags"]==canary["typeFlags"] if complete else None,
            "type_count_categories":list(TYPE_COUNTS),"type_count_deltas":section(complete,TYPE_COUNTS),
            "reference_count_categories":list(REF_COUNTS),"reference_count_deltas":section(ref,REF_COUNTS),
            "reference_categories":list(metadata.REF_CATEGORIES),
            "reference_category_deltas":[y-x for x,y in zip(canary["referenceCategories"],target["referenceCategories"])] if ref else None,
            "attribute_categories":list(metadata.ATTR_CATEGORIES),
            "assembly_attribute_category_deltas":attrs("assemblyAttributes") if complete else None,
            "type_attribute_category_deltas":attrs("typeAttributes") if complete else None,
            "type_population_complete":pop_complete,
            "population_count_categories":list(metadata.POP[1:]),
            "population_count_deltas":[pop[k]-canary["population"][k] for k in metadata.POP[1:]] if pop_complete else None}
    return result

def aggregate(previous,canary,observed,target):
    need(observed==previous,"metadata_explicit_reference_exact_replay")
    metadata.validate(target)
    lookup=observed["compatibility_observation"]["target"]
    # The helper runs after the unchanged lookup. Cross-check its exact
    # observed class and byte identity before admitting metadata differences.
    if target["state"]==1:
        need(target["exactLoadedAssemblies"]==lookup["targetLoadedAssemblies"] and
             target["exactByteAssemblies"]==lookup["targetLoadedBytesExact"] and
             target["exactTypeMatches"]==lookup["reflectionTypeMatches"] and
             int(target["scriptableType"])==lookup["reflectionScriptableMatches"] and
             int(target["abstractType"])==lookup["reflectionAbstractMatches"] and
             int(target["openGenericType"])==lookup["reflectionGenericMatches"],"metadata_lookup_crosscheck")
    result={"scope":"exact_original_registration_metadata_vs_authored_positive_control",
            "historical_explicit_reference_exact_replay":True,"historical_authored_metadata_pinned":True,
            "authored_metadata_helper_exact":True,"original_21_dlls_exact":True,"other_20_metadata_exact":True,
            "candidate_editor_projection_unchanged":True,"original_metadata_observation_complete":target["state"]==1,
            "historical_lookup":observed,"metadata":target,"comparison":differences(canary,target)}
    result.update({k:False for k in FALSE})
    return result

def stage(a):
    historical(a)
    old.stage(a)
    p=a.project/HELPER
    need(not p.exists(),"metadata_helper_absent")
    metadata.old.put(p,a.helper.read_bytes())
    need(fingerprint(p)==fingerprint(a.helper),"metadata_helper_pin")
    old.baseline.write(a.state/"metadata-helper-pin.json",{"run":a.run,
        "helper":list(fingerprint(p)),
        "smoke":list(fingerprint(a.project/"Assets/Editor/GTGradientPackageSmoke.cs"))})
    print("GT_GRADIENT_ORIGINAL_REGISTRATION_METADATA_STAGED")

def verify(a):
    previous,canary=historical(a)
    p=a.project/HELPER
    pin=old.aba.read(a.state/"metadata-helper-pin.json")
    need(pin=={"run":a.run,"helper":list(fingerprint(p)),
               "smoke":list(fingerprint(a.project/"Assets/Editor/GTGradientPackageSmoke.cs"))}
         and fingerprint(p)==fingerprint(a.helper),"metadata_helper_rehash")
    target=metadata.validate(metadata.old.read(a.private/"registration-metadata.json"))
    final=a.report;replay=a.state/"metadata-explicit-replay.json";a.report=replay
    old.verify(a);observed=old.aba.read(replay)
    q=aggregate(previous,canary,observed,target)
    old.baseline.write(final,q)
    print("GT_GRADIENT_ORIGINAL_REGISTRATION_METADATA_CENSUS "+json.dumps(q,sort_keys=True))

class Controls(unittest.TestCase):
    def fixture(self):return metadata.Controls().fixture()
    def test_exact(self):
        q=self.fixture();r=differences(q,q)
        self.assertTrue(all(r["flag_equalities"]));self.assertEqual(r["reference_category_deltas"],[0]*7)
    def test_class_difference(self):
        q=self.fixture();v=self.fixture();v["sealedType"]=False;v["baseDepth"]=4;v["scriptableBaseDepth"]=2
        v["unityObjectBaseDepth"]=3;v["systemObjectBaseDepth"]=4;v["sameAssemblyBases"]=1
        r=differences(q,v);self.assertFalse(r["flag_equalities"][FLAG_KEYS.index("sealedType")])
        self.assertEqual(r["type_count_deltas"],[0,1,1,1,1,1,0])
    def test_reference_difference(self):
        q=self.fixture();v=self.fixture();v["referenceCount"]=3;v["referenceCategories"][-1]=1
        self.assertEqual(differences(q,v)["reference_category_deltas"],[0,0,0,0,0,0,1])
    def test_unavailable_reference(self):
        q=self.fixture();v=self.fixture();v.update(referenceState=2,referenceCount=0,coreReferenceNameMatches=0,
            coreReferenceIdentityMatches=0,referenceCategories=[0]*7)
        self.assertIsNone(differences(q,v)["reference_category_deltas"])
    def test_unavailable_attributes(self):
        q=self.fixture();v=self.fixture();v["typeAttributes"]["state"]=2
        self.assertIsNone(differences(q,v)["type_attribute_category_deltas"])
    def test_partial_population(self):
        q=self.fixture();v=self.fixture();v["population"].update(state=2,total=2,missing=1,loaderErrors=1)
        self.assertIsNone(differences(q,v)["population_count_deltas"])
    def test_incomplete_metadata(self):
        q=self.fixture();v=self.fixture();v.update(state=2,failureStage=2)
        self.assertIsNone(differences(q,v)["flag_equalities"])
    def test_false_claim(self):
        q=self.fixture();v=self.fixture();v["attributeInstantiated"]=True
        with self.assertRaises(ValueError):differences(q,v)
    def test_replay_drift(self):
        with self.assertRaises(ValueError):aggregate({},self.fixture(),{"changed":True},self.fixture())
    def test_lookup_crosscheck(self):
        q={"compatibility_observation":{"target":{"targetLoadedAssemblies":1,"targetLoadedBytesExact":1,
            "reflectionTypeMatches":1,"reflectionScriptableMatches":1,"reflectionAbstractMatches":0,"reflectionGenericMatches":0}}}
        m=self.fixture();r=aggregate(q,m,q,m);self.assertTrue(r["original_metadata_observation_complete"])
        self.assertTrue(all(r[k] is False for k in FALSE))
        v=self.fixture();v["scriptableType"]=False
        with self.assertRaises(ValueError):aggregate(q,m,q,v)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","probe","smoke","project","private","manifest","managed","handoff","report","interaction",
              "causal","failed","state","lookup-prior","compatibility-prior","control-receipt","explicit-prior","metadata-prior","helper"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_ORIGINAL_REGISTRATION_METADATA_ADAPTER_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:{"stage":stage,"verify":verify}[a.mode](a)
    except Exception as e:
        reason=str(e)
        print("GT_GRADIENT_ORIGINAL_REGISTRATION_METADATA_INCONCLUSIVE="+a.mode+":"+
              (reason if reason.startswith("metadata_") and reason.isidentifier() else "other"),flush=True)
        raise SystemExit(2) from None
if __name__=="__main__":main()
