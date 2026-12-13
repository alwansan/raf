#!/usr/bin/env python3
"""Exact original renderer-slot -> Material21 -> Shader48 source priority.

Extend the six-scene witness to all 40 scenes and all 82 original owners.
No inferred name aliases, GPU visibility, export Dummy status, or runtime
dependency activation. Only aggregate counts leave the disposable runner.
"""
import argparse,contextlib,gc,json,re
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_p05_full_original_shader_program_census as census
from scripts import gt_p03_shader_dependency_graph as dep
from scripts import gt_p05_transitive_program_gap_boundary as gap
from scripts.b03_original_renderer_materials import RENDERER_CLASSES
from scripts.b21_scene_lightmap_links import PIN as SIX_SCENES

D=Path("clients/GT/sessions/20261129-top-material-engine-context")
CENSUS=D/"p05-full-original-shader-program-census-actual-49069471967.json"
GAP=D/"p05-transitive-program-gap-platform-boundary-actual-49070349133.json"
EMPTY=D/"p05-empty-program-dependency-role-actual-49071137978.json"
SCENES={f"level{i}" for i in range(40)}
STATUSES={"linked_direct_and_pointer_closure","linked_direct_transitive_gap","direct_program_gap",
    "unresolved_material_shader","supplemental_material_outside_prior_census","null_material",
    "malformed_material_pointer","external_index_out_of_range","unresolved_material_owner",
    "material_target_missing_or_wrong_type"}
def need(ok,code):
    if not ok:raise ValueError(code)
def admitted(p,run):
    r=json.loads(p.read_text())
    need(r["run"]==run and r["conclusion"]=="success" and r["artifact_digest_locally_verified"] and r["artifact_crc_verified"] and r["independent_aggregate_pass"] and census.canonical(r["observed"])==r["canonical_observed_json_digest"],"receipt_integrity")
    return r["observed"]
def admission():
    c=admitted(CENSUS,49069471967);g=admitted(GAP,49070349133);e=admitted(EMPTY,49071137978)
    need((c["source_owner_files"],c["source_materials"],c["source_exact_material_links"],c["unresolved_material_aliases"],c["cohorts"]["all"]["shader_objects"])==(85,1556,1542,14,225),"prior_scope")
    need(g["reachability"]["direct_material_root_counts"]=={"all_reachable_slots_linked":1538,"direct_gap":0,"transitive_gap_only":4} and e["role"]["affected_material_root_shaders"]==4 and e["role"]["empty_shader_structure"]["passes"]==0,"prior_scope")
    return c,g,e
def material_target(owner,raw,tables,original_materials,extra_materials):
    try:ptr=dep.typed_pointer(raw)
    except (ValueError,TypeError,KeyError):return None,"malformed_material_pointer"
    f,p=ptr
    if p==0:return None,"null_material"
    if f>len(tables[owner]):return None,"external_index_out_of_range"
    target,how=dep.resolve(owner,ptr,tables)
    if target in original_materials:return target,"original_material"
    if target in extra_materials:return target,"supplemental_material_outside_prior_census"
    if f:
        path=tables[owner][f-1]
        if isinstance(path,str):
            norm=path.replace("\\","/")
            matches=[x for x in dep.SUPPLEMENTAL if norm in (x,"Raft_Data/"+x)]
            if len(matches)==1:
                target=(matches[0],p)
                if target in extra_materials:return target,"supplemental_material_outside_prior_census"
                return None,"material_target_missing_or_wrong_type"
    return None,"unresolved_material_owner" if target is None else "material_target_missing_or_wrong_type"
def rank_group(weights,renderer_sets,material_sets,states,rows):
    # No identifier, digest, name or per-object pointer is exposed.
    result=[]
    for k,n in weights.items():
        q=rows[k].get("observation",{})
        result.append(dict(renderer_slots=n,distinct_renderers=len(renderer_sets[k]),distinct_materials=len(material_sets[k]),
            source_program_state=states[k],source_passes=q.get("passes",0),source_stage_slots=sum(q.get("stage_counts",{}).values())))
    return sorted(result,key=lambda r:(-r["renderer_slots"],-r["distinct_renderers"],-r["distinct_materials"],r["source_program_state"],r["source_passes"],r["source_stage_slots"]))
