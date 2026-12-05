"""Full scope/view module attribution extending the admitted WM01 scoped observer.
Publish only bounded aggregates/ordinals, never raw payloads or shader identities.
"""
import argparse,hashlib,json,re,subprocess,tarfile,unittest
from pathlib import Path
from collections import defaultdict
from tools.white_mesh_batch import wm01_integrated_route_capture as prior
need=prior.need;load=prior.load;sha=prior.sha
LIMIT=64*1024*1024
COUNTS=(6234,96480,4032)
PHASES=("a0","b0","a1")
MARKERS=tuple(f"s{s}v{v}{p}" for s in range(4) for v in range(2) for p in PHASES)
CONTEXTS=tuple((s,v,i) for s in range(4) for v in range(2) for i in (range(3) if s==3 else (s,)))
def history():
    prior.history()
    a=load(Path("clients/WHITE_MESH/actual-47512961963.json"));q=a["route"]
    need(a["run_id"]==47512961963 and a["job_id"]==145652184605 and a["head_sha"]=="44fdfab5961e4826ac02096949e284a23795a560" and a["conclusion"]=="success")
    need(q["scope"]=="diagnostic_slot1_view0" and q["status"]=="OBSERVED_DIAGNOSTIC_MODULE_PAIR" and q["diagnostic_route_unique"] is True and q["active_lane_ordinal"]==0 and q["active_key_ordinal"]==20 and q["integrated_catalog_pairs"]==524 and q["integrated_distinct_module_pairs"]==436 and q["layer_off_on_frames_exact"]==56 and q["both_clean_exit"] is True)
def archive(path):
    need(path.is_file() and 1024<=path.stat().st_size<=LIMIT and path.stat().st_size%512==0)
    with path.open("rb") as f:
        f.seek(-1024,2);need(f.read()==b"\0"*1024)
    out={};total=0
    with tarfile.open(path,"r:") as t:
        for m in t:
            name=m.name.removeprefix("./")
            if m.isdir() and name in ("","."):continue
            need(m.isfile() and not m.issym() and not m.islnk() and name not in out and re.fullmatch(r"capture-error|s[0-3]v[01](?:a0|b0|a1)-[0-9]{1,3}\.(?:json|vert\.spv|frag\.spv)",name))
            need(0<m.size<=2*1024*1024 and len(out)<769)
            total+=m.size;need(total<=LIMIT)
            f=t.extractfile(m);need(f is not None);raw=f.read(m.size+1);need(len(raw)==m.size);out[name]=raw
    return out


def collect(files,validate):
    need("capture-error" not in files)
    expected=set();rows={m:defaultdict(list) for m in MARKERS};all_draws=0;unexpected=0
    for name,raw in sorted(files.items()):
        if not name.endswith(".json"):continue
        stem=name[:-5];m=stem.split("-")[0];r=json.loads(raw)
        need(m in rows and r["schema"]==1 and r["marker"]==m and type(r["count"]) is int and type(r["instances"]) is int)
        expected.add(name);all_draws+=1
        for ext in ("vert.spv","frag.spv"):
            if stem+"."+ext in files:expected.add(stem+"."+ext)
        if r["kind"]!="draw_indexed" or r["count"] not in COUNTS:continue
        slot=COUNTS.index(r["count"])
        scope=int(m[1])
        if (scope!=3 and scope!=slot) or r["instances"]!=1:
            unexpected+=1;continue
        need(r["complete"] is True and r["dynamic_vertex"] is False and r["vertex_entry"] and r["fragment_entry"])
        v=files[stem+".vert.spv"];f=files[stem+".frag.spv"];validate(v,0);validate(f,4)
        rows[m][slot].append((sha(v),sha(f)))
    need(set(files)==expected and all_draws<=256)
    return rows,all_draws,unexpected

