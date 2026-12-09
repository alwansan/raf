"""Fail-closed private fifth-material Vulkan route evidence discriminator.

A draw capture's observed shader-module pair can match multiple compiled
keyword routes. Keep the complete reverse index, never select a single
route by filtering to a desired material or pass. Synthetic tests do not
constitute actual Unity, Android, or engine route evidence.
"""
import argparse,json,re,unittest
from collections import defaultdict,Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_preserved_consumer_full_unity as full
from tools.white_mesh_batch import wm01_scene_bundle_probe as bundle
from tools.white_mesh_batch import wm01_android_layer_canary as capture

need=full.need;load=full.load
COUNTS=tuple(full.COUNTS);ADDED=tuple(full.ADDED)
HASH=re.compile(r"[0-9a-f]{64}")

def history():
    p=load(Path("clients/WHITE_MESH/actual-48009212412.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==(48009212412,147282753504,"0e4debc0ebf54462f1169d4be5324c6c79c62246","success",21,60))
    need(q["status"]=="OBSERVED_FIFTH_FULL_UNITY_IMPORT" and q["decoded_pairs"]==q["source_named_graph_exact_pairs"]==564 and q["diagnostic_decoded_pairs"]==q["diagnostic_exact_io_pairs"]==40 and q["original_decoded_pairs"]==524)
    need(q["original_per_pass_io_nonregression"] and q["engine_routes_verified"] is False and q["game_runtime"] is False)

def route_specs(packet,counts=COUNTS,added=ADDED):
    need(len(packet["lanes"])==len(counts)==len(added)==7)
    result={}
    for i,lane in enumerate(packet["lanes"]):
        need(lane["ordinal"]==i and lane["source_pass"]==i and lane["pass_name"]=="WM01_PASS_"+str(i))
        fixed=lane["fixed_names"];active=[x["name"] for x in lane["keywords"]]
        need(len(fixed)==len(set(fixed)) and len(active)==len(set(active)) and not set(fixed)&set(active))
        need(len(lane["variants"])==counts[i])
        for v in lane["variants"]:
            names=v["keywords"];need(type(names) is list and len(names)==len(set(names)) and set(names)<=set(active))
            k=(i,tuple(sorted(names)));need(k not in result and type(v["diagnostic_addition"]) is bool)
            result[k]=dict(diagnostic=v["diagnostic_addition"],full_key=frozenset(names)|frozenset(fixed),declared=frozenset(active)|frozenset(fixed))
        need(sum(result[k]["diagnostic"] for k in result if k[0]==i)==added[i])
    return result

def index_catalog(packet,catalog,counts=COUNTS,added=ADDED):
    specs=route_specs(packet,counts,added);need(set(catalog)==set(specs))
    reverse=defaultdict(list)
    for key,pair in catalog.items():
        need(type(pair) in (tuple,list) and len(pair)==2 and all(type(h) is str and HASH.fullmatch(h) is not None for h in pair))
        reverse[tuple(pair)].append(key)
    return specs,dict(reverse)

def compare_catalogs(packet,reference,actual,counts=COUNTS,added=ADDED):
    specs,reverse=index_catalog(packet,reference,counts,added);index_catalog(packet,actual,counts,added)
    need(reference==actual)
    return specs,reverse

def classify_pair(pair,specs,reverse,saved):
    need(type(saved) in (set,frozenset) and all(type(k) is str for k in saved))
    keys=reverse.get(tuple(pair),[])
    # Report every compatible key globally; do not use saved keyword subset
    # to turn an ambiguous module identity into a claimed unique route.
    matches=[specs[k] for k in keys]
    compatible=sum((saved&r["declared"])<=r["full_key"] for r in matches)
    missing_saved=sum(bool((saved&r["declared"])-r["full_key"]) for r in matches)
    diagnostic=sum(r["diagnostic"] for r in matches)
    return dict(catalog_module_pair_matched=bool(keys),matching_keys=len(keys),matching_passes=len({k[0] for k in keys}),matching_diagnostic_keys=diagnostic,matching_original_keys=len(keys)-diagnostic,saved_projected_subset_compatible_keys=compatible,saved_projected_subset_missing_keys=missing_saved,unique_candidate_key=len(keys)==1,unique_diagnostic_key=len(keys)==1 and diagnostic==1,all_matching_keys_diagnostic=bool(keys) and diagnostic==len(keys),all_matching_keys_saved_projection_compatible=bool(keys) and compatible==len(keys))

def capture_pair(files,marker,index_count,validate=capture.validate):
    # Require the calling transport to have independently authenticated the
    # marker window as a single isolated target draw. Count alone is not
    # target identity: reject extra same-count draws rather than choosing one.
    need(type(marker) is str and re.fullmatch(r"[a-z][a-z0-9]{0,15}",marker) is not None and type(index_count) is int and index_count>0)
    need("capture-error" not in files)
    matches=[];observed=0
    for name,data in files.items():
        if not name.endswith(".json") or name=="receipt.json":continue
        stem=name[:-5]
        r=json.loads(data);need(r["schema"]==1)
        if r["marker"]!=marker:continue
        need(re.fullmatch(re.escape(marker)+r"-[0-9]{1,3}",stem) is not None)
        observed+=1
        if r["kind"]!="draw_indexed" or r["count"]!=index_count or r["instances"]!=1:continue
        need(r["complete"] is True and r["dynamic_vertex"] is False and r["vertex_entry"] and r["fragment_entry"])
        v,f=files[stem+".vert.spv"],files[stem+".frag.spv"];validate(v,0);validate(f,4)
        matches.append((capture.digest(v),capture.digest(f)))
    need(0<observed<=128 and len(matches)==1)
    return matches[0],observed

def actual_catalog(tree,packet,decoder,counts=COUNTS,added=ADDED):
    c=bundle.catalog(tree,packet,decoder,expected_counts=counts)
    index_catalog(packet,c,counts,added)
    return c

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        p={"lanes":[]};c={}
        for i in range(7):
            keys=[{"keywords":["D"],"diagnostic_addition":True}] if i==0 else [{"keywords":[],"diagnostic_addition":False}]
            p["lanes"].append(dict(ordinal=i,source_pass=i,pass_name="WM01_PASS_"+str(i),fixed_names=[],keywords=[{"name":"D"}],variants=keys))
            c[(i,tuple(keys[0]["keywords"]))]=(f"{i:064x}",f"{i+8:064x}")
        return p,c
    def test_unique_and_unknown(self):
        p,c=self.fixture();s,r=index_catalog(p,c,(1,)*7,(1,0,0,0,0,0,0))
        q=classify_pair(c[(0,("D",))],s,r,{"D"});self.assertTrue(q["unique_diagnostic_key"]);self.assertTrue(q["all_matching_keys_saved_projection_compatible"])
        self.assertFalse(classify_pair(("f"*64,"e"*64),s,r,{"D"})["catalog_module_pair_matched"])
    def test_ambiguity_cannot_be_erased_by_saved_keywords(self):
        p,c=self.fixture();c[(1,())]=c[(0,("D",))]
        s,r=index_catalog(p,c,(1,)*7,(1,0,0,0,0,0,0));q=classify_pair(c[(1,())],s,r,{"D"})
        self.assertEqual(q["matching_keys"],2);self.assertEqual(q["matching_passes"],2);self.assertFalse(q["unique_candidate_key"]);self.assertFalse(q["all_matching_keys_diagnostic"]);self.assertEqual(q["saved_projected_subset_compatible_keys"],1)
    def test_extra_missing_invalid(self):
        p,c=self.fixture()
        for bad in ({k:v for k,v in c.items() if k!=(0,("D",))},dict(c,**{})):
            if bad==c:bad[(0,())]=("0"*64,"1"*64)
            with self.assertRaises(ValueError):index_catalog(p,bad,(1,)*7,(1,0,0,0,0,0,0))
    def test_unique_draw_and_collision(self):
        files={}
        def add(i):
            k="b0-"+str(i);files[k+".json"]=json.dumps(dict(schema=1,marker="b0",kind="draw_indexed",count=12,instances=1,complete=True,dynamic_vertex=False,vertex_entry="main",fragment_entry="main")).encode();files[k+".vert.spv"]=b"v";files[k+".frag.spv"]=b"f"
        add(0);pair,n=capture_pair(files,"b0",12,lambda *_:None);self.assertEqual(n,1);self.assertEqual(pair,(capture.digest(b"v"),capture.digest(b"f")))
        add(1)
        with self.assertRaises(ValueError):capture_pair(files,"b0",12,lambda *_:None)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Controls);r=unittest.TextTestRunner(verbosity=2).run(suite)
    q=dict(status="AUTHORED_FIFTH_ROUTE_EVIDENCE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,failures=len(r.failures),errors=len(r.errors),actual_catalog_decoded=False,actual_draw_capture_observed=False,actual_engine_selected_route_verified=False,original_payload_exported=False,game_runtime=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM01_FIFTH_ROUTE_EVIDENCE_CONTROLS "+json.dumps(q,sort_keys=True))
    return 0 if r.wasSuccessful() else 2
if __name__=="__main__":raise SystemExit(main())
