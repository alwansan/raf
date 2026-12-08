"""Read-only authored registration metadata baseline; replay prior three arms.

The common C# helper collects only bounded class/module flags, reference and
attribute category counts, base-chain depths and type population. Never
instantiate attributes or execute original methods; no private names emitted.
"""
import argparse
import json
import unittest
from pathlib import Path
from scripts import gt_gradient_editor_registration_canary as old
need=old.need
FLAGS=("typeOwnedByAssembly","moduleOwnedByAssembly","manifestModuleExact","moduleVersionIdPresent",
       "metadataTokenIsTypeDef","publicType","visibleType","nestedType","classType","abstractType","sealedType",
       "genericType","openGenericType","serializableType","importType","specialNameType","scriptableType")
FALSE=("originalMethodInvoked","attributeInstantiated","actualOriginalImportVerified","production","device","XAPK")
INT=("state","failureStage","exactLoadedAssemblies","exactByteAssemblies","exactTypeMatches","modules","assemblyFlags",
     "typeFlags","baseDepth","scriptableBaseDepth","unityObjectBaseDepth","systemObjectBaseDepth","sameAssemblyBases",
     "otherAssemblyBases","referenceState","referenceCount","coreReferenceNameMatches","coreReferenceIdentityMatches")
POP=("state","total","loaded","missing","loaderErrors","classificationErrors","scriptable","concreteScriptable","visibleConcreteScriptable")
REF_CATEGORIES=("framework_core","system","unity_engine_core","unity_engine_module","unity_editor","unity_other","other")
ATTR_CATEGORIES=("compiler","debuggable","target_framework","friend_assembly","reflection","interop","unity_engine","system_other","other")
HELPER="Assets/Editor/GTRegistrationMetadata.cs"
def vector(v,n,bound):
    need(type(v) is list and len(v)==n and all(type(x) is int and 0<=x<=bound for x in v),"metadata_vector")
def attributes(q):
    need(set(q)=={"state","total","categories"} and type(q["state"]) is int and q["state"] in (0,1,2)
         and type(q["total"]) is int and 0<=q["total"]<=4096,"metadata_attributes")
    vector(q["categories"],9,4096)
    need(sum(q["categories"])==q["total"] and (q["state"]==1 or q["total"]==0),"metadata_attribute_partition")
def population(q):
    need(set(q)==set(POP) and all(type(q[k]) is int and 0<=q[k]<=200000 for k in POP) and
         q["state"] in (0,1,2,3),"metadata_population")
    need(q["total"]==q["loaded"]+q["missing"] and q["loaded"]>=q["scriptable"]>=q["concreteScriptable"]>=q["visibleConcreteScriptable"]
         and q["classificationErrors"]<=q["loaded"],"metadata_population_partition")
    if q["state"]==1:need(q["missing"]==q["loaderErrors"]==0,"metadata_population_complete")
    if q["state"] in (0,3):need(not any(q[k] for k in POP if k!="state"),"metadata_population_unobserved")