def classify(rows,baseline,index,active):
    result=[];pairs={}
    for scope,view,slot in CONTEXTS:
        arms=[rows.get(f"s{scope}v{view}{p}",{}).get(slot,[]) for p in PHASES]
        counts=[len(a) for a in arms]
        row=dict(scope=scope,view=view,slot=slot,target_draw_counts=counts,target_index_count=COUNTS[slot],all_markers_unique=counts==[1,1,1])
        if row["all_markers_unique"]:
            a,b,c=(x[0] for x in arms);pairs[scope,view,slot]=(a,b,c)
            row.update(a_rollback_pair_exact=a==c,fixed_pair_exact=a==baseline[slot] and c==baseline[slot],b_pair_differs_from_fixed=b!=a)
            if slot==0:
                row["untouched_slot0_pair_exact"]=a==b==c==baseline[slot]
            else:
                matches=index.get(b,[]);eligible=[x for x in matches if x["subshader"]==active]
                row.update(integrated_exact_pair_candidates=len(matches),active_subshader_candidates=len(eligible),integrated_pair_exact=bool(eligible),route_unique=len(eligible)==1)
                if len(eligible)==1:row.update(active_lane_ordinal=eligible[0]["lane"],active_key_ordinal=eligible[0]["key_ordinal"])
        result.append(row)
    comparisons=[]
    for view in range(2):
        for slot in range(3):
            a=pairs.get((slot,view,slot));b=pairs.get((3,view,slot))
            comparisons.append(dict(view=view,slot=slot,comparable=a is not None and b is not None,all_three_pairs_exact=a is not None and b is not None and a==b))
    return dict(rows=result,contexts=len(result),expected_target_draws=3*len(result),
                observed_target_draws=sum(sum(r["target_draw_counts"]) for r in result),
                complete_contexts=sum(r["all_markers_unique"] for r in result),
                fixed_exact_contexts=sum(r.get("fixed_pair_exact") is True for r in result),
                rollback_exact_contexts=sum(r.get("a_rollback_pair_exact") is True for r in result),
                untouched_slot0_exact_contexts=sum(r.get("untouched_slot0_pair_exact") is True for r in result),
                integrated_exact_contexts=sum(r.get("integrated_pair_exact") is True for r in result),
                integrated_unique_contexts=sum(r.get("route_unique") is True for r in result),
                isolated_full_comparisons=comparisons,isolated_full_exact_contexts=sum(x["all_three_pairs_exact"] for x in comparisons))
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
    baseline={}
    for slot in range(3):
        z,entries=shader(fixed_root,"wm01-multi-fixed-forward",expected,"wm01_layout"+str(slot))
        passes=[p for sub in z["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==1)
        v,f=lookup(passes[0],z,entries);k=frozenset(packet["shaders"][slot]["saved_keywords"]);need(k in v and k in f)
        baseline[slot]=pair(v[k]|f[k],entries,{})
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
    o=dict(status="INCONCLUSIVE",phase="history",original_game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_scene_identity_verified=False,original_engine_routes_verified=False,original_payload_exported=False,XAPK=False,scope="all_diagnostic_slots_full_renderer_two_views")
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
        o["phase"]="trace";need(archive(a.baseline/"trace.tar")=={})
        from tools.white_mesh_batch.wm01_android_layer_canary import validate
        rows,total,unexpected=collect(archive(a.observed/"trace.tar"),validate)
        o.update(all_observed_draws=total,unexpected_target_draws=unexpected,markers_with_target_draws=sum(bool(v) for v in rows.values()))
        o["phase"]="module_catalog"
        fixed,index,total=catalog(a.fixed,a.integrated,a.decoder,a.run_id)
        o.update(integrated_catalog_pairs=total,integrated_distinct_module_pairs=len(index))
        active={4:0,3:1}[load(a.observed/"receipt.json")["integrated_pass_count"]]
        o["phase"]="attribution";o.update(classify(rows,fixed,index,active))
        need(o["unexpected_target_draws"]==0 and o["complete_contexts"]==o["fixed_exact_contexts"]==o["rollback_exact_contexts"]==12 and o["untouched_slot0_exact_contexts"]==4 and o["integrated_exact_contexts"]==8)
        o.update(status="OBSERVED_FULL_DIAGNOSTIC_MODULE_PAIRS",phase="complete",active_subshader=active,diagnostic_routes_all_unique=o["integrated_unique_contexts"]==8)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="route_capture_contract" if str(e)=="route_capture_contract" else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_FULL_ROUTE_CAPTURE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_FULL_DIAGNOSTIC_MODULE_PAIRS" else 2

class Controls(unittest.TestCase):
    def fixture(self):
        fixed={i:(f"a{i}",f"b{i}") for i in range(3)};index={("c1","d1"):[dict(lane=0,subshader=0,key_ordinal=20)],("c2","d2"):[dict(lane=0,subshader=0,key_ordinal=21)]}
        rows={m:defaultdict(list) for m in MARKERS}
        for scope,view,slot in CONTEXTS:
            a=fixed[slot];b=a if slot==0 else (f"c{slot}",f"d{slot}")
            for p,x in zip(PHASES,(a,b,a),strict=True):rows[f"s{scope}v{view}{p}"][slot].append(x)
        return rows,fixed,index
    def test_complete(self):
        q=classify(*self.fixture(),0);self.assertEqual((q["complete_contexts"],q["fixed_exact_contexts"],q["rollback_exact_contexts"],q["untouched_slot0_exact_contexts"],q["integrated_exact_contexts"],q["integrated_unique_contexts"],q["isolated_full_exact_contexts"],q["observed_target_draws"]),(12,12,12,4,8,8,6,36))
    def test_ambiguous(self):
        rows,fixed,index=self.fixture();index["c1","d1"].append(dict(lane=1,subshader=0,key_ordinal=5));q=classify(rows,fixed,index,0)
        self.assertEqual((q["integrated_exact_contexts"],q["integrated_unique_contexts"]),(8,4))
    def test_wrong_subshader(self):
        rows,fixed,index=self.fixture();index["c2","d2"][0]["subshader"]=1;q=classify(rows,fixed,index,0);self.assertEqual(q["integrated_exact_contexts"],4)
    def test_missing(self):
        rows,fixed,index=self.fixture();rows["s3v1b0"][2]=[];q=classify(rows,fixed,index,0);self.assertEqual(q["complete_contexts"],11)
    def test_rollback(self):
        rows,fixed,index=self.fixture();rows["s3v1a1"][2]=[("c2","d2")];q=classify(rows,fixed,index,0);self.assertEqual(q["rollback_exact_contexts"],11)
    def test_untouched_control(self):
        rows,fixed,index=self.fixture();rows["s0v0b0"][0]=[("x","y")];q=classify(rows,fixed,index,0);self.assertEqual(q["untouched_slot0_exact_contexts"],3)
    def test_cross_scope(self):
        rows,fixed,index=self.fixture();rows["s3v1b0"][1]=[("c2","d2")];q=classify(rows,fixed,index,0);self.assertEqual(q["isolated_full_exact_contexts"],5)
    def test_unexpected_slot(self):
        r=dict(schema=1,marker="s0v0a0",kind="draw_indexed",count=COUNTS[1],instances=1)
        _,_,unexpected=collect({"s0v0a0-0.json":json.dumps(r).encode()},lambda *_:None);self.assertEqual(unexpected,1)
    def test_capture_error(self):
        with self.assertRaises(ValueError):collect({"capture-error":b"x"},lambda *_:None)
    def test_history(self):history()
if __name__=="__main__":raise SystemExit(main())
