"""Select a bounded NEW material cohort from prior observed saved sets.
Reuse authenticated source and exact same-export evidence. Inspect at most
four materials, three single-slot scene renderers each. No new providers,
asset mutation, runtime selection, candidate install or full-game claim.
"""
import argparse,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_exact_source_shader_consumers as census
from tools.white_mesh_batch import wm01_cohort_keyword_domain as keyword
from tools.white_mesh_batch import wm01_preserved_consumer_scene_scope as scope

tx=census.tx;need=tx.need;load=tx.load
PER_SET=2
RENDERERS_PER_MATERIAL=3

def history():
    keyword.history()
    p=load(Path("clients/WHITE_MESH/actual-48130999642.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48130999642,147706825264,"3e0b33108577075d3a49f7841e248c5453d21741","success",49))
    need(q["status"]=="OBSERVED_BOUNDED_COHORT_KEYWORD_DOMAIN_PROJECTION" and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["known_five_saved_set_materials"],q["known_five_saved_set_exact_export_materials"],q["known_five_saved_set_slots"],q["known_five_distinct_saved_sets"])==(361,361,32338,2))
    need((q["saved_union_pass_used_all_passes_original_compatible_materials"],q["saved_union_pass_used_all_passes_with_diagnostic_only_materials"],q["saved_union_pass_used_at_least_one_pass_no_candidate_materials"])==(402,43,5))
    need(q["material_installation_admitted"] is q["actual_engine_selected_route_verified"] is False)

def choose(matches,exact,known,slots,limit=PER_SET):
    need(1<=limit<=PER_SET)
    original={r[0] for r in known};sets=list(dict.fromkeys(tuple(r[2]) for r in known))
    need(len(sets)==2)
    result=[]
    for group,s in enumerate(sets):
        available=[k for k in exact if k not in original and matches[k]==s and slots[k]>0]
        ordered=sorted(available,key=lambda k:(-slots[k],k))
        result.extend((group,k) for k in ordered[:limit])
    need(len({k for _,k in result})==len(result)<=2*limit)
    return result

def select_renderers(rows,rt,ix,source,limit=RENDERERS_PER_MATERIAL):
    need(1<=limit<=RENDERERS_PER_MATERIAL)
    # Prefer distinct actual scene files; do not admit prefab or disabled graph.
    eligible=[];seen=set()
    for rk,indices in rows:
        if indices!=[0] or rk not in rt or rt[rk][0] not in ix:continue
        p=ix[rt[rk][0]][0]
        if p.suffix.lower()!=".unity":continue
        try:
            r=source.obj(rk[1:],"MeshRenderer").read_typetree(check_read=False)
            if len(r["m_Materials"])!=1 or scope.flag(r["m_Enabled"])[0] is not True:continue
        except Exception:continue
        eligible.append((rk,indices))
        if rt[rk][0] not in seen:
            seen.add(rt[rk][0])
        # Limit scanning, not all eligible population claim.
        if len(eligible)>=48:break
    chosen=[];scenes=set()
    for row in eligible:
        g=rt[row[0]][0]
        if g not in scenes:chosen.append(row);scenes.add(g)
        if len(chosen)==limit:return chosen
    chosen.extend(row for row in eligible if row not in chosen)
    return chosen[:limit]

def inspect(project,w,t,key,matches,hits,stats,details,progress):
    history()
    need((len(matches),len(hits),stats["matching_renderer_slots"],len(details["exact"]))==(450,31837,34585,449))
    source=details["source"];known=details["known_ordered"];exact=details["exact"]
    known_sets={tuple(r[2]) for r in known}
    slots=Counter(k for _,row in hits.values() for _,k in row)
    same={k for k,v in matches.items() if v in known_sets}
    need(len(same)==361 and same<=set(exact) and sum(slots[k] for k in same)==32338)
    choices=choose(matches,exact,known,slots);need(len(choices)==4)
    out=Counter();out["sample_materials"]=len(choices);out["sample_source_slots"]=sum(slots[k] for _,k in choices)
    # Authenticate renderer trace identities against all rows, not merely
    # uniqueness within selected samples. No source keys leave this function.
    progress["phase"]="sample_renderer_lineage"
    rt=details["mesh_traces"];rev=defaultdict(set)
    for r in t["objects"]:
        try:
            src=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            ptr=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[ptr].add(src)
        except Exception:continue
    selected_keys={k for _,k in choices}
    renderer_rows=defaultdict(list)
    for rk,(cls,row) in sorted(hits.items()):
        if cls!="MeshRenderer":continue
        sk=(23,*rk);target=rt.get(sk)
        if target is None or rev[target]!={sk}:continue
        by_material=defaultdict(list)
        for idx,mk in row:
            if mk in selected_keys:by_material[mk].append(idx)
        for mk,indices in by_material.items():renderer_rows[mk].append((sk,indices))
    ix=tx.resources.file_index(project,{rt[rk][0] for rows in renderer_rows.values() for rk,_ in rows})
    b=load(tx.ROOT/"b02.json")
    need(b["export_instance"]==w["export_instance"]==t["export_instance"])
    old_stream=source.stream
    source.stream=lambda name:scope.staged_stream(source,name)
    try:
        for i,(group,k) in enumerate(choices):
            progress.update(phase="bounded_new_material_scene_admission",sample_materials_completed=i,sample_materials_ready=out["sample_materials_scene_ready"])
            out[f"saved_set_group{group}_sample_materials"]+=1
            out[f"saved_set_group{group}_sample_source_slots"]+=slots[k]
            selected=select_renderers(renderer_rows[k],rt,ix,source)
            out["sample_renderer_candidates"]+=len(selected)
            mat=None
            try:
                if len(selected)==RENDERERS_PER_MATERIAL:
                    q=scope.renderer_scope(source,t,k,project,selected,{rk:rt[rk] for rk,_ in selected},exact[k],w,b)
                    mat=q["fifth_material"]
                    for field in ("original_renderer_filter_mesh_graphs_exact","ordered_material_graphs_exact","mesh_geometry_exact","hierarchy_exact","reduced_scene_closure_exact","single_material_scene_ready"):
                        out["sample_"+field]+=q[field]
                    if q["scene_packet_ready"]:
                        out["sample_materials_scene_ready"]+=1;out[f"saved_set_group{group}_scene_ready_materials"]+=1
                else:
                    out["sample_materials_fewer_than_three_scene_candidates"]+=1
                    mat=scope.material_scope(source,k,exact[k],w,b,project)
            except Exception:
                out["sample_admission_unproved_materials"]+=1
            if mat is not None:
                out["sample_materials_inspected"]+=1
                out["sample_materials_saved_values_and_texture_edges_exact"]+=mat["material_saved_values_and_texture_edges_exact"]
                out["sample_texture_targets"]+=mat["distinct_nonnull_textures"]
                out["sample_texture_top_exact"]+=mat["texture_top_exact"]
                out["sample_materials_all_texture_top_exact"]+=mat["texture_top_exact"]==mat["distinct_nonnull_textures"]
                out["sample_materials_with_missing_texture_providers"]+=mat["texture_missing_provider_count"]>0
            # Only aggregate per sample index; do not publish private keys,
            # names, per-material keyword strings, paths, or payload.
            out[f"sample{i}_source_slot_count"]=slots[k]
            out[f"sample{i}_scene_candidates"]=len(selected)
            out[f"sample{i}_material_values_and_texture_edges_exact"]=int(bool(mat and mat["material_saved_values_and_texture_edges_exact"]))
            source.cache.clear()
    finally:source.stream=old_stream
    need(out["sample_materials_inspected"]+out["sample_admission_unproved_materials"]==len(choices))
    need(out["sample_materials_scene_ready"]<=out["sample_materials_saved_values_and_texture_edges_exact"]<=out["sample_materials_inspected"])
    need(out["sample_renderer_candidates"]<=len(choices)*RENDERERS_PER_MATERIAL)
    # Explicit zeros for important admission outcomes.
    for k in ("sample_materials_scene_ready","sample_materials_saved_values_and_texture_edges_exact","sample_materials_all_texture_top_exact","sample_mesh_geometry_exact","sample_hierarchy_exact","sample_single_material_scene_ready","sample_admission_unproved_materials"):out[k]+=0
    return dict(out,sampled_known_saved_set_only=True,previous_five_excluded=True,additional_stream_providers_acquired=False,material_installation_admitted=False,actual_engine_selected_route_verified=False,individual_scene_readiness_only=True)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,full_game_fanout_verified=False,production_admitted=False,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen);captured.update(census.observe(src,chosen,result,inspect));result["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True and captured["individual_scene_readiness_only"])
        result.update(captured,status="OBSERVED_BOUNDED_NEW_COHORT_SCENE_READINESS",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_NEW_COHORT_SCENE_READINESS "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_selection_excludes_old_and_unproved_and_new_saved_set(self):
        a,b,c,d,e,f,g=[("owner",i) for i in range(7)]
        matches={a:("A",),b:("B",),c:("A",),d:("A",),e:("B",),f:("B",),g:("C",)}
        known=[(a,None,("A",)),(b,None,("B",))]
        slots=Counter({a:100,b:100,c:4,d:6,e:7,f:50,g:99})
        self.assertEqual(choose(matches,{k:True for k in (a,b,c,d,e,g)},known,slots),[(0,d),(0,c),(1,e)])
    def test_single_slot_enabled_scene_selection(self):
        a,b,c,d=[(23,"owner",i) for i in range(4)]
        rows=[(a,[0]),(b,[0]),(c,[0,1]),(d,[0])]
        rt={a:("x",1),b:("x",2),c:("y",3),d:("z",4)}
        ix={"x":(Path("a.unity"),None),"y":(Path("b.unity"),None),"z":(Path("a.prefab"),None)}
        source=SimpleNamespace(obj=lambda k,cls:SimpleNamespace(read_typetree=lambda **kw:dict(m_Materials=[{}],m_Enabled=True)))
        self.assertEqual(select_renderers(rows,rt,ix,source),[(a,[0]),(b,[0])])

if __name__=="__main__":raise SystemExit(main())
