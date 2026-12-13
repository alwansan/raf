#!/usr/bin/env python3
"""Private original stage translation; candidate identity is source-only."""
import argparse,contextlib,gc,hashlib,json,shutil
from collections import Counter
from pathlib import Path
from scripts import gt_p05_historical_post23_weighted_residual as hist
from scripts.gt_p05_historical_post23_weighted_residual import (
    fan,census,dep,SCENES,SIX_SCENES,RENDERER_CLASSES,need,admission,source_weights,classify,shape)
from tools.gt_full_b46_native_arrays import shader_program_census as pc
from scripts.w1_recover_graphics_programs import translate
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-historical-post23-weighted-residual-actual-49078007504.json")
FLAGS=("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")

def previous():
    r=json.loads(PROOF.read_text())
    need(r["run"]==49078007504 and r["head"]=="3711a62d2771e9cbda927e5618bb15e7fb0b7718" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["artifact_api_and_upload_log_digest_agree"],"prior_receipt")
    q=r["observed"]
    need(q["status"]=="OBSERVED_P05_HISTORICAL_POST23_WEIGHTED_RESIDUAL_CANDIDATES" and len(q["anonymous_priority"])==35 and not q["same_export_residual_guid_identity_verified"],"prior_scope")
    top=q["anonymous_priority"][0]
    need((top["scene_slots"],top["all_owner_slots"],top["source_material_documents"],top["source_passes"],top["source_stage_slots"])==(10721,10724,3,3,50) and top["scene_slots"]>q["anonymous_priority"][1]["scene_slots"],"prior_top")
    return q

def select_target(top,groups,names,source,raw):
    need(top["state"]=="unique_name_weight_and_raw_shape_candidate" and top["original_name_candidates"]==top["anonymous_raw_shape_matches"]==1,"candidate_state")
    digests={k:hashlib.sha256(n.encode("utf-8")).hexdigest() for k,n in names.items()}
    counts=Counter(digests.values())
    matches=[k for k,d in digests.items() if counts[d]==1 and groups.get(d)==top["historical_material_documents"] and shape(source[k])==shape(top)]
    need(len(matches)==1 and sum(shape(x)==shape(top) for x in raw)==1,"candidate_ambiguous")
    return matches[0]

def dedup_programs(items):
    result={};occurrences=Counter()
    for st,code in items:
        need(type(st) is int and st in range(5) and type(code) is bytes and 0<len(code)<=16*1024*1024,"program_extent")
        key=(st,hashlib.sha256(code).digest())
        need(key not in result or result[key]==code,"program_hash_collision")
        result[key]=code;occurrences[st]+=1
    return result,occurrences

def translate_tree(tree,private):
    report,unique=census.inventory_shader(tree)
    need(report["status"]=="all_serialized_slots_linked","source_linkage")
    obs=report["observation"]
    subs,passes=pc.pass_slots(tree)
    tables=[pc.records(parts) for platform,parts in pc.decoded_platforms(tree) if platform==4]
    need(len(tables)==1 and len(passes)==3 and sum(map(len,passes))==50,"source_topology")
    items=[];per_pass=[]
    for row in passes:
        stages=Counter()
        for _,st,_,_,meta in row:
            code,_=pc.linked_program(meta,tables[0],st)
            items.append((st,code));stages[str(st)]+=1
        per_pass.append(dict(stages))
    programs,occ=dedup_programs(items)
    need(set(programs)==unique and sum(occ.values())==50 and len(programs)<=50,"independent_dedup")
    need(all(shutil.which(x) for x in ("vkd3d-compiler","spirv-val","spirv-cross","glslangValidator")),"translation_tools")
    private.mkdir(mode=0o700)
    results={str(st):dict(distinct=0,attempted=0,unsupported_stage=0,vulkan11_valid=0,hlsl_recovered=0,roundtrip_vulkan11_valid=0) for st in sorted(occ)}
    for i,((st,_),code) in enumerate(programs.items()):
        d=results[str(st)];d["distinct"]+=1
        if st not in (0,1):d["unsupported_stage"]+=1;continue
        folder=private/("program-%03d"%i);folder.mkdir(mode=0o700)
        result=translate(code,st,folder);d["attempted"]+=1
        need(all(type(result.get(k)) is bool for k in FLAGS),"translation_result")
        need(not result["hlsl_recovered"] or result["vulkan11_valid"],"translation_order")
        need(not result["roundtrip_vulkan11_valid"] or result["hlsl_recovered"],"translation_order")
        for k in FLAGS:d[k]+=int(result[k])
    return dict(source_subshaders=subs,source_passes=len(passes),source_stage_slots=50,source_stage_slots_by_pass=per_pass,
        source_stage_occurrences={str(k):v for k,v in occ.items()},source_unique_programs=len(programs),
        source_variant_pair_states=obs["route_states"],translation_by_stage=results,
        all_original_stages_roundtrip_valid=sum(x["roundtrip_vulkan11_valid"] for x in results.values())==len(programs),numeric_or_visual_equivalence=False)

