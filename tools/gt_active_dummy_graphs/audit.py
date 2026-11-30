"""G1-G3: exact source activity and same-export MeshRenderer admission over ALL residual ranks.

Reuse one authenticated 12-owner bounded export and existing vendor-only baseline.
Fresh original source slot census is NOT runtime visibility, spawning, or game
pixels. Never activate a source object or install a candidate. All owner/PathID,
GUID, source properties, shader names, and original payload stay private.
"""
from __future__ import annotations
import argparse,contextlib,json,os
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_restore_first_shader_priority as priority
from scripts import t3_original_renderer_shader_impact as original
from scripts.b21_scene_lightmap_links import PIN,verify_source
from scripts.a12_probe_original_blur_passes import SHADER_OWNERS
from scripts.w1_stage_zip2_owners import fingerprint
from scripts.w1_probe_original_shader_links import resolve_pointer
from tools.gt_shader_fanout import audit as fanout,source_join
from tools.gt_top_original_renderer import probe as graph
from tools.gt_original_light_hierarchy.audit import Graph,Unresolved,flag,local,kind

STATUS="OBSERVED_ALL_RESIDUAL_RANKS_ORIGINAL_ACTIVITY_AND_EXACT_EXPORT_GRAPH"
STATES=("active","renderer_disabled","hierarchy_inactive","unknown")
FALSE=dict(original_source_or_identifiers_exported=False,original_payload_exported=False,
           source_activation_is_not_runtime_visibility=True,original_renderer_draw_verified=False,
           original_shader_full_equivalence_verified=False,white_mesh_repair_verified=False,
           original_game_runtime_verified=False,production=False,android_device=False,XAPK=False)
def need(b,code):
    if not b:raise ValueError(code)
def state(enabled,chain):
    need(enabled is None or type(enabled) is bool,"renderer_flag_type")
    need(type(chain) is list and 0<len(chain)<=256 and all(x is None or type(x) is bool for x in chain),"hierarchy_flag_type")
    if enabled is False:return "renderer_disabled"
    if any(x is False for x in chain):return "hierarchy_inactive"
    if enabled is None or any(x is None for x in chain):return "unknown"
    return "active"

def context(g,rid):
    try:
        d=g.body(rid)
        owner=local(d.get("m_GameObject"),g.table,{("GameObject",1)})
        need(rid in g.ids(owner),"renderer_owner_reciprocity")
        chain=g.chain(g.transform_for(owner),owner)
        return state(flag(d.get("m_Enabled"))[0],[r[0] for r in chain]),owner
    except (Unresolved,ValueError,TypeError,KeyError,AttributeError,IndexError):
        return "unknown",None

def indexed_priority(queue,joint):
    dummy=[r for r in queue if r["program_status"]=="dummy"]
    by_guid={r["exported_Shader_GUID"]:r for r in dummy}
    need(len(by_guid)==len(dummy)==joint["source_dummy_targets"]==joint["exact_guid_intersection"],"rank_identity_population")
    order=sorted(dummy,key=lambda r:(-r["original_scene_renderer_material_slots"],r["exported_Shader_GUID"]))
    rows={r["source_rank"]:r for r in joint["joint_anonymous_priority"]}
    need(set(rows)==set(range(1,len(order)+1)),"rank_population")
    result={}
    for i,q in enumerate(order,1):
        row=rows[i]
        need(row["source_scene_slots"]==q["original_scene_renderer_material_slots"],"rank_slot_identity")
        key=(q["original_owner"],q["original_shader_path_id"])
        need(key not in result,"rank_identity_collision")
        result[key]=(q,row)
    return result

def mesh_source(g,scene,owner,rid,mat,externals,load):
    d=g.body(rid)
    need(len(d["m_Materials"])==1 and resolve_pointer(scene,externals,d["m_Materials"][0])==mat,"source_single_material")
    need(owner is not None and rid in g.ids(owner),"renderer_owner_reciprocity")
    fs=[i for i in g.ids(owner) if kind(g.table[i])==("MeshFilter",33)]
    need(len(fs)==1,"source_filter_population")
    f=fs[0];fd=g.body(f)
    need(local(fd["m_GameObject"],g.table,{("GameObject",1)})==owner,"source_filter_owner")
    mesh=resolve_pointer(scene,externals,fd["m_Mesh"])
    need(mesh is not None,"source_mesh_null")
    file=load(mesh[0])
    obj=file.objects.get(mesh[1])
    need(obj is not None and obj.type.name=="Mesh","source_mesh_class")
    return ((23,scene,rid),(33,scene,f),(21,*mat),(43,*mesh))

