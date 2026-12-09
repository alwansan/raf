"""Same-run per-pass Vulkan route/module A/B; private comparison commitments never exported."""
import argparse,contextlib,io,json,re,subprocess,tempfile,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,sha,module_records
from tools.gt_volumetric_unity import vendor_preupgraded_bundle as vendor,hybrid_preupgraded_bundle as hybrid
from scripts.w1_recover_depth_passes import stage_variants
from scripts.w1_recover_graphics_programs import decoded_platforms,records

KEYWORDS=("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices")
def collect(passes,entries,get_modules):
    need(len(passes)==13,"pass_count")
    cache={};unique={};out=[]
    for p in passes:
        v=stage_variants(p["progVertex"]);f=stage_variants(p["progFragment"]) or v
        by=[]
        for model,rows in ((0,v),(4,f)):
            need(len(rows)==3,"route_count")
            routes=[]
            for bucket,index,r in rows:
                i=r.get("m_BlobIndex")
                need(type(i) is int and 0<=i<len(entries),"blob_index")
                keys=[r.get(k,[]) or [] for k in KEYWORDS]
                need(all(type(k) is list and len(k)<=256 and all(type(x) is int and 0<=x<=65535 for x in k) for k in keys),"keyword")
                if i not in cache:
                    cache[i]=get_modules(entries[i][1])
                    for models,m in cache[i]:
                        need(bool(models) and models<={0,4},"model")
                        d=vendor.digest(m)
                        need(d not in unique or unique[d]==m,"digest")
                        unique[d]=m
                        need(len(unique)<=256,"module_cap")
                hits=sorted(vendor.digest(m) for models,m in cache[i] if model in models)
                need(bool(hits),"stage_missing")
                routes.append(dict(key=[bucket,index,keys],modules=hits))
            routes.sort(key=lambda r:json.dumps(r["key"],sort_keys=True))
            need(len({json.dumps(r["key"]) for r in routes})==3,"route_key")
            by.append(routes)
        out.append(by)
    return out,unique

def validate(unique,private):
    with tempfile.TemporaryDirectory(prefix="all-modules-",dir=private) as temp:
        for i,m in enumerate(unique.values()):
            path=Path(temp)/(str(i)+".spv");path.write_bytes(m)
            p=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(path)],capture_output=True,timeout=30)
            need(p.returncode==0,"spirv_validation")
    return len(unique)

