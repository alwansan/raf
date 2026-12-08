"""Authored 3032-type population proxy: add two abstract ScriptableObjects.

Preserve all 3030 prior fixture types and two references. Match the original
aggregate population, not the exact abstract/open-generic category identity.
No original input, activation, methods, or attribute instantiation.
"""
import argparse
import copy
import json
import unittest
from pathlib import Path
from scripts import gt_gradient_editor_registration_canary as old
from scripts import gt_gradient_editor_registration_metadata_canary as meta
need=old.need
BASE_NAMES=("GTRegistrationCanary","GTRegistrationOpen","GTRegistrationSealedAttribute","GTRegistrationOpenAttribute")
NAMES=BASE_NAMES+tuple("GTRegistrationPopulation%03d"%i for i in range(4,85))
FACTORS=((True,False),(False,False),(True,True),(False,True))+((True,False),)*81
SIZE=85
TOTAL=3032
NONCONCRETE=2
PLAIN=TOTAL-SIZE-NONCONCRETE
POP3030_PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/priority-original-managed-light-provider-palette-gradient-editor-registration-population3030-actual-47993639888.json")
POP85_PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/priority-original-managed-light-provider-palette-gradient-editor-registration-population85-actual-47990850666.json")
FACTOR_PRIOR=Path("clients/GT/sessions/20261129-top-material-engine-context/priority-original-managed-light-provider-palette-gradient-editor-registration-factorial-actual-47988371422.json")
ORIGINAL=Path("clients/GT/sessions/20261129-top-material-engine-context/priority-original-managed-light-provider-palette-gradient-editor-original-registration-metadata-actual-47983727905.json")
def source(index):
    sealed,attr=FACTORS[index]
    return ("namespace GTRegistrationFixtures { "+("[UnityEngine.CreateAssetMenu] " if attr else "")+
            "public "+("sealed " if sealed else "")+"class "+NAMES[index]+
            " : UnityEngine.ScriptableObject { public int Marker; } }\n").encode("ascii")
def plain_source():
    # One file avoids thousands of separate Unity asset imports.
    return ("namespace GTRegistrationPlain {\n"+"".join(
        "public sealed class GTPlain%04d {}\n"%i for i in range(PLAIN))+"}\n").encode("ascii")
def nonconcrete_source():
    return ("namespace GTRegistrationAbstractFixtures {\n"+"".join(
        "public abstract class GTAbstract%02d : UnityEngine.ScriptableObject {}\n"%i for i in range(NONCONCRETE))+"}\n").encode("ascii")
def history(a):
    old.history(a)
    previous=old.read(POP3030_PRIOR)
    need(previous["run"]==47993639888 and previous["conclusion"]=="success" and previous["cleanup_pass"] and
         previous["independent_aggregate_pass"] and previous["observed"]["registered_counts"]==[85]*3 and
         previous["observed"]["tuple_replay_across_plugin_arms"]==[True]*85 and
         previous["observed"]["reference_count"]==2 and previous["observed"]["metadata"]["population"]=={
             "state":1,"total":3030,"loaded":3030,"missing":0,"loaderErrors":0,"classificationErrors":0,
             "scriptable":85,"concreteScriptable":85,"visibleConcreteScriptable":85},"population3030_prior")
    p85=old.read(POP85_PRIOR)
    need(p85["run"]==47990850666 and p85["conclusion"]=="success" and p85["cleanup_pass"] and
         p85["independent_aggregate_pass"] and p85["observed"]["registered_counts"]==[85]*3 and
         p85["observed"]["tuple_replay_across_plugin_arms"]==[True]*85 and
         p85["observed"]["reference_count"]==2 and p85["observed"]["metadata"]["population"]["total"]==85,
         "population85_prior")
    p=old.read(a.registration_prior)
    need(p["run"]==47980742795 and p["conclusion"]=="success" and p["cleanup_pass"] is True and
         p["independent_aggregate_pass"] is True and p["observed"]["same_compiled_assembly_metadata_exact"] is True,"factor_prior")
    meta.validate(p["observed"]["metadata"],positive=True)
    q=old.read(ORIGINAL)
    need(q["run"]==47983727905 and q["conclusion"]=="success" and q["independent_aggregate_pass"] is True and
         q["cleanup_pass"] is True and q["observed"]["metadata"]["sealedType"] is False and
         q["observed"]["metadata"]["typeAttributes"]["categories"][6]==1 and
         q["actual_original_import_verified"] is False,"factor_original_prior")
    need(q["observed"]["metadata"]["population"]=={
        "state":1,"total":TOTAL,"loaded":TOTAL,"missing":0,"loaderErrors":0,"classificationErrors":0,
        "scriptable":SIZE+NONCONCRETE,"concreteScriptable":SIZE,"visibleConcreteScriptable":SIZE},"original_count_partition")
    f=old.read(FACTOR_PRIOR)
    need(f["run"]==47988371422 and f["conclusion"]=="success" and f["cleanup_pass"] and f["independent_aggregate_pass"] and
         f["observed"]["registration_matrix"]==[[True]*4]*3 and f["observed"]["tuple_replay_across_plugin_arms"]==[True]*4,
         "population_factor_prior")
    return f["observed"]
