"""WM02 four-pass route capture contract, source-free controls.

The actual compiled Android bundle is the catalog authority; never filter a
module-pair reverse lookup by desired pass, saved keywords or expected result.
The caller must separately authenticate the target draw window and geometry.
No actual Unity or guest evidence is produced by the authored controls.
"""
import argparse,json,re,subprocess,unittest
from collections import defaultdict,Counter
from pathlib import Path
from tools.white_mesh_batch import wm02_integrated_router as router
from tools.white_mesh_batch import wm01_fifth_route_evidence as older
from tools.white_mesh_batch import wm01_android_layer_canary as capture
from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models

need=router.need;load=router.load
COUNTS=(8,13,8,2);COVERS=(8,40,8,2);FIXED=(1,0,0,1)
HASH=re.compile(r"[0-9a-f]{64}");NAME=re.compile(r"[_A-Za-z][_A-Za-z0-9]*")

def history():
    router.history()
    a=load(Path("clients/WHITE_MESH/actual-48306277395.json"));s=a["stage_observation"];q=a["verify_observation"]
    need((a["run_id"],a["job_id"],a["head_sha"],a["conclusion"],a["successful_steps"])==
         (48306277395,148311389265,"cf0090fc6549055f72ccf1e7b180883ebe68aa87","success",21))
    need(a["cleanup_success"] and s["source_rehash_gate_passed"] and s["wm02_router_stage_ready"] and q["wm02_exact_integrated_shader_admitted"])
    need(q["wm02_router_totals"]["decoded"]==q["wm02_router_totals"]["exact_io"]==q["wm02_router_totals"]["calibrated_graph"]==31)
    need(not q["wm02_engine_route_selection_verified"] and not q["wm02_runtime_binding_verified"])
    return q

def names(values):
    need(type(values) is list and all(type(k) is str and NAME.fullmatch(k) for k in values))
    need(len(values)==len(set(values)))
    return frozenset(values)

def specs(packet):
    need(packet["schema"]==1 and packet["name"]==router.NAME and len(packet["lanes"])==4)
    out={}
    for i,lane in enumerate(packet["lanes"]):
        need(lane["ordinal"]==i and lane["pass_name"]=="WM02_PASS_"+str(i))
        fixed=names(lane["fixed_names"]);active=names([x["name"] for x in lane["keywords"]])
        need(len(fixed)==FIXED[i] and not fixed&active and all(type(x["flag"]) is int and x["flag"]==0 for x in lane["keywords"]))
        allowed=[names(v["keywords"]) for v in lane["variants"]];cover=[names(v["keywords"]) for v in lane["candidate_keys"]]
        need(len(allowed)==len(set(allowed))==COUNTS[i] and len(cover)==len(set(cover))==COVERS[i])
        need(set(allowed)<=set(cover) and all(k<=active for k in cover))
        need(len(set(cover)-set(allowed))==(27 if i==1 else 0))
        for k in allowed:out[(i,tuple(sorted(k)))]=dict(projected=k,full=k|fixed,declared=active|fixed,fixed=fixed)
    need(len(out)==31)
    return out

def reverse_index(packet,catalog):
    s=specs(packet);need(set(s)==set(catalog));rev=defaultdict(list)
    for k,pair in catalog.items():
        need(type(pair) in (tuple,list) and len(pair)==2 and all(type(h) is str and HASH.fullmatch(h) for h in pair))
        rev[tuple(pair)].append(k)
    return s,dict(rev)

def classify(pair,s,rev,saved,source_registry):
    need(type(pair) in (tuple,list) and len(pair)==2 and all(type(h) is str and HASH.fullmatch(h) for h in pair))
    need(type(saved) in (set,frozenset) and type(source_registry) in (set,frozenset))
    need(all(type(k) is str and NAME.fullmatch(k) for k in saved|source_registry))
    need(len(source_registry)==27 and all(x["declared"]<=source_registry for x in s.values()))
    keys=rev.get(tuple(pair),[]);wanted=saved&source_registry
    # No saved-key filtering of the complete global pair matches.
    full=sum(s[k]["full"]==wanted for k in keys)
    per_pass=sum(s[k]["full"]==wanted&s[k]["declared"] for k in keys)
    subset=sum((wanted&s[k]["declared"])<=s[k]["full"] for k in keys)
    return dict(catalog_pair_matched=bool(keys),matching_projected_keys=len(keys),matching_passes=len({k[0] for k in keys}),
        unique_projected_key=len(keys)==1,full_source_saved_equal_keys=full,pass_saved_equal_keys=per_pass,
        pass_saved_subset_compatible_keys=subset,saved_outside_source_registry=len(saved-source_registry),
        any_projected_fixed_axis=any(bool(s[k]["fixed"]) for k in keys),
        original_engine_selection_verified=False,original_numeric_or_runtime_binding_verified=False)