def capture(a):
    prior=(vendor if a.arm=="vendor" else hybrid).observe(a)
    need(prior["candidate_accepted"] and prior["stable_all_stages"] and prior["strict_gate_unchanged"],"prior_accept")
    bundle=a.private/"bundle/gtprobe"
    r=json.loads(read(a.private/"diagnostic-private.json",16384))
    need(sha(bundle,128*1024**2)==r["bundleSha256"],"bundle")
    import UnityPy
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        ts=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
        matches=[t for t in ts if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
        need(len(matches)==1 and list(matches[0]["platforms"])==[18],"shader_identity")
        t=matches[0];subs=t["m_ParsedForm"]["m_SubShaders"]
        need(len(subs)==1,"subshader")
        tables=list(decoded_platforms(t));need(len(tables)==1 and tables[0][0]==18,"platform")
        routes,unique=collect(subs[0]["m_Passes"],records(tables[0][1]),lambda b:module_records(b,a.decoder))
        valid=validate(unique,a.private)
    need(valid==len(unique)>0,"all_modules")
    q=dict(run=a.run,arm=a.arm,accepted=True,all_modules_validated=valid,routes=routes)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_COMPILED_PASS_AB_PRIVATE_CAPTURE "+a.arm+" PASS")

def compare(v,h,run):
    for q,arm in ((v,"vendor"),(h,"hybrid")):
        need(set(q)=={"run","arm","accepted","all_modules_validated","routes"} and q["run"]==run and q["arm"]==arm
             and q["accepted"] is True and type(q["all_modules_validated"]) is int and 0<q["all_modules_validated"]<=256
             and len(q["routes"])==13,"arm_contract")
        for pair in q["routes"]:
            need(len(pair)==2 and all(len(rows)==3 for rows in pair),"routes")
            for rows in pair:
                need(all(set(r)=={"key","modules"} and type(r["key"]) is list and len(r["key"])==3 and
                         bool(r["modules"]) and all(re.fullmatch("[0-9a-f]{64}",x) for x in r["modules"]) for r in rows),"private_schema")
                need(len({json.dumps(r["key"]) for r in rows})==3,"duplicate_key")
    out=[]
    for ordinal,(a,b) in enumerate(zip(v["routes"],h["routes"],strict=True)):
        stages=[]
        for stage,(x,y) in zip(("vertex","fragment"),zip(a,b,strict=True),strict=True):
            xm={json.dumps(r["key"],sort_keys=True):r["modules"] for r in x}
            ym={json.dumps(r["key"],sort_keys=True):r["modules"] for r in y}
            common=set(xm)&set(ym)
            equal=sum(xm[k]==ym[k] for k in common)
            xu={d for r in x for d in r["modules"]};yu={d for r in y for d in r["modules"]}
            stages.append(dict(stage=stage,vendor_routes=len(xm),hybrid_routes=len(ym),
                route_keys_equal=set(xm)==set(ym),matching_route_modules=equal,
                vendor_unique_modules=len(xu),hybrid_unique_modules=len(yu),shared_unique_modules=len(xu&yu),
                raw_stage_modules_equal=xm==ym))
        out.append(dict(ordinal=ordinal,stages=stages,all_raw_routes_equal=all(s["raw_stage_modules_equal"] for s in stages)))
    return dict(status="OBSERVED_COMPILED_PASS_AB",run=run,both_candidates_accepted=True,
        separate_fresh_projects=True,all_modules_vulkan11_validated=[v["all_modules_validated"],h["all_modules_validated"]],
        pass_rows=out,first12_equal_passes=sum(p["all_raw_routes_equal"] for p in out[:12]),
        first12_equal_stage_routes=sum(s["matching_route_modules"] for p in out[:12] for s in p["stages"]),
        selected_ordinal12_raw_routes_equal=out[12]["all_raw_routes_equal"],
        raw_identity_not_numeric_or_visual_equivalence=True,original_numeric_visual_verified=False,
        runtime_parameter_semantics_verified=False,private_names_or_payload_exported=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def fixture(self,arm):
        rows=[[dict(key=[0,i,[[],[],[]]],modules=["a"*64]) for i in range(3)],
              [dict(key=[0,i,[[],[],[]]],modules=["b"*64]) for i in range(3)]]
        import copy
        return dict(run="r",arm=arm,accepted=True,all_modules_validated=2,routes=[copy.deepcopy(rows) for _ in range(13)])
    def test_exact(self):
        q=compare(self.fixture("vendor"),self.fixture("hybrid"),"r")
        self.assertEqual((q["first12_equal_passes"],q["first12_equal_stage_routes"]),(12,72))
    def test_selected_only(self):
        h=self.fixture("hybrid");h["routes"][12][0][0]["modules"]=["c"*64]
        q=compare(self.fixture("vendor"),h,"r")
        self.assertEqual(q["first12_equal_passes"],12);self.assertFalse(q["selected_ordinal12_raw_routes_equal"])
    def test_first12_change(self):
        h=self.fixture("hybrid");h["routes"][2][1][0]["modules"]=["c"*64]
        q=compare(self.fixture("vendor"),h,"r")
        self.assertEqual((q["first12_equal_passes"],q["first12_equal_stage_routes"]),(11,71))
    def test_same_count_wrong_key(self):
        h=self.fixture("hybrid");h["routes"][2][0][0]["key"][1]=99
        self.assertFalse(compare(self.fixture("vendor"),h,"r")["pass_rows"][2]["stages"][0]["route_keys_equal"])
    def test_wrong_run(self):
        with self.assertRaises(ValueError):compare(self.fixture("vendor"),self.fixture("hybrid"),"other")
    def test_unaccepted(self):
        h=self.fixture("hybrid");h["accepted"]=False
        with self.assertRaises(ValueError):compare(self.fixture("vendor"),h,"r")
    def test_missing_validation(self):
        h=self.fixture("hybrid");h["all_modules_validated"]=0
        with self.assertRaises(ValueError):compare(self.fixture("vendor"),h,"r")
    def test_duplicate_keys(self):
        h=self.fixture("hybrid");h["routes"][0][0][1]["key"]=h["routes"][0][0][0]["key"]
        with self.assertRaises(ValueError):compare(self.fixture("vendor"),h,"r")
    def test_invalid_hash(self):
        h=self.fixture("hybrid");h["routes"][0][0][0]["modules"]=["private"]
        with self.assertRaises(ValueError):compare(self.fixture("vendor"),h,"r")
    def test_combined_collect(self):
        rows=[{"m_BlobIndex":0} for _ in range(3)]
        p={"progVertex":{"m_SubPrograms":rows},"progFragment":{"m_SubPrograms":[]}}
        routes,unique=collect([p]*13,[(0,b"x")],lambda b:[({0},b"v"),({4},b"f")])
        self.assertEqual(len(routes),13);self.assertEqual(len(unique),2)
    def test_missing_stage(self):
        rows=[{"m_BlobIndex":0} for _ in range(3)]
        p={"progVertex":{"m_SubPrograms":rows},"progFragment":{"m_SubPrograms":[]}}
        with self.assertRaises(ValueError):collect([p]*13,[(0,b"x")],lambda b:[({0},b"v")])

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true");p.add_argument("--compare",action="store_true")
    for k in ("private","project","decoder","output","captures"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");p.add_argument("--arm",choices=("vendor","hybrid"));a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_COMPILED_PASS_AB_CONTROLS_PASS="+str(r.testsRun));return
    try:
        if not a.compare:capture(a);return
        q=compare(*(json.loads(read(a.captures/(arm+".json"),262144)) for arm in ("vendor","hybrid")),a.run)
        with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_COMPILED_PASS_AB "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_COMPILED_PASS_AB_INCONCLUSIVE "+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
