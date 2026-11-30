"""Independent source-only Fire34 contract, not on-screen fire identification.
No names, private source IDs, material values, raw pixels or shader bytes leave.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from scripts import t3_original_renderer_shader_impact as source
from scripts import t3_original_particle_shader_state as states
from scripts.t3_original_particle_emitter_semantics import hint_categories, local_gameobject_name, EXPECTED_RANKS
from scripts.b21_scene_lightmap_links import verify_source
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.t3_original_texture_stream_dependencies import manifest_stream_index
from scripts.t3_original_particle_texture_targets import assess
from scripts.a12_probe_original_blur_passes import SHADER_OWNERS
from scripts.w1_stage_zip2_owners import fingerprint

STATUS="OBSERVED_ORIGINAL_FIRE34_SOURCE_RESOURCE_CONTRACT"

def need(ok,code):
    if not ok:raise ValueError(code)

def select(ranks,rows):
    # Rejoin BOTH rank-34 cohorts, do not infer identity from a tied rank.
    need(sorted(ranks.values(),reverse=True)==EXPECTED_RANKS,"rank_population")
    keys={k for k,n in ranks.items() if n==34};groups=defaultdict(list);seen=set()
    for shader,rid,n,tags in rows:
        need(shader in keys and (shader,rid) not in seen and type(n) is int and 1<=n<=256
             and set(tags)<={"fire_like","smoke_like","water_like"},"row_schema")
        seen.add((shader,rid));groups[shader].append((n,set(tags)))
    need(set(groups)==keys and len(seen)==34,"rank34_renderer_coverage")
    classes={}
    for k,rr in groups.items():
        need(len(rr)==17 and sum(n for n,_ in rr)==34,"rank34_slot_coverage")
        labels={tag for _,tags in rr for tag in tags}
        need(len(labels)==1 and all(tags==labels for _,tags in rr),"rank34_hint_ambiguity")
        tag=next(iter(labels));need(tag in ("fire_like","smoke_like") and tag not in classes,"rank34_hint_ambiguity")
        classes[tag]=k
    need(set(classes)=={"fire_like","smoke_like"},"rank34_hint_coverage")
    return classes["fire_like"]

def pass_contract(parsed):
    subs=parsed.get("m_SubShaders")
    need(type(subs) is list and 0<len(subs)<=16,"subshader_scope")
    counts=Counter();rows=[]
    for sub in subs:
        passes=sub.get("m_Passes");need(type(passes) is list and 0<len(passes)<=64,"pass_scope")
        for p in passes:
            counts["passes"]+=1
            if p.get("m_Type")!=0:
                counts["non_normal"]+=1;continue
            counts["normal"]+=1
            try:q=states.classify_state(p["m_State"])
            except (ValueError,TypeError,KeyError):
                counts["state_unresolved"]+=1;continue
            counts["state_classified"]+=1
            rows.append(q)
    need(counts["passes"]==counts["non_normal"]+counts["normal"]
         and counts["normal"]==counts["state_classified"]+counts["state_unresolved"],"pass_accounting")
    return dict(subshaders=len(subs),pass_count=counts["passes"],normal_passes=counts["normal"],
                non_normal_passes=counts["non_normal"],classified_states=counts["state_classified"],
                unresolved_normal_states=counts["state_unresolved"],classified_state_rows=rows)

def slot_contract(materials,resolve):
    counts=Counter();typed=Counter()
    for owner,slots in materials:
        for ptr,uv in slots.values():
            counts["total"]+=1
            counts["uv_complete" if uv is not None else "uv_unknown"]+=1
            fid,pid=ptr
            if pid==0:
                need(fid==0,"null_pointer_shape");counts["null"]+=1;continue
            target,cls=resolve(owner,ptr)
            if cls=="Texture2D":
                counts["typed_texture2d"]+=1;typed[target]+=1
            elif cls=="outside_pinned_owners":counts["outside_pinned_owners"]+=1
            else:counts["other_or_unresolved"]+=1
    need(counts["total"]==sum(counts[k] for k in ("null","typed_texture2d","outside_pinned_owners","other_or_unresolved"))
         and counts["total"]==counts["uv_complete"]+counts["uv_unknown"],"slot_accounting")
    return {k:counts[k] for k in ("total","null","typed_texture2d","outside_pinned_owners","other_or_unresolved","uv_complete","uv_unknown")},typed

def scan(root,manifest):
    import UnityPy
    ranks={};mats={}
    q=source.load_original(root,manifest,private_particle_slot_counts=ranks,private_particle_materials=mats)
    need(q["status"]==source.STATUS and q["six_original_scenes_sha_verified"] is True
         and q["original_particle_Shader48_ranked_material_slot_use_no_identity"]==EXPECTED_RANKS
         and set(ranks)==set(mats),"source_auth")
    inverse={}
    for shader,keys in mats.items():
        for m in keys:
            need(m not in inverse,"material_shader_alias");inverse[m]=shader
    rows=[]
    for scene,pin in source.SCENE_PINS.items():
        p=root/"Raft_Data"/scene;verify_source(p,pin)
        f=UnityPy.load(str(p)).file;byid={o.path_id:o for o in f.objects.values()};ext=[x.path for x in f.externals]
        for o in byid.values():
            if o.type.name!="ParticleSystemRenderer":continue
            d=o.read_typetree(check_read=False);slots=Counter()
            for ptr in d["m_Materials"]:
                m=resolve_pointer(scene,ext,ptr);s=inverse.get(m)
                if s is not None and ranks[s]==34:slots[s]+=1
            if slots:
                tags=hint_categories(local_gameobject_name(d,byid))
                rows.extend((s,(scene,o.path_id),n,tags) for s,n in slots.items())
    key=select(ranks,rows)
    files={}
    def file(owner):
        if owner not in files:
            need(owner in source.SHADER_OWNERS_SELECTED,"owner_not_pinned")
            p=root/"Raft_Data"/owner
            need(not p.is_symlink() and fingerprint(p)==SHADER_OWNERS[owner],"owner_sha")
            files[owner]=UnityPy.load(str(p)).file
        return files[owner]
    def obj(key,cls):
        o=file(key[0]).objects.get(key[1])
        need(o is not None and o.type.name==cls,"typed_source_identity")
        return o
    parsed=obj(key,"Shader").read_typetree()["m_ParsedForm"]
    passes=pass_contract(parsed)
    materials=[];need(0<len(mats[key])<=34,"material_scope")
    for m in sorted(mats[key]):
        d=obj(m,"Material").read_typetree()
        ext=[x.path for x in file(m[0]).externals]
        need(resolve_pointer(m[0],ext,d["m_Shader"])==key,"material_shader_identity")
        materials.append((m[0],normalize_texenvs(d["m_SavedProperties"]["m_TexEnvs"])))
    def resolve(owner,ptr):
        k=resolve_pointer(owner,[x.path for x in file(owner).externals],dict(m_FileID=ptr[0],m_PathID=ptr[1]))
        need(k is not None,"nonnull_target")
        if k[0] not in source.SHADER_OWNERS_SELECTED:return k,"outside_pinned_owners"
        o=file(k[0]).objects.get(k[1])
        return k,o.type.name if o is not None else "unresolved"
    slots,typed=slot_contract(materials,resolve)
    # Existing strict stream verifier accepts only the three material owners.
    eligible={k:n for k,n in typed.items() if k[0] in source.MATERIAL_OWNERS}
    records={}
    for k in eligible:
        d=obj(k,"Texture2D").read_typetree()
        records[k]=("Texture2D",{f:d.get(f) for f in ("m_Width","m_Height","m_TextureFormat","m_CompleteImageSize","m_StreamData")})
    stream=None
    if eligible:
        try:
            s=assess(eligible,records,manifest_stream_index(manifest),root/"Raft_Data",
                     expected_local=sum(eligible.values()),expected_distinct=len(eligible))
            stream={k:v for k,v in s.items() if type(v) is int and k!="schema_version"}
        except (ValueError,TypeError,KeyError):pass
    return dict(status=STATUS,rank34_fire_renderer_memberships=17,rank34_fire_slots=34,
                rank34_smoke_renderer_memberships=17,rank34_smoke_slots=34,rank_tie_distinguished=True,
                material_objects=len(materials),material_shader_links_verified=len(materials),
                pass_contract=passes,texture_slots=slots,distinct_typed_texture2d=len(typed),
                stream_eligible_texture2d=len(eligible),stream_eligible_bindings=sum(eligible.values()),
                stream_metadata_counts=stream,stream_metadata_accepted=stream is not None,
                original_identifiers_exported=False,original_payload_exported=False,
                name_hint_is_not_onscreen_emitter_identity=True,original_game_runtime_verified=False,
                same_export_verified=False,black_fire_restored=False,production=False,android_device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    try:q=scan(a.original,a.manifest)
    except Exception:
        q=dict(status="INCONCLUSIVE",failure_reason="source_contract_or_coverage_unproven",
               original_identifiers_exported=False,original_payload_exported=False,
               black_fire_restored=False,production=False,android_device=False,XAPK=False)
    a.out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print(json.dumps(q,sort_keys=True))
    return 0 if q["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
