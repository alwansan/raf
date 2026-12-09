"""WM02 exact original keyword domains, minimum declaration cover and
material-saved projection. No stage translation, routing synthesis or Unity.
Never substitute a related keyword set for a missing source pair.
"""
import argparse,json,re,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.gt_original_921_all_variants import enumerate_all
from tools.white_mesh_batch import wm02_all31_unity_routes as prior
from tools.white_mesh_batch import wm01_multi_keyword_cover as cover
from tools.white_mesh_batch import wm01_direct_multi_route_layout as route

pre=prior.pre;tx=prior.tx;need=prior.need;load=prior.load
STATUS="OBSERVED_WM02_ORIGINAL_KEYWORD_COVER_AND_MATERIAL_PROJECTION"
COUNTS=(8,13,8,2)
ORPHANS=(8,0,0,0)

def history():
    prior.history()
    p=load(Path("clients/WHITE_MESH/actual-48302687069.json"));s=p["stage_observation"];q=p["verify_observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48302687069,148298867022,"ff35b152ace85f12d604819803db1234f183364a","success",3,21))
    need(p["cleanup_success"] and s["source_rehash_gate_passed"] and s["wm02_all31_paired_lanes"]==31
         and q["status"]==prior.OBSERVED and q["wm02_all31_measurement_complete"] and q["wm02_all31_structural_diagnostic_exact"]
         and q["wm02_same_run_tagged_and_shared_sentinel_calibrated"] and not q["wm02_engine_route_selection_verified"])
    c=q["wm02_all31_census"]
    need(c["total"]["all_structural_diagnostic"]==c["total"]["bundle_built"]==31 and c["metadata_comparisons"]==93
         and not c["failed_ordinals"] and not c["failure_types"] and c["raw_state_exact"]==0)
    need([x["all_structural_diagnostic"] for x in c["per_pass"]]==list(COUNTS))
    return q

def domains(parsed,pairs,orphans):
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    need(len(names)==len(set(names))==len(flags)==27 and all(type(n) is str and re.fullmatch(r"[_A-Za-z][_A-Za-z0-9]*",n) for n in names)
         and all(type(b) is int and b in (0,1) for b in flags))
    rows=[(set(),set()) for _ in range(4)]
    def get(v):return frozenset(route.keyword_key((v["player_bucket"],variant_key(v["original_variant_metadata"])),len(names)))
    for row in pairs:
        pi=row["pass"];need(row["subshader"]==0 and 0<=pi<4)
        k=get(row["vs"]);need(k==get(row["fs"]) and k not in rows[pi][0] and k not in rows[pi][1])
        for r in rows[pi]:r.add(k)
    for row in orphans:
        pi=row["pass"];need(row["subshader"]==0 and 0<=pi<4 and row["stage"]==1)
        k=get(row["variant"]);need(k not in rows[pi][0] and k not in rows[pi][1]);rows[pi][0].add(k)
    need(tuple(len(v&f) for v,f in rows)==COUNTS and tuple(len(v-f) for v,f in rows)==ORPHANS and all(not f-v for v,f in rows))
    return names,flags,rows

def projection(v,f,saved,weights,scope):
    need(set(saved)==set(weights) and all(type(n) is int and n>=0 for n in weights.values()))
    out=Counter();slots=Counter();hist=Counter();slot_hist=Counter()
    for m,want in saved.items():
        key=want&scope
        match=lambda k:k&scope==key
        n=sum(match(k) for k in v&f);ov=sum(match(k) for k in v-f);of=sum(match(k) for k in f-v)
        label=("paired_unique" if n==1 else "paired_multiple" if n>1 else "orphan_only" if ov+of else "no_match")
        out[label]+=1;slots[label]+=weights[m]
        hist[(n,ov,of)]+=1;slot_hist[(n,ov,of)]+=weights[m]
    need(sum(out.values())==len(saved) and sum(slots.values())==sum(weights.values()))
    return dict(scope_axes=len(scope),material_counts=dict(out),source_slot_counts=dict(slots),
                candidate_histogram=[dict(paired=k[0],orphan_vertex=k[1],orphan_fragment=k[2],materials=hist[k],source_slots=slot_hist[k]) for k in sorted(hist)],
                actual_engine_route_selection_verified=False)

def census(names,flags,rows,saved,weights):
    need(len(rows)==4 and len(saved)==16 and sum(weights.values())==16718 and len(names)==len(flags)==27)
    all_axes=set(range(len(names)));union=set().union(*saved.values())
    need(all(x<=all_axes for x in saved.values()))
    report=[]
    for pi,(v,f) in enumerate(rows):
        p=v&f;used=set().union(*v,*f)
        need((len(p),len(v-f),len(f-v))==(COUNTS[pi],ORPHANS[pi],0))
        row=dict(pass_ordinal=pi,paired=len(p),orphan_vertex=len(v-f),orphan_fragment=len(f-v),
                 source_used_axes=len(used),source_fixed_paired_axes=len(set.intersection(*(set(k) for k in p))),
                 raw_flag_population=dict(Counter(str(flags[k]) for k in used)),minimum_cover_measured=False)
        try:
            row["minimum_cover"]=cover.compare(p,v,f,flags);row["minimum_cover_measured"]=True
        except Exception as e:
            # Bounded algorithm failure is unproved, never an exact cover.
            row["minimum_cover_failure_type"]=type(e).__name__
        scopes={"saved_union":union,"pass_used_saved_union":union&used,"all_source_axes":all_axes,
                "pass_used_axes":used,"raw_flag0":{i for i,b in enumerate(flags) if b==0},"raw_flag1":{i for i,b in enumerate(flags) if b==1}}
        row["material_projections"]={label:projection(v,f,saved,weights,scope) for label,scope in scopes.items()}
        report.append(row)
    measured=[r["minimum_cover"] for r in report if r["minimum_cover_measured"]]
    return dict(passes=report,paired_total=31,orphan_vertex_total=8,materials=16,source_slots=16718,
                source_keyword_registry_count=27,source_keyword_flag_counts=dict(Counter(map(str,flags))),
                distinct_saved_declared_sets=len(set(saved.values())),saved_union_axes=len(union),
                cover_measured_passes=len(measured),cover_complete=len(measured)==4,
                cover_paired_keys=sum(x["paired"] for x in measured),
                minimum_cover_total=sum(x["minimum_cartesian_superset"] for x in measured),
                extra_cover_total=sum(x["extra_keys"] for x in measured),
                extra_vertex_only_total=sum(x["extra_vertex_only"] for x in measured),
                extra_fragment_only_total=sum(x["extra_fragment_only"] for x in measured),
                extra_neither_stage_total=sum(x["extra_neither_stage"] for x in measured),
                exact_without_strip_passes=sum(x["exact_without_strip"] for x in measured),
                raw_flag_scope_semantics_verified=False,actual_engine_route_selection_verified=False,orphan_synthesis_count=0)

def observe(a,source,project,w,b,t,key,rows,refs,weights,physical,states,trace,baseline,o):
    h=history()
    need(baseline["wm02_selected_materials"]==baseline["wm02_material_saved_values_edges_exact"]==16 and baseline["wm02_source_mesh_renderer_slots"]==16718 and baseline["wm02_distinct_texture2d_identities"]==41)
    need(set(rows)==set(refs) and len(rows)==16)
    obj=source.obj(key,"Shader");raw=obj.get_raw_data();tree=obj.read_typetree(check_read=False)
    need(len(raw)==45556 and tree["platforms"]==[4])
    parsed=tree["m_ParsedForm"];sub=parsed["m_SubShaders"];need(len(sub)==1 and len(sub[0]["m_Passes"])==4)
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4];need(len(tables)==1)
    o["phase"]="exact_wm02_source_keyword_domains"
    pairs,orphans,passes,distinct=enumerate_all(parsed,tables[0],variants=stage_variants,permutation=variant_key,linker=linked_program,topology=(4,31,8,55))
    names,flags,rows_by_pass=domains(parsed,pairs,orphans)
    registry={n:i for i,n in enumerate(names)};saved={};outside=Counter();kw_counts=Counter()
    o["phase"]="exact_wm02_material_saved_keyword_join"
    for mk in sorted(rows):
        mat=source.obj(mk,"Material").read_typetree(check_read=False)
        need(source.resolve(mk[0],mat["m_Shader"])==key)
        keywords=pre.prior.census.bridge.graph.keywords(mat)
        need(type(keywords) in (list,tuple,set,frozenset) and all(type(n) is str for n in keywords))
        k=set(keywords);need(len(k)==len(keywords))
        saved[mk]=frozenset(registry[n] for n in k if n in registry)
        outside[len(k-set(names))]+=1;kw_counts[len(k)]+=1
    ww={m:weights[m] for m in rows}
    need(sum(ww.values())==16718 and len(saved)==16)
    o["phase"]="bounded_declaration_cover_and_material_projections"
    o["wm02_keyword_census"]=census(names,flags,rows_by_pass,saved,ww)
    o["wm02_saved_material_keyword_count_histogram"]={str(k):v for k,v in sorted(kw_counts.items())}
    o["wm02_saved_undeclared_keyword_count_histogram"]={str(k):v for k,v in sorted(outside.items())}
    need(obj.get_raw_data()==raw)
    o.update(wm02_keyword_projection_measurement_complete=True,wm02_source_material_keywords_rejoined=16,
             wm02_candidate_rebuilt=False,wm02_engine_route_selection_verified=False,wm02_new_provider_acquired=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    old=tx.identity_plan;captured={};extra={};base_extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return pre.inspect(*args,extra=base_extra,contrast_hook=lambda *xs:observe(a,*xs,extra))
        captured.update(pre.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and extra["wm02_keyword_projection_measurement_complete"])
        o.update(captured);o.update(extra);o.update(status=STATUS,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM02_KEYWORD_COVER_MATERIAL_PROJECTION "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==STATUS else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_projections_preserve_orphans_and_weights(self):
        a,b,c,d=map(frozenset,({0},{1},{2},{3}))
        q=projection({a,b,c},{a,b},{"a":a,"b":c,"c":d},{"a":9,"b":4,"c":1},{0,1,2,3})
        self.assertEqual(q["material_counts"],{"paired_unique":1,"orphan_only":1,"no_match":1})
        self.assertEqual(q["source_slot_counts"],{"paired_unique":9,"orphan_only":4,"no_match":1})
        q=projection({a,b,c},{a,b},{"m":a},{"m":10},set())
        self.assertEqual(q["material_counts"],{"paired_multiple":1})
    def test_cover_classifies_unpaired_extra(self):
        a,b,c=map(frozenset,({0,1},{0},{1}))
        # The independent axes co-occur in a paired row; their Cartesian blank
        # option is not a paired source route.
        q=cover.compare({a,b,c},{a,b,c,frozenset()},{a,b,c},[0,0])
        self.assertEqual((q["minimum_cartesian_superset"],q["extra_vertex_only"],q["extra_neither_stage"]),(4,1,0))
    def test_no_assumed_runtime_selection(self):
        q=projection({frozenset()},{frozenset()},{"m":frozenset()},{"m":1},set())
        self.assertFalse(q["actual_engine_route_selection_verified"])

if __name__=="__main__":raise SystemExit(main())