def actual_catalog(packet,parsed,entries,decoder):
    s=specs(packet);need(parsed["m_Name"]==packet["name"])
    subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==4)
    need(router.layout.packed(router.layout.layout_snapshot(parsed)["properties"])==
         router.layout.packed(packet["expected"]["properties"]))
    names_=parsed["m_KeywordNames"];flags=dict(zip(names_,parsed["m_KeywordFlags"],strict=True));need(len(names_)==len(flags))
    cache={};out={}
    def modules(i):
        if i not in cache:
            need(type(i) is int and 0<=i<len(entries))
            vals=[]
            for raw in unity_vulkan_modules(entries[i][1]):
                if raw[:4]==b"LOMS":
                    result=subprocess.run([str(decoder)],input=raw,capture_output=True,timeout=15)
                    need(result.returncode==0);raw=result.stdout
                need(20<=len(raw)<=2*1024**2)
                models=spirv_execution_models(raw);need(models in ({0},{4}))
                model=next(iter(models));capture.validate(raw,model);vals.append((model,capture.digest(raw)))
            need(bool(vals));cache[i]=vals
        return cache[i]
    for i,(p,lane) in enumerate(zip(subs[0]["m_Passes"],packet["lanes"],strict=True)):
        need(p["m_State"]["m_Name"]==lane["pass_name"])
        v=router.base.lookup(router.stage_variants(p["progVertex"]),names_,entries)
        f=router.base.lookup(router.stage_variants(p["progFragment"]),names_,entries)
        if not f:f=v
        v,f=router.normalize(lane,v),router.normalize(lane,f)
        want={frozenset(k[1]) for k in s if k[0]==i}
        need(set(v)==set(f)==want)
        for side in (v,f):
            q=router.compare_keys(lane,side,flags)
            need(not any(q[k] for k in ("missing","unexpected","missing_declared_flags","flag_mismatches")))
        for key in want:
            found={0:set(),4:set()}
            for idx in v[key]|f[key]:
                for model,digest in modules(idx):found[model].add(digest)
            need(len(found[0])==len(found[4])==1)
            out[(i,tuple(sorted(key)))]=(next(iter(found[0])),next(iter(found[4])))
    reverse_index(packet,out)
    return out

def compare_catalogs(packet,reference,actual):
    s,rev=reverse_index(packet,reference);reverse_index(packet,actual)
    need(reference==actual);return s,rev

def observe_capture(packet,reference,actual,files,marker,index_count,saved,source_registry,*,target_window_authenticated):
    # Index count alone is not proof of target identity. Retain every global
    # route for an observed pair, reject a second same-count target draw.
    need(target_window_authenticated is True)
    s,rev=compare_catalogs(packet,reference,actual)
    pair,n=older.capture_pair(files,marker,index_count)
    return classify(pair,s,rev,saved,source_registry)|dict(marker_draws_observed=n,
         actual_candidate_pair_observed=True,original_engine_selection_verified=False)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        p=dict(schema=1,name=router.NAME,lanes=[]);c={}
        for i,n in enumerate(COUNTS):
            # Deterministic fabricated keyword labels; no source names.
            axes=["K"+str(i)+"_"+str(j) for j in range((COVERS[i]-1).bit_length())]
            allkeys=[[x for j,x in enumerate(axes) if k&(1<<j)] for k in range(COVERS[i])]
            fixed=["F"+str(i)] if FIXED[i] else []
            p["lanes"].append(dict(ordinal=i,pass_name="WM02_PASS_"+str(i),fixed_names=fixed,
                keywords=[dict(name=x,flag=0) for x in axes],variants=[dict(keywords=k) for k in allkeys[:n]],
                candidate_keys=[dict(keywords=k) for k in allkeys]))
            for j,k in enumerate(allkeys[:n]):c[i,tuple(sorted(k))]=(f"{100*i+j:064x}",f"{100*i+j+1000:064x}")
        registry=set().union(*(x["declared"] for x in specs(p).values()))
        registry|={"Unused"+str(i) for i in range(27-len(registry))}
        return p,c,registry
    def test_all31_strict(self):
        p,c,_=self.fixture();s,r=reverse_index(p,c);self.assertEqual(len(s),31)
        bad=dict(c);bad.pop(next(iter(bad)))
        with self.assertRaises(ValueError):reverse_index(p,bad)
        bad=dict(c);bad[next(iter(bad))]=("1"*64,"2"*64)
        with self.assertRaises(ValueError):compare_catalogs(p,c,bad)
    def test_global_ambiguity_not_hidden(self):
        p,c,registry=self.fixture();first=(0,());second=(2,());c[second]=c[first]
        s,r=reverse_index(p,c);q=classify(c[first],s,r,{"F0"},registry)
        self.assertEqual((q["matching_projected_keys"],q["matching_passes"],q["full_source_saved_equal_keys"]),(2,2,1))
        self.assertFalse(q["unique_projected_key"]);self.assertFalse(q["original_engine_selection_verified"])
    def test_fixed_axis_and_saved_not_equal(self):
        p,c,registry=self.fixture();s,r=reverse_index(p,c)
        q=classify(c[0,()],s,r,set(),registry)
        self.assertTrue(q["unique_projected_key"]);self.assertTrue(q["any_projected_fixed_axis"])
        self.assertEqual(q["full_source_saved_equal_keys"],0);self.assertEqual(q["pass_saved_subset_compatible_keys"],1)
        self.assertFalse(classify(("f"*64,"e"*64),s,r,set(),registry)["catalog_pair_matched"])
    def test_extra_orphan_not_admitted(self):
        p,c,_=self.fixture();p["lanes"][1]["variants"]+=p["lanes"][1]["candidate_keys"][13:14]
        with self.assertRaises(ValueError):reverse_index(p,c)
    def test_window_identity_required(self):
        p,c,registry=self.fixture()
        with self.assertRaises(ValueError):observe_capture(p,c,c,{},"b0",12,set(),registry,target_window_authenticated=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    q=dict(status="AUTHORED_WM02_ROUTE_CAPTURE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",
        controls=r.testsRun,failures=len(r.failures),errors=len(r.errors),
        actual_catalog_decoded=False,actual_draw_capture_observed=False,original_engine_selection_verified=False,
        original_payload_exported=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_ROUTE_CAPTURE_CONTROLS "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2

if __name__=="__main__":raise SystemExit(main())