def join(renderers,tables,materials,extra_materials,shader_of,rows,edges):
    gaps={k for k,r in rows.items() if r["status"]!="all_serialized_slots_linked"}
    states={k:("direct_program_gap" if k in gaps else "linked_direct_transitive_gap" if dep.closure({k},edges)&gaps else "linked_direct_and_pointer_closure") for k in rows}
    scopes={"all_original_owners":lambda o:True,"all_40_scenes":lambda o:o in SCENES,"non_scene_owners":lambda o:o not in SCENES,"historical_six_scenes":lambda o:o in SIX_SCENES}
    out={}
    for label,select in scopes.items():
        kinds=Counter();slot_states=Counter();class_slots=Counter();read_states=Counter();byshader=Counter();rsets=defaultdict(set);msets=defaultdict(set);used=set();objects=0;slots=0
        for (o,pid),(kind,raw_slots,read_state) in renderers.items():
            if not select(o):continue
            objects+=1;kinds[kind]+=1;read_states[read_state]+=1
            if raw_slots is None:continue
            for raw in raw_slots:
                slots+=1;class_slots[kind]+=1
                mk,code=material_target(o,raw,tables,materials,extra_materials)
                if code=="original_material":
                    used.add(mk);sh=shader_of[mk]
                    if sh is None:code="unresolved_material_shader"
                    else:
                        code=states[sh];byshader[sh]+=1;rsets[sh].add((o,pid));msets[sh].add(mk)
                need(code in STATUSES,"slot_state");slot_states[code]+=1
        ranked=rank_group(byshader,rsets,msets,states,rows)
        need(sum(kinds.values())==sum(read_states.values())==objects and sum(slot_states.values())==sum(class_slots.values())==slots,"slot_partition")
        exact=sum(byshader.values())
        need(exact==sum(slot_states[k] for k in ("linked_direct_and_pointer_closure","linked_direct_transitive_gap","direct_program_gap"))==sum(x["renderer_slots"] for x in ranked),"shader_weight_partition")
        out[label]=dict(renderer_objects=objects,renderer_read_states=dict(read_states),renderer_classes=dict(kinds),material_slots=slots,
            slot_states=dict(slot_states),slots_by_renderer_class=dict(class_slots),distinct_original_materials_referenced=len(used),
            distinct_exact_source_shader_roots=len(byshader),exact_source_shader_slots=exact,anonymous_shader_priority=ranked)
    return out
def selftest():
    admission()
    m={("level0",2),("resources.assets",3)};x={(dep.SUPPLEMENTAL[0],9)}
    tables={"level0":["archive:/resources.assets",dep.SUPPLEMENTAL[0],"library/unity default resources","unmatched.asset"],"resources.assets":[]}
    assert material_target("level0",{"m_FileID":0,"m_PathID":2},tables,m,x)==(("level0",2),"original_material")
    assert material_target("level0",{"m_FileID":1,"m_PathID":3},tables,m,x)==(("resources.assets",3),"original_material")
    assert material_target("level0",{"m_FileID":2,"m_PathID":9},tables,m,x)==((dep.SUPPLEMENTAL[0],9),"supplemental_material_outside_prior_census")
    assert material_target("level0",{"m_FileID":3,"m_PathID":9},tables,m,x)==(None,"unresolved_material_owner")
    assert material_target("level0",{"m_FileID":5,"m_PathID":9},tables,m,x)==(None,"external_index_out_of_range")
    assert material_target("level0",{"m_FileID":1,"m_PathID":9},tables,m,x)==(None,"material_target_missing_or_wrong_type")
    assert material_target("level0",{"m_FileID":0,"m_PathID":0},tables,m,x)==(None,"null_material")
    assert material_target("level0",{"m_FileID":True,"m_PathID":9},tables,m,x)==(None,"malformed_material_pointer")
    def ptr(f,p):return {"m_FileID":f,"m_PathID":p}
    r={("level0",10):("MeshRenderer",[ptr(0,2),ptr(0,2),ptr(1,3),ptr(0,0),ptr(2,9)],"decoded_nonempty"),("resources.assets",11):("MeshRenderer",None,"typetree_unreadable")}
    shaders={0:{"status":"all_serialized_slots_linked"},1:{"status":"no_serialized_slots"}}
    z=join(r,tables,m,x,{("level0",2):0,("resources.assets",3):None},shaders,{0:{1},1:set()})
    q=z["all_original_owners"]
    assert q["renderer_objects"]==2 and q["material_slots"]==5 and q["exact_source_shader_slots"]==2
    assert q["slot_states"]=={"linked_direct_transitive_gap":2,"unresolved_material_shader":1,"null_material":1,"supplemental_material_outside_prior_census":1}
    assert q["anonymous_shader_priority"][0]["distinct_renderers"]==q["anonymous_shader_priority"][0]["distinct_materials"]==1
    assert z["all_40_scenes"]["renderer_objects"]==1 and z["non_scene_owners"]["renderer_read_states"]=={"typetree_unreadable":1}
    print("GT_P05_ORIGINAL_RENDERER_FANOUT_CONTROLS_PASS")
