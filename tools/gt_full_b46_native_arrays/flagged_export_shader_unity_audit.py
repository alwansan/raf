"""Audit actual Unity Android Vulkan combined compiler results privately.

The source-free API calibration established that a non-external Vertex
request returns both stages in a bounded snippet table. Require the exact
preprocessed diagnostic marker, byte-committed result, exactly one validated
Vertex and Fragment module, and exact source-derived location/type maps.
Do not claim whole-program equivalence, engine keyword or device parity.
"""
import argparse,hashlib,json,os,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from scripts.t3_spirv_interface_name_drift import read_reflection
from tools.gt_full_b46_native_arrays import unity_variant_api_audit as api
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
def need(b,m):
    if not b:raise ValueError(m)
def sha(data):return hashlib.sha256(data).hexdigest()
def expected_map(raw):
    need(type(raw) is dict and len(raw)<=32,"expected_interface_shape")
    out={}
    for k,t in raw.items():
        need(type(k) is str and re.fullmatch(r"0|[1-9]\d?",k) is not None and 0<=int(k)<32
             and type(t) is str and 0<len(t)<=128,"expected_interface_shape")
        out[int(k)]=t
    return out
def compare(vs,fs,expected):
    v=expected_map(expected["vertex_outputs"]);f=expected_map(expected["fragment_inputs"])
    need(all(v.get(k)==t for k,t in f.items()),"expected_pair_shape")
    c=Counter(expected_vertex_outputs=len(v),expected_fragment_inputs=len(f),
              actual_vertex_outputs=len(vs),actual_fragment_inputs=len(fs))
    for label,want,actual in (("vertex",v,vs),("fragment",f,fs)):
        c[label+"_missing_locations"]+=len(set(want)-set(actual))
        c[label+"_extra_locations"]+=len(set(actual)-set(want))
        c[label+"_type_drift"]+=sum(want[k]!=actual[k] for k in set(want)&set(actual))
        c[label+"_exact_location_types"]+=sum(want.get(k)==t for k,t in actual.items())
    pair=all(vs.get(k)==t for k,t in fs.items())
    c["actual_fragment_locations_matched"]+=sum(vs.get(k)==t for k,t in fs.items())
    if not pair:state="unity_pair_interface_unproven"
    elif vs!=v or fs!=f:state="unity_pair_compatible_source_interface_drift"
    else:state="unity_pair_exact_source_interface"
    return state,c
def inspect(raw,decoder,folder,expected):
    kind,mods=api.extract(raw)
    if kind!="bare_snippet_table" or len(mods)!=2:return "combined_format_unproven",Counter()
    interfaces={}
    for j,m in enumerate(mods):
        try:
            model=api.decode(m,decoder,folder,j)
            need(model in (0,4) and model not in interfaces,"module_model_population")
            r=read_reflection(folder/("module-%d.spv"%j))
            interfaces[model]=candidate.interface(r,"outputs" if model==0 else "inputs")
        except Exception:return "combined_module_validation_or_reflection_unproven",Counter()
    if set(interfaces)!={0,4}:return "combined_module_model_unproven",Counter()
    state,c=compare(interfaces[0],interfaces[4],expected)
    c["validated_combined_modules"]+=2
    return state,c
def partition(routes,starts):
    need(type(starts) is list and len(starts)==len(routes) and all(type(p) is int and 0<p<=n for p,n in zip(starts,routes,strict=True)),"projected_partition_shape")
    return {(j,k):"projected" if k>=starts[j] else "paired" for j,m in enumerate(routes) for k in range(m)}
