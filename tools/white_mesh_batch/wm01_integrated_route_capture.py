"""Private exact SPIR-V pair attribution for one original-derived diagnostic slot/view.
No shader bytes, hashes, keywords, source names, capture images or raw trace are exported.
"""
import argparse,hashlib,io,json,re,subprocess,tarfile,unittest
from pathlib import Path
from collections import defaultdict

MARKERS=("a0","b0","a1")
LIMIT=64*1024*1024
COUNT=96480
def need(x):
    if not x:raise ValueError("route_capture_contract")
def load(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def history():
    a=load(Path("clients/WHITE_MESH/actual-47509616228.json"))
    need(a["run_id"]==47509616228 and a["head_sha"]=="ac78a41c7a1e5c6b1b57ad8facc283dcbea2b820" and a["conclusion"]=="success")
    need(a["verifier"]["threading_mode_exact"] is True and a["verifier"]["graphics_multi_threaded"] is False and a["verifier"]["matched_canary_draws"]==3 and a["verifier"]["layer_baseline_frames_exact"] is True)
    need(a["transport"]["exit_code"]==0 and all(q["fatal_signal_count"]==q["java_fatal_count"]==q["matched_process_records"]==0 and q["process_exit_observed"] is True for q in a["arms"]))

def archive(path):
    need(path.is_file() and 1024<=path.stat().st_size<=LIMIT and path.stat().st_size%512==0)
    with path.open("rb") as f:
        f.seek(-1024,2);need(f.read()==b"\0"*1024)
    out={};total=0
    with tarfile.open(path,"r:") as t:
        for m in t:
            name=m.name.removeprefix("./")
            if m.isdir() and name in ("","."):continue
            need(m.isfile() and not m.issym() and not m.islnk() and name not in out and re.fullmatch(r"capture-error|(?:a0|b0|a1)-[0-9]{1,3}\.(?:json|vert\.spv|frag\.spv)",name))
            need(0<m.size<=2*1024*1024 and len(out)<769)
            total+=m.size;need(total<=LIMIT)
            f=t.extractfile(m);need(f is not None);raw=f.read(m.size+1);need(len(raw)==m.size);out[name]=raw
    return out

def collect(files,validate):
    need("capture-error" not in files)
    expected=set();rows={m:[] for m in MARKERS};all_draws=0
    for name,raw in sorted(files.items()):
        if not name.endswith(".json"):continue
        stem=name[:-5];m=stem.split("-")[0];r=json.loads(raw)
        need(m in rows and r["schema"]==1 and r["marker"]==m and type(r["count"]) is int and type(r["instances"]) is int)
        expected.add(name);all_draws+=1
        for ext in ("vert.spv","frag.spv"):
            if stem+"."+ext in files:expected.add(stem+"."+ext)
        if r["kind"]!="draw_indexed" or r["count"]!=COUNT or r["instances"]!=1:continue
        need(r["complete"] is True and r["dynamic_vertex"] is False and r["vertex_entry"] and r["fragment_entry"])
        v=files[stem+".vert.spv"];f=files[stem+".frag.spv"];validate(v,0);validate(f,4)
        rows[m].append((sha(v),sha(f)))
    need(set(files)==expected and all_draws<=256)
    return rows,all_draws

def classify(rows,baseline,index,active):
    counts={m:len(rows[m]) for m in MARKERS}
    out=dict(target_draw_counts=counts,target_index_count=COUNT,all_markers_unique=all(x==1 for x in counts.values()))
    if not out["all_markers_unique"]:return out
    a,b,c=(rows[m][0] for m in MARKERS)
    out.update(a_rollback_pair_exact=a==c,fixed_pair_exact=a==baseline and c==baseline,
        integrated_pair_differs_from_fixed=b!=a)
    matches=index.get(b,[])
    eligible=[x for x in matches if x["subshader"]==active]
    out.update(integrated_exact_pair_candidates=len(matches),active_subshader_candidates=len(eligible),
               integrated_pair_exact=bool(eligible),route_unique=len(eligible)==1)
    if len(eligible)==1:out.update(active_lane_ordinal=eligible[0]["lane"],active_key_ordinal=eligible[0]["key_ordinal"])
    return out

def catalog(fixed_root,integrated_root,decoder,run):
    import UnityPy
    from tools.white_mesh_batch import wm01_integrated_original_routes as ir
    from tools.white_mesh_batch import wm01_multi_fixed_forward_bundle as fb
    from tools.white_mesh_batch.d_android_native_bundle import serialized_container
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
    from tools.white_mesh_batch.wm01_android_layer_canary import validate
    def shader(root,filename,expected,address):
        path=root/"bundle"/filename;data=path.read_bytes()
        need(0<len(data)<=128*1024*1024 and load(root/"build.json")["bundle_sha256"]==sha(data))
        env=UnityPy.load(data);owners=[x for x in env.objects if x.type.name=="AssetBundle"];need(len(owners)==1)
        assets=serialized_container(owners[0],owners[0].read_typetree(),expected,{})
        t=assets[address].read_typetree();need(list(t["platforms"])==[18])
        (platform,segments),=list(decoded_platforms(t));need(platform==18)
        return t["m_ParsedForm"],records(segments)
    def lookup(p,z,entries):
        names=z["m_KeywordNames"]
        v=ir.base.lookup(stage_variants(p["progVertex"]),names,entries);f=ir.base.lookup(stage_variants(p["progFragment"]),names,entries)
        return v,f or v
    def pair(indices,entries,cache):
        sets={0:set(),4:set()}
        for i in sorted(indices):
            if i not in cache:
                r=[]
                for raw in unity_vulkan_modules(entries[i][1]):
                    if raw[:4]==b"LOMS":
                        x=subprocess.run([str(decoder)],input=raw,capture_output=True,timeout=15);need(x.returncode==0);raw=x.stdout
                    need(20<=len(raw)<=2*1024*1024)
                    models=spirv_execution_models(raw);need(models in ({0},{4}));model=next(iter(models))
                    validate(raw,model);r.append((model,sha(raw)))
                need(bool(r));cache[i]=r
            for model,h in cache[i]:sets[model].add(h)
        need(len(sets[0])==len(sets[4])==1)
        return (next(iter(sets[0])),next(iter(sets[4])))
    packet=load(fixed_root/"assembly.json");need(packet["run_id"]==run and packet["fixed_forward_diagnostic_only"] is True)
    expected={f"wm01_layout{i}":"Shader" for i in range(5)}|{f"wm01_multi_native{i}":"Texture2D" for i in range(10)}|{f"wm01_multi_material{i}":"Material" for i in range(3)}|{"wm01_multi_geometry":"Mesh","wm01_multi_prefab":"GameObject"}
    z,entries=shader(fixed_root,"wm01-multi-fixed-forward",expected,"wm01_layout1")
    passes=[p for sub in z["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==1)
    v,f=lookup(passes[0],z,entries);k=frozenset(packet["shaders"][1]["saved_keywords"]);need(k in v and k in f)
    baseline=pair(v[k]|f[k],entries,{})
    packet=load(integrated_root/"input.json");need(packet["run_id"]==run and len(packet["lanes"])==7)
    z,entries=shader(integrated_root,"wm01-integrated-original",{"wm01_integrated_shader":"Shader","wm01_integrated_material":"Material"},"wm01_integrated_shader")
    index=defaultdict(list);cache={};total=0
    for i,x in enumerate(packet["lanes"]):
        p=z["m_SubShaders"][x["subshader"]]["m_Passes"][x["local_pass"]];v,f=lookup(p,z,entries)
        def projected(table):
            out=defaultdict(set)
            for k,idx in table.items():out[ir.strip.projected(x,k)].update(idx)
            return out
        v=projected(v);f=projected(f)
        keys=sorted({tuple(sorted(a["keywords"])) for a in x["variants"]})
        want={frozenset(k) for k in keys};need(set(v)==set(f)==want and len(keys)==ir.cover.COUNTS[i])
        for j,key in enumerate(keys):
            k=frozenset(key);h=pair(v[k]|f[k],entries,cache)
            index[h].append(dict(lane=i,subshader=x["subshader"],key_ordinal=j));total+=1
    need(total==524)
    return baseline,index,total

def main():
    p=argparse.ArgumentParser()
    for n in ("baseline","observed","fixed","integrated","decoder","baseline-verify","observed-verify","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_scene_identity_verified=False,original_engine_routes_verified=False,original_payload_exported=False,XAPK=False,scope="diagnostic_slot1_view0")
    try:
        history();o["phase"]="paired_raster"
        for root,verify,arm in ((a.baseline,a.baseline_verify,"baseline"),(a.observed,a.observed_verify,"observed")):
            q=load(verify);r=load(root/"receipt.json");t=load(root/"teardown-safe.json")
            need(q["status"]=="OBSERVED_INTEGRATED_ANDROID_RASTER" and q["captures_compared"]==56 and q["slot0_unchanged"] is True)
            need(r["run_id"]==a.run_id and r["graphics_multi_threaded"] is False)
            need(t["arm"]==arm and t["layer_configuration_exact"] is True and t["process_exit_observed"] is True and t["clean_exit"] is True and t["fatal_signal_count"]==t["java_fatal_count"]==t["matched_process_records"]==0)
        need(load(a.baseline/"receipt.json")==load(a.observed/"receipt.json"))
        need((a.baseline/"direct-raster-captures.rgba").read_bytes()==(a.observed/"direct-raster-captures.rgba").read_bytes())
        for n in ("bundle","integrated-bundle","input.json"):need(sha((a.baseline/n).read_bytes())==sha((a.observed/n).read_bytes()))
        o.update(both_clean_exit=True,graphics_multi_threaded=False,layer_off_on_frames_exact=56,receipt_pair_exact=True)
        o["phase"]="trace"
        need(archive(a.baseline/"trace.tar")=={})
        from tools.white_mesh_batch.wm01_android_layer_canary import validate
        rows,total=collect(archive(a.observed/"trace.tar"),validate)
        o["all_observed_draws"]=total
        o["target_draw_counts"]={k:len(v) for k,v in rows.items()}
        o["phase"]="module_catalog"
        fixed,index,total=catalog(a.fixed,a.integrated,a.decoder,a.run_id)
        o.update(integrated_catalog_pairs=total,integrated_distinct_module_pairs=len(index))
        active={4:0,3:1}[load(a.observed/"receipt.json")["integrated_pass_count"]]
        o["phase"]="attribution"
        o.update(classify(rows,fixed,index,active))
        need(o.get("all_markers_unique") is True and o.get("fixed_pair_exact") is True and o.get("a_rollback_pair_exact") is True and o.get("integrated_pair_exact") is True)
        o.update(status="OBSERVED_DIAGNOSTIC_MODULE_PAIR",phase="complete",active_subshader=active,diagnostic_route_unique=o["route_unique"])
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="route_capture_contract" if str(e)=="route_capture_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_INTEGRATED_ROUTE_CAPTURE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_DIAGNOSTIC_MODULE_PAIR" and o.get("diagnostic_route_unique") is True else 2

class Controls(unittest.TestCase):
    def test_unique(self):
        a=("a","b");b=("c","d");q=classify({"a0":[a],"b0":[b],"a1":[a]},a,{b:[dict(lane=1,subshader=0,key_ordinal=2)]},0)
        self.assertTrue(q["fixed_pair_exact"] and q["route_unique"])
    def test_ambiguous(self):
        a=("a","b");b=("c","d");q=classify({"a0":[a],"b0":[b],"a1":[a]},a,{b:[dict(lane=1,subshader=0,key_ordinal=i) for i in range(2)]},0)
        self.assertTrue(q["integrated_pair_exact"]);self.assertFalse(q["route_unique"])
    def test_wrong_subshader(self):
        a=("a","b");b=("c","d");q=classify({"a0":[a],"b0":[b],"a1":[a]},a,{b:[dict(lane=4,subshader=1,key_ordinal=0)]},0)
        self.assertFalse(q["integrated_pair_exact"])
    def test_rollback(self):
        a=("a","b");b=("c","d");q=classify({"a0":[a],"b0":[b],"a1":[b]},a,{b:[dict(lane=1,subshader=0,key_ordinal=2)]},0)
        self.assertFalse(q["fixed_pair_exact"])
    def test_duplicate_draw(self):
        a=("a","b");q=classify({"a0":[a,a],"b0":[a],"a1":[a]},a,{},0)
        self.assertFalse(q["all_markers_unique"])
    def test_capture_error(self):
        with self.assertRaises(ValueError):collect({"capture-error":b"x"},lambda *_:None)
    def test_history(self):history()
if __name__=="__main__":raise SystemExit(main())
