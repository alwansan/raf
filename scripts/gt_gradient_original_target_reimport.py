"""Bounded same-domain synchronous target plugin reimport; only aggregates published."""
import argparse,copy,json,unittest
from pathlib import Path
from scripts.gt_gradient_original_reference_identity_census import read,need
from scripts.gt_gradient_original_script_lookup_diagnostic import FIELDS
PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/priority-original-managed-light-provider-palette-gradient-editor-reference-identity-census-actual-47997759562.json")
KEYS=("all","representations","runtimeIndex","editorIndex")
FLAGS=("pluginBytesExact","metaBytesExact","guidExact","editorCompatible","anyPlatform","androidCompatible","nativePlugin","reflectionExact","mainAssetPresent")
NUMBERS=("targetNameRows","targetNameValidTuples","originalClassRows","distinctOriginalClasses","distinctVisibleConcreteScriptables","exactTargetTuples")
def counts(c):
    need(type(c) is dict and set(c)==set(FIELDS) and all(type(v) is int and 0<=v<=200000 for v in c.values()),"counts_schema")
    need(c["objects"]>=c["monoScripts"]>=c["fullNameMatches"]+c["nullClasses"]+c["getClassErrors"] and c["fullNameMatches"]>=c["assemblyMatches"]>=c["scriptableMatches"] and all(c[k]<=c["scriptableMatches"] for k in ("exactByteMatches","validTupleMatches","exactPluginPathMatches")),"counts_partition")
def frame(f):
    need(type(f) is dict and set(f)==set(KEYS+FLAGS+NUMBERS+("runtimeIndexState","editorIndexState")),"frame_schema")
    need(all(type(f[k]) is bool for k in FLAGS) and all(f[k] for k in ("pluginBytesExact","metaBytesExact","guidExact","reflectionExact")),"pins")
    need(all(type(f[k]) is int and 0<=f[k]<=200000 for k in NUMBERS),"numbers")
    for k in KEYS:counts(f[k])
    for k in ("runtimeIndex","editorIndex"):
        need(type(f[k+"State"]) is int and f[k+"State"] in (0,1,2),"index_state")
        if f[k+"State"]!=1:need(not any(f[k].values()),"unobserved_index")
    a=f["all"];need(f["targetNameValidTuples"]<=f["targetNameRows"]<=a["monoScripts"] and
        f["distinctVisibleConcreteScriptables"]<=min(85,f["distinctOriginalClasses"])<=f["originalClassRows"]<=a["monoScripts"]-a["nullClasses"]-a["getClassErrors"] and
        f["exactTargetTuples"]<=min(a["exactByteMatches"],a["validTupleMatches"],a["exactPluginPathMatches"],f["originalClassRows"]),"class_partition")
    return f
def aggregate(raw,run,hist):
    need(type(raw) is dict and set(raw)=={"run","attempted","synchronousReturned","lockEntered","lockReleased","targetAssemblyNameCategory","frames"} and raw["run"]==run,"run")
    need(all(raw[k] is True for k in ("attempted","synchronousReturned","lockEntered","lockReleased")) and type(raw["targetAssemblyNameCategory"]) is int and raw["targetAssemblyNameCategory"] in (0,1,2),"operation")
    need(type(raw["frames"]) is list and len(raw["frames"])==4,"frames")
    a,a2,b,b2=map(frame,raw["frames"]);need(a==a2 and b==b2,"repeat")
    need(all(a[k]==b[k] for k in FLAGS),"identity_or_importer_drift")
    need(a["all"]==hist["allAssets"] and a["representations"]==hist["representations"] and a["runtimeIndex"]==hist["runtimeIndex"] and a["editorIndex"]==hist["editorIndex"] and a["runtimeIndexState"]==hist["runtimeIndexState"] and a["editorIndexState"]==hist["editorIndexState"],"historical_lookup")
    need(a["all"]["monoScripts"]==a["all"]["nullClasses"]==1230 and a["exactTargetTuples"]==0,"historical_null")
    observed=b["exactTargetTuples"]==1 and all(b["all"][k]==1 for k in ("fullNameMatches","assemblyMatches","scriptableMatches","exactByteMatches","validTupleMatches","exactPluginPathMatches"))
    state="exact_target_registration_observed" if observed else "partial_or_changed_lookup" if a!=b else "no_lookup_change_observed"
    return dict(scope="isolated_original_target_synchronous_reimport_same_domain",historical_lookup_exact_replay=True,source_dll_meta_guid_exact=True,
        importer_flags_unchanged=True,synchronous_reimport_returned=True,reload_lock_entered_and_released=True,before_repeat_exact=True,after_repeat_exact=True,
        target_assembly_name_category=raw["targetAssemblyNameCategory"],lookup_state=state,exact_target_monoscript_registration_observed=observed,
        before=a,after=b,serialized_original_asset_import_verified=False,actual_original_import_verified=False,causal_original_registration_verified=False,
        fresh_domain_after_reimport_verified=False,original_method_deliberately_invoked=False,production=False,device=False,XAPK=False)
