"""Source-only equivalence audit for the eight ForwardBase projected pairs.

An equivalent private combined candidate is NOT proof of original engine
stage-sharing or admission to production. Keep original per-stage identities.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile
from tools.gt_top_engine_orphan_routes import audit as orphan
from scripts.gt_original_921_all_variants import authenticated_shader_reader,enumerate_all
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.gt_original_921_semantics import verify_varyings
from scripts import t3_original_renderer_shader_impact as original
from scripts import t3_original_top_shader_dxbc_feasibility as top

STATUS="OBSERVED_ORIGINAL_DERIVED_VERTEXLIGHT_PAIR_EQUIVALENCE"
need=orphan.need
PUBLIC=orphan.PUBLIC_ENGINE_BITS

def parameters(v,stage,source_pass,table):
    program=source_pass["original_vertex_program" if stage==1 else "original_fragment_program"]
    bucket,ordinal=v["player_bucket"],v["bucket_ordinal"]
    need(type(bucket) is int and type(ordinal) is int and bucket>=0 and ordinal>=0,"parameter_location")
    groups=program["m_ParameterBlobIndices"]
    need(bucket<len(groups) and ordinal<len(groups[bucket]),"parameter_location")
    idx=groups[bucket][ordinal]
    need(type(idx) is int and 0<=idx<len(table),"parameter_index")
    raw=table[idx][1];need(type(raw) is bytes and bool(raw),"parameter_bytes")
    return idx,raw

def normalized(r):
    # Compare only resolved metadata; omit original route ordinal and blob
    # index from equality, keeping those separate as independent observations.
    need(r["stage"] in (0,1),"stage_role")
    return (r["stage"],r["source_texture_sampler_bindings"],r["source_constant_buffer_layouts"])

def has_color(r):
    need(r["stage"]==1,"vertex_role")
    members=[m for b in r["source_constant_buffer_layouts"] for m in b["members"] if m["name"]=="unity_LightColor"]
    need(len(members)<=1,"member_ambiguity")
    if members:
        m=members[0]
        need(m["type"]==0 and m["matrix"] is False and m["array_size"]==8 and m["columns"]==4,"observed_light_member_schema")
    return bool(members)

def equal_bytes(a,b):
    need(type(a) is bytes and type(b) is bytes and bool(a) and bool(b),"candidate_bytes")
    return a==b

def observe(*,keys,projected_vs,paired_vs,projected_fs,paired_fs,projected_params,paired_params,
            projected_records,paired_records,projected_body,paired_body):
    need(len(projected_records)==len(paired_records)==2 and
        [r["stage"] for r in projected_records]==[1,0] and [r["stage"] for r in paired_records]==[1,0],"stage_record_roles")
    need("VERTEXLIGHT_ON" in keys,"vertexlight_bit")
    need(len(projected_params)==len(paired_params)==2 and all(len(x)==2 for x in projected_params+paired_params),"parameter_population")
    for records_,params in ((projected_records,projected_params),(paired_records,paired_params)):
        need(all(r["original_parameter_blob_index"]==p[0] for r,p in zip(records_,params)),"parameter_record_binding")
    same_fs=equal_bytes(projected_fs,paired_fs)
    same_vs=equal_bytes(projected_vs,paired_vs)
    same_vp=equal_bytes(projected_params[0][1],paired_params[0][1])
    same_fp=equal_bytes(projected_params[1][1],paired_params[1][1])
    same_vlayout=normalized(projected_records[0])==normalized(paired_records[0])
    same_flayout=normalized(projected_records[1])==normalized(paired_records[1])
    same_body=equal_bytes(projected_body,paired_body)
    need(same_fs and same_fp and same_flayout,"fixed_fragment_identity")
    member=has_color(projected_records[0]);paired_member=has_color(paired_records[0])
    exact=same_vs and same_vp and same_vlayout and same_body
    return dict(public_engine_bits=sorted(keys&PUBLIC),other_keyword_count=len(keys-PUBLIC),
        same_vertex_program_bytes=same_vs,same_vertex_parameter_blob_index=projected_params[0][0]==paired_params[0][0],
        same_vertex_parameter_bytes=same_vp,same_vertex_resolved_bindings=same_vlayout,
        same_projected_fragment_bytes=same_fs,same_projected_fragment_parameter_bytes=same_fp,
        same_projected_fragment_resolved_bindings=same_flayout,
        same_combined_candidate_body_bytes=same_body,projected_vertex_light_member=member,
        paired_vertex_light_member=paired_member,exact_private_candidate_equivalence=exact)

def summarize(rows):
    need(len(rows)==8,"eight_rows")
    count={k:sum(r[k] is True for r in rows) for k in (
        "same_vertex_program_bytes","same_vertex_parameter_blob_index","same_vertex_parameter_bytes",
        "same_vertex_resolved_bindings","same_projected_fragment_bytes","same_projected_fragment_parameter_bytes",
        "same_projected_fragment_resolved_bindings","same_combined_candidate_body_bytes","projected_vertex_light_member",
        "paired_vertex_light_member","exact_private_candidate_equivalence")}
    need(count["same_projected_fragment_bytes"]==count["same_projected_fragment_parameter_bytes"]==
        count["same_projected_fragment_resolved_bindings"]==8,"fragment_population")
    need(count["projected_vertex_light_member"]==4,"historical_member_population")
    absent=[r for r in rows if not r["projected_vertex_light_member"]]
    present=[r for r in rows if r["projected_vertex_light_member"]]
    # These classifications are observations, not forced predictions. A
    # divergent result remains visible and will require an explicit follow-up.
    return dict(status=STATUS,observations=rows,counts=count,
        absent_member_exact_candidate_equivalences=sum(r["exact_private_candidate_equivalence"] for r in absent),
        present_member_exact_candidate_equivalences=sum(r["exact_private_candidate_equivalence"] for r in present),
        all_four_absent_member_routes_exact_candidate_equivalent=all(r["exact_private_candidate_equivalence"] for r in absent),
        all_four_present_member_routes_distinct_vertex_bytes=all(not r["same_vertex_program_bytes"] for r in present),
        original_stage_sharing_verified=False,original_missing_fragment_program_recovered=False,
        runtime_all_routes_verified=False,production_admission_blocked=True,
        original_game_runtime_verified=False,white_mesh_repair_verified=False,
        production=False,android_device=False,XAPK=False)

def run(a,out):
    from tools.gt_top_material_pass_routes.audit import load_history
    previous=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46230939922.json").read_text())
    need(previous["run"]==46230939922 and previous["head"]=="58a3d5f3c62edf0ff1b273023e5f5f7bf6ca812b" and
        previous["status"]=="OBSERVED_ISOLATED_SOURCE_VERTEXLIGHT_UNIFORMS" and previous["source_route_member_coverage"]==4 and
        previous["counts"]["active_source_uniform_matches"]==12 and previous["original_stage_sharing_verified"] is False,"previous_source_uniform_receipt")
    history=load_history();use={}
    src=original.load_original(a.original,a.manifest,private_slot_counts=use)
    key=top.selected_high_use(use,src)
    tree=authenticated_shader_reader(a.original)(key);parsed=tree["m_ParsedForm"];names=parsed["m_KeywordNames"]
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"source_platform");table=tables[0]
    pairs,orphans,passes,unique=enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,linker=linked_program)
    _,stats=keyword_routes(parsed,pairs,orphans,passes)
    for k in ("source_exact_keyword_routes_by_pass","source_keyword_universe_size_by_pass","source_unmatched_vertex_keyword_sets_by_pass"):
        need(stats[k]==history[k],"historical_route_shape")
    need(len(pairs)==33 and len(orphans)==8 and len(unique)==58,"source_population")
    by_pass={(p["subshader"],p["pass"]):p for p in passes}
    used=set();rows=[];out["phase"]="independent_pair_equivalence"
    for o in orphans:
        need((o["subshader"],o["pass"],o["stage"])==(0,0,1),"orphan_scope")
        q=orphan.projection(o,pairs,names);p=q["candidate"]
        need(q["kind"]=="unique_one_bit_subset" and q["removed"]=={"VERTEXLIGHT_ON"} and p is not None,"projection_rule")
        f=p["fs"];v=o["variant"];b=p["vs"];loc=(f["player_bucket"],f["bucket_ordinal"])
        need(loc not in used,"projection_duplicate");used.add(loc)
        sp=by_pass[(o["subshader"],o["pass"])]
        x=(parameters(v,1,sp,table),parameters(f,0,sp,table))
        y=(parameters(b,1,sp,table),parameters(f,0,sp,table))
        ov,pv,fs=(unique[r["program_ref"]]["source_code"] for r in (v,b,f))
        verify_varyings(ov,fs);verify_varyings(pv,fs)
        with tempfile.TemporaryDirectory(prefix="gt-vl-equivalence-",dir=a.out.parent) as td:
            root=Path(td);on=root/"projected";off=root/"paired";on.mkdir(mode=0o700);off.mkdir(mode=0o700)
            orphan.compile_candidate(on,o,p,passes,table,unique)
            # Use the existing stage-preserving compiler with the authentic
            # paired VS metadata. No keyword or parameter relabeling.
            exact=dict(subshader=p["subshader"],**{"pass":p["pass"]},stage=1,variant=b)
            orphan.compile_candidate(off,exact,p,passes,table,unique)
            r1=json.loads((on/"original-private-parameter-records.json").read_text())["stage_records"]
            r2=json.loads((off/"original-private-parameter-records.json").read_text())["stage_records"]
            row=observe(keys=orphan.keywords(v,names),projected_vs=ov,paired_vs=pv,projected_fs=fs,paired_fs=fs,
                projected_params=x,paired_params=y,projected_records=r1,paired_records=r2,
                projected_body=(on/"combined-explicit-wrapper.txt").read_bytes(),paired_body=(off/"combined-explicit-wrapper.txt").read_bytes())
        rows.append(row);out["completed_comparisons"]=len(rows)
    need(len(used)==8,"projection_population")
    out.update(summarize(rows));out.update(phase="complete",source_metadata_pairs_compared=8,compiled_candidate_pairs=16,
        compiled_entrypoints=32,original_source_only=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",production=False,XAPK=False,android_device=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False,original_stage_sharing_verified=False,production_admission_blocked=True)
    try:run(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("parameter_location","parameter_index","parameter_bytes","stage_role","vertex_role","member_ambiguity",
            "observed_light_member_schema","candidate_bytes","stage_record_roles","vertexlight_bit","parameter_population",
            "parameter_record_binding","fixed_fragment_identity","eight_rows","fragment_population","historical_member_population",
            "previous_source_uniform_receipt","source_platform","historical_route_shape","source_population","orphan_scope",
            "projection_rule","projection_duplicate","projection_population"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_VERTEXLIGHT_EQUIVALENCE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
