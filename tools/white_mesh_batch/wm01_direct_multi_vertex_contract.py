"""Exact standard vertex attribute semantic/mask census, with pinned source
payload history. Never supply missing vertex bytes or guess default values.
Only standard Unity attribute ordinals and bounded DXBC masks are public.
"""
import json
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_unity_material_population as prior

def history():
    prior.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47457236082.json").read_text());q=a["observation"];m=q["multi_draw_input_mesh"];v=q["multi_draw_inputs_totals"]["vertex"]
    direct.need(a["run"]==47457236082 and a["job"]==145473673641 and a["head"]=="3f2f00662d075bbdde26228a04481797842d3d7f" and a["conclusion"]=="success" and a["authored_controls"]==179 and a["artifact"]["id"]==15904574845
        and q["status"]=="OBSERVED_WM01_ADDITIONAL_DRAW_INPUT_CENSUS" and q["source_owners_rehashed"] is True and q["multi_draw_inputs_measurement_complete"] is True
        and q["multi_draw_inputs_projection_counts"]==prior.COUNTS and q["multi_draw_inputs_parameter_blobs_decoded"]==145 and q["multi_draw_inputs_totals"]["pairs"]==215
        and m["vertices"]==26310 and m["triangles_by_ordered_slot"]==[2078,32160,1344] and m["vertex_bytes"]==841920 and m["index_bytes"]==213492
        and m["raw_vertex_payload_authenticated"] is True and m["source_stream_payload"] is True and m["source_stream"]["stream_providers_rehashed"] is True and m["source_stream"]["stream_provider_bytes_authenticated"]==545736336
        and m["geometry"]["position_vertices_examined"]==m["geometry"]["uv0_vertices_examined"]==26310 and m["geometry"]["geometric_triangles_examined"]==35582
        and m["geometry"]["position_nonfinite"]==m["geometry"]["uv0_nonfinite"]==m["geometry"]["zero_cross_product_triangles"]==0 and m["geometry"]["uv0_constant"] is False
        and v==dict(component_fill_required_records=215,component_type_compatible_records=860,missing_channel_records=215,present_channel_records=860,system_value_records=40,used_component_extent_exact_records=645,used_user_records=1075)
        and all(q[k] is False for k in ("multi_draw_inputs_vertex_fetch_verified","multi_draw_inputs_runtime_upload_verified","multi_draw_inputs_engine_route_selected","multi_draw_inputs_production_authorized","multi_renderer_draw_verified","game_runtime","XAPK")),"multi_vertex_contract_history")
    return q

def channel_rows(channels):
    direct.need(type(channels) is list and 0<len(channels)<=14,"multi_vertex_contract_schema")
    out=[]
    for i,c in enumerate(channels):
        direct.need(all(type(c[k]) is int and 0<=c[k]<=255 for k in ("stream","offset","format","dimension")),"multi_vertex_contract_schema")
        if not c["dimension"]:continue
        d=c["dimension"]%16
        direct.need(1<=d<=4 and c["format"]<=11,"multi_vertex_contract_schema")
        out.append(dict(attribute=i,stream=c["stream"],offset=c["offset"],format=c["format"],dimension_low_nibble=d,high_nibble_present=c["dimension"]>=16))
    return out

def signature_rows(signature,channels):
    from tools.white_mesh_batch.wm01_direct_multi_draw_inputs import semantic_channel
    result=[]
    for x in signature:
        if x["system_value"] or not x["used_mask"]:continue
        attr=semantic_channel(x["semantic"],x["index"])
        mask=x["used_mask"];typ=x["type"]
        direct.need(type(mask) is int and 1<=mask<=15 and typ in (1,2,3),"multi_vertex_contract_schema")
        if attr is None:
            result.append(dict(attribute=-1,status="unmapped",used_mask=mask,missing_mask=mask,component_type=typ,dimension=0,format=-1))
            continue
        ch=channels[attr] if attr<len(channels) else {}
        dim=ch.get("dimension",0)%16
        fmt=ch.get("format",-1) if dim else -1
        missing=mask&~((1<<dim)-1)
        status="missing_channel" if not dim else "component_fill" if missing else "extent_exact"
        result.append(dict(attribute=attr,status=status,used_mask=mask,missing_mask=missing,component_type=typ,dimension=dim,format=fmt))
    direct.need(len({x["attribute"] for x in result if x["attribute"]>=0})==sum(x["attribute"]>=0 for x in result),"multi_vertex_contract_schema")
    return result

def aggregate(rows):
    def tally(group):
        c=Counter();details=Counter();pair_profiles=Counter()
        for pair in group:
            profile=[]
            for x in pair:
                k=(x["attribute"],x["status"],x["used_mask"],x["missing_mask"],x["component_type"],x["dimension"],x["format"])
                details[k]+=1;c[x["status"]]+=1;profile.append(k)
            pair_profiles[tuple(sorted(profile))]+=1
        fields=("attribute","status","used_mask","missing_mask","component_type","dimension","format")
        return dict(pairs=len(group),missing_channel_records=c["missing_channel"],component_fill_required_records=c["component_fill"],extent_exact_records=c["extent_exact"],unmapped_records=c["unmapped"],
            rows=[dict(zip(fields,k))|{"records":n} for k,n in sorted(details.items())],distinct_pair_input_profiles=len(pair_profiles))
    return dict(totals=tally([q for _,_,q in rows]),
        by_pass_material=[[tally([q for p,m,q in rows if (p,m)==(pi,mi)]) for mi in range(2)] for pi in range(7)])