def join_exact_candidates(project,candidates):
    wanted=defaultdict(set)
    for _,_,keys,_,_ in candidates:
        for guid,fid in keys:wanted[guid].add(fid)
    if not wanted:return [],Counter()
    docs=graph.actual_docs(project,wanted);good=[];seen=set();bad=Counter()
    for rank,rkey,keys,mat,sg in candidates:
        try:
            need(all(k in docs and docs[k][0]==c for k,c in zip(keys,(23,33,21,43))),"export_typed_documents")
            rk,fk,mk,xk=keys
            need(rk[0]==fk[0],"export_scene_identity")
            graph.check_links(docs[rk][1],docs[fk][1],docs[mk][1],rk[0],fk[0],mk,(sg,4800000),xk)
            need(graph.keywords(mat)==graph.keywords(docs[mk][1]),"export_saved_keyword_drift")
        except (ValueError,KeyError,TypeError,AttributeError,IndexError):
            bad[rank]+=1;continue
        need(rkey not in seen,"exact_graph_source_collision")
        seen.add(rkey);good.append((rank,rkey))
    return good,bad

def choose_next(rows):
    # The previous stable rank-one subset was fully censused and inactive.
    # A different original rank is preferable; keep rank one available only
    # for a new, explicitly distinct active cohort, never silently reselect.
    choices=[r for r in rows if r["source_rank"]!=1 and r["active_exact_single_slot_graphs"]>0]
    if not choices:return None
    r=min(choices,key=lambda x:(x["actual_export_rank"],-x["active_exact_single_slot_graphs"],x["source_rank"]))
    return {k:r[k] for k in ("source_rank","actual_export_rank","active_exact_single_slot_graphs","renderer_slots")}

