"""Offline combined-stage validation of forty source-qualified witnesses.

Keep the 524 original exact-key pairs separate and immutable. The additional
40 routes are diagnostic candidates only, not proven original engine routes.
No Unity shader asset, installation, material rewrite or game execution.
"""
import argparse,functools,json,unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_preserved_consumer_interface as interface
from tools.white_mesh_batch import wm01_preserved_consumer_stage_gap as gap
from tools.white_mesh_batch import wm01_direct_multi_pair_compose as compose
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as domain
from tools.white_mesh_batch import wm01_multi_keyword_cover as cover

need=tx.need;load=tx.load

def history():
    interface.history()
    p=load(Path("clients/WHITE_MESH/actual-47996112601.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==(47996112601,147239735480,"2c9174af147977f5436faeef3fe972417c78bddb","success",17,51))
    need(q["status"]=="OBSERVED_PRESERVED_CONSUMER_OFFLINE_INTERFACE_CENSUS" and q["all_offline_witness_interfaces_compatible"] and q["original_non_system_signature_exact"]==q["witness_count"]==40)
    need(q["distinct_programs_observed"]==q["distinct_programs_translated"]==50 and q["parameter_blobs_observed"]==q["parameter_blobs_decoded"]==36 and not q["parameter_decode_failures"])
    need(q["stages"]["counts"]["observed"]==q["stages"]["counts"]["accepted"]==q["stages"]["counts"]["resource_binding_exact"]==q["stages"]["counts"]["named_cb_offsets_exact"]==80 and q["stages"]["counts"]["vertex_semantics_exact"]==40)
    need(q["witnesses"]["counts"]["observed"]==q["witnesses"]["counts"]["accepted"]==q["witnesses"]["counts"]["vulkan_locations_exact"]==q["witnesses"]["counts"]["shared_uniform_layout_compatible"]==40)
    need(not q["stages"]["failures"] and not q["witnesses"]["failures"] and q["renderer_edges_exact"]==3 and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need(q["unity_shader_composed"] is q["orphan_pairs_installed"] is q["actual_engine_selected_route_verified"] is q["preserved_consumer_admitted_for_repair"] is False)

def extension(old,new,vertex,fragment,axis,flags):
    old=set(map(frozenset,old));new=set(map(frozenset,new));vertex=set(map(frozenset,vertex));fragment=set(map(frozenset,fragment))
    need(old and old==vertex&fragment and not old&new)
    need(new<=fragment-vertex and all(axis in k and k-{axis} in old for k in new))
    need(not any(axis in k for k in vertex))
    groups,fixed,superset=cover.plan(old|new,flags)
    need(old|new<=superset)
    projected={k-fixed for k in old|new}
    need(len(projected)==len(old)+len(new))
    extras=superset-(old|new)
    return dict(original_pairs=len(old),added_diagnostic_keys=len(new),combined_catalog_keys=len(projected),key_collisions=0,original_keys_preserved=True,minimum_declaration_cover=len(superset),unassigned_cover_keys=len(extras),unassigned_fragment_only=len(extras&(fragment-vertex)),unassigned_vertex_only=len(extras&(vertex-fragment)),unassigned_neither_stage=len(extras-(vertex|fragment)),fixed_axes=len(fixed),variable_axes=sum(len(g) for g,_,_ in groups))

def exact_combined(r):
    fields=("accepted","merged_layouts","combined_hlsl","vertex_compiled","fragment_compiled","vertex_valid","fragment_valid","vertex_resource_names_types_exact","fragment_resource_names_types_exact","vertex_io_locations_exact","fragment_io_locations_exact","combined_pair_varying_locations_compatible","pinned_attribute_population_preserved")
    return all(r.get(k) is True for k in fields)

def combined(parsed,rows,saved,tasks,pairs,stages,checks,dirs,bound,root):
    need(len(tasks)==len(stages)==80 and len(pairs)==len(checks)==40 and all(r["accepted"] for r in stages+checks))
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"];a,b=map(frozenset,saved);need(a<b and len(b-a)==1)
    axis=next(iter(b-a));plans=[]
    for pi,(v,f,p,ov,of) in enumerate(rows):
        conv=lambda keys:{frozenset(domain.route.keyword_key(k,len(names))) for k in keys}
        keys=interface.select_witnesses(v,f,p,saved,len(names))
        q=extension(conv(p),conv([fk for vk,fk in keys]),conv(v),conv(f),axis,flags)
        need(q["original_pairs"]==cover.COUNTS[pi] and q["added_diagnostic_keys"]==gap.EXPECTED[pi])
        plans.append(dict(pass_ordinal=pi,**q))
    need(sum(q["combined_catalog_keys"] for q in plans)==564)
    entries=[]
    for pi,a,b,vn,fn in pairs:
        need(tasks[vn][2]==1 and tasks[fn][2]==0 and stages[vn]["number"]==vn and stages[fn]["number"]==fn)
        entries.append((pi,a,b,stages[vn],stages[fn]))
    output=root/"diagnostic-composed";output.mkdir(mode=0o700)
    def worker(task):
        return compose.combined_pair(task,dirs,bound,output,pinned_varyings=True,stage_guard_probe=True)
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(worker,enumerate(entries)))
    need(len(results)==40)
    per=[]
    for pi in range(7):
        rs=[q for q in results if q["pass_ordinal"]==pi]
        need(len(rs)==gap.EXPECTED[pi])
        per.append(dict(pass_ordinal=pi,compiled_census=compose.summarize(rs),fully_exact_combined=sum(exact_combined(r) for r in rs)))
    return dict(diagnostic_candidate_keys=40,original_exact_pair_keys=524,combined_catalog_keys=564,pass_catalogs=plans,combined_compile_census=compose.summarize(results),fully_exact_combined=sum(exact_combined(r) for r in results),by_pass=per,all_combined_interfaces_and_resources_exact=all(exact_combined(r) for r in results),original_pairs_rebuilt_or_modified=False,actual_engine_selected_route_verified=False,unity_shader_built=False,orphan_pairs_installed=False,preserved_consumer_admitted_for_repair=False)

def observe(source,chosen):
    old=interface.verify_interfaces;measured={}
    def capture(*args):measured.update(combined(*args))
    interface.verify_interfaces=functools.partial(old,compose_hook=capture)
    try:q=interface.observe(source,chosen)
    finally:interface.verify_interfaces=old
    need(q["all_offline_witness_interfaces_compatible"] and q["renderer_edges_exact"]==3 and q["inventory_unchanged"] and measured.get("diagnostic_candidate_keys")==40)
    measured.update(renderer_edges_exact=3,inventory_unchanged=True,independent_interfaces_reproduced=True)
    return measured

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,production_modified=False,game_runtime=False,full_game_fanout_verified=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        result["phase"]="fifth_offline_combined_stage_census"
        try:captured.update(observe(src,chosen))
        except Exception as e:result["compose_failure_type"]=type(e).__name__;raise
        return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True)
        result.update(captured,status="OBSERVED_PRESERVED_CONSUMER_OFFLINE_COMPOSITION",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_PRESERVED_OFFLINE_COMPOSITION "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_additive_cover_without_fallback(self):
        a=frozenset({0});b=frozenset({0,1});c=frozenset({0,2})
        r=extension({a},{b},{a},{a,b,c},1,[0,0,0])
        self.assertEqual((r["original_pairs"],r["added_diagnostic_keys"],r["combined_catalog_keys"],r["key_collisions"]),(1,1,2,0))
        for new,v,f in (({a},{a},{a,b}),({b},{a,b},{a,b}),({c},{a},{a,c})):
            with self.assertRaises(ValueError):extension({a},new,v,f,1,[0,0,0])
    def test_compiled_does_not_mean_exact(self):
        self.assertFalse(exact_combined(dict(accepted=True,vertex_compiled=True,fragment_compiled=True)))
if __name__=="__main__":raise SystemExit(main())