def stage(a):
    history(a)
    old.stage(a)
    p=a.project.resolve();priv=a.private.resolve()
    old.put(p/meta.HELPER,a.helper.read_bytes())
    if a.phase=="source":
        need((p/"Assets/Canary"/(NAMES[0]+".cs")).read_bytes()==source(0),"factor_baseline_source")
        for i in range(1,SIZE):old.put(p/"Assets/Canary"/(NAMES[i]+".cs"),source(i))
        old.put(p/"Assets/Canary/GTRegistrationPlainPopulation.cs",plain_source())
        old.put(p/"Assets/Canary/GTRegistrationAbstractPopulation.cs",nonconcrete_source())
    q=old.read(priv/"query.json")
    q["pins"]={x.relative_to(p).as_posix():old.sha(x) for x in (p/"Assets").rglob("*")
               if x.is_file() and x.suffix in (".cs",".asmdef",".dll")}
    tmp=priv/"query-population85.json";old.write(tmp,q);tmp.replace(priv/"query.json")
def metadata_rows(rows):
    need(type(rows) is list and len(rows)==SIZE,"factor_count")
    base=rows[0]
    for i,q in enumerate(rows):
        meta.validate(q)
        sealed,attr=FACTORS[i]
        need(q["state"]==1 and q["manifestModuleExact"] and q["modules"]==1 and
             q["publicType"] and q["visibleType"] and q["classType"] and q["scriptableType"] and
             not any(q[k] for k in ("nestedType","abstractType","genericType","openGenericType","importType")) and
             q["sealedType"] is sealed and q["typeFlags"]==(base["typeFlags"] if sealed else base["typeFlags"]&~256) and
             bool(q["typeFlags"]&256)==sealed,"factor_flags")
        need(q["baseDepth"]==3 and q["scriptableBaseDepth"]==1 and q["unityObjectBaseDepth"]==2 and
             q["systemObjectBaseDepth"]==3 and q["sameAssemblyBases"]==0 and q["otherAssemblyBases"]==3 and
             q["referenceState"]==1 and q["coreReferenceIdentityMatches"]==1 and
             q["assemblyAttributes"]["state"]==q["typeAttributes"]["state"]==1,"factor_identity")
        pop=q["population"]
        need(pop["state"]==1 and pop["classificationErrors"]==0 and
             pop["total"]==pop["loaded"]==TOTAL and pop["scriptable"]==SIZE+NONCONCRETE and all(pop[k]==SIZE for k in ("concreteScriptable","visibleConcreteScriptable")),"factor_population")
        expected=[0]*9;expected[6]=int(attr)
        need(q["typeAttributes"]=={"state":1,"total":int(attr),"categories":expected},"factor_attribute")
        norm=lambda x:{k:v for k,v in x.items() if k not in ("sealedType","typeFlags","typeAttributes")}
        need(norm(q)==norm(base),"factor_shared_assembly")
    return rows
def observations(q,run,phase):
    need(set(q)=={"run","phase","rows"} and q["run"]==run and q["phase"]==phase and
         type(q["rows"]) is list and len(q["rows"])==SIZE,"factor_query")
    fingerprints=[]
    for i,r in enumerate(q["rows"]):
        need(set(r)=={"index","all","second","tupleReplay","fingerprint","metadata"} and type(r["index"]) is int and
             r["index"]==i and type(r["tupleReplay"]) is bool,"factor_schema")
        for k in ("all","second"):
            old.counts(r[k])
            need(r[k]["getClassErrors"]==0 and r[k]["exactTypes"]<=1,"factor_lookup")
        f=r["fingerprint"]
        need((isinstance(f,str) and old.SHA.fullmatch(f) is not None) if r["tupleReplay"] else f in ("",None),"factor_fingerprint")
        need(not r["tupleReplay"] or old.exact(r["all"]) and old.exact(r["second"]),"factor_tuple")
        if r["tupleReplay"]:fingerprints.append(f)
    need(len(fingerprints)==len(set(fingerprints)),"factor_duplicate_tuple")
    metadata_rows([r["metadata"] for r in q["rows"]])
    return q["rows"]
