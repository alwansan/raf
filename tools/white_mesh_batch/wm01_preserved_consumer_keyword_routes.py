"""Bounded source-only route contrast for the preserved fifth material.

The exact original class48 object and source material identities are supplied
by the independently proven source bridge. Compare paired D3D11 keys under
explicit projections, not guessed local/global semantics or Unity selection.
Only aggregate counts leave the private runner. No new providers, builds,
renderer edits, or repair admission.
"""
import argparse,hashlib,json,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_preserved_consumer_source_bridge as bridge
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as domain
from tools.white_mesh_batch import wm01_multi_keyword_cover as cover

need=tx.need;load=tx.load

def history():
    bridge.history()
    p=load(Path("clients/WHITE_MESH/actual-47992152636.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(47992152636,147226716987,"3238c7b549d106dbf44c311ffd3b9d11c6ff8a07","success",16))
    need(q["status"]=="OBSERVED_PRESERVED_CONSUMER_ORIGINAL_SOURCE_BRIDGE" and q["source_shader_trace_exact"]==5 and q["selected_original_shader_count"]==1 and q["preserved_original_shader_matches_case0"] and not q["preserved_source_keywords_match_case0"])
    need(q["matching_renderers"]==q["matching_slots"]==q["matching_mesh_renderer_export_unproved"]==3 and q["matching_mesh_renderer_export_exact"]==0 and q["exact_inventory_unchanged"] and q["source_rehash_gate_passed"])
    need(q["preserved_consumer_admitted_for_repair"] is q["full_game_fanout_verified"] is False)
    r=load(Path("clients/WHITE_MESH/actual-47978034443.json"));z=r["observation"]
    need(r["conclusion"]=="success" and r["run_id"]==47978034443 and z["source_shader_identity_exact"] and z["completed_scene_bundles"]==28)

def project(v,f,saved,scope):
    # Keys are exact paired stage permutations, values are private code and
    # parameter fingerprints. Removing the constrained axes gives the same
    # external keyword context, not a selected engine variant.
    paired=set(v)&set(f)
    need(len(saved)==2 and all(k<=scope for k in saved))
    rows=[]
    for want in saved:
        keys={k for k in paired if k&scope==want}
        env={k-scope:k for k in keys}
        need(len(env)==len(keys))
        rows.append(env)
    a,b=rows;common=set(a)&set(b);stats=Counter()
    for c in common:
        av,af=v[a[c]],f[a[c]];bv,bf=v[b[c]],f[b[c]]
        stats["vertex_code_changed"]+=av[0]!=bv[0]
        stats["fragment_code_changed"]+=af[0]!=bf[0]
        stats["vertex_parameter_changed"]+=av[1]!=bv[1]
        stats["fragment_parameter_changed"]+=af[1]!=bf[1]
        stats["both_stages_and_parameters_identical"]+=(av,af)==(bv,bf)
    return dict(case0_pairs=len(a),fifth_pairs=len(b),shared_external_contexts=len(common),case0_only_contexts=len(set(a)-set(b)),fifth_only_contexts=len(set(b)-set(a)),
        case0_orphan_vertex=sum(k&scope==saved[0] for k in set(v)-paired),fifth_orphan_vertex=sum(k&scope==saved[1] for k in set(v)-paired),
        case0_orphan_fragment=sum(k&scope==saved[0] for k in set(f)-paired),fifth_orphan_fragment=sum(k&scope==saved[1] for k in set(f)-paired),
        **{k:stats[k] for k in ("vertex_code_changed","fragment_code_changed","vertex_parameter_changed","fragment_parameter_changed","both_stages_and_parameters_identical")})

def route_measure(source,rows,*,orphan_hook=None,program_hook=None):
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
    need(len(rows)==5 and len({r[0] for r in rows})==5 and len({r[1] for r in rows})==1)
    key=rows[0][1];shader=source.obj(key,"Shader").read_typetree()
    parsed=shader["m_ParsedForm"];names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    need(len(names)==len(set(names))==len(flags)==37 and Counter(flags)=={0:27,1:10})
    all_saved=[set(r[2]) for r in rows];need(all_saved[0]!=all_saved[4])
    universe=set(names)
    saved=[frozenset(i for i,n in enumerate(names) if n in s) for s in all_saved]
    pair=[saved[0],saved[4]];union=set().union(*pair)
    tables=[records(parts) for platform,parts in decoded_platforms(shader) if platform==4];need(len(tables)==1);table=tables[0]
    private={};distinct,routes=domain.programs.gather(parsed,table,private,variants=stage_variants,permutation=variant_key,linker=linked_program)
    need(len(routes)==7 and private["multi_program_pairs"]==524)
    if program_hook is not None:program_hook(parsed,table,distinct,routes,pair)
    reports=[]
    for i,(v,f,p,ov,of) in enumerate(routes):
        def mapping(items):
            out={}
            for k,r in items.items():
                z=frozenset(domain.route.keyword_key(k,len(names)));need(z not in out)
                out[z]=(r["ident"],hashlib.sha256(table[r["parameter_index"]][1]).hexdigest())
            return out
        vv,ff=mapping(v),mapping(f)
        paired=set(vv)&set(ff);need(len(paired)==len(p)==cover.COUNTS[i] and len(set(vv)-paired)==len(ov) and len(set(ff)-paired)==len(of))
        used=set().union(*set(vv),*set(ff))
        local=union&used
        # These are two declared projections, not runtime local/global rules.
        full=project(vv,ff,pair,union)
        pass_used=project(vv,ff,[k&local for k in pair],local)
        all_projections=domain.projection(paired,set(vv),set(ff),saved,flags)
        if orphan_hook is not None:orphan_hook(i,v,f,p,ov,of,vv,ff,pair,flags,len(names))
        reports.append(dict(pass_ordinal=i,light_mode=cover.MODES[i],original_paired_keys=len(paired),orphan_vertex=len(ov),orphan_fragment=len(of),case0_fifth_saved_difference_axes_in_pass=len((pair[0]^pair[1])&used),saved_union_projection=full,pass_used_saved_projection=pass_used,all_five_raw_flag_projections=all_projections))
    return dict(source_pair_count=524,source_orphan_vertex_count=private["multi_program_orphan_vs"],source_orphan_fragment_count=private["multi_program_orphan_fs"],source_saved_keyword_counts=[len(x) for x in all_saved],source_saved_undeclared_counts=[len(x-universe) for x in all_saved],case0_fifth_saved_common=len(all_saved[0]&all_saved[4]),case0_only_saved=len(all_saved[0]-all_saved[4]),fifth_only_saved=len(all_saved[4]-all_saved[0]),source_export_saved_keyword_equality=[r[3] for r in rows],passes=reports,actual_engine_selected_route_verified=False,orphan_pairs_synthesized=False,raw_flag_scope_semantics_verified=False)

def observe(source,chosen):
    old_mat=bridge.source_material;old_trace=tx.prior.trace_targets
    rows=[];traces=[]
    def material(src,mk,tk,typed,tp):
        shader,keywords,uv=old_mat(src,mk,tk,typed,tp)
        try:export_exact=tuple(sorted(bridge.graph.keywords(typed)))==keywords
        except Exception:export_exact=None
        rows.append((mk,shader,keywords,export_exact))
        return shader,keywords,uv
    def trace(t,keys):
        result,counts=old_trace(t,keys)
        traces.append(dict(requested=len(keys),unique_physical_after_alias_rejection=len(result),classes=counts))
        return result,counts
    bridge.source_material=material;tx.prior.trace_targets=trace
    try:q=bridge.observe(source,chosen)
    finally:bridge.source_material=old_mat;tx.prior.trace_targets=old_trace
    need(q["preserved_original_shader_matches_case0"] and not q["preserved_source_keywords_match_case0"] and q["matching_renderers"]==q["matching_slots"]==3 and q["exact_inventory_unchanged"])
    need(len(traces)==1 and traces[0]["requested"]==3)
    out=route_measure(source,rows)
    out.update(renderer_trace_classification=traces[0],renderer_export_exact=q["matching_mesh_renderer_export_exact"],renderer_export_unproved=q["matching_mesh_renderer_export_unproved"],renderer_schema_unresolved=q["renderer_schema_unresolved"],same_export_inventory_unchanged=q["exact_inventory_unchanged"],preserved_consumer_admitted_for_repair=False)
    return out

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,production_modified=False,game_runtime=False,full_game_fanout_verified=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        result["phase"]="fifth_original_route_projection"
        try:captured.update(observe(src,chosen))
        except Exception as e:result["route_failure_type"]=type(e).__name__;raise
        return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("source_pair_count")==524)
        result.update(captured,status="OBSERVED_PRESERVED_CONSUMER_SOURCE_ROUTE_PROJECTION",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_PRESERVED_KEYWORD_ROUTES "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_same_context_distinct_stage_and_parameter(self):
        a=frozenset({0,2});b=frozenset({1,2});c=frozenset({0,3})
        v={a:("v",0),b:("w",0),c:("v",0)};f={a:("f",1),b:("f",2),c:("f",1)}
        q=project(v,f,[{0},{1}],{0,1})
        self.assertEqual((q["case0_pairs"],q["fifth_pairs"],q["shared_external_contexts"],q["case0_only_contexts"]),(2,1,1,1))
        self.assertEqual((q["vertex_code_changed"],q["fragment_code_changed"],q["fragment_parameter_changed"]),(1,0,1))
    def test_no_fallback_or_orphan_pairing(self):
        a=frozenset({0});b=frozenset({1})
        v={a:("v",0),b:("w",0)};f={a:("f",1)}
        q=project(v,f,[{0},{1}],{0,1})
        self.assertEqual((q["case0_pairs"],q["fifth_pairs"],q["shared_external_contexts"],q["fifth_orphan_vertex"]),(1,0,0,1))
        with self.assertRaises(ValueError):project(v,f,[{0},{1}],{0})
    def test_identical_projected_pass(self):
        a=frozenset({0,3});v={a:("v",0)};f={a:("f",1)}
        q=project(v,f,[{0},{0}],{0})
        self.assertEqual(q["both_stages_and_parameters_identical"],1)
if __name__=="__main__":raise SystemExit(main())
