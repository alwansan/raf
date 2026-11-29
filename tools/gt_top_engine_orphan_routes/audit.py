"""Source-only classification of the eight vertex-only ForwardBase routes.
A unique projected FS and compatible signatures are evidence for a candidate
stage-sharing rule, not proof of Unity's original stage selection.
Do not install, substitute or discard any source route here.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile
from scripts import t3_original_renderer_shader_impact as original
from scripts import t3_original_top_shader_dxbc_feasibility as top
from scripts.gt_original_921_all_variants import authenticated_shader_reader,enumerate_all,stage_parameter_records
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.probe_original_compute_containers import scan_blob
from scripts.run_original_dxbc_translation_probe import version_tokens
from scripts.gt_original_921_semantics import verify_varyings
from tools.gt_top_resource_closure import selected_source_abi as abi

STATUS="OBSERVED_ORIGINAL_FORWARD_VERTEX_ONLY_SOURCE_CLASSIFICATION"
PUBLIC_ENGINE_BITS=frozenset(("DIRECTIONAL","LIGHTPROBE_SH","LIGHTMAP_ON","DIRLIGHTMAP_COMBINED","DYNAMICLIGHTMAP_ON",
                             "INSTANCING_ON","VERTEXLIGHT_ON","SHADOWS_SCREEN","SHADOWS_SHADOWMASK","LIGHTMAP_SHADOW_MIXING",
                             "FOG_LINEAR","FOG_EXP","FOG_EXP2"))

def need(ok,reason):
    if not ok:raise ValueError(reason)

def keywords(v,names):
    x=v["original_variant_metadata"]
    need(not x.get("m_GlobalKeywordIndices") and not x.get("m_LocalKeywordIndices"),"keyword_scope")
    i=x["m_KeywordIndices"]
    need(type(i) is list and len(i)==len(set(i)) and all(type(n) is int and 0<=n<len(names) for n in i),"keyword_indices")
    return frozenset(names[n] for n in i)

def envelope(v):
    x=v["original_variant_metadata"]
    return v["player_bucket"],x.get("m_ShaderHardwareTier"),tuple(x.get("m_GlobalKeywordIndices") or ()),tuple(x.get("m_LocalKeywordIndices") or ())

def projection(orphan,pairs,names):
    v=orphan["variant"];bits=keywords(v,names)
    same=[p for p in pairs if (p["subshader"],p["pass"])==(orphan["subshader"],orphan["pass"]) and envelope(p["fs"])==envelope(v)]
    subsets=[p for p in same if keywords(p["fs"],names)<bits]
    nearest=[]
    if subsets:
        distance=min(len(bits-keywords(p["fs"],names)) for p in subsets)
        nearest=[p for p in subsets if len(bits-keywords(p["fs"],names))==distance]
    exact=[p for p in same if keywords(p["fs"],names)==bits]
    # Do not treat order-insensitive identical sets as a missing bit.
    if exact:return dict(kind="exact_set_metadata_difference",candidate=None,removed=frozenset(),same_scope=len(same),nearest=len(exact))
    if not nearest:return dict(kind="no_subset",candidate=None,removed=frozenset(),same_scope=len(same),nearest=0)
    if len(nearest)!=1:return dict(kind="ambiguous_subset",candidate=None,removed=frozenset(),same_scope=len(same),nearest=len(nearest))
    p=nearest[0];removed=bits-keywords(p["fs"],names)
    if len(removed)!=1:return dict(kind="multiple_removed_bits",candidate=None,removed=removed,same_scope=len(same),nearest=1)
    return dict(kind="unique_one_bit_subset",candidate=p,removed=removed,same_scope=len(same),nearest=1)

def inventory(table,referenced):
    all_programs=set();unlinked=set();entries=Counter();unlinked_entries=Counter();mixed=0
    for i,(_,raw) in enumerate(table):
        hits=scan_blob(raw)["valid_dxbc_containers"]
        if len(hits)>1:mixed+=1
        for h in hits:
            off=h["offset_in_original_object"];data=raw[off:off+h["bytes"]]
            v=version_tokens(data);need(len(v)==1,"raw_program_stage")
            stage=v[0]["shader_stage_code"];ident=(stage,hashlib.sha256(data).hexdigest())
            all_programs.add(ident);entries[stage]+=1
            if i not in referenced:unlinked.add(ident);unlinked_entries[stage]+=1
    return all_programs,unlinked,dict(entries),dict(unlinked_entries),mixed

def references(pairs,orphans):
    variants=[p[r] for p in pairs for r in ("vs","fs")]+[o["variant"] for o in orphans]
    return {v["original_variant_metadata"]["m_BlobIndex"] for v in variants}

def compile_candidate(private,orphan,pair,passes,table,unique):
    # Keep each stage's own original bucket, ordinal, parameter index,
    # source SHA and keyword metadata. Never relabel the FS metadata.
    x={"subshader":orphan["subshader"],"pass":orphan["pass"],"vs":orphan["variant"],"fs":pair["fs"]}
    dirs={}
    for role,stage in (("vs",1),("fs",0)):
        ident=x[role]["program_ref"];need(ident[0]==stage,"source_stage_role")
        folder=private/role;folder.mkdir(mode=0o700)
        r=translate(unique[ident]["source_code"],stage,folder)
        need(r["dxbc_sha256"]==ident[1] and all(r[k] is True for k in
             ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"source_translation")
        dirs[ident]=role
    counts=stage_parameter_records([x],[],passes,table,private,dirs)
    need(counts["original_variant_stages_with_parameter_records"]==2 and
         counts["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==2 and
         counts["named_constant_buffer_candidate_stages_vulkan11_valid"]==2,"stage_parameter_proof")
    rows=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
    need(len(rows)==2 and [x["stage"] for x in rows]==[1,0],"stage_record_roles")
    report=abi.combined_candidate(private,rows,x,dirs)
    need(report["combined_entrypoints_compiled_and_validated"]==2,"combined_compile")
    return counts

def run(a,out):
    from tools.gt_top_material_pass_routes.audit import load_history
    history=load_history()
    use={};src=original.load_original(a.original,a.manifest,private_slot_counts=use)
    key=top.selected_high_use(use,src)
    tree=authenticated_shader_reader(a.original)(key);parsed=tree["m_ParsedForm"]
    tables=[(platform,records(parts)) for platform,parts in decoded_platforms(tree)]
    dx=[t for p,t in tables if p==4];need(len(dx)==1,"original_platform")
    table=dx[0]
    pairs,orphans,passes,unique=enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,linker=linked_program)
    packet,stats=keyword_routes(parsed,pairs,orphans,passes)
    for k in ("source_exact_keyword_routes_by_pass","source_keyword_universe_size_by_pass","source_unmatched_vertex_keyword_sets_by_pass"):
        need(stats[k]==history[k],"historical_route_shape")
    need(len(pairs)==33 and len(orphans)==8 and len(unique)==58 and all((o["subshader"],o["pass"],o["stage"])==(0,0,1) for o in orphans),"source_route_population")
    names=parsed["m_KeywordNames"]
    out.update(phase="raw_D3D11_table_inventory",original_paired_routes=33,original_vertex_only_routes=8,
               original_distinct_referenced_programs=58,original_serialized_platform_count=len(tables),
               original_D3D11_records=len(table))
    refs=references(pairs,orphans)
    all_programs,unlinked,entries,unlinked_entries,mixed=inventory(table,refs)
    need(set(unique)<=all_programs,"raw_inventory_covers_all_referenced_programs")
    out.update(raw_program_entries_by_stage=entries,raw_unlinked_entries_by_stage=unlinked_entries,
               raw_distinct_programs=len(all_programs),raw_distinct_unlinked_fragment_programs=sum(s==0 for s,h in unlinked-set(unique)),
               raw_distinct_unlinked_vertex_programs=sum(s==1 for s,h in unlinked-set(unique)),
               raw_multi_program_records=mixed,raw_table_inventory_verified=True)
    # All exact source passes retained. Only compare unpaired vertex variants
    # against the eight *same-pass* authenticated fragment variants.
    out["phase"]="source_keyword_projection"
    observations=[];projected=[];removed_sets=[];used=set();fs_programs=set();sig_ok=0;compiled=0
    for o in orphans:
        q=projection(o,pairs,names);p=q["candidate"];removed=q["removed"]
        row=dict(projection=q["kind"],same_scope_fragments=q["same_scope"],nearest_count=q["nearest"],
                 removed_keyword_count=len(removed),public_engine_bits=sorted(removed&PUBLIC_ENGINE_BITS),
                 other_removed_bit_count=len(removed-PUBLIC_ENGINE_BITS),signature_compatible=False,
                 private_combined_candidate_compiled=False)
        if p is not None:
            projected.append(p);removed_sets.append(removed)
            fs=p["fs"];used.add((fs["player_bucket"],fs["bucket_ordinal"]));fs_programs.add(fs["program_ref"])
            vs=unique[o["variant"]["program_ref"]]["source_code"];fs=unique[p["fs"]["program_ref"]]["source_code"]
            try:
                row["compatible_original_fragment_varying_records"]=verify_varyings(vs,fs)
                row["signature_compatible"]=True;sig_ok+=1
            except ValueError:
                row["signature_compatible"]=False
            if row["signature_compatible"]:
                try:
                    with tempfile.TemporaryDirectory(prefix="gt-orphan-abi-",dir=a.out.parent) as td:
                        counts=compile_candidate(Path(td),o,p,passes,table,unique)
                    row.update(private_combined_candidate_compiled=True,parameter_records_verified=2,
                               named_constant_buffer_offsets_verified=counts["named_constant_buffer_reflected_offsets_verified"],
                               original_varying_records_verified=counts["original_vertex_fragment_varying_records_matched"])
                    compiled+=1
                except (ValueError,RuntimeError,OSError,KeyError,TypeError) as e:
                    row["candidate_compile_failure_type"]=type(e).__name__
        observations.append(row);out["completed_orphan_analyses"]=len(observations)
    one_rule=len(removed_sets)==8 and len(set(removed_sets))==1
    all_exact=one_rule and len(projected)==8 and len(used)==8
    out.update(status=STATUS,phase="complete",observations=observations,
               projection_population=dict(Counter(x["projection"] for x in observations)),
               unique_one_bit_projected_candidates=len(projected),one_common_removed_keyword=one_rule,
               common_public_engine_bits=sorted(removed_sets[0]&PUBLIC_ENGINE_BITS) if one_rule else [],
               one_to_one_eight_fragment_projection=all_exact,distinct_projected_fragment_programs=len(fs_programs),original_signature_compatible_candidates=sig_ok,
               combined_candidate_pairs_compiled=compiled,combined_candidate_entries_compiled=compiled*2,
               all_eight_source_derived_candidate_pairs_feasible=all_exact and sig_ok==compiled==8,
               original_stage_sharing_verified=False,original_missing_fragment_program_recovered=False,
               production_admission_blocked=True,production_installation_performed=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",production=False,XAPK=False,android_device=False,
                             original_game_runtime_verified=False,white_mesh_repair_verified=False,
                             original_stage_sharing_verified=False,production_admission_blocked=True)
    try:run(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("keyword_scope","keyword_indices","raw_program_stage","source_stage_role","source_translation",
                      "stage_parameter_proof","stage_record_roles","combined_compile","original_platform","historical_route_shape",
                      "source_route_population","raw_inventory_covers_all_referenced_programs"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_ORPHAN_ROUTES "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
