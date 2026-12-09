"""Offline interface/parameter evidence for 40 fifth-material stage witnesses.

Reproduce the proven single-axis projection, retain the exact source programs,
independently validate their interfaces and resource layouts. Do not install,
claim original engine stage selection, or construct a new Unity shader.
"""
import argparse,functools,json,tempfile,unittest
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_preserved_consumer_keyword_routes as routes
from tools.white_mesh_batch import wm01_preserved_consumer_stage_gap as gap
from tools.white_mesh_batch import wm01_direct_multi_parameters as param
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as domain

need=tx.need;load=tx.load

def history():
    gap.history();param.history()
    p=load(Path("clients/WHITE_MESH/actual-47994788610.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==(47994788610,147235421010,"5c75766536c5ec03f00f67419606bef70e1ba2b2","success",16,49))
    need(q["status"]=="OBSERVED_PRESERVED_CONSUMER_STAGE_GAP_AND_RENDERER_DOCUMENTS" and q["source_pair_count"]==524 and q["orphan_fragment_count"]==40 and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need(q["renderer"]["matching_mesh_renderer_export_exact"]==q["renderer"]["matching_mesh_renderer_export_slots_exact"]==3 and q["renderer"]["matching_mesh_renderer_export_unproved"]==0)
    for i,r in enumerate(q["orphan_fragment_witnesses"]):
        n=gap.EXPECTED[i]
        need(r["pass_ordinal"]==i and all(r[k]==n for k in ("fifth_orphan_fragment_count","one_axis_removed_vertex_exists","reduced_vertex_is_already_paired","same_bucket_and_nonkeyword_metadata_witnesses")))
        need(all(r[k]==0 for k in ("vertex_keys_containing_extra_axis","fragment_code_already_in_paired_population","no_vertex_after_one_axis_removal","same_context_fragment_code_equal")))
    need(q["preserved_consumer_admitted_for_repair"] is q["actual_stage_interface_compatibility_verified"] is q["actual_engine_selected_route_verified"] is q["orphan_pairs_synthesized"] is False)

def select_witnesses(v,f,paired,sets,name_count):
    a,b=map(frozenset,sets);need(a<b and len(b-a)==1)
    axis=next(iter(b-a))
    def index(rows):
        d={}
        for key in rows:
            k=frozenset(domain.route.keyword_key(key,name_count));need(k not in d);d[k]=key
        return d
    vi,fi=index(v),index(f)
    need(set(vi)&set(fi)=={frozenset(domain.route.keyword_key(k,name_count)) for k in paired})
    need(not any(axis in k for k in vi))
    out=[]
    for k in sorted(set(fi)-set(vi),key=lambda x:tuple(sorted(x))):
        if not b<=k:continue
        reduced=k-{axis}
        need(reduced in vi and reduced in fi)
        vk,fk=vi[reduced],fi[k]
        need(vk in paired and fk not in paired and vk[0]==fk[0])
        need(tuple((n,x) for n,x in vk[1] if n!="m_KeywordIndices")==tuple((n,x) for n,x in fk[1] if n!="m_KeywordIndices"))
        out.append((vk,fk))
    return out

def verify_interfaces(parsed,table,distinct,rows,saved,*,compose_hook=None,witness_plan=None,result_hook=None):
    from scripts.w1_recover_graphics_programs import translate
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    from scripts.gt_original_921_semantics import verify_varyings
    from scripts.gt_original_921_shaderlab import paired_uniform_layouts
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    need(len(passes)==len(rows)==7)
    tasks=[];pairs=[];ids=set();indices=set()
    if witness_plan is not None:
        need(set(witness_plan)<=set(range(7)))
        need(compose_hook is None or callable(compose_hook))
        need(0<sum(map(len,witness_plan.values()))<=160)
    for pi,(v,f,p,ov,of) in enumerate(rows):
        if witness_plan is None:
            witnesses=select_witnesses(v,f,p,saved,len(parsed["m_KeywordNames"]))
            need(len(witnesses)==gap.EXPECTED[pi])
        else:
            witnesses=sorted(witness_plan.get(pi,()))
            need(len(witnesses)==len(set(witnesses)) and all(vk in v and fk in f for vk,fk in witnesses))
        for vk,fk in witnesses:
            a,b=v[vk],f[fk];vn=len(tasks)
            for stage,key,r in ((1,vk,a),(0,fk,b)):
                need(r["ident"][0]==stage and r["ident"] in distinct)
                tasks.append((len(tasks),pi,stage,key,r,passes[pi]))
                ids.add(r["ident"]);indices.add(r["parameter_index"])
            pairs.append((pi,a,b,vn,vn+1))
    total=40 if witness_plan is None else sum(map(len,witness_plan.values()))
    need(len(tasks)==2*total and len(pairs)==total)
    original=[]
    for pi,a,b,vn,fn in pairs:
        try:
            n=verify_varyings(distinct[a["ident"]],distinct[b["ident"]])
            original.append(dict(pass_ordinal=pi,exact=True,varying_count=n))
        except Exception as e:original.append(dict(pass_ordinal=pi,exact=False,reason=param.reason(e)))
    with tempfile.TemporaryDirectory(prefix="wm01-fifth-interface-") as tmp:
        root=Path(tmp);programs=root/"programs";programs.mkdir(mode=0o700)
        dirs={ident:programs/f"stage-{i:03d}" for i,ident in enumerate(sorted(ids))}
        def translation(ident):
            try:
                _,flags=domain.programs.translate_one((ident,distinct[ident]),dirs[ident],translate)
                return ident,all(flags)
            except Exception:return ident,False
        with ThreadPoolExecutor(max_workers=4) as pool:translated=dict(pool.map(translation,sorted(ids)))
        layouts={};decode_fail=Counter()
        for i in sorted(indices):
            try:
                x={};parse_parameter_blob(table[i][1],private_layout=x);layouts[i]=x
            except Exception as e:decode_fail[param.reason(e)]+=1
        bound=root/"bound";bound.mkdir(mode=0o700)
        def bind(t):
            n,pi,stage,k,r,p=t
            if not translated[r["ident"]]:
                return dict(number=n,pass_ordinal=pi,stage=stage,accepted=False,failure_phase="translate",failure_reason="translation_unproved")
            return param.stage_result(t,layouts,dirs,bound)
        with ThreadPoolExecutor(max_workers=4) as pool:stage_results=list(pool.map(bind,tasks))
        def compare(item):
            i,(pi,a,b,vn,fn)=item;vr=stage_results[vn];fr=stage_results[fn]
            q=dict(pass_ordinal=pi,original_signature_exact=original[i]["exact"],bound_stages_admitted=vr["accepted"] and fr["accepted"],vulkan_locations_exact=False,shared_uniform_layout_compatible=False,accepted=False)
            if not q["original_signature_exact"]:
                q.update(failure_phase="original_signature",failure_reason=original[i]["reason"]);return q
            if not q["bound_stages_admitted"]:
                q.update(failure_phase="bound_stages",failure_reason="stage_unproved");return q
            r=param.pair_result(a,b,vr,fr,dirs,bound)
            q["vulkan_locations_exact"]=r["vulkan_locations_exact"]
            if not r["accepted"]:
                q.update(failure_phase=r["failure_phase"],failure_reason=r["failure_reason"]);return q
            try:
                paired_uniform_layouts([vr,fr]);q["shared_uniform_layout_compatible"]=True;q["accepted"]=True
            except Exception as e:
                safe={"original_921_incompatible_shared_uniform_block","original_921_conflicting_shared_uniform_member"}
                q.update(failure_phase="shared_uniform_layout",failure_reason=str(e) if str(e) in safe else param.reason(e))
            return q
        with ThreadPoolExecutor(max_workers=4) as pool:checks=list(pool.map(compare,enumerate(pairs)))
        if compose_hook is not None:compose_hook(parsed,rows,saved,tasks,pairs,stage_results,checks,dirs,bound,root)
    need(len(checks)==total and len(stage_results)==2*total)
    if result_hook is not None:result_hook(tasks,pairs,checks)
    sf=("parameter_decoded","resource_binding_exact","named_cb_offsets_exact","vertex_semantics_exact","accepted")
    pf=("original_signature_exact","bound_stages_admitted","vulkan_locations_exact","shared_uniform_layout_compatible","accepted")
    by_pass=[dict(pass_ordinal=i,stages=param.tally([r for r in stage_results if r["pass_ordinal"]==i],sf),witnesses=param.tally([r for r in checks if r["pass_ordinal"]==i],pf)) for i in range(7)]
    return dict(witness_count=total,original_non_system_signature_exact=sum(r["exact"] for r in original),distinct_programs_observed=len(ids),distinct_programs_translated=sum(translated.values()),parameter_blobs_observed=len(indices),parameter_blobs_decoded=len(layouts),parameter_decode_failures=dict(decode_fail),stages=param.tally(stage_results,sf),witnesses=param.tally(checks,pf),by_pass=by_pass,all_offline_witness_interfaces_compatible=all(r["accepted"] for r in checks),actual_engine_selected_route_verified=False,unity_shader_composed=False,orphan_pairs_installed=False,preserved_consumer_admitted_for_repair=False)

def observe(source,chosen):
    old=routes.route_measure;result={}
    def capture(*args):result.update(verify_interfaces(*args))
    routes.route_measure=functools.partial(old,program_hook=capture)
    try:q=gap.observe(source,chosen)
    finally:routes.route_measure=old
    need(result.get("witness_count")==40 and q["renderer"]["matching_mesh_renderer_export_exact"]==3 and q["inventory_unchanged"])
    result.update(renderer_edges_exact=3,inventory_unchanged=True)
    return result

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,production_modified=False,game_runtime=False,full_game_fanout_verified=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        result["phase"]="fifth_offline_interfaces"
        try:captured.update(observe(src,chosen))
        except Exception as e:result["interface_failure_type"]=type(e).__name__;raise
        return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True)
        result.update(captured,status="OBSERVED_PRESERVED_CONSUMER_OFFLINE_INTERFACE_CENSUS",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_PRESERVED_OFFLINE_INTERFACES "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_witness_strict_single_axis(self):
        def k(ids,b=0,other="0"):return b,(("m_KeywordIndices",json.dumps(ids)),("m_Test",other))
        a=k([0,2]);b=k([0,1,2]);v={a:0};f={a:0,b:0}
        self.assertEqual(select_witnesses(v,f,{a},[{0},{0,1}],3),[(a,b)])
        for wrong in (k([0,1,2],1),k([0,1,2],0,"1")):
            with self.assertRaises(ValueError):select_witnesses(v,{a:0,wrong:0},{a},[{0},{0,1}],3)
        with self.assertRaises(ValueError):select_witnesses({a:0,b:0},f,{a,b},[{0},{0,1}],3)
        with self.assertRaises(ValueError):select_witnesses(v,{b:0},set(),[{0},{0,1}],3)
if __name__=="__main__":raise SystemExit(main())