def run(a,out):
    import UnityPy
    private={}
    out["phase"]="fresh_exact_source_and_export_priority"
    queue,source=priority.real_authenticated_queue(a.original,a.manifest,a.project,a.w1,a.b02,private_source_graph=private)
    exported,ranked=fanout.scan(a.project)
    joint=source_join.join(queue,source,exported,ranked)
    need(set(private)=={"edges","materials","typed","material_trees"},"private_source_graph")
    index=indexed_priority(queue,joint)
    w1,b02,rt=[json.loads(f.read_text()) for f in (a.w1,a.b02,a.renderer_trace)]
    need(all(t["schema_version"]==1 for t in (w1,b02,rt)) and graph.GUID.fullmatch(w1["export_instance"])
         and w1["export_instance"]==b02["export_instance"]==rt["export_instance"],"same_export_instance")
    mt=graph.trace_map(w1,{21,48});rr=graph.trace_map(rt,{23,33,43})
    for sh,(q,row) in index.items():
        need(mt[(48,*sh)]==(4800000,q["exported_Shader_GUID"],"3"),"shader_pointer")
    edges=private["edges"];mats=private["materials"]
    need(len(edges)==original.SCENE_MATERIAL_SLOTS and len(index)<=64,"source_edge_population")
    by_scene=defaultdict(list)
    for scene,rid,cls,mat in edges:
        sh=mats.get(mat)
        if sh in index:by_scene[scene].append((rid,cls,mat,sh))
    need(sum(map(len,by_scene.values()))==joint["source_dummy_slots"],"source_dummy_slot_population")
    root=a.original/"Raft_Data";cache={}
    pins=dict(PIN)
    pins.update({k:SHADER_OWNERS[k] for k in (*original.SHADER_OWNERS_SELECTED,"globalgamemanagers.assets")})
    def load(owner):
        need(owner in pins,"mesh_owner_not_in_authenticated_stage")
        if owner not in cache:
            path=root/owner
            need(path.is_file() and not path.is_symlink() and fingerprint(path)==pins[owner],"mesh_owner_SHA")
            cache[owner]=UnityPy.load(str(path)).file
        return cache[owner]
    counts=defaultdict(Counter);distinct=defaultdict(lambda:defaultdict(set));candidates=[]
    out["phase"]="complete_serialized_source_hierarchy_census"
    for scene,pin in PIN.items():
        if not by_scene[scene]:continue
        f=load(scene);g=Graph(list(f.objects.values()))
        ext=[x.path for x in f.externals];contexts={}
        for rid,cls,mat,sh in by_scene[scene]:
            q,row=index[sh];rank=row["source_rank"];c=counts[rank]
            if rid not in contexts:contexts[rid]=context(g,rid)
            status,owner=contexts[rid]
            c["slots_"+status]+=1;distinct[rank][status].add((scene,rid))
            if cls=="MeshRenderer":
                c["mesh_slots_"+status]+=1
            if cls=="SkinnedMeshRenderer":
                c["skinned_slots_"+status]+=1
            if status!="active" or cls!="MeshRenderer":continue
            try:
                d=g.body(rid)
                if len(d["m_Materials"])!=1:
                    c["active_mesh_slots_multimaterial"]+=1;continue
                c["active_mesh_single_slot_attempts"]+=1
                keys=mesh_source(g,scene,owner,rid,mat,ext,load)
                c["active_typed_source_single_slot_graphs"]+=1
            except (Unresolved,ValueError,KeyError,TypeError,AttributeError,IndexError):
                c["active_mesh_source_graph_unresolved"]+=1;continue
            try:
                need(all(keys[i] in rr for i in (0,1,3)) and keys[2] in mt,"typed_trace_unavailable")
                export=tuple(graph.native_key((rr if i!=2 else mt)[k]) for i,k in enumerate(keys))
                need(len(export)==4,"trace_population")
                c["active_typed_export_trace_graphs"]+=1
                candidates.append((rank,(scene,rid),export,private["material_trees"][mat],q["exported_Shader_GUID"]))
            except (ValueError,KeyError,TypeError):
                c["active_mesh_trace_unresolved"]+=1
        cache.pop(scene,None)
    cache.clear()
    need(len(candidates)<=original.SCENE_RENDERERS,"candidate_budget")
    out["phase"]="same_instance_actual_yaml_graph_links"
    good,bad=join_exact_candidates(a.project,candidates)
    exact=Counter(rank for rank,_ in good)
    rows=[]
    for sh,(q,row) in index.items():
        rank=row["source_rank"];c=counts[rank]
        need(sum(c["slots_"+x] for x in STATES)==row["source_scene_slots"],"rank_slot_accounting")
        need(c["active_typed_export_trace_graphs"]==exact[rank]+bad[rank],"rank_export_accounting")
        need(c["active_mesh_single_slot_attempts"]==c["active_typed_source_single_slot_graphs"]+c["active_mesh_source_graph_unresolved"],"rank_source_graph_accounting")
        need(c["active_typed_source_single_slot_graphs"]==c["active_typed_export_trace_graphs"]+c["active_mesh_trace_unresolved"],"rank_trace_accounting")
        need(c["mesh_slots_active"]==c["active_mesh_single_slot_attempts"]+c["active_mesh_slots_multimaterial"],"rank_active_mesh_accounting")
        item=dict(row,**{k:dict((s,c[k+"_"+s]) for s in STATES) for k in ("slots","mesh_slots","skinned_slots")},
                  distinct_source_renderers_by_state={s:len(distinct[rank][s]) for s in STATES},
                  active_mesh_single_slot_attempts=c["active_mesh_single_slot_attempts"],
                  active_mesh_multimaterial_slots=c["active_mesh_slots_multimaterial"],
                  active_typed_source_single_slot_graphs=c["active_typed_source_single_slot_graphs"],
                  active_mesh_source_graph_unresolved=c["active_mesh_source_graph_unresolved"],
                  active_typed_export_trace_graphs=c["active_typed_export_trace_graphs"],
                  active_mesh_trace_unresolved=c["active_mesh_trace_unresolved"],
                  active_exact_single_slot_graphs=exact[rank],active_export_graph_rejected=bad[rank])
        rows.append(item)
    rows.sort(key=lambda r:r["actual_export_rank"])
    need(sum(sum(r["slots"].values()) for r in rows)==joint["source_dummy_slots"],"source_slot_total")
    next_rank=choose_next(rows)
    out.update(status=STATUS,phase="complete",source_commit=original.SCENE_PINS and "15964ea8f246b6e076ce26b60931ee2e1a9a2385",
               source_scenes=6,source_dummy_ranks=len(rows),source_dummy_slots=joint["source_dummy_slots"],
               actual_export_dummy_material_documents=joint["actual_export_dummy_material_documents"],
               actual_export_dummy_renderer_slots=joint["actual_export_dummy_renderer_slots"],
               actual_export_dummy_targets=joint["actual_export_dummy_targets_with_material_documents"],
               exact_guid_intersection=joint["exact_guid_intersection"],same_export_instance_verified=True,
               complete_source_slot_accounting=True,serialized_activity_counts={s:sum(r["slots"][s] for r in rows) for s in STATES},
               active_exact_single_slot_graphs=sum(exact.values()),rank_rows=rows,
               distinct_new_rank_admitted=next_rank is not None,selected_distinct_rank=next_rank,
               source_mesh_geometry_bytes_verified=False,original_material_texture_payload_verified=False,
               original_saved_keyword_parity_for_exact_graphs=True,
               source_slot_counts_are_not_export_slot_counts=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("original","manifest","project","w1","b02","renderer-trace","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    need(not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and not a.out.resolve().is_relative_to(a.original.resolve())
         and not a.out.resolve().is_relative_to(a.project.resolve()),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="start",**FALSE)
    safe={"rank_identity_population","rank_population","rank_slot_identity","rank_identity_collision",
          "private_source_graph","same_export_instance","shader_pointer","source_edge_population",
          "source_dummy_slot_population","candidate_budget","rank_slot_accounting","rank_export_accounting",
          "rank_source_graph_accounting","rank_trace_accounting","rank_active_mesh_accounting","source_slot_total",
          "exact_graph_source_collision"}
    try:
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            run(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe else "private_failure_"+type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n",encoding="utf8")
    print("GT_ACTIVE_DUMMY_GRAPHS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