def validate(q,positive=False):
    need(set(q)==set(FLAGS+FALSE+INT+("referenceCategories","assemblyAttributes","typeAttributes","population")),"metadata_schema")
    need(all(type(q[k]) is bool for k in FLAGS) and all(q[k] is False for k in FALSE),"metadata_flags")
    need(all(type(q[k]) is int and 0<=q[k]<=2147483647 for k in INT),"metadata_count")
    need(q["state"] in (1,2) and q["failureStage"] in (0,1,2,3,4) and (q["state"]==1)==(q["failureStage"]==0),"metadata_state")
    need(q["exactLoadedAssemblies"]<=4096 and q["exactLoadedAssemblies"]>=q["exactByteAssemblies"] and q["exactTypeMatches"]<=1 and q["modules"]<=256,"metadata_identity_counts")
    need(q["baseDepth"]<=64 and q["baseDepth"]==q["sameAssemblyBases"]+q["otherAssemblyBases"] and
         all(q[k]<=q["baseDepth"] for k in ("scriptableBaseDepth","unityObjectBaseDepth","systemObjectBaseDepth")),"metadata_base")
    vector(q["referenceCategories"],7,4096)
    need(q["referenceState"] in (0,1,2) and q["referenceCount"]==sum(q["referenceCategories"])<=4096 and
         q["referenceCount"]>=q["coreReferenceNameMatches"]>=q["coreReferenceIdentityMatches"] and
         (q["referenceState"]==1 or q["referenceCount"]==0),"metadata_reference")
    for k in ("assemblyAttributes","typeAttributes"):attributes(q[k])
    population(q["population"])
    if q["state"]==1:
        need(q["exactLoadedAssemblies"]==q["exactByteAssemblies"]==q["exactTypeMatches"]==1 and
             all(q[k] for k in ("typeOwnedByAssembly","moduleOwnedByAssembly","moduleVersionIdPresent","metadataTokenIsTypeDef")) and q["modules"]>0,"metadata_exact_type")
    if positive:
        need(q["state"]==1 and q["manifestModuleExact"] and q["modules"]==1 and q["publicType"] and q["visibleType"] and q["classType"] and q["sealedType"] and
             q["scriptableType"] and not any(q[k] for k in ("nestedType","abstractType","genericType","openGenericType","importType")) and
             q["baseDepth"]==3 and q["scriptableBaseDepth"]==1 and q["unityObjectBaseDepth"]==2 and q["systemObjectBaseDepth"]==3 and
             q["sameAssemblyBases"]==0 and q["otherAssemblyBases"]==3 and q["referenceState"]==1 and
             q["coreReferenceNameMatches"]==1 and q["assemblyAttributes"]["state"]==q["typeAttributes"]["state"]==1 and
             q["population"]["state"]==1 and q["population"]["total"]==q["population"]["loaded"]==1 and q["population"]["classificationErrors"]==0 and q["population"]["scriptable"]==q["population"]["concreteScriptable"]==q["population"]["visibleConcreteScriptable"]==1,
             "metadata_positive")
    return q
def historical(a):
    p=old.read(a.registration_prior);q=p["observed"]
    need(p["run"]==47976865515 and p["conclusion"]=="success" and p["cleanup_pass"] is True and p["independent_aggregate_pass"] is True and
         q["source_free"] is True and q["compiled_canary_bytes_identical"] and q["dll_tuple_replay_across_arms"] and
         q["both_dll_arm_flags_and_source_controls_verified"] and [r["phase"] for r in q["arms"]]==list(old.PHASES) and
         all(r["canary_registration_observed"] and r["source_control_registration_observed"] for r in q["arms"]),"metadata_prior")
    return q
def stage(a):
    historical(a);old.stage(a)
    p=a.project.resolve();priv=a.private.resolve();q=old.read(priv/"query.json")
    old.put(p/HELPER,a.helper.read_bytes());q["pins"][HELPER]=old.sha(p/HELPER)
    tmp=priv/"query-with-helper.json";old.write(tmp,q);tmp.replace(priv/"query.json")
def observe(a):
    prior=historical(a);q=validate(old.read(a.private/"registration-metadata.json"),positive=True)
    old.observe(a)
    current=old.read(a.state/(a.phase+".json"))
    safe={k:v for k,v in current.items() if k not in ("compiled_sha","tuple_fingerprint")}
    expected=next(r for r in prior["arms"] if r["phase"]==a.phase)
    # Preserve the exact historical per-arm registration census. Metadata
    # helper is a plain static class in the existing editor assembly.
    need(safe==expected,"metadata_registration_replay")
    old.write(a.state/(a.phase+"-metadata.json"),q)
    print("GT_REGISTRATION_METADATA_CANARY_ARM "+json.dumps(dict(phase=a.phase,metadata=q),sort_keys=True))