def observe(a):
    historical=history(a)
    q=old.read(a.private/"registration-population85.json")
    rows=observations(q,a.run,a.phase)
    # Match the exact four historical type metadata rows except population.
    norm=lambda m:{k:v for k,v in m.items() if k!="population"}
    phase_index=old.PHASES.index(a.phase)
    need(all(norm(rows[i]["metadata"])==norm(historical["rows"][phase_index][i]["metadata"]) for i in range(4)),
         "population_prior_type_metadata")
    p85=old.read(POP85_PRIOR)["observed"]
    need(norm(rows[0]["metadata"])==norm(p85["metadata"]),"population85_target_metadata")
    p3030=old.read(POP3030_PRIOR)["observed"]
    need(norm(rows[0]["metadata"])==norm(p3030["metadata"]),"population3030_target_metadata")
    need(rows[0]["metadata"]["population"]==old.read(ORIGINAL)["observed"]["metadata"]["population"],"original_count_replay")
    baseline_meta=old.read(a.private/"registration-metadata.json")
    need(rows[0]["metadata"]==baseline_meta,"factor_baseline_metadata")
    old.observe(a)
    baseline=old.read(a.state/(a.phase+".json"))
    need(rows[0]["tupleReplay"]==baseline["canaryTupleReplay"] and rows[0]["all"]==baseline["canaryAll"] and
         rows[0]["fingerprint"]==baseline["tuple_fingerprint"],"factor_baseline_lookup")
    old.write(a.state/(a.phase+"-population85.json"),q)
def finish(a):
    historical=history(a)
    report=a.report;a.report=a.state/"primary-registration.json";old.finish(a)
    primary=old.read(a.report)
    rows=[observations(old.read(a.state/(ph+"-population85.json")),a.run,ph) for ph in old.PHASES]
    need(primary["compiled_canary_bytes_identical"] and primary["both_dll_arm_flags_and_source_controls_verified"],"factor_primary")
    need([r["metadata"] for r in rows[0]]==[r["metadata"] for r in rows[1]]==[r["metadata"] for r in rows[2]],"factor_metadata_replay")
    replay=[rows[1][i]["tupleReplay"] and rows[2][i]["tupleReplay"] and
            rows[1][i]["fingerprint"]==rows[2][i]["fingerprint"] for i in range(SIZE)]
    q={"scope":"authored_3032_total_type_abstract_proxy_registration","source_free":True,"original_source_acquired":False,
       "actual_original_import_verified":False,"causal_original_registration_verified":False,"production":False,"device":False,"XAPK":False,
       "compiled_canary_bytes_identical":True,"metadata_replay_exact":True,"primary_registration":primary,
       "historical_population":3030,"authored_population":TOTAL,"authored_scriptable_population":SIZE+NONCONCRETE,
       "authored_concrete_scriptable_population":SIZE,"authored_abstract_proxy_population":NONCONCRETE,"authored_plain_population":PLAIN,
       "original_population_counts_exact":True,"original_nonconcrete_type_identity_verified":False,
       "prior_four_type_metadata_except_population_exact":True,"prior85_target_metadata_except_population_exact":True,
       "prior3030_target_metadata_except_population_exact":True,
       "reference_count":rows[0][0]["metadata"]["referenceCount"],"phases":list(old.PHASES),
       "tuple_replay_across_plugin_arms":replay,
       "registration_matrix":[[r["tupleReplay"] for r in group] for group in rows],
       "registered_counts":[sum(r["tupleReplay"] for r in group) for group in rows],
       "prior_four_registered_counts":[sum(r["tupleReplay"] for r in group[:4]) for group in rows],
       "metadata":rows[0][0]["metadata"],
       "lookup_population_counts":[[sum(r["all"][k] for r in group) for k in ("objects","monoScripts","nullClasses","getClassErrors","exactTypes","validTuples")] for group in rows]}
    old.write(report,q)
    print("GT_REGISTRATION_POPULATION3032_CENSUS "+json.dumps(q,sort_keys=True))