def actual(a,out):
    p=json.loads((a.private/"compile-plan.json").read_text())
    r=json.loads((a.private/"gpu-result.json").read_text())
    s=json.loads(a.staging.read_text())
    need(s["phase"]=="complete" and s["private_diagnostic_shader_candidate_installed"] is True
         and s["private_unity_admission_packet_prepared"] is True
         and s["private_shader_candidate_graph_and_material_exact"] is True
         and s["source_unchanged"] is True,"staging")
    need(r["runId"]==os.environ["GT_MIP_RUN_ID"] and r["unityVersion"]=="2021.3.45f2"
         and r["guardVerified"] is True,"guard")
    flags=("vulkan","cleanup","planScope")
    need(r["phase"]=="complete" and all(r[k] is True for k in flags)
         and all(r[k]==0 for k in ("addedFiles","missingFiles","changedFiles"))
         and r["projectColorSpace"]==r["activeColorSpace"]==1,"environment")
    need(p["schema"]==1 and len(p["shaders"])==len(r["rows"])==1,"shader_population")
    seen=set();total=0;weighted=Counter();shader_states=Counter();states=Counter();counts=Counter();scope_counts=Counter();part_states={k:Counter() for k in ("paired","projected")};part_counts={k:Counter() for k in part_states};part_scope=Counter()
    with tempfile.TemporaryDirectory(prefix="gt-unity-compiled-modules-",dir=a.private) as tmp:
        folder=Path(tmp)
        for i,(item,row) in enumerate(zip(p["shaders"],r["rows"],strict=True)):
            asset=f"Assets/GTPrivateArray/{i:02d}.shader"
            need(item["asset"]==asset and row["shaderIndex"]==i and type(item["consumers"]) is int and item["consumers"]==630,"shader_identity")
            need(re.fullmatch(r"[0-9a-f]{64}",item["sha256"]) is not None and sha((a.project/asset).read_bytes())==item["sha256"],"wrapper_identity")
            need(item["fileId"]==4800000 and re.fullmatch(r"[0-9a-f]{32}",item["guid"]) is not None,"shader_identity")
            need(sha((a.project/(asset+".meta")).read_bytes())==item["metaSha256"],"same_export_meta_identity")
            out["unity_same_export_guid_and_fileid_verified"]=row["actualGuidAndFileId"] is True
            out["unity_meta_identity_verified"]=row["metaIdentity"] is True
            out["unity_import_has_error"]=row["importHasError"]
            out["unity_actual_passes"]=row["actualPasses"]
            routes=item["routes"];ex=item["expected_interfaces"]
            need(type(routes) is list and 0<len(routes)<=20 and len(ex)==len(routes)
                 and all(type(n) is int and 0<n<=1024 for n in routes)
                 and all(type(x) is list and len(x)==n for x,n in zip(ex,routes,strict=True)),"expected_route_shape")
            n=sum(routes);scope_counts.update(shaders=1,passes=len(routes),routes=n,weighted_slots=item["consumers"])
            parts=partition(routes,item["projected_starts"])
            for j,ep in enumerate(ex):
                for k,e in enumerate(ep):
                    v=expected_map(e["vertex_outputs"]);f=expected_map(e["fragment_inputs"])
                    need(all(v.get(k)==t for k,t in f.items()),"expected_pair_shape")
                    scope_counts["expected_locations"]+=len(v)+len(f)
                    part_scope[parts[j,k]+"_routes"]+=1;part_scope[parts[j,k]+"_locations"]+=len(v)+len(f)
            local=Counter();observed=row["routes"];row_ok=all(row[k] is True for k in ("identity","metaIdentity","actualGuidAndFileId","imported","serializedScope","complete")) and row["importHasError"] is False and row["actualPasses"]==len(routes)
            need(type(observed) is list and len(observed)<=n and row["visitedRoutes"]==len(observed),"observed_route_population")
            expected_keys=[(j,k) for j,m in enumerate(routes) for k in range(m)]
            for key,q in zip(expected_keys,observed):
                j,k=key;need((q["pass"],q["ordinal"])==key,"route_identity")
                need(all(type(q[z]) is bool for z in ("preprocessSuccess","markerExact","compileSuccess","errors","exception"))
                     and type(q["bytes"]) is int and 0<=q["bytes"]<=16*1024*1024,"route_result_shape")
                if not (q["preprocessSuccess"] and q["markerExact"] and q["compileSuccess"] and not q["errors"] and not q["exception"] and q["bytes"]>0):
                    local["route_compile_or_marker_unproven"]+=1;part_states[parts[key]]["route_compile_or_marker_unproven"]+=1;continue
                name=f"combined-{i:02d}-{j:02d}-{k:04d}.bin";f=a.private/name
                need(name not in seen and not f.is_symlink() and f.is_file() and f.stat().st_size==q["bytes"],"private_binary_identity")
                raw=f.read_bytes();need(sha(raw)==q["sha256"],"binary_digest")
                seen.add(name);total+=len(raw);need(total<=512*1024*1024,"binary_budget")
                state,c=inspect(raw,a.decoder,folder,ex[j][k]);local[state]+=1;counts.update(c)
                part_states[parts[key]][state]+=1;part_counts[parts[key]].update(c)
            local["route_not_visited"]+=n-len(observed)
            for key in expected_keys[len(observed):]:part_states[parts[key]]["route_not_visited"]+=1
            need(sum(local.values())==n,"route_partition")
            label="all_unity_source_interfaces_exact" if row_ok and local["unity_pair_exact_source_interface"]==n else "unity_source_interfaces_unproven"
            states.update(local);shader_states[label]+=1;weighted[label]+=item["consumers"]
    need(seen=={x.name for x in a.private.glob("combined-*.bin")},"unexpected_private_binary")
    need(scope_counts=={"shaders":1,"passes":4,"routes":41,"weighted_slots":630,"expected_locations":464}
         and part_scope=={"paired_routes":33,"paired_locations":364,"projected_routes":8,"projected_locations":100}
         and sum(part_states["paired"].values())==33 and sum(part_states["projected"].values())==8
         and sum(states.values())==41,"full_scope")
    out.update(status="OBSERVED_FLAGGED_SAME_EXPORT_SHADER_ISOLATED_UNITY_ANDROID_VULKAN",phase="complete",
        source_scope=dict(scope_counts),route_module_states={k:v for k,v in states.items() if v},
        interface_counts=dict(counts),shader_interface_states=dict(shader_states),weighted_slot_interface_states=dict(weighted),
        partition_scope=dict(part_scope),partition_module_states={k:dict(v) for k,v in part_states.items()},partition_interface_counts={k:dict(v) for k,v in part_counts.items()},
        all_diagnostic_unity_interfaces_exact=states["unity_pair_exact_source_interface"]==41 and shader_states["all_unity_source_interfaces_exact"]==1,
        all_projected_unity_interfaces_exact=part_states["projected"]["unity_pair_exact_source_interface"]==8 and shader_states["all_unity_source_interfaces_exact"]==1,
        private_binary_results_read=len(seen),private_shader_subset_only=True,source_wrapper_stage_verified=True,assets_unchanged=True,editor_vulkan=True,unity_shader_import_verified=row_ok)
