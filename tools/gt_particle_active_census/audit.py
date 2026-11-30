"""Source-only, anonymous six-shader particle activation census.
No private original names, IDs, scene paths, assets or game pixels leave staging.
Saved active hierarchy and an enabled renderer do not establish emission at runtime.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from scripts import t3_original_renderer_shader_impact as source
from scripts.t3_original_particle_emitter_semantics import hint_categories, EXPECTED_RANKS
from scripts.b03_original_renderer_materials import pointer_shape
from scripts.b21_scene_lightmap_links import verify_source
from tools.gt_original_light_hierarchy.audit import Graph, local, flag
from tools.gt_remaining_scene_lighting.audit import kind
from pathlib import PurePosixPath

STATUS="OBSERVED_ORIGINAL_PARTICLE_SAVED_ACTIVATION_CENSUS"
STATES=("active_enabled","active_disabled","hierarchy_inactive","unknown")
EMITTER=("reciprocal","missing_or_ambiguous","unknown")
TAGS=("fire_like","smoke_like","water_like")

def need(ok,code):
    if not ok:raise ValueError(code)

def saved_state(chain,enabled):
    if not chain or any(v is not True and v is not False and v is not None for v in chain):
        return "unknown"
    if any(v is False for v in chain):return "hierarchy_inactive"
    if any(v is None for v in chain) or enabled is None:return "unknown"
    if enabled is True:return "active_enabled"
    if enabled is False:return "active_disabled"
    return "unknown"

def context(g,rid):
    state="unknown";emitter="unknown";tags=set();name_known=False
    try:
        d=g.body(rid)
        go=local(d.get("m_GameObject"),g.table,{("GameObject",1)})
        ids=g.ids(go);need(rid in ids,"renderer_owner_reciprocity")
        name=g.body(go).get("m_Name")
        name_known=type(name) is str and 0<len(name)<=4096
        tags=hint_categories(name) if name_known else set()
        candidates=[i for i in ids if kind(g.table[i])==("ParticleSystem",198)]
        if len(candidates)!=1:emitter="missing_or_ambiguous"
        else:
            p=g.body(candidates[0])
            if local(p.get("m_GameObject"),g.table,{("GameObject",1)})==go:
                emitter="reciprocal"
        chain=g.chain(g.transform_for(go),go)
        state=saved_state([row[0] for row in chain],flag(d.get("m_Enabled"))[0])
    except Exception:
        # Never publish private exceptions/IDs. Unresolved stays distinct.
        pass
    return state,emitter,tags,name_known

def summarize(ranks,rows):
    need(sorted(ranks.values(),reverse=True)==EXPECTED_RANKS,"rank_population")
    grouped=defaultdict(list);seen=set();slot_total=0
    for shader,renderer,n,state,emitter,tags,name_known in rows:
        need(shader in ranks and (shader,renderer) not in seen and type(n) is int and 1<=n<=256
             and state in STATES and emitter in EMITTER and set(tags)<=set(TAGS)
             and type(name_known) is bool and (name_known or not tags),"row_schema")
        seen.add((shader,renderer));grouped[shader].append((n,state,emitter,tags,name_known))
        slot_total+=n
    need(set(grouped)==set(ranks) and slot_total==sum(EXPECTED_RANKS),"slot_coverage")
    result=[]
    for shader,records in grouped.items():
        need(sum(x[0] for x in records)==ranks[shader],"slot_coverage")
        state_rows=Counter();state_slots=Counter();emitter_rows=Counter();hints=Counter()
        for n,state,emitter,tags,name_known in records:
            state_rows[state]+=1;state_slots[state]+=n;emitter_rows[emitter]+=1
            hints["name_known"]+=int(name_known)
            if state=="active_enabled" and emitter=="reciprocal":
                hints["saved_active_enabled_reciprocal"]+=1
                for tag in tags:hints["saved_active_enabled_reciprocal_"+tag]+=1
            for tag in tags:hints[tag]+=1
        result.append(dict(source_slot_rank=ranks[shader],renderer_memberships=len(records),
                           saved_state_renderers={k:state_rows[k] for k in STATES},
                           saved_state_slots={k:state_slots[k] for k in STATES},
                           emitter_owner={k:emitter_rows[k] for k in EMITTER},
                           **{k:hints[k] for k in ("name_known",*TAGS,"saved_active_enabled_reciprocal",
                              *("saved_active_enabled_reciprocal_"+t for t in TAGS))}))
    # Rank-34 tie is anonymous, not an invented persistent identity.
    result.sort(key=lambda row:(-row["source_slot_rank"],json.dumps(row,sort_keys=True)))
    need(result[0]["renderer_memberships"]==54,"particle108_renderer_coverage")
    return dict(status=STATUS,source_shader_groups=6,typed_slot_coverage=slot_total,
                renderer_shader_memberships=len(seen),distinct_typed_renderers=len({key[1] for key in seen}),
                groups=result,coverage_complete=True,original_identifiers_exported=False,
                name_hint_is_not_onscreen_emitter_identity=True,saved_activation_is_not_runtime_emission=True,
                original_game_runtime_verified=False,black_fire_restored=False,android_device=False,production=False,XAPK=False)

def scan(root,manifest):
    import UnityPy
    ranks={};mats={}
    q=source.load_original(root,manifest,private_particle_slot_counts=ranks,private_particle_materials=mats)
    need(q["status"]==source.STATUS and q["six_original_scenes_sha_verified"] is True
         and q["original_particle_Shader48_ranked_material_slot_use_no_identity"]==EXPECTED_RANKS
         and q["original_particle_typed_Shader48_material_slots"]==sum(EXPECTED_RANKS),"source_rank_identity")
    material_to_shader={}
    for shader,ms in mats.items():
        for m in ms:
            need(m not in material_to_shader,"material_shader_alias")
            material_to_shader[m]=shader
    rows=[]
    for scene,pin in source.SCENE_PINS.items():
        p=root/"Raft_Data"/scene;verify_source(p,pin)
        f=UnityPy.load(str(p)).file;g=Graph(list(f.objects.values()))
        ext=[row.path for row in f.externals];types={i:o.type.name for i,o in g.table.items()}
        for rid,obj in g.table.items():
            if obj.type.name!="ParticleSystemRenderer":continue
            d=obj.read_typetree(check_read=False)
            need(isinstance(d,dict) and type(d.get("m_Materials")) is list,"renderer_material_schema")
            slots=Counter()
            for ptr in d["m_Materials"]:
                state,fid,pid=pointer_shape(ptr,types,len(ext))
                if state=="null_material_slot":continue
                need(state=="external_target_unverified","material_pointer_shape")
                owner=PurePosixPath(ext[fid-1].replace(chr(92),"/")).name
                shader=material_to_shader.get((owner,pid))
                if shader is not None:slots[shader]+=1
            if slots:
                ctx=context(g,rid)
                rows.extend((shader,(scene,rid),n,*ctx) for shader,n in slots.items())
    return summarize(ranks,rows)

def main():
    p=argparse.ArgumentParser()
    for name in ("original","manifest","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    try:q=scan(a.original,a.manifest)
    except Exception:
        q=dict(status="INCONCLUSIVE",failure_reason="source_census_or_coverage_unproven",
               original_identifiers_exported=False,black_fire_restored=False,production=False,android_device=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print(json.dumps(q,sort_keys=True))
    return 0 if q["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