def audit(a):
    p=read(PRIOR);need(p["run"]==47997759562 and p["conclusion"]=="success" and p["cleanup_pass"] and p["independent_aggregate_pass"],"reference_prior")
    need(read(a.reference)==p["observed"],"reference_replay")
    meta=read(a.base);hist=meta["historical_lookup"]["compatibility_observation"]["target"]
    return aggregate(read(a.private/"target-reimport-private.json"),a.run,hist)
class Controls(unittest.TestCase):
    def fixture(self):
        empty=dict.fromkeys(FIELDS,0);c=dict(empty,objects=1231,monoScripts=1230,nullClasses=1230)
        f=dict(all=c.copy(),representations=c.copy(),runtimeIndex=empty.copy(),editorIndex=empty.copy(),runtimeIndexState=1,editorIndexState=1,**dict.fromkeys(FLAGS,True),**dict.fromkeys(NUMBERS,0))
        raw=dict(run="run",attempted=True,synchronousReturned=True,lockEntered=True,lockReleased=True,targetAssemblyNameCategory=0,frames=[copy.deepcopy(f) for _ in range(4)])
        hist=dict(allAssets=c.copy(),representations=c.copy(),runtimeIndex=empty.copy(),editorIndex=empty.copy(),runtimeIndexState=1,editorIndexState=1)
        return raw,hist
    def call(self,r,h):return aggregate(r,"run",h)
    def test_nochange(self):
        r,h=self.fixture();self.assertEqual(self.call(r,h)["lookup_state"],"no_lookup_change_observed")
    def positive(self,f):
        a=f["all"];a["nullClasses"]-=1
        for k in ("fullNameMatches","assemblyMatches","scriptableMatches","exactByteMatches","validTupleMatches","exactPluginPathMatches"):a[k]=1
        for k in ("originalClassRows","distinctOriginalClasses","distinctVisibleConcreteScriptables","exactTargetTuples"):f[k]=1
    def test_positive(self):
        r,h=self.fixture()
        for f in r["frames"][2:]:self.positive(f)
        self.assertTrue(self.call(r,h)["exact_target_monoscript_registration_observed"])
    def test_partial(self):
        r,h=self.fixture()
        for f in r["frames"][2:]:f["targetNameRows"]=1
        self.assertEqual(self.call(r,h)["lookup_state"],"partial_or_changed_lookup")
    def reject(self,fn):
        r,h=self.fixture();fn(r,h)
        with self.assertRaises(ValueError):self.call(r,h)
    def test_drift(self):self.reject(lambda r,h:r["frames"][3].update(targetNameRows=1))
    def test_meta(self):self.reject(lambda r,h:r["frames"][2].update(metaBytesExact=False))
    def test_guid(self):self.reject(lambda r,h:r["frames"][2].update(guidExact=False))
    def test_history(self):self.reject(lambda r,h:h["allAssets"].update(objects=1232))
    def test_lock(self):self.reject(lambda r,h:r.update(lockReleased=False))
    def test_unproved(self):self.reject(lambda r,h:r["frames"][2].update(exactTargetTuples=1))
    def test_importer(self):self.reject(lambda r,h:[f.update(editorCompatible=False) for f in r["frames"][2:]])
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","audit"))
    for k in ("base","reference","private","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_TARGET_REIMPORT_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=audit(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_GRADIENT_TARGET_REIMPORT_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        m=str(e);print("GT_GRADIENT_TARGET_REIMPORT_INCONCLUSIVE="+(m if m.isidentifier() else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
