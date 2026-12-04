"""Private source-bound route collision and render-state representability census.
No orphan pairing, engine route selection, ShaderLab admission or runtime claim.
"""
import hashlib,json
from collections import defaultdict,Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_parameters as parameters

def history():
    parameters.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47407261779.json").read_text());q=a["observation"]
    direct.need(a["run"]==47407261779 and a["job"]==145301026991 and a["head"]=="fc04e35ae26689ecfc14a17bedb14a1aa544160e" and a["conclusion"]=="success" and a["authored_controls"]==45 and a["artifact"]["id"]==15880625559
        and q["status"]==direct.MULTI_PARAMETER_PASS and q["source_owners_rehashed"] is True and q["multi_parameter_measurement_complete"] is True and q["multi_parameter_bindings_all_exact"] is True
        and q["multi_parameter_blobs_decoded"]==q["multi_parameter_blobs_observed"]==381 and q["multi_parameter_blob_failures"]=={}
        and q["multi_parameter_stage_census"]["counts"]==dict(accepted=1435,named_cb_offsets_exact=1435,observed=1435,parameter_decoded=1435,resource_binding_exact=1435,vertex_semantics_exact=708)
        and q["multi_parameter_stage_census"]["failures"]=={} and q["multi_parameter_pair_census"]["counts"]==dict(accepted=524,bound_stages_admitted=524,observed=524,original_signature_exact=524,vulkan_locations_exact=524)
        and q["multi_parameter_pair_census"]["failures"]=={} and q["multi_parameter_orphan_vs_census"]["counts"]["accepted"]==184 and q["multi_parameter_orphan_fs_census"]["counts"]["accepted"]==203
        and q["multi_parameter_stage_totals"]==dict(reflected_offsets=17855,sampler_bindings=3452,texture_bindings=3642,vertex_semantics_restored=3047)
        and all(q[k] is False for k in ("multi_parameter_runtime_upload_verified","multi_program_orphans_paired","multi_program_shaderlab_composed","multi_renderer_draw_verified","game_runtime","XAPK")),"multi_route_layout_history")

def keyword_key(key,count):
    # variant_key contains JSON-encoded tier and serialized keyword arrays.
    bucket,metadata=key;m={k:json.loads(v) for k,v in metadata}
    direct.need(not m.get("m_GlobalKeywordIndices") and not m.get("m_LocalKeywordIndices"),"multi_route_layout_keyword")
    ids=m.get("m_KeywordIndices")
    direct.need(type(ids) is list and len(ids)==len(set(ids)) and all(type(i) is int and 0<=i<count for i in ids),"multi_route_layout_keyword")
    return tuple(sorted(ids))

def classify(pairs,orphan_vs,orphan_fs):
    """Input private fingerprints and exact keyword tuples; never choose a row."""
    groups=defaultdict(list)
    for key,fingerprint in pairs:groups[key].append(fingerprint)
    v=Counter(orphan_vs);f=Counter(orphan_fs);keys=set(groups)|v.keys()|f.keys()
    c=Counter()
    for k in keys:
        rows=groups.get(k,[]);n=len(rows)
        if n:
            c["paired_keyword_sets"]+=1
            if n==1:c["singleton_pair_sets"]+=1
            elif len(set(rows))==1:c["duplicate_byte_identical_pair_sets"]+=1
            else:c["conflicting_pair_sets"]+=1
            if v[k] or f[k]:c["paired_sets_with_orphans"]+=1
            if n==1 and not v[k] and not f[k]:c["unambiguous_singleton_sets"]+=1
        else:c["orphan_only_sets"]+=1
        if v[k] and f[k]:c["sets_with_both_orphan_stages"]+=1
    return dict(pairs_observed=len(pairs),orphan_vs_observed=len(orphan_vs),orphan_fs_observed=len(orphan_fs),**{k:c[k] for k in ("paired_keyword_sets","singleton_pair_sets","duplicate_byte_identical_pair_sets","conflicting_pair_sets","paired_sets_with_orphans","unambiguous_singleton_sets","orphan_only_sets","sets_with_both_orphan_stages")})

def bound_fingerprint(temp,result):
    direct.need(result["accepted"] is True,"multi_route_layout_bound_stage")
    folder=temp/f'bound-{result["number"]:04d}'
    files=[folder/"varying-bound.hlsl",folder/"varying-bound.spv"]
    direct.need(all(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=16*1024**2 for p in files),"multi_route_layout_bound_stage")
    return tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in files)

def observe_routes(parsed,route_rows,results,lookup,temp,out):
    from scripts.gt_original_921_keyword_routes import shaderlab_layout
    direct.need(out["multi_parameter_bindings_all_exact"] is True and len(route_rows)==7,"multi_route_layout_population")
    out["phase"]="multi_route_keyword_projection"
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    direct.need(len(names)==len(flags)==len(set(names))==37,"multi_route_layout_keyword")
    pass_rows=[]
    for pi,(v,f,paired,ov,of) in enumerate(route_rows):
        p=[]
        for k in sorted(paired,key=repr):
            vr=results[lookup[pi,1,k]];fr=results[lookup[pi,0,k]]
            # Hash each compiled bound stage AND HLSL, conservatively retaining
            # differences in source text, not claiming semantic equivalence.
            p.append((keyword_key(k,len(names)),bound_fingerprint(temp,vr)+bound_fingerprint(temp,fr)))
        pass_rows.append(classify(p,[keyword_key(k,len(names)) for k in ov],[keyword_key(k,len(names)) for k in of]))
    direct.need(sum(x["pairs_observed"] for x in pass_rows)==524 and sum(x["orphan_vs_observed"] for x in pass_rows)==184 and sum(x["orphan_fs_observed"] for x in pass_rows)==203,"multi_route_layout_population")
    out.update(multi_route_layout_per_pass=pass_rows,multi_route_layout_totals={k:sum(x[k] for x in pass_rows) for k in pass_rows[0]},
        multi_route_keyword_projection_complete=True,multi_route_bucket_or_tier_collapse_authorized=False,multi_route_orphans_paired=False,multi_route_engine_selection_verified=False)
    out["phase"]="multi_route_original_property_render_state_layout"
    passes=[dict(subshader=si,pass_index=pi,original_state=p["m_State"]) for si,sub in enumerate(parsed["m_SubShaders"]) for pi,p in enumerate(sub["m_Passes"])]
    direct.need(len(passes)==7,"multi_route_layout_population")
    rows=[{"subshader":p["subshader"],"pass":p["pass_index"],"original_state":p["original_state"]} for p in passes]
    out.update(multi_route_layout_strict_serialized=False,multi_route_layout_property_count=27,multi_route_layout_pass_count=7)
    try:
        layout,stats=shaderlab_layout(parsed,rows,expected_property_count=27)
        direct.need(stats["original_authored_property_count"]==27 and stats["original_render_states_serialized"]==7 and bool(layout),"multi_route_layout_population")
        out["multi_route_layout_strict_serialized"]=True
    except (ValueError,KeyError,TypeError,IndexError) as e:
        # Never publish property names, state values, or raw exceptions.
        safe={"PROPERTY_FLAGS_OR_ATTRIBUTES","PROPERTY_TEXTURE_DEFAULT","original_921_property_count_drift","multi_route_layout_population"}
        out["multi_route_layout_failure"]=str(e) if str(e) in safe else type(e).__name__
    out.update(multi_route_layout_measurement_complete=True,multi_route_shaderlab_composed=False,multi_route_runtime_verified=False)