def finish(a):
    prior=historical(a)
    report=a.report;a.report=a.state/"registration-replay.json"
    old.finish(a);need(old.read(a.report)==prior,"metadata_prior_aggregate_replay")
    rows=[validate(old.read(a.state/(phase+"-metadata.json")),positive=True) for phase in old.PHASES]
    need(rows[0]==rows[1]==rows[2],"metadata_identical_assembly_replay")
    q={"scope":"authored_registration_managed_metadata_positive_control","source_free":True,
       "historical_registration_exact_replay":True,"same_compiled_assembly_metadata_exact":True,
       "reference_categories":list(REF_CATEGORIES),"attribute_categories":list(ATTR_CATEGORIES),
       "registration_arms":list(old.PHASES),"metadata":rows[0],"original_source_acquired":False,
       "actual_original_import_verified":False,"causal_original_registration_verified":False,
       "production":False,"device":False,"XAPK":False}
    old.write(report,q);print("GT_REGISTRATION_METADATA_CANARY_CENSUS "+json.dumps(q,sort_keys=True))

class Controls(unittest.TestCase):
    def fixture(self):
        q={k:False for k in FLAGS+FALSE};q.update({k:0 for k in INT})
        q.update(state=1,exactLoadedAssemblies=1,exactByteAssemblies=1,exactTypeMatches=1,modules=1,
                 baseDepth=3,scriptableBaseDepth=1,unityObjectBaseDepth=2,systemObjectBaseDepth=3,otherAssemblyBases=3,
                 referenceState=1,referenceCount=2,coreReferenceNameMatches=1,coreReferenceIdentityMatches=1,
                 referenceCategories=[1,0,1,0,0,0,0])
        for k in FLAGS[:5]+("publicType","visibleType","classType","sealedType","scriptableType"):q[k]=True
        q.update(assemblyAttributes={"state":1,"total":1,"categories":[1]+[0]*8},
                 typeAttributes={"state":1,"total":0,"categories":[0]*9},
                 population=dict.fromkeys(POP,0))
        q["population"].update(state=1,total=1,loaded=1,scriptable=1,concreteScriptable=1,visibleConcreteScriptable=1)
        return q
    def test_positive(self):self.assertEqual(validate(self.fixture(),True),self.fixture())
    def test_private_rejected(self):
        q=self.fixture();q["visibleType"]=False
        with self.assertRaises(ValueError):validate(q,True)
    def test_reference_partition(self):
        q=self.fixture();q["referenceCount"]=3
        with self.assertRaises(ValueError):validate(q)
    def test_attribute_partition(self):
        q=self.fixture();q["typeAttributes"]["total"]=1
        with self.assertRaises(ValueError):validate(q)
    def test_population_partition(self):
        q=self.fixture();q["population"]["missing"]=1
        with self.assertRaises(ValueError):validate(q)
    def test_base_partition(self):
        q=self.fixture();q["otherAssemblyBases"]=2
        with self.assertRaises(ValueError):validate(q)
    def test_no_invocation(self):
        q=self.fixture();q["attributeInstantiated"]=True
        with self.assertRaises(ValueError):validate(q)
    def test_raw_identity_rejected(self):
        q=self.fixture();q["typeName"]="Private"
        with self.assertRaises(ValueError):validate(q)
    def test_partial_population(self):
        q=self.fixture();q["population"].update(state=2,total=2,missing=1,loaderErrors=1)
        validate(q)
        with self.assertRaises(ValueError):validate(q,True)
    def test_unknown_attributes(self):
        q=self.fixture();q["typeAttributes"]["state"]=2;validate(q)
        with self.assertRaises(ValueError):validate(q,True)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","observe","finish"));p.add_argument("--phase",choices=old.PHASES)
    for k in ("project","private","state","prior","source","smoke","report","registration-prior","helper"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_REGISTRATION_METADATA_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:{"stage":stage,"observe":observe,"finish":finish}[a.mode](a)
    except Exception as e:
        # Preserve only an allowlisted diagnostic class, never private names.
        reason=str(e)
        print("GT_REGISTRATION_METADATA_INCONCLUSIVE="+a.mode+":"+(reason if reason.startswith("metadata_") and reason.isidentifier() else "other"),flush=True)
        raise SystemExit(2) from None
if __name__=="__main__":main()