def selftest():
    hist.selftest();previous()
    h=lambda n:hashlib.sha256(n.encode()).hexdigest()
    x=dict(zip(hist.FIELDS,(3,7,8,7,8,3,3,50,"all_serialized_slots_linked")))
    top=dict(x,state="unique_name_weight_and_raw_shape_candidate",original_name_candidates=1,anonymous_raw_shape_matches=1,historical_material_documents=3)
    assert select_target(top,{h("A"):3},{1:"A"},{1:x},[x])==1
    for g,n,s,r in [({h("A"):3},{1:"A",2:"A"},{1:x,2:x},[x]),({h("A"):3},{1:"A"},{1:x},[x,x]),({h("A"):2},{1:"A"},{1:x},[x]),({h("A"):3,h("B"):3},{1:"A",2:"B"},{1:x,2:x},[x])]:
        try:select_target(top,g,n,s,r)
        except ValueError as e:assert str(e)=="candidate_ambiguous"
        else:raise AssertionError("ambiguous fixture accepted")
    a,o=dedup_programs([(1,b"a"),(1,b"a"),(0,b"a"),(1,b"b")])
    assert len(a)==3 and o=={1:3,0:1}
    for item in [(9,b"x"),(0,b"")]:
        try:dedup_programs([item])
        except ValueError as e:assert str(e)=="program_extent"
        else:raise AssertionError("bad program admitted")
    print("GT_P05_TOP_RESIDUAL_TRANSLATION_CONTROLS_PASS")

def actual(a):
    import UnityPy
    prior,raw,groups=admission()
    replay={"status":"INCONCLUSIVE","phase":"admission"};dep.actual(a,replay)
    need(replay==census.admission(),"source_graph_replay")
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
    need(fan.join(renderers,tables,materials,extra_materials,shader_of,rows,edges)==prior["scopes"],"source_fanout_replay")
    names={k:v["name"] for k,v in metas.items()}
    source=source_weights(renderers,tables,materials,extra_materials,shader_of,rows)
    result=classify(groups,names,source,raw["anonymous_raw_dummy_shader_priority"])
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    replayed=dict(status="OBSERVED_P05_HISTORICAL_POST23_WEIGHTED_RESIDUAL_CANDIDATES",historical_run=43929698985,historical_artifact=14264742322,
        historical_dummy_materials=98,historical_dummy_guids=37,historical_name_digest_groups=35,historical_member_sha_verified=True,source_graph_replay_exact=True,source_fanout_replay_exact=True,
        original_source_unchanged=True,original_shader_objects=225,source_only=True,**result,current_postrestorer_recount_verified=False,
        same_export_residual_guid_identity_verified=False,name_digest_or_anonymous_shape_promoted=False,shader_program_android_equivalence_verified=False,
        original_identifiers_published=False,original_payloads_published=False,unity_executed=False,production=False,game=False,device=False,XAPK=False)
    need(replayed==previous(),"exact_priority_replay")
    target=select_target(result["anonymous_priority"][0],groups,names,source,raw["anonymous_raw_dummy_shader_priority"])
    path=root/target[0]
    env=UnityPy.load(str(path))
    obj=env.file.objects.get(target[1])
    need(obj is not None and obj.type.name=="Shader","candidate_object")
    t=obj.read_typetree()
    need(dep.shader_meta(t)==metas[target],"candidate_metadata")
    translated=translate_tree(t,a.work/"private-translation")
    need(all(dep.zip2.fingerprint(root/o)==pins["Raft_Data/"+o][1:] for o in owners),"source_mutation")
    return dict(status="OBSERVED_P05_TOP_WEIGHTED_RESIDUAL_PRIVATE_TRANSLATION",prior_run=49078007504,
        exact_priority_replay=True,private_source_candidate_unique=True,source_candidate=result["anonymous_priority"][0],
        **translated,original_source_unchanged=True,source_only=True,
        same_export_residual_guid_identity_verified=False,current_postrestorer_recount_verified=False,
        unity_executed=False,production=False,game=False,device=False,XAPK=False,
        original_identifiers_published=False,original_payloads_published=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("checkout","work","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:selftest();return
    try:
        need(all(x.is_absolute() for x in (a.checkout,a.work,a.out)) and not a.out.exists() and not a.out.is_relative_to(a.work),"paths")
        with (a.out.parent/"gt-p05-top-residual-translation-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=actual(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_RESIDUAL_TRANSLATION_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"prior_receipt","prior_scope","prior_top","candidate_state","candidate_ambiguous","program_extent","program_hash_collision","source_linkage","source_topology","independent_dedup","translation_tools","translation_result","translation_order","exact_priority_replay","candidate_object","candidate_metadata","raw_scope","historical_provenance","historical_member_digest","historical_scope","historical_summary","historical_name_groups","source_weight_replay","group_partition","source_graph_replay","source_fanout_replay","source_mutation","paths"}
        print("GT_P05_TOP_RESIDUAL_TRANSLATION_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