def actual(a):
    import UnityPy
    prior,prior_gap,prior_empty=admission()
    need(census.actual(a)==prior,"program_census_replay")
    root=a.work/"owners/Raft/Raft_Data";pins=dep.zip2.manifest(a.checkout)
    rows={};metas={};tables={};types={};materials={};arrays=set();renderers={};extra_materials=set();other_renderer_headers=Counter()
    owners=sorted(set(dep.OWNERS)|set(dep.SUPPLEMENTAL))
    need(len(owners)==85 and SCENES<=set(dep.OWNERS) and set(SIX_SCENES)<=SCENES,"scene_scope")
    for o in owners:
        path=root/o;need(dep.zip2.fingerprint(path)==pins["Raft_Data/"+o][1:],"owner_pin")
        env=UnityPy.load(str(path));tables[o]=[r.path for r in env.file.externals]
        if o in dep.SUPPLEMENTAL:types[o]={pid:obj.type.name for pid,obj in env.file.objects.items()}
        for pid,obj in env.file.objects.items():
            k=(o,pid);kind=obj.type.name
            if kind=="Shader":
                t=obj.read_typetree();metas[k]=dep.shader_meta(t);rows[k],_=census.inventory_shader(t)
            elif kind=="Material":
                if o in dep.OWNERS:
                    t=obj.read_typetree(check_read=False);materials[k]=(dep.typed_pointer(t["m_Shader"]),dep.normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]))
                else:extra_materials.add(k)
            elif kind=="Texture2DArray" and o in dep.OWNERS:arrays.add(k)
            elif o in dep.OWNERS and kind in RENDERER_CLASSES:
                try:t=obj.read_typetree(check_read=False)
                except Exception:renderers[k]=(kind,None,"typetree_unreadable");continue
                v=t.get("m_Materials") if type(t) is dict else None
                if type(v) is not list:renderers[k]=(kind,None,"material_array_schema_unknown");continue
                need(len(v)<=4096,"renderer_slot_budget")
                renderers[k]=(kind,v,"decoded_nonempty" if v else "decoded_empty")
            elif o in dep.OWNERS and kind.endswith("Renderer"):
                # Outside the established six-class witness; no scope promotion.
                other_renderer_headers["scene" if o in SCENES else "non_scene"]+=1
        del env;gc.collect()
    known=set(rows);need((len(known),len(materials),len(arrays))==(225,1556,9),"source_population")
    edges={k:{v for p in metas[k]["ptrs"] if (v:=census.source_target(k[0],p,tables,types,known)) is not None} for k in known}
    need(sum(map(len,edges.values()))==116,"graph_scope")
    shader_of={};weights=Counter();aw=Counter()
    for k,(ptr,texenv) in materials.items():
        sh=census.source_target(k[0],ptr,tables,types,known);shader_of[k]=sh
        if sh is not None:weights[sh]+=1
        n=sum(dep.resolve(k[0],p,tables)[0] in arrays for p,_ in texenv.values())
        if n:need(sh is not None,"array_root_missing");aw[sh]+=n
    need(sum(weights.values())==1542 and len(shader_of)==1556 and sum(aw.values())==28,"material_population")
    need(gap.reachability(rows,edges,weights,aw)==prior_gap["reachability"],"gap_replay")
    result=join(renderers,tables,materials,extra_materials,shader_of,rows,edges)
    six=result["historical_six_scenes"]
    need(six["material_slots"]==1639 and six["slot_states"].get("null_material",0)==4,"historical_six_scene_slot_replay")
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    return dict(status="OBSERVED_P05_ORIGINAL_RENDERER_SHADER_FANOUT",prior_full_program_census_replay_exact=True,prior_transitive_gap_replay_exact=True,
        source_owner_files=85,original_renderer_owner_scope=82,original_scene_scope=40,source_materials=1556,source_exact_material_links=1542,source_shader_objects=225,
        renderer_classes_scope=sorted(RENDERER_CLASSES),other_renderer_class_headers_outside_scope=dict(other_renderer_headers),supplemental_material_objects_outside_prior_census=len(extra_materials),
        historical_six_scene_material_slots_replayed=True,scopes=result,original_source_unchanged=True,source_only=True,
        export_dummy_status_verified=False,runtime_draw_visibility_verified=False,shader_program_android_equivalence_verified=False,
        original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-renderer-fanout-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        # Publish compact phase counts to logs, full anonymous weights to safe artifact.
        print("GT_P05_ORIGINAL_RENDERER_FANOUT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"receipt_integrity","prior_scope","slot_state","slot_partition","shader_weight_partition","program_census_replay","scene_scope","owner_pin","renderer_slot_budget","source_population","graph_scope","array_root_missing","material_population","gap_replay","historical_six_scene_slot_replay","source_mutation","paths"}
        print("GT_P05_ORIGINAL_RENDERER_FANOUT_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