class Controls(unittest.TestCase):
    def fixture(self):
        rows=[]
        for i,(sealed,attr) in enumerate(FACTORS):
            m=meta.Controls().fixture()
            m.update(sealedType=sealed,typeFlags=256 if sealed else 0)
            m["population"].update(total=TOTAL,loaded=TOTAL,scriptable=SIZE+NONCONCRETE,concreteScriptable=SIZE,visibleConcreteScriptable=SIZE)
            m["typeAttributes"]={"state":1,"total":int(attr),"categories":[0]*6+[int(attr),0,0]}
            c={k:1 for k in old.FIELDS};c["nullClasses"]=c["getClassErrors"]=0
            rows.append(dict(index=i,all=c.copy(),second=c.copy(),tupleReplay=True,fingerprint=f"{i:064x}",metadata=m))
        return {"run":"test","phase":"source","rows":rows}
    def test_source(self):
        self.assertEqual(source(0),old.source(old.CANARY))
        self.assertEqual(len(set(source(i) for i in range(SIZE))),SIZE)
        for i,(sealed,attr) in enumerate(FACTORS):
            self.assertEqual(b"sealed class" in source(i),sealed)
            self.assertEqual(b"CreateAssetMenu" in source(i),attr)
    def test_complete(self):observations(self.fixture(),"test","source")
    def test_wrong_factor(self):
        q=self.fixture();q["rows"][1]["metadata"]["sealedType"]=True
        with self.assertRaises(ValueError):observations(q,"test","source")
    def test_attribute(self):
        q=self.fixture();q["rows"][2]["metadata"]["typeAttributes"]={"state":1,"total":0,"categories":[0]*9}
        with self.assertRaises(ValueError):observations(q,"test","source")
    def test_duplicate_tuple(self):
        q=self.fixture();q["rows"][1]["fingerprint"]=q["rows"][0]["fingerprint"]
        with self.assertRaises(ValueError):observations(q,"test","source")
    def test_incomplete_lookup(self):
        q=self.fixture();q["rows"][1]["all"]["exactBytes"]=0
        with self.assertRaises(ValueError):observations(q,"test","source")
    def test_observed_absence(self):
        q=self.fixture();r=q["rows"][1];r["tupleReplay"]=False;r["fingerprint"]=""
        for k in ("all","second"):r[k].update(exactTypes=0,scriptableTypes=0,exactBytes=0,pathMatches=0,validTuples=0,nullClasses=1)
        observations(q,"test","source")
    def test_shared_assembly(self):
        q=self.fixture();q["rows"][1]["metadata"]["referenceCount"]+=1;q["rows"][1]["metadata"]["referenceCategories"][0]+=1
        with self.assertRaises(ValueError):observations(q,"test","source")
    def test_population_wrong_count(self):
        q=self.fixture();q["rows"][1]["metadata"]["population"]["total"]=TOTAL-1
        with self.assertRaises(ValueError):observations(q,"test","source")
    def test_missing_row(self):
        q=self.fixture();q["rows"].pop()
        with self.assertRaises(ValueError):observations(q,"test","source")
    def test_plain_source(self):
        data=plain_source().decode("ascii")
        self.assertEqual(data.count("public sealed class GTPlain"),2945)
        self.assertEqual(len(set(data.splitlines()[1:-1])),2945)
        self.assertNotIn("ScriptableObject",data)
        self.assertNotIn("UnityEngine",data)
    def test_scriptable_population_changed(self):
        q=self.fixture()
        q["rows"][0]["metadata"]["population"]["scriptable"]=86
        with self.assertRaises(ValueError):observations(q,"test","source")
    def test_nonconcrete_source(self):
        data=nonconcrete_source().decode("ascii")
        self.assertEqual(data.count("public abstract class GTAbstract"),2)
        self.assertEqual(data.count(": UnityEngine.ScriptableObject"),2)
        self.assertEqual(len(set(data.splitlines()[1:-1])),2)
        self.assertNotIn("public sealed",data)
    def test_concrete_population_drift(self):
        q=self.fixture()
        q["rows"][0]["metadata"]["population"]["concreteScriptable"]=86
        with self.assertRaises(ValueError):observations(q,"test","source")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","observe","finish"));p.add_argument("--phase",choices=old.PHASES)
    for k in ("project","private","state","prior","source","smoke","report","registration-prior","helper"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--outcome");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_REGISTRATION_POPULATION3032_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:{"stage":stage,"observe":observe,"finish":finish}[a.mode](a)
    except Exception as e:
        reason=str(e)
        print("GT_REGISTRATION_POPULATION3032_INCONCLUSIVE="+a.mode+":"+(reason if reason.isidentifier() else "other"),flush=True)
        raise SystemExit(2) from None
if __name__=="__main__":main()
