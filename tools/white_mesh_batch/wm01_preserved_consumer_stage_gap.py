"""Measure fifth-consumer stage gaps and actual bounded renderer documents.

No orphan program is paired, rebuilt or installed. A vertex stage whose key
matches after removing exactly one saved keyword is a source witness, NOT
evidence of engine stage selection or compatible shader execution.
"""
import argparse,functools,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_preserved_consumer_source_bridge as bridge
from tools.white_mesh_batch import wm01_preserved_consumer_keyword_routes as prior
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as domain

need=tx.need;load=tx.load
EXPECTED=[16,0,0,16,8,0,0]

def history():
    prior.history()
    p=load(Path("clients/WHITE_MESH/actual-47993465360.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==(47993465360,147231025531,"21ae90141c08d50d2baa1f010cb0a901a9b455e4","success",16,45))
    need(q["status"]=="OBSERVED_PRESERVED_CONSUMER_SOURCE_ROUTE_PROJECTION" and q["source_pair_count"]==524 and q["source_saved_keyword_counts"]==[2,2,2,2,3] and q["source_saved_undeclared_counts"]==[0]*5 and q["source_export_saved_keyword_equality"]==[True]*5)
    need(q["case0_only_saved"]==0 and q["fifth_only_saved"]==1 and q["case0_fifth_saved_common"]==2)
    need([r["pass_used_saved_projection"]["fifth_orphan_fragment"] for r in q["passes"]]==EXPECTED)
    need([r["pass_used_saved_projection"]["fifth_pairs"] for r in q["passes"]]==[0,39,16,0,0,30,8])
    need(q["renderer_trace_classification"]["unique_physical_after_alias_rejection"]==3 and q["renderer_export_exact"]==0 and q["renderer_export_unproved"]==3 and q["same_export_inventory_unchanged"])
    need(q["actual_engine_selected_route_verified"] is q["orphan_pairs_synthesized"] is q["preserved_consumer_admitted_for_repair"] is False)

def projected_stage_gap(vv,ff,pair):
    a,b=map(frozenset,pair);need(a<b and len(b-a)==1)
    axis=next(iter(b-a));paired=set(vv)&set(ff)
    orphans={k for k in set(ff)-paired if k&b==b}
    stats=Counter();witness=[]
    paired_f={ff[k] for k in paired};paired_code={x[0] for x in paired_f}
    for k in orphans:
        reduced=k-{axis}
        stats["fragment_code_already_in_paired_population"]+=ff[k][0] in paired_code
        stats["fragment_code_and_parameters_already_paired"]+=ff[k] in paired_f
        if reduced not in vv:
            stats["no_vertex_after_one_axis_removal"]+=1;continue
        witness.append((k,reduced))
        stats["one_axis_removed_vertex_exists"]+=1
        stats["reduced_vertex_is_already_paired"]+=reduced in paired
        stats["reduced_vertex_is_orphan"]+=reduced not in paired
        if reduced in ff:
            stats["same_context_reduced_fragment_exists"]+=1
            stats["same_context_fragment_code_equal"]+=ff[k][0]==ff[reduced][0]
            stats["same_context_fragment_parameters_equal"]+=ff[k][1]==ff[reduced][1]
            stats["same_context_fragment_code_and_parameters_equal"]+=ff[k]==ff[reduced]
    need(stats["one_axis_removed_vertex_exists"]+stats["no_vertex_after_one_axis_removal"]==len(orphans))
    fields=("one_axis_removed_vertex_exists","no_vertex_after_one_axis_removal","reduced_vertex_is_already_paired","reduced_vertex_is_orphan","fragment_code_already_in_paired_population","fragment_code_and_parameters_already_paired","same_context_reduced_fragment_exists","same_context_fragment_code_equal","same_context_fragment_parameters_equal","same_context_fragment_code_and_parameters_equal")
    return dict(fifth_orphan_fragment_count=len(orphans),vertex_keys_containing_extra_axis=sum(axis in k for k in vv),fragment_keys_containing_extra_axis=sum(axis in k for k in ff),**{k:stats[k] for k in fields}),witness

def pass_gap(i,v,f,p,ov,of,vv,ff,pair,flags,name_count):
    r,w=projected_stage_gap(vv,ff,pair)
    need(r["fifth_orphan_fragment_count"]==EXPECTED[i])
    axis=next(iter(pair[1]-pair[0]))
    def raw_index(rows):
        out={}
        for k in rows:
            z=frozenset(domain.route.keyword_key(k,name_count));need(z not in out);out[z]=k
        return out
    vi,fi=raw_index(v),raw_index(f)
    bucket=other=both=0
    for fk,vk in w:
        a,b=vi[vk],fi[fk]
        same_bucket=a[0]==b[0]
        same_other=tuple((k,x) for k,x in a[1] if k!="m_KeywordIndices")==tuple((k,x) for k,x in b[1] if k!="m_KeywordIndices")
        bucket+=same_bucket;other+=same_other;both+=same_bucket and same_other
    r.update(pass_ordinal=i,extra_saved_raw_flag=flags[axis],same_serialized_bucket_witnesses=bucket,same_nonkeyword_metadata_witnesses=other,same_bucket_and_nonkeyword_metadata_witnesses=both)
    return r

def slot_class(doc,slots,owner,export_ptr):
    if doc is None:return "document_missing"
    if doc[0]!=23:return "wrong_document_class"
    body=doc[1]
    if type(body) is not dict or type(body.get("m_Materials")) is not list:return "material_array_unproved"
    refs=body["m_Materials"]
    if not slots or not all(type(i) is int and 0<=i<len(refs) for i in slots):return "slot_index_unproved"
    want=(export_ptr[0],export_ptr[1],str(export_ptr[2]))
    results=[tx.join.compare_pointer(refs[i],owner,want) for i in slots]
    if all(x=="exact_physical_reference" for x in results):return "exact"
    if "physical_reference_mismatch" in results:return "physical_pointer_mismatch"
    return "pointer_unproved"

def inspect(project,matches,rt,export_ptr,*,expected_count=3):
    # Use the earlier scene-specific, complete-file SHA-pinned reader, with
    # no changes to the global 128 MiB file limit or source/export inventory.
    need(1<=expected_count<=3 and len(matches)==len(rt)==len({x[0] for x in matches})==expected_count)
    ix=tx.resources.file_index(project,{v[0] for v in rt.values()})
    want=defaultdict(set);stats=Counter();docs={};blocked={};scene_bytes=0
    for k,slots in matches:
        target=rt.get(k)
        if target is not None and target[0] in ix:want[target[0]].add(target[1])
    for guid,fids in want.items():
        path=ix[guid][0]
        try:
            if path.suffix.lower()==".unity":
                stats["scene_files_requested"]+=1
                n=path.stat().st_size
                stats["scene_files_over_legacy_128mib_limit"]+=n>tx.fanout.MAX_FILE
                if n>tx.join.LIMIT:blocked[guid]="scene_over_bounded_cap";continue
                reader,size=tx.join.safe_scene_reader(path);scene_bytes+=size;need(scene_bytes<=1024**3)
                def read(p,limit):
                    need(p.absolute()==path.absolute());return reader(p,limit)
                part=bridge.graph.actual_docs(project,{guid:fids},scene_snapshot=read)
                stats["scene_files_read_complete"]+=1
            else:
                stats["non_scene_files_requested"]+=1
                part=bridge.graph.actual_docs(project,{guid:fids})
                stats["non_scene_files_read_complete"]+=1
            need(set(part)<={(guid,i) for i in fids})
            docs.update(part)
        except Exception as e:
            blocked[guid]="document_read_"+type(e).__name__ if type(e).__name__ in ("ValueError","KeyError","TypeError","OSError","UnicodeDecodeError","MemoryError") else "document_read_other"
    counts=Counter()
    for k,slots in matches:
        target=rt.get(k)
        if target is None:cls="trace_missing"
        elif target[0] not in ix:cls="physical_meta_missing"
        elif target[0] in blocked:cls=blocked[target[0]]
        else:cls=slot_class(docs.get(target),slots,target[0],export_ptr)
        counts[cls]+=1
        if cls=="exact":stats["exact_slots"]+=len(slots)
    need(sum(counts.values())==expected_count)
    return dict(matching_mesh_renderer_export_exact=counts["exact"],matching_mesh_renderer_export_slots_exact=stats["exact_slots"],matching_mesh_renderer_export_unproved=expected_count-counts["exact"],renderer_document_classifications=dict(counts),same_export_documents_read=len(docs),complete_scene_bytes_read=scene_bytes,scene_files_requested=stats["scene_files_requested"],scene_files_read_complete=stats["scene_files_read_complete"],scene_files_over_legacy_128mib_limit=stats["scene_files_over_legacy_128mib_limit"],non_scene_files_requested=stats["non_scene_files_requested"],non_scene_files_read_complete=stats["non_scene_files_read_complete"])

def observe(source,chosen):
    old_renderer=bridge.renderer_census;old_route=prior.route_measure
    renderer=[];passes=[]
    def inspection(*args):
        q=inspect(*args);renderer.append(q);return q
    def capture(*args):passes.append(pass_gap(*args))
    bridge.renderer_census=functools.partial(old_renderer,inspection_hook=inspection)
    prior.route_measure=functools.partial(old_route,orphan_hook=capture)
    try:q=prior.observe(source,chosen)
    finally:bridge.renderer_census=old_renderer;prior.route_measure=old_route
    need(len(renderer)==1 and len(passes)==7 and q["same_export_inventory_unchanged"] and q["source_export_saved_keyword_equality"]==[True]*5)
    need(q["source_pair_count"]==524 and sum(r["fifth_orphan_fragment_count"] for r in passes)==40)
    return dict(source_pair_count=524,orphan_fragment_witnesses=passes,orphan_fragment_count=40,renderer=renderer[0],inventory_unchanged=True,preserved_consumer_admitted_for_repair=False,orphan_pairs_synthesized=False,actual_stage_interface_compatibility_verified=False,actual_engine_selected_route_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,production_modified=False,game_runtime=False,full_game_fanout_verified=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        result["phase"]="fifth_stage_and_renderer_document_discrimination"
        try:captured.update(observe(src,chosen))
        except Exception as e:result["discriminator_failure_type"]=type(e).__name__;raise
        return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True)
        result.update(captured,status="OBSERVED_PRESERVED_CONSUMER_STAGE_GAP_AND_RENDERER_DOCUMENTS",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_PRESERVED_STAGE_GAP "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_one_axis_witness_not_pair(self):
        a=frozenset({0,2});b=a|{1};c=frozenset({0,1,3})
        v={a:("v",0)};f={a:("f",0),b:("g",1),c:("f",0)}
        r,w=projected_stage_gap(v,f,[{0},{0,1}])
        self.assertEqual((r["fifth_orphan_fragment_count"],r["one_axis_removed_vertex_exists"],r["no_vertex_after_one_axis_removal"]),(2,1,1))
        self.assertEqual(r["fragment_code_and_parameters_already_paired"],1)
        self.assertEqual(r["same_context_fragment_code_equal"],0);self.assertEqual(w,[(b,a)])
    def test_stage_exclusive_not_assumed(self):
        a=frozenset({0,1});v={a:("v",0)};f={a:("f",0)}
        r,w=projected_stage_gap(v,f,[{0},{0,1}])
        self.assertEqual(r["vertex_keys_containing_extra_axis"],1);self.assertEqual(w,[])
        with self.assertRaises(ValueError):projected_stage_gap(v,f,[{0},{0,1,2}])
    def test_slots_fail_closed(self):
        g="a"*32;h="b"*32;owner="c"*32;ptr=(2100000,g,2)
        doc=(23,dict(m_Materials=[dict(fileID="2100000",guid=g,type="2")]))
        self.assertEqual(slot_class(doc,[0],owner,ptr),"exact")
        self.assertEqual(slot_class(doc,[0],owner,(2100000,h,2)),"physical_pointer_mismatch")
        self.assertEqual(slot_class(doc,[1],owner,ptr),"slot_index_unproved")
        self.assertEqual(slot_class(None,[0],owner,ptr),"document_missing")
if __name__=="__main__":raise SystemExit(main())