class Controls(unittest.TestCase):
    def test_partition(self):
        self.assertEqual(partition([3,1],[2,1]),{(0,0):"paired",(0,1):"paired",(0,2):"projected",(1,0):"paired"})
    def test_invalid_partition(self):
        for starts in ([0,1],[4,1],[2],[True,1]):
            with self.assertRaisesRegex(ValueError,"projected_partition_shape"):partition([3,1],starts)
    def test_match(self):
        self.assertEqual(compare({0:"vec4",3:"vec4"},{3:"vec4"},{"vertex_outputs":{"0":"vec4","3":"vec4"},"fragment_inputs":{"3":"vec4"}})[0],"unity_pair_exact_source_interface")
    def test_compatible_relocated(self):
        self.assertEqual(compare({0:"vec4"},{0:"vec4"},{"vertex_outputs":{"3":"vec4"},"fragment_inputs":{"3":"vec4"}})[0],"unity_pair_compatible_source_interface_drift")
    def test_wrong_type(self):
        self.assertEqual(compare({3:"vec4"},{3:"vec2"},{"vertex_outputs":{"3":"vec4"},"fragment_inputs":{"3":"vec4"}})[0],"unity_pair_interface_unproven")
    def test_missing_unused(self):
        state,c=compare({3:"vec4"},{3:"vec4"},{"vertex_outputs":{"0":"vec4","3":"vec4"},"fragment_inputs":{"3":"vec4"}})
        self.assertEqual(state,"unity_pair_compatible_source_interface_drift");self.assertEqual(c["vertex_missing_locations"],1)
    def test_invalid_map(self):
        with self.assertRaisesRegex(ValueError,"expected_interface_shape"):expected_map({"03":"vec4"})
    def test_unknown_format(self):
        self.assertEqual(inspect(b"unknown",None,None,{})[0],"combined_format_unproven")
def main():
    p=argparse.ArgumentParser()
    for k in ("private","project","decoder","staging","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE_FLAGGED_SAME_EXPORT_SHADER_UNITY_ADMISSION",phase="start",
        original_payload_exported=False,original_runtime_keyword_selection_verified=False,whole_program_equivalence_verified=False,
        original_missing_fragment_program_recovered=False,original_stage_sharing_verified=False,
        original_shader_runtime_verified=False,private_diagnostic_selectors_only=True,same_export_rejoin=True,production=False,device=False,XAPK=False)
    try:actual(a,out)
    except Exception:out["rejection"]="private_contract_unproven"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_EXPORT_SHADER_UNITY "+json.dumps(out,sort_keys=True))
    return 0 if out["status"].startswith("OBSERVED_") else 2
if __name__=="__main__":raise SystemExit(main())
