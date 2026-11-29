"""Observe the common native BC3 array PPtr fix on every one of its 14
source-bound Materials, not only the selected diagnostic Material.

Use exact same-export PNG/meta and Material/meta bytes, exact full 41-route
candidate under its source GUID, and the already proved full native array.
Original type3 -> one-byte type2 -> restored type3, under the same asset GUID.
No game scenes, persistent installation, or Player build.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import struct
from tools.gt_top_engine_full_vertexlight_add_gate import audit as add_gate
from tools.gt_top_engine_projected_cohort import audit as cohort
from tools.gt_top_engine_export_transaction import audit as tx
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources,prestage,selected_material_reference as ref
from tools.gt_top_resource_closure import selected_original_draw as draw
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from scripts import gt_material_route_values as values
from tools.gt_top_resource_closure import selected_array_causal as sample_tap, selected_stage_provider as stage_provider
from scripts.gt_resource_register_contract import mask_noncode
from scripts import gt_particle108_local_texture_document as native
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs

STATUS="OBSERVED_SHARED_NATIVE_ARRAY_MATERIAL_POINTER_COHORT"
NUMERIC_STATUS="OBSERVED_SHARED_ARRAY_NUMERIC_RUNTIME_CLASSIFICATION"
CAUSAL_STATUS="OBSERVED_SHARED_ARRAY_NUMERIC_SETTER_AND_SCHEMA_DIAGNOSIS"
KEYWORD_STATUS="OBSERVED_SHARED_ARRAY_READ_KEYWORD_TRANSITIONS_AND_SETTER_DIAGNOSIS"
COLOR_STATUS="OBSERVED_SHARED_ARRAY_COLOR_STORAGE_AND_GETTER_PATHS"
GPU_STATUS="OBSERVED_SHARED_ARRAY_COLOR_SCHEMA_UNIFORM_WITNESS"
DRAW_STATUS="OBSERVED_SHARED_ARRAY_SELECTED_MESH_MATERIAL_DRAW_DIAGNOSTICS"
ARRAY_DRAW_STATUS="OBSERVED_SHARED_ARRAY_ACTUAL_CANDIDATE_ARRAY_AND_DIRECT_DRAW_DIAGNOSTICS"
ROUTE_TAP_STATUS="OBSERVED_SHARED_ARRAY_FORWARD_BASE_SAMPLE_ROUTE_DIAGNOSTICS"
ALPHA_CAUSAL_STATUS="OBSERVED_SELECTED_FORWARD_BASE_SAMPLE_ALPHA_INTERVENTION"
ROUTE_MODE="_GTSharedArrayRouteMode"
need=tx.need

def history():
    h=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46239251601.json").read_text())
    need(h["run"]==46239251601 and h["head"]=="fe1750b5b6ac2b1a52d725d8e796018356ead87c" and
        h["status"]=="OBSERVED_COHORT_TEXTURE_TOP_MIP_AND_ARRAY_GRID" and
        h["texture2d_top_mip_classifications"]=={"raw_rgba_exact":83,"declared_dxt5nm_exact":41} and
        h["shared_array"]["shared_materials"]==14 and h["shared_array"]["renderer_graphs_using_array"]==631 and
        h["shared_array"]["original_meta_restored"] and h["all_lower_mip_pixels_verified"] is False,"payload_receipt")

def material_bytes(raw,body,prop,guid,fid):
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    heads=list(re.finditer(r"(?m)^---[^\n]*$",text))
    need(text.startswith("%YAML") and len(heads)==1 and heads[0].group()=="--- !u!21 &2100000" and
         text[heads[0].end():]==body,"standalone_material_document")
    fixed=ref.repair_native_reference(body,prop,guid,fid,3)
    pattern=rb"(?m)^([ \t]*m_Texture: \{fileID: 18700000, guid: "+guid.encode()+rb", type: )3(\}[ \t]*\r?)$"
    result,n=re.subn(pattern,lambda m:m[1]+b"2"+m[2],raw)
    need(n==1 and len(result)==len(raw) and sum(a!=b for a,b in zip(raw,result,strict=True))==1,"material_single_byte")
    after=result.decode("utf-8-sig").replace("\r\n","\n")
    need(after==text[:heads[0].end()]+fixed,"material_byte_inverse")
    return result

def stage(a,out):
    history()
    h=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46239997813.json").read_text())
    need(h["run"]==46239997813 and h["head"]=="f2240fc499b800ead246927d8f6e78ae984f9f08" and
        h["status"]=="INCONCLUSIVE_SHARED_ARRAY_MATERIAL_RUNTIME" and h["shared_array_runtime_pptr_correction_verified"] is False and
        len(h["editor_phase_counts"])==3 and all(p["array_pointer_expected"]==14 and p["declared_numbers"]==407 and
        p["runtime_numbers_exact"]==399 for p in h["editor_phase_counts"]),"prior_numeric_failure")
    proof=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46246105329.json").read_text())
    need(proof["run"]==46246105329 and proof["head"]=="9624681af456a866c83842ba28595ded6b17e83f" and
        proof["status"]==NUMERIC_STATUS and proof["numeric_observations_stable"] and
        proof["all_saved_serialized_numbers_bit_exact"] and not proof["legacy_strict_gate_passed"] and
        all(p["categories"].get("runtime_drift_saved_exact")==8 and p["categories"].get("incompatible_property_type")==1
            for p in proof["numeric_phase_counts"]),"prior_numeric_classification")
    color_history=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46251074835.json").read_text())
    need(color_history["run"]==46251074835 and color_history["head"]=="1391465f3d5f766140704f63293508429e5024ab" and
        color_history["status"]==KEYWORD_STATUS and not color_history["legacy_strict_gate_passed"] and
        all(p["mismatch_types"]=={"Color":8} and p["setter_outcomes"]=={"clone_differs_fresh_differs":8}
            for p in color_history["setter_phase_counts"]) and
        all(p["changed_operations"]=={"keyword_has_property":9} for p in color_history["keyword_read_phase_counts"]),"prior_color_diagnosis")
    gpu_history=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46253512796.json").read_text())
    need(gpu_history["run"]==46253512796 and gpu_history["head"]=="0e9917fb7c9988bde3b1caae0509cf0ef1859904" and
        gpu_history["status"]==COLOR_STATUS and not gpu_history["legacy_strict_gate_passed"] and
        all(p["counts"]["vector_saved_source_exact"]==8 and p["alpha_ulp"]=={"exact":8} and
            p["rgb_ulp"]=={"exact":12,"1_ulp":8,"2_to_4_ulp":4} for p in gpu_history["color_path_phase_counts"]),"prior_gpu_color_diagnosis")
    draw_history=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46254474944.json").read_text())
    need(draw_history["run"]==46254474944 and draw_history["head"]=="6cc374a48ef78bf48ffffc4cb3c67e0bb3bd4b40" and
        draw_history["status"]==GPU_STATUS and not draw_history["legacy_strict_gate_passed"] and
        all(p["counts"]["gpu_linear_prediction_exact"]==8 and p["counts"]["control_source_exact"]==1
            for p in draw_history["color_gpu_phase_counts"]),"prior_material_draw_diagnosis")
    array_draw_history=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46257692431.json").read_text())
    need(array_draw_history["run"]==46257692431 and array_draw_history["head"]=="7aee6c68d5ef4f49b05c74659e620fabf2891233" and
        array_draw_history["status"]==DRAW_STATUS and not array_draw_history["legacy_strict_gate_passed"] and
        array_draw_history["material_draw_pointer_comparison"]["pointer_corrected_changed_views"]==0 and
        all(p["counts"]["color_a_b_distinct_views"]==0 and p["counts"]["repeat_exact_views"]==42
            for p in array_draw_history["material_draw_phase_counts"]),"prior_array_draw_diagnosis")
    tap_history=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46259298941.json").read_text())
    need(tap_history["run"]==46259298941 and tap_history["head"]=="ba9797c913ca6c37beeb8c2fb112748dd772f2ae" and
        tap_history["status"]==ARRAY_DRAW_STATUS and not tap_history["legacy_strict_gate_passed"] and
        tap_history["array_direct_draw_phase_counts"][1]["counts"]["array_red_green_distinct"]==0 and
        tap_history["array_direct_draw_phase_counts"][1]["counts"]["array_repeat_restore_exact"]==42,"prior_route_tap_diagnosis")
    alpha_history=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46260937141.json").read_text())
    need(alpha_history["run"]==46260937141 and alpha_history["head"]=="bbf45a6153d4b1d87ceffd4cd8f7889fa3b4296e" and
        alpha_history["status"]==ROUTE_TAP_STATUS and not alpha_history["original_shader_resource_contribution_verified"] and
        alpha_history["base_route_tap_counts"]["normal_exact_views"]==42 and
        alpha_history["base_route_tap_counts"]["sample_endpoint_matches"]==134107 and
        alpha_history["base_route_tap_selected_pair_counts"]["endpoint_matches"]==9606 and
        alpha_history["array_direct_draw_phase_counts"][1]["counts"]["array_red_green_distinct"]==0,"prior_alpha_intervention_basis")
    add_gate.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="shared_array_material_population")
    p=a.draw_private;cfg=json.loads((p/"expected.json").read_text())
    fc=json.loads((p/"full-candidate-config.json").read_text())
    plan=json.loads(a.plan.read_text());shader=tuple(plan["shader"])
    from scripts.gt_original_921_all_variants import authenticated_shader_reader
    parsed=authenticated_shader_reader(a.original)(shader)["m_ParsedForm"]
    declarations={}
    for prop in parsed["m_PropInfo"]["m_Props"]:
        name=prop["m_Name"];typ=prop["m_Type"]
        need(name not in declarations and type(typ) is int and 0<=typ<=4 and type(prop["m_Flags"]) is int,"source_property_schema")
        declarations[name]=dict(source_type=("Color","Vector","Float","Range","Texture")[typ],
            source_flags=prop["m_Flags"],source_range_bits=[signed_bits(prop["m_DefValue[1]"]),signed_bits(prop["m_DefValue[2]"])] if typ==3 else [])
    need(len(declarations)==35,"source_property_schema")
    w,b,r=[json.loads(x.read_text()) for x in (a.w1,a.b02,a.renderer_trace)]
    need(w["schema_version"]==b["schema_version"]==r["schema_version"]==1 and graph.GUID.fullmatch(w["export_instance"]) and
         w["export_instance"]==b["export_instance"]==r["export_instance"],"same_export_instance")
    mt=graph.trace_map(w,{21,48});rr=graph.trace_map(r,{23,33,43})
    trace=graph.trace_map(b,set(prestage.TYPES.values()))
    need(mt[(48,*shader)]==(4800000,cfg["shader_guid"],"3") and fc["route_counts"]==[16,13,8,4],"source_candidate_identity")
    candidates,_=graph.source_candidates(a.original,shader,mt,rr)
    graphs,mats,_=tx.exact_graphs(a.project,candidates,cfg["shader_guid"])
    safe,hashes=cohort.census(a,candidates,graphs,mats,b)
    out["resource_census"]=safe
    need(safe["all_cohort_material_values_exact"] and safe["all_cohort_saved_texenv_edges_exact"] and
         safe["unique_typed_texture_edge_identities"]==125,"same_cohort_census")
    source=resources.Source(a);freq=Counter(v[0] for v in graphs.values())
    index=resources.file_index(a.project,{g for g,f in mats.values()})
    rows=[];texture_edges=set();all_counts=Counter();selected=tuple(plan["material"])
    for key,dest in sorted(mats.items()):
        original=source.obj(key,"Material").read_typetree(check_read=False)
        before=normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"])
        path,meta=index[dest[0]]
        body=resources.document(path,dest[1],21)
        actual=native.strict_mapping(body)["Material"]
        after=normalize_texenvs(actual["m_SavedProperties"]["m_TexEnvs"],exported=True)
        edges={};array=[]
        for name in sorted(before):
            status,edge=cohort.slot(before[name],after[name],key[0],dest[0],source,trace)
            need(status in ("null_exact","typed_exact"),"shared_slot_identity")
            edges[name]=edge
            if edge is not None and edge[3]==187:array.append(name)
        if not array:continue
        need(len(array)==1 and len(before)==6 and dest[1]==2100000 and path.suffix.lower()==".mat","shared_material_shape")
        prop=array[0];edge=edges[prop]
        need(edge[1]==(cfg["array_guid"],18700000) and edge[2]==3 and prop==cfg["selected_property"],"shared_array_identity")
        raw=path.read_bytes();fixed=material_bytes(raw,body,prop,cfg["array_guid"],18700000)
        meta_bytes=path.with_name(path.name+".meta").read_bytes()
        need(meta_bytes.decode("utf-8-sig").replace("\r\n","\n")==meta,"shared_material_meta")
        idx=len(rows);blob="shared-mat-"+str(idx)
        for suffix,data in ((".before",raw),(".after",fixed),(".meta",meta_bytes)):prior.put(p/(blob+suffix),data)
        slots=[]
        for name in sorted(before):
            edge=edges[name]
            slot=dict(name=name,uv=list(before[name][1]),guid="",file_id=0,cls=0)
            if edge is not None:
                src,exp,kind,cls=edge
                need(cls in (28,187) and kind==3,"shared_texture_type")
                slot.update(guid=exp[0],file_id=exp[1],cls=cls)
                if cls==28:texture_edges.add((src,exp,kind,cls))
            slots.append(slot);all_counts["class_"+str(slot["cls"])]+=1
        numbers=[]
        normalized=values.normalize(original)
        need(not normalized["m_Ints"],"shared_int_unimplemented")
        def number(name,kind,bits):
            return dict(name=name,kind=kind,value=[draw.float_from_bits(v) for v in bits],
                source_bits=[v if v<2**31 else v-2**32 for v in bits],
                **declarations.get(name,dict(source_type="undeclared",source_flags=0,source_range_bits=[])))
        numbers.extend(number(n,"float",[v]) for n,v in sorted(normalized["m_Floats"].items()))
        numbers.extend(number(n,"color",v) for n,v in sorted(normalized["m_Colors"].items()))
        need(type(original["m_EnableInstancingVariants"]) in (bool,int),"shared_instancing_schema")
        rows.append(dict(path="Assets/GTDraw/Shared/Materials/"+str(idx)+".mat",guid=dest[0],file_id=dest[1],
            before_blob=blob+".before",before_sha=draw.sha(raw),after_blob=blob+".after",after_sha=draw.sha(fixed),
            meta_blob=blob+".meta",meta_sha=draw.sha(meta_bytes),slots=slots,numbers=numbers,
            array_property=prop,instancing=bool(original["m_EnableInstancingVariants"]),graph_count=freq[key],selected=key==selected))
    out["source_saved_schema_census"]=source_saved_schema_census(rows)
    need(len(rows)==14 and sum(x["graph_count"] for x in rows)==631 and sum(x["selected"] for x in rows)==1 and
         all_counts["class_187"]==14 and sum(all_counts.values())==84,"shared_material_population")
    targets=resources.file_index(a.project,{e[1][0] for e in texture_edges})
    imported={x["guid"]:x for x in cfg["assets"]};assets=[]
    for key,exp,kind,cls in sorted(texture_edges):
        guid,fid=exp;path,meta=targets[guid]
        need(path.suffix.lower()==".png" and fid==2800000,"shared_texture_importer")
        raw=path.read_bytes();m=path.with_name(path.name+".meta").read_bytes()
        sha,ms=draw.sha(raw),draw.sha(m)
        if guid in imported:
            a0=imported[guid]
            need(a0["sha256"]==sha and a0["meta_sha256"]==ms and a0["file_id"]==fid,"shared_existing_texture_identity")
            assets.append(dict(path=a0["path"],guid=guid,file_id=fid,sha256=sha,meta_sha256=ms,reuse=True))
        else:
            n=len(assets);blob="shared-tex-"+str(n)
            prior.put(p/(blob+".bytes"),raw);prior.put(p/(blob+".meta"),m)
            assets.append(dict(path="Assets/GTDraw/Shared/Tex/"+str(n)+".png",blob=blob+".bytes",meta_blob=blob+".meta",
                guid=guid,file_id=fid,sha256=sha,meta_sha256=ms,reuse=False))
    need(len(assets)==len(texture_edges)==all_counts["class_28"] and sum(x["reuse"] for x in assets)==3 and
         len({x["guid"] for x in assets+rows})==len(assets)+len(rows),"shared_texture_population")
    need({k:tx.sha_file(k) for k in hashes}==hashes,"source_resource_drift")
    original_shader=(p/fc["shader_blob"]).read_bytes()
    need(draw.sha(original_shader)==fc["sha"],"gpu_source_shader_hash")
    names=sorted({n["name"] for m in rows for n in m["numbers"] if n["source_type"]=="Color" and n["kind"]=="color"})
    gpu=uniform_witness_shader(original_shader.decode("utf-8"),names).encode("utf-8")
    gpu_path=a.unity_project/"Assets/GTDraw/Shared/ColorUniformWitness.shader"
    gpu_path.parent.mkdir(parents=True,exist_ok=True);need(not gpu_path.exists(),"gpu_witness_path");gpu_path.write_bytes(gpu)
    need({m["array_property"] for m in rows}=={cfg["selected_property"]},"route_tap_shared_property")
    rc=json.loads((p/"engine-route-config.json").read_text())
    route_shader,route_table,route_block=route_tap_shader(original_shader.decode("utf-8"),fc,rc,cfg["selected_property"])
    from scripts.gt_original_921_shaderlab import verify_entrypoints
    verify_entrypoints(route_block,p,routes=[fc["all_source_keyword_routes"][0]])
    route_bytes=route_shader.encode("utf-8")
    route_path=a.unity_project/"Assets/GTDraw/Shared/ArrayRouteWitness.shader"
    need(not route_path.exists(),"route_tap_path");route_path.write_bytes(route_bytes)
    out.update(base_route_tap_compiled_entries=32,base_route_static_site_histogram=dict(Counter(str(r["sites"]) for r in route_table)))
    private=dict(run_id=a.run_id,shader_sha=fc["sha"],array_guid=cfg["array_guid"],materials=rows,assets=assets,
        gpu_shader_sha=draw.sha(gpu),gpu_names=names,route_tap_sha=draw.sha(route_bytes),route_tap_table=route_table)
    prior.put(p/"shared-array-config.json",json.dumps(private,sort_keys=True).encode())
    cs=a.unity_project/"Assets/Editor/SelectedEngineRouteDraw.cs"
    cs.write_text(witness.once(cs.read_text(),"static void CaptureEngineRoutes(","static void CaptureAddRoutes("))
    (a.unity_project/"Assets/Editor/SelectedSharedArrayMaterials.cs").write_bytes((Path(__file__).parent/"SelectedSharedArrayMaterials.cs").read_bytes())
    out.update(status="PREPARED_ONLY",phase="shared_array_materials_prepared",shared_materials=14,shared_renderer_graphs=631,
        saved_slots=84,nonnull_texture2d_slots=all_counts["class_28"],null_slots=all_counts["class_0"],
        shared_array_slots=14,unique_texture2d_imports=len(assets),reused_exact_texture2d=3,
        private_single_byte_repairs=14,planned_material_import_observations=42,source_export_unchanged=True)

def summarize(cfg,er):
    need(er["run_id"]==cfg["run_id"],"shared_run_identity")
    mats=cfg["materials"];assets=cfg["assets"]
    need(len(mats)==14 and sum(x["graph_count"] for x in mats)==631 and len({x["guid"] for x in mats})==14 and
        len({x["guid"] for x in assets})==len(assets)>3,"shared_config_population")
    expected_slots=sum(len(x["slots"]) for x in mats)
    expected_tex=sum(s["cls"]==28 for x in mats for s in x["slots"])
    need(expected_slots==84 and expected_tex==len(assets) and sum(s["cls"]==187 for x in mats for s in x["slots"])==14,"shared_config_slots")
    phases=er["phases"]
    need([x["name"] for x in phases]==["before","corrected","restored"],"shared_phase_population")
    ok=er["phase"]=="complete" and er["failure_category"]=="" and er["texture_identities"]==er["texture_files_exact"]==er["texture_metas_exact"]==len(assets) and er["native_array_identity"] is True and er["native_array_bytes_exact"] is True and er["native_array_sampler_exact"] is True
    for x in phases:
        ok &= (x["materials"]==x["material_ids"]==x["shader_ids"]==x["instancing_matches"]==x["array_pointer_expected"]==x["yaml_exact"]==x["meta_exact"]==14 and
            x["serialized_slots_and_uv"]==expected_slots and x["texture2d_runtime_exact"]==expected_tex and
            x["declared_numbers"]>0 and x["declared_numbers"]==x["runtime_numbers_exact"] and x["keywords_stable"]==14)
    return dict(status=STATUS if ok else "INCONCLUSIVE_SHARED_ARRAY_MATERIAL_RUNTIME",
        shared_array_runtime_pptr_correction_verified=bool(ok),shared_materials=14,shared_renderer_graphs=631,
        shared_material_runtime_observations=42,shared_texture2d_imports=len(assets),editor_phase_counts=phases,
        native_array_raw_bytes_verified=er["native_array_bytes_exact"],all_cohort_lower_mip_pixels_verified=False,
        shared_renderer_actual_draws_verified=False,original_game_runtime_verified=False,white_mesh_repair_verified=False,
        production_admission_blocked=True,production=False,android_device=False,XAPK=False)

def signed_bits(v):
    return struct.unpack("<i",struct.pack("<f",v))[0]

def bit_array(v,n):
    return type(v) is list and len(v)==n and all(type(x) is int and -2**31<=x<2**31 for x in v)

def zero_sign_only(a,b):
    return a!=b and len(a)==len(b) and all(x==y or {x,y}=={0,-2**31} for x,y in zip(a,b))

def classify_number(num,row):
    n=1 if num["kind"]=="float" else 4
    expected=num["source_bits"]
    need(bit_array(expected,n) and [signed_bits(v) for v in num["value"]]==expected,"numeric_source_bits")
    need(bit_array(row["json_bits"],n),"numeric_json_bits")
    need(row["serialized_state"] in ("exact_entry","missing","duplicate","unsupported") and
        (bit_array(row["serialized_bits"],n) if row["serialized_state"]=="exact_entry" else row["serialized_bits"]==[]),"numeric_serialized_schema")
    typ=row["property_type"]
    need(typ in ("undeclared","Float","Range","Color","Vector","Texture","Int"),"numeric_property_type")
    declared=typ!="undeclared"
    compatible=(num["kind"]=="float" and typ in ("Float","Range")) or (num["kind"]=="color" and typ in ("Color","Vector"))
    need((bit_array(row["legacy_bits"],n) if declared else row["legacy_bits"]==[]) and
        (bit_array(row["typed_bits"],n) and bit_array(row["default_bits"],n) if compatible else
        row["typed_bits"]==row["default_bits"]==[]),"numeric_getter_schema")
    serialized=row["serialized_bits"]
    runtime=row["typed_bits"]
    if not declared:category="undeclared"
    elif not compatible:category="incompatible_property_type"
    elif runtime==expected:
        if row["legacy_bits"]!=expected:category="typed_getter_exact_legacy_differs"
        elif row["json_bits"]!=expected:category="source_bits_exact_json_differs"
        else:category="typed_runtime_exact"
    elif zero_sign_only(runtime,expected):category="typed_runtime_signed_zero_only"
    elif serialized==expected and runtime==row["default_bits"]:category="runtime_default_match_saved_exact"
    elif serialized==expected:category="runtime_drift_saved_exact"
    else:category="runtime_drift_saved_not_exact"
    return dict(category=category,declared=declared,compatible=compatible,
        legacy_json_exact=declared and row["legacy_bits"]==row["json_bits"],
        legacy_source_exact=declared and row["legacy_bits"]==expected,
        typed_source_exact=compatible and runtime==expected,
        json_source_exact=row["json_bits"]==expected,
        serialized_source_exact=row["serialized_state"]=="exact_entry" and serialized==expected,
        serialized_zero_sign_only=row["serialized_state"]=="exact_entry" and zero_sign_only(serialized,expected),
        serialized_state=row["serialized_state"],property_type=typ)

def numeric_summary(cfg,er):
    # Preserve the old strict gate verbatim. New classification never turns
    # an unexplained discrepancy into an accepted numeric value.
    previous=summarize(cfg,er)
    mats=cfg["materials"];assets=cfg["assets"]
    need(len(mats)==14 and all(m["numbers"] for m in mats),"numeric_material_population")
    expected=[(i,j) for i,m in enumerate(mats) for j,n in enumerate(m["numbers"])]
    phases=er["phases"]
    snapshots=[];phase_counts=[]
    for p in phases:
        rows=p["numbers"]
        need([(r["material_index"],r["number_index"]) for r in rows]==expected,"numeric_row_population")
        counts=Counter();categories=Counter();types=Counter();serialized=Counter();affected=set()
        for row,(i,j) in zip(rows,expected,strict=True):
            result=classify_number(mats[i]["numbers"][j],row)
            categories[result["category"]]+=1
            types[result["property_type"]]+=1
            serialized[result["serialized_state"]]+=1
            for k,v in result.items():
                if type(v) is bool:counts[k]+=int(v)
            if result["declared"] and not result["typed_source_exact"]:affected.add(i)
        need(counts["declared"]==p["declared_numbers"] and counts["legacy_json_exact"]==p["runtime_numbers_exact"],"numeric_legacy_conservation")
        need(sum(categories.values())==len(expected) and sum(types.values())==len(expected) and sum(serialized.values())==len(expected),"numeric_count_conservation")
        phase_counts.append(dict(name=p["name"],saved_numbers=len(expected),counts=dict(counts),
            categories=dict(categories),property_types=dict(types),serialized_states=dict(serialized),
            materials_with_typed_runtime_mismatch=len(affected),renderer_graphs_with_typed_runtime_mismatch=sum(mats[i]["graph_count"] for i in affected)))
        snapshots.append(rows)
    stable=snapshots[0]==snapshots[1]==snapshots[2]
    pointers=(er["phase"]=="complete" and er["failure_category"]=="" and
        er["texture_identities"]==er["texture_files_exact"]==er["texture_metas_exact"]==len(assets) and
        all(er[k] is True for k in ("native_array_identity","native_array_bytes_exact","native_array_sampler_exact")) and
        all(p["materials"]==p["material_ids"]==p["shader_ids"]==p["instancing_matches"]==p["array_pointer_expected"]==
            p["yaml_exact"]==p["meta_exact"]==p["keywords_stable"]==14 and p["serialized_slots_and_uv"]==84 and
            p["texture2d_runtime_exact"]==42 for p in phases))
    complete=bool(stable and pointers and len(expected)>0 and all(p["counts"]["declared"]>0 for p in phase_counts))
    all_typed=complete and all(p["counts"]["typed_source_exact"]==p["counts"]["declared"] for p in phase_counts)
    all_saved=complete and all(p["counts"]["serialized_source_exact"]==len(expected) for p in phase_counts)
    return dict(status=NUMERIC_STATUS if complete else "INCONCLUSIVE_SHARED_ARRAY_NUMERIC_RUNTIME_CLASSIFICATION",
        previous_strict_gate_preserved=True,legacy_strict_gate_passed=previous["status"]==STATUS,
        shared_array_pointer_only_controls_verified=bool(pointers),numeric_observations_stable=stable,
        all_declared_typed_runtime_numbers_bit_exact=bool(all_typed),all_saved_serialized_numbers_bit_exact=bool(all_saved),
        shared_array_runtime_pptr_correction_verified=previous["shared_array_runtime_pptr_correction_verified"],
        numeric_phase_counts=phase_counts,original_game_runtime_verified=False,white_mesh_repair_verified=False)

def source_saved_schema_census(materials):
    counts=Counter()
    for m in materials:
        for n in m["numbers"]:
            typ=n["source_type"]
            kind=n["kind"]
            need(kind in ("float","color") and typ in ("Color","Vector","Float","Range","Texture","undeclared"),"source_property_schema")
            if typ=="undeclared":counts["undeclared"]+=1
            elif (kind=="float" and typ in ("Float","Range")) or (kind=="color" and typ in ("Color","Vector")):counts["compatible"]+=1
            else:counts["incompatible"]+=1
    return dict(counts)

KEYWORD_OPERATIONS=("keyword_repeat_query",)+("keyword_serialized_slot","keyword_has_property","keyword_get_texture","keyword_texture_identity")*6
def keyword_read_summary(phases,*,complete):
    phase_counts=[];any_change=False
    for p in phases:
        reads=p.get("keyword_reads",[])
        need(type(reads) is list and len(reads)<=14,"keyword_read_population")
        if complete:need(len(reads)==14,"keyword_read_population")
        changed=Counter();counts=Counter()
        for i,r in enumerate(reads):
            need(r["material_index"]==i and type(r["steps"]) is list,"keyword_read_population")
            steps=r["steps"];expected=[(n,op) for n in (1,2) for op in KEYWORD_OPERATIONS]
            need(len(steps)<=len(expected) and [(x["pass"],x["operation"]) for x in steps]==expected[:len(steps)],"keyword_step_population")
            if complete:need(len(steps)==len(expected) and r["second_pass_slots_exact"] is True and r["second_pass_keywords_exact"] is True,"keyword_second_pass")
            prev=None;material_changed=False
            for s in steps:
                a,b,add,rem=(s[k] for k in ("before_count","after_count","added","removed"))
                need(all(type(x) is int and 0<=x<=1024 for x in (a,b,add,rem)) and rem<=a and add<=b and a-rem+add==b and (prev is None or a==prev),"keyword_delta_schema")
                prev=b;counts["steps"]+=1
                if add or rem:
                    changed[s["operation"]]+=1
                    counts["first_pass_changes" if s["pass"]==1 else "second_pass_changes"]+=1
                    counts["added"]+=add;counts["removed"]+=rem
                    material_changed=True;any_change=True
            counts["materials_observed"]+=1;counts["materials_with_changes"]+=int(material_changed)
            counts["second_pass_slots_exact"]+=int(r.get("second_pass_slots_exact") is True)
            counts["second_pass_keywords_exact"]+=int(r.get("second_pass_keywords_exact") is True)
        phase_counts.append(dict(name=p["name"],counts=dict(counts),changed_operations=dict(changed)))
    return dict(keyword_read_phase_counts=phase_counts,pre_read_keyword_identity_verified=bool(complete and not any_change),
        keyword_read_transitions_observed=any_change,keyword_read_diagnosis_complete=complete,
        keyword_runtime_repair_verified=False)

def setter_summary(cfg,er,numeric):
    # Private identity-keyed rows only; publish aggregate counts, never names/bits.
    need(numeric["status"]==NUMERIC_STATUS and numeric["numeric_observations_stable"],"setter_baseline")
    mats=cfg["materials"]; phases=[]
    for p in er["phases"]:
        counters=Counter(); by_type=Counter(); causes=Counter(); expected=[]; seen=set()
        for row in p["numbers"]:
            i,j=row["material_index"],row["number_index"]
            num=mats[i]["numbers"][j]; result=classify_number(num,row)
            typ=row["property_type"]; n=len(num["source_bits"])
            need(type(row["shader_flags"]) is int and bit_array(row["range_bits"],2 if typ=="Range" else 0),"setter_shader_schema")
            counters["saved_rows"]+=1
            counters["source_type_exact"]+=int(typ==num["source_type"])
            if result["declared"]:
                counters["source_flags_exact"]+=int(row["shader_flags"]==num["source_flags"])
            if typ=="Range":
                counters["range_rows"]+=1
                counters["source_range_exact"]+=int(row["range_bits"]==num["source_range_bits"])
            if result["category"]=="incompatible_property_type":
                counters["incompatible_source_type_exact"]+=int(typ==num["source_type"])
            if not result["compatible"]:continue
            mismatch=not result["typed_source_exact"]
            if mismatch or typ not in seen:
                expected.append((i,j,mismatch,typ,row,num))
            if not mismatch:seen.add(typ)
        actual=p["setter_rows"]
        need([(x["material_index"],x["number_index"]) for x in actual]==[(i,j) for i,j,*_ in expected],"setter_row_population")
        for x,(i,j,mismatch,typ,row,num) in zip(actual,expected,strict=True):
            bits=num["source_bits"]; n=len(bits)
            for key in ("clone_initial","clone_after_set","fresh_after_set","original_after","clone_after_restore"):
                need(bit_array(x[key],n),"setter_bits")
            for key,size in (("clamp_bits",1 if typ=="Range" else 0),("linear_bits",4 if typ=="Color" else 0),("gamma_bits",4 if typ=="Color" else 0)):
                need(bit_array(x[key],size),"setter_bits")
            need(type(x["original_unchanged"]) is bool and x["original_unchanged"] and x["original_after"]==row["typed_bits"],"setter_original_mutated")
            counters["tested_rows"]+=1
            counters["clone_initial_exact"]+=int(x["clone_initial"]==row["typed_bits"])
            counters["clone_restore_exact"]+=int(x["clone_after_restore"]==x["clone_initial"])
            if not mismatch:
                counters["positive_controls"]+=1
                counters["positive_controls_exact"]+=int(x["clone_after_set"]==bits and x["fresh_after_set"]==bits)
                continue
            counters["mismatch_rows"]+=1;by_type[typ]+=1
            c=x["clone_after_set"]==bits;f=x["fresh_after_set"]==bits
            causes[("clone_exact" if c else "clone_differs")+"_"+("fresh_exact" if f else "fresh_differs")]+=1
            if x["clamp_bits"] and x["clamp_bits"]!=bits and x["clamp_bits"]==row["typed_bits"]:counters["range_clamp_prediction_exact"]+=1
            if x["linear_bits"] and x["linear_bits"]!=bits and x["linear_bits"]==row["typed_bits"]:counters["color_linear_prediction_exact"]+=1
            if x["gamma_bits"] and x["gamma_bits"]!=bits and x["gamma_bits"]==row["typed_bits"]:counters["color_gamma_prediction_exact"]+=1
        need(counters["positive_controls"]>0 and counters["positive_controls"]==counters["positive_controls_exact"] and
            counters["mismatch_rows"]>0,"setter_positive_controls")
        phases.append(dict(name=p["name"],counts=dict(counters),mismatch_types=dict(by_type),setter_outcomes=dict(causes)))
    stable=all({k:v for k,v in p.items() if k!="name"}=={k:v for k,v in phases[0].items() if k!="name"} for p in phases)
    return dict(status=CAUSAL_STATUS if stable else "INCONCLUSIVE_SHARED_ARRAY_NUMERIC_SETTER_AND_SCHEMA_DIAGNOSIS",
        setter_phase_counts=phases,setter_aggregates_stable=stable,original_material_mutation=False,
        runtime_numeric_repair_verified=False,original_game_runtime_verified=False,white_mesh_repair_verified=False)

def ulp_bucket(a,b):
    if a==b:return "exact"
    if {a,b}=={0,-2**31}:return "signed_zero"
    ua=a&0xffffffff;ub=b&0xffffffff
    if (ua&0x7f800000)==0x7f800000 or (ub&0x7f800000)==0x7f800000:return "nonfinite"
    def ordered(u):return (0xffffffff-u) if u&0x80000000 else (u|0x80000000)
    d=abs(ordered(ua)-ordered(ub))
    return "1_ulp" if d==1 else "2_to_4_ulp" if d<=4 else "5_to_16_ulp" if d<=16 else "over_16_ulp"

def color_path_summary(cfg,er):
    mats=cfg["materials"];phases=[]
    for phase in er["phases"]:
        observed={(r["material_index"],r["number_index"]):r for r in phase["numbers"]}
        counts=Counter();rgb=Counter();alpha=Counter();saved=Counter()
        for s in phase["setter_rows"]:
            i,j=s["material_index"],s["number_index"];r=observed[(i,j)];n=mats[i]["numbers"][j]
            paths=s.get("color_paths")
            need(type(paths) is list,"color_path_list_schema")
            if r["property_type"]!="Color":
                need(len(paths)==0,"color_path_unexpected_noncolor")
                counts["noncolor_empty_lists"]+=1
                continue
            need(len(paths)==1,"color_path_color_cardinality")
            bits=n["source_bits"];q=paths[0]
            need(type(q) is dict and bit_array(bits,4),"color_path_bits_schema")
            for k in ("original_vector","clone_color_vector","fresh_color_vector","vector_color","vector_vector","color32_prediction"):
                need(bit_array(q[k],4),"color_path_bits")
            for k in ("clone_color","fresh_color","vector"):
                state=q[k+"_saved_state"];data=q[k+"_saved_bits"]
                need(state in ("exact_entry","missing","duplicate","unsupported") and
                     (bit_array(data,4) if state=="exact_entry" else data==[]),"color_path_saved_schema")
            mismatch=r["typed_bits"]!=bits;counts["rows"]+=1
            counts["mismatch_rows"]+=int(mismatch);counts["control_rows"]+=int(not mismatch)
            if not mismatch:
                # Do not require the alternate API to match a legacy positive:
                # record its result separately without admitting a repair.
                counts["control_original_vector_exact"]+=int(q["original_vector"]==bits)
                counts["control_vector_color_exact"]+=int(q["vector_color"]==bits)
                counts["control_vector_vector_exact"]+=int(q["vector_vector"]==bits)
                continue
            for k in ("original_vector","clone_color_vector","fresh_color_vector","vector_color","vector_vector"):
                counts[k+"_source_exact"]+=int(q[k]==bits)
            counts["original_vector_matches_color_getter"]+=int(q["original_vector"]==r["typed_bits"])
            counts["fresh_color_vector_matches_color_getter"]+=int(q["fresh_color_vector"]==s["fresh_after_set"])
            counts["clone_fresh_color_getter_equal"]+=int(s["clone_after_set"]==s["fresh_after_set"])
            counts["original_fresh_color_getter_equal"]+=int(r["typed_bits"]==s["fresh_after_set"])
            counts["color32_prediction_matches_runtime"]+=int(q["color32_prediction"]==r["typed_bits"] and q["color32_prediction"]!=bits)
            for k in ("clone_color","fresh_color","vector"):
                state=q[k+"_saved_state"];data=q[k+"_saved_bits"]
                saved[k+"_"+state]+=1
                counts[k+"_saved_source_exact"]+=int(state=="exact_entry" and data==bits)
            for index,(a,b) in enumerate(zip(bits,r["typed_bits"],strict=True)):
                (rgb if index<3 else alpha)[ulp_bucket(a,b)]+=1
        need(counts["rows"]==counts["mismatch_rows"]+counts["control_rows"] and
            counts["mismatch_rows"]>0 and counts["control_rows"]>0 and
            sum(rgb.values())==3*counts["mismatch_rows"] and sum(alpha.values())==counts["mismatch_rows"] and
            counts["rows"]+counts["noncolor_empty_lists"]==len(phase["setter_rows"]),"color_path_count_conservation")
        phases.append(dict(name=phase["name"],counts=dict(counts),rgb_ulp=dict(rgb),alpha_ulp=dict(alpha),saved_states=dict(saved)))
    stable=all({k:v for k,v in p.items() if k!="name"}=={k:v for k,v in phases[0].items() if k!="name"} for p in phases)
    return dict(status=COLOR_STATUS if stable else "INCONCLUSIVE_SHARED_ARRAY_COLOR_STORAGE_AND_GETTER_PATHS",
        color_path_phase_counts=phases,color_path_aggregates_stable=stable,color_runtime_repair_verified=False,
        runtime_numeric_repair_verified=False,keyword_runtime_repair_verified=False,
        legacy_strict_gate_passed=False,shared_array_runtime_pptr_correction_verified=False,production_admission_blocked=True)

def uniform_witness_shader(original,names):
    # Copy the property declaration envelope exactly; the diagnostic shader has
    # no original passes or claims about their use of these uniforms.
    blocks=re.findall(r"(?ms)^Properties[ \t]*\{.*?^\}[ \t]*\n(?=SubShader[ \t]*\{)",original)
    need(len(blocks)==1 and 0<len(names)<=35 and names==sorted(set(names)) and
        all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",n) and re.search(r"\b"+re.escape(n)+r"\s*\(",blocks[0]) for n in names),"gpu_property_envelope")
    def fragment(value,decl=""):
        return ("Pass { ZTest Always ZWrite Off Cull Off Blend Off\n"
                "HLSLPROGRAM\n#pragma target 3.5\n#pragma vertex vert_img\n#pragma fragment frag\n"
                '#include "UnityCG.cginc"\n'+decl+"\nfloat4 frag(v2f_img i) : SV_Target { return "+value+"; }\nENDHLSL\n}\n")
    return 'Shader "Hidden/GT/ColorUniformWitness" {\n'+blocks[0]+"SubShader {\n"+fragment("float4(0.125,0.25,0.5,0.75)")+"".join(fragment(n,"float4 "+n+";") for n in names)+"}\nFallback Off\n}\n"

def gpu_color_summary(cfg,er):
    phases=[]
    expected_const=[signed_bits(v) for v in (0.125,0.25,0.5,0.75)]
    expected_a=[signed_bits(v) for v in (0,1,0,1)]
    expected_b=[signed_bits(v) for v in (1,0,1,0)]
    for p in er["phases"]:
        observed={(r["material_index"],r["number_index"]):r for r in p["numbers"]}
        counts=Counter();buckets=Counter()
        for s in p["setter_rows"]:
            i,j=s["material_index"],s["number_index"];r=observed[(i,j)]
            if r["property_type"]!="Color":continue
            bits=cfg["materials"][i]["numbers"][j]["source_bits"];q=s["color_paths"][0]["gpu"]
            need(type(q) is dict and all(q[k] is True for k in ("schema_exact","saved_exact","all_pixels_equal","source_getter_unchanged")),"gpu_clone_identity")
            need(all(bit_array(q[k],4) for k in ("saved_bits","getter_bits","pixel_bits","constant_bits","control_a","control_b")) and
                q["saved_bits"]==bits and q["getter_bits"]==r["typed_bits"],"gpu_bit_binding")
            need(q["constant_bits"]==expected_const and q["control_a"]==expected_a and q["control_b"]==expected_b,"gpu_control")
            mismatch=r["typed_bits"]!=bits;counts["rows"]+=1
            counts["mismatch_rows"]+=int(mismatch);counts["control_rows"]+=int(not mismatch)
            if not mismatch:
                counts["control_source_exact"]+=int(q["pixel_bits"]==bits)
                continue
            gpu=q["pixel_bits"]
            counts["gpu_source_exact"]+=int(gpu==bits)
            counts["gpu_getter_exact"]+=int(gpu==r["typed_bits"])
            counts["gpu_neither_exact"]+=int(gpu!=bits and gpu!=r["typed_bits"])
            counts["gpu_linear_prediction_exact"]+=int(gpu==s["linear_bits"])
            counts["gpu_gamma_prediction_exact"]+=int(gpu==s["gamma_bits"])
            for a,b in zip(bits,gpu,strict=True):buckets[ulp_bucket(a,b)]+=1
        need(counts["rows"]==9 and counts["mismatch_rows"]==8 and counts["control_rows"]==1 and
            sum(buckets.values())==32,"gpu_row_population")
        phases.append(dict(name=p["name"],counts=dict(counts),source_ulp=dict(buckets)))
    stable=all({k:v for k,v in p.items() if k!="name"}=={k:v for k,v in phases[0].items() if k!="name"} for p in phases)
    return dict(status=GPU_STATUS if stable else "INCONCLUSIVE_SHARED_ARRAY_COLOR_SCHEMA_UNIFORM_WITNESS",
        color_gpu_phase_counts=phases,color_gpu_aggregates_stable=stable,
        diagnostic_schema_uniform_readback_verified=True,original_shader_uniform_binding_verified=False,
        original_game_runtime_verified=False,color_runtime_repair_verified=False,legacy_strict_gate_passed=False,
        keyword_runtime_repair_verified=False,production_admission_blocked=True)

def shared_image_valid(x):
    fields=("visible","nonfinite","white_rgb","magenta_rgb","black_rgb","other_rgb")
    need(type(x) is dict and set(x)=={"sha","constant_visible_rgb",*fields} and
        type(x["sha"]) is str and re.fullmatch(r"[0-9a-f]{64}",x["sha"]) and
        all(type(x[k]) is int and 0<=x[k]<=128*128 for k in fields) and
        type(x["constant_visible_rgb"]) is bool and
        sum(x[k] for k in fields[2:])==x["visible"] and
        (x["visible"]>0 or not x["constant_visible_rgb"]),"shared_draw_image_schema")
    return x

def shared_views(x):
    need(type(x) is list and len(x)==3,"shared_draw_view_population")
    return [shared_image_valid(v) for v in x]

def material_draw_summary(cfg,er):
    clear=shared_views(er["draw_clear"]);geometry=shared_views(er["draw_geometry_control"])
    need(all(x["visible"]==x["nonfinite"]==0 for x in clear) and
        all(x["visible"]>0 and x["nonfinite"]==0 and x["sha"]!=c["sha"] for x,c in zip(geometry,clear,strict=True)),"shared_draw_geometry_control")
    mats=cfg["materials"];phases=[];baselines={};controls={}
    for p in er["phases"]:
        rows=p["material_draws"];observed={(r["material_index"],r["number_index"]):r for r in p["numbers"]}
        need([r["material_index"] for r in rows]==list(range(len(mats))),"shared_draw_material_population")
        counts=Counter();phase_baseline={};phase_controls={}
        for i,(r,m) in enumerate(zip(rows,mats,strict=True)):
            need(r["selected_source_pair"] is m["selected"] and all(r[k] is True for k in
                ("clone_shader_exact","clone_saved_exact","clone_slots_exact","clone_keywords_initial_exact")),"shared_draw_clone_identity")
            need(type(r["clone_keywords_after_baseline_exact"]) is bool,"shared_draw_clone_identity")
            expected=[j for j,n in enumerate(m["numbers"]) if observed[(i,j)]["property_type"]=="Color" and observed[(i,j)]["typed_bits"]!=n["source_bits"]]
            need([x["number_index"] for x in r["colors"]]==expected,"shared_draw_color_population")
            base=shared_views(r["baseline"]);repeat=shared_views(r["repeat"]);phase_baseline[i]=base
            for v,(b,rep) in enumerate(zip(base,repeat,strict=True)):
                need((b["visible"]==0)==(b["sha"]==clear[v]["sha"]) and (rep["visible"]==0)==(rep["sha"]==clear[v]["sha"]),"shared_draw_clear_relation")
                counts["baseline_views"]+=1
                counts["finite_baseline_views"]+=int(b["nonfinite"]==0)
                counts["visible_baseline_views"]+=int(b["visible"]>0 and b["nonfinite"]==0)
                counts["repeat_exact_views"]+=int(b==rep)
                counts["selected_source_pair_views"]+=int(m["selected"])
                counts["selected_source_pair_visible_views"]+=int(m["selected"] and b["visible"]>0 and b["nonfinite"]==0)
            counts["clone_keywords_baseline_exact"]+=int(r["clone_keywords_after_baseline_exact"])
            for c in r["colors"]:
                j=c["number_index"]
                need(all(c[k] is True for k in ("clone_saved_a_exact","clone_saved_b_exact","clone_restored_exact")) and type(c["keywords_stable"]) is bool,"shared_draw_color_identity")
                a,b,rest=[shared_views(c[k]) for k in ("a","b","restored")]
                phase_controls[(i,j)]=(a,b,rest)
                for v,(x,y,z,orig,rep) in enumerate(zip(a,b,rest,base,repeat,strict=True)):
                    need(all((t["visible"]==0)==(t["sha"]==clear[v]["sha"]) for t in (x,y,z)),"shared_draw_clear_relation")
                    counts["color_view_pairs"]+=1
                    stable=orig==rep==z and all(t["nonfinite"]==0 for t in (x,y,z,orig)) and c["keywords_stable"] and r["clone_keywords_after_baseline_exact"]
                    counts["color_repeat_restore_controls_exact"]+=int(stable)
                    counts["color_a_b_distinct_views"]+=int(stable and x["sha"]!=y["sha"] and (x["visible"]>0 or y["visible"]>0))
                    counts["color_baseline_distinct_views"]+=int(stable and (x["sha"]!=orig["sha"] or y["sha"]!=orig["sha"]))
        phases.append(dict(name=p["name"],counts=dict(counts)))
        baselines[p["name"]]=phase_baseline;controls[p["name"]]=phase_controls
    need(list(baselines)==["before","corrected","restored"] and all(p["counts"]["baseline_views"]==42 and p["counts"]["color_view_pairs"]==24 for p in phases),"shared_draw_phase_population")
    compare=Counter()
    for i,m in enumerate(mats):
        a,b,c=(baselines[k][i] for k in baselines)
        for x,y,z in zip(a,b,c,strict=True):
            compare["baseline_view_triplets"]+=1
            compare["before_restored_exact"]+=int(x==z)
            compare["pointer_corrected_changed_views"]+=int(x==z and x["nonfinite"]==y["nonfinite"]==0 and x["sha"]!=y["sha"])
            compare["pointer_corrected_visible_views"]+=int(y["visible"]>0 and y["nonfinite"]==0)
            compare["selected_pair_pointer_changed_views"]+=int(m["selected"] and x==z and x["nonfinite"]==y["nonfinite"]==0 and x["sha"]!=y["sha"])
    # Observation only. A nonfinite, invisible, unstable or unaffected view
    # is retained, never turned into a positive causal control.
    return dict(status=DRAW_STATUS,material_draw_phase_counts=phases,material_draw_pointer_comparison=dict(compare),
        selected_mesh_all_material_diagnostics_complete=True,original_mesh_material_pair_count=sum(m["selected"] for m in mats),
        shared_renderer_actual_draws_verified=False,original_shader_uniform_binding_verified=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False,legacy_strict_gate_passed=False,
        shared_array_runtime_pptr_correction_verified=False,production_admission_blocked=True)

def array_direct_draw_summary(cfg,er):
    need(er.get("array_control_payloads_verified") is True,"array_draw_control_payload")
    clear=shared_views(er["draw_clear"]);geometry=shared_views(er["draw_geometry_control"])
    phases=[]
    for phase in er["phases"]:
        name=phase["name"];counts=Counter();pixels=Counter();by_view=[set() for _ in range(3)]
        rows=phase["material_draws"]
        need(len(rows)==14,"array_draw_population")
        for m,r in zip(cfg["materials"],rows,strict=True):
            base=shared_views(r["baseline"]);rep=shared_views(r["repeat"]);direct=shared_views(r["direct"])
            arr=r["array_controls"]
            need(type(arr) is list and len(arr)==int(name=="corrected"),"array_draw_population")
            for v,(x,y,z) in enumerate(zip(base,rep,direct,strict=True)):
                need((z["visible"]==0)==(z["sha"]==clear[v]["sha"]),"array_draw_clear_relation")
                by_view[v].add(x["sha"]);counts["views"]+=1
                counts["direct_clone_exact"]+=int(x==z)
                counts["direct_clone_repeat_exact"]+=int(x==y==z)
                counts["selected_direct_clone_exact"]+=int(m["selected"] and x==z)
                counts["direct_geometry_control_exact"]+=int(z==geometry[v])
                counts["clone_geometry_control_exact"]+=int(x==geometry[v])
                counts["constant_visible_rgb_views"]+=int(x["constant_visible_rgb"])
                for k in ("white_rgb","magenta_rgb","black_rgb","other_rgb","visible","nonfinite"):pixels[k]+=x[k]
            for q in arr:
                need(all(q[k] is True for k in ("red_exact","green_exact","restored_exact")) and type(q["keywords_stable"]) is bool,"array_draw_control_identity")
                red,green,rest=[shared_views(q[k]) for k in ("red","green","restored")]
                for v,(x,y,z,a,b,d) in enumerate(zip(red,green,rest,base,rep,direct,strict=True)):
                    need(all((t["visible"]==0)==(t["sha"]==clear[v]["sha"]) for t in (x,y,z)),"array_draw_clear_relation")
                    stable=a==b==d==z and q["keywords_stable"] and all(t["nonfinite"]==0 for t in (x,y,z,a))
                    counts["array_view_pairs"]+=1
                    counts["array_repeat_restore_exact"]+=int(stable)
                    counts["array_red_green_distinct"]+=int(stable and x["sha"]!=y["sha"] and (x["visible"]>0 or y["visible"]>0))
                    counts["array_red_green_baseline_distinct"]+=int(stable and (x["sha"]!=a["sha"] or y["sha"]!=a["sha"]))
                    counts["selected_array_red_green_distinct"]+=int(m["selected"] and stable and x["sha"]!=y["sha"] and (x["visible"]>0 or y["visible"]>0))
        need(counts["views"]==42 and counts["array_view_pairs"]==(42 if name=="corrected" else 0),"array_draw_population")
        phases.append(dict(name=name,counts=dict(counts),baseline_rgb_pixels=dict(pixels),distinct_clone_images_per_view=[len(x) for x in by_view]))
    return dict(status=ARRAY_DRAW_STATUS,array_direct_draw_phase_counts=phases,
        isolated_array_control_draws_completed=True,original_shader_resource_contribution_verified=False,
        shared_renderer_actual_draws_verified=False,original_game_runtime_verified=False,
        white_mesh_repair_verified=False,legacy_strict_gate_passed=False,production_admission_blocked=True)

def reversible_inserts(body,edits):
    need(len({i for i,_ in edits})==len(edits) and all(0<=i<=len(body) for i,_ in edits),"route_tap_edit_overlap")
    result=body
    for i,addition in sorted(edits,reverse=True):result=result[:i]+addition+result[i:]
    inverse=result
    for i,addition in sorted(edits):
        need(inverse[i:i+len(addition)]==addition,"route_tap_inverse")
        inverse=inverse[:i]+inverse[i+len(addition):]
    need(inverse==body,"route_tap_inverse")
    return result

def route_sample_tap(body,prop,mask):
    need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",prop) is not None and 0<=mask<32 and
        not any(x in body for x in (ROUTE_MODE,"GTSharedArrayCapture","gt_shared_array_")),"route_tap_identifier")
    code=mask_noncode(body);ident=re.escape(prop)
    calls=list(re.finditer(r"\b"+ident+r"\s*\.\s*([A-Za-z_]\w*)\s*\(",code))
    need(len(calls)<=32 and all(x[1] in ("Sample","SampleLevel","SampleBias","SampleGrad","Load") for x in calls),"route_tap_sample_methods")
    decl=re.findall(r"\bTexture2DArray\s*<\s*float4\s*>\s+"+ident+r"\s*;",code)
    need(len(decl)<=1 and (not calls or len(decl)==1),"route_tap_declaration")
    spans=[(x.start(),sample_tap.matching(code,x.end()-1,"(",")")+1) for x in calls]
    need(all(x[1]<y[0] for x,y in zip(spans,spans[1:])),"route_tap_nested")
    typ,_,ret,pos=stage_provider.entry(body,"fs")
    entries=list(re.finditer(r"\b[A-Za-z_]\w*\s+gt_fs_main\s*\([^;{}]*\)\s*(?::\s*SV_Target0?)?\s*\{",code))
    need(len(entries)==1,"route_tap_fragment_entry")
    lhs=ret
    if typ!="float4":
        struct=stage_provider.struct_anchor(body,typ)[2]
        fields=re.findall(r"\bfloat4\s+([A-Za-z_]\w*)\s*:\s*SV_Target0?\s*;",struct,re.I)
        need(len(fields)==1 and len(re.findall(r":\s*SV_Target\d*",struct,re.I))==1,"route_tap_fragment_target")
        lhs+="."+fields[0]
    declaration=("float "+ROUTE_MODE+";\nstatic float4 gt_shared_array_value;\nstatic float gt_shared_array_hit;\n"
        "float4 GTSharedArrayCapture(float4 v){"
        "if ("+ROUTE_MODE+">=3.0 && "+ROUTE_MODE+"<=10.0) "
        "v.a=("+ROUTE_MODE+"==3.0 || "+ROUTE_MODE+"==5.0 || "+ROUTE_MODE+"==7.0 || "+ROUTE_MODE+"==9.0)?0.0:1.0;"
        "gt_shared_array_value=v;gt_shared_array_hit=1.0;return v;}\n")
    edits=[(0,declaration),(entries[0].end(),"\ngt_shared_array_hit=0.0;gt_shared_array_value=float4(0,0,0,0);\n"),
        (pos,"\nif ("+ROUTE_MODE+"==1.0) "+lhs+"=float4("+str(mask+1)+".0,"+str(len(calls))+".0,gt_shared_array_hit,1.0);\n"
             "else if ("+ROUTE_MODE+"==2.0) "+lhs+"=gt_shared_array_hit>0.5?gt_shared_array_value:float4(0.25,0.5,0.75,1.0);\n"
             # Modes 3/4 preserve the original fragment return; 5/6 expose the
             # injected sample alpha; 7/8 force output alpha to one; 9/10 encode
             # original fragment alpha in red with a sentinel. No texture swap.
             "else if ("+ROUTE_MODE+"==5.0 || "+ROUTE_MODE+"==6.0) "+lhs+"=gt_shared_array_hit>0.5?float4(gt_shared_array_value.a,0.375,0.625,1.0):float4(0.25,0.5,0.75,1.0);\n"
             "else if ("+ROUTE_MODE+"==7.0 || "+ROUTE_MODE+"==8.0) "+lhs+"=float4("+lhs+".rgb,1.0);\n"
             "else if ("+ROUTE_MODE+"==9.0 || "+ROUTE_MODE+"==10.0) "+lhs+"=float4("+lhs+".a,0.375,0.625,1.0);\n")]
    for lo,hi in spans:edits.extend([(lo,"GTSharedArrayCapture("),(hi,")")])
    return reversible_inserts(body,edits),dict(mask=mask,sites=len(calls),declaration=bool(decl))

def route_tap_shader(raw,fc,rc,prop):
    wrappers=add_gate.add.blocks(raw);original=wrappers[0];names=rc["names"]
    need(len(names)==len(set(names))==5 and len(fc["all_source_keyword_routes"][0])==16,"route_tap_population")
    masks=sorted(sum(1<<names.index(n) for n in key) for key in fc["all_source_keyword_routes"][0])
    need(len(set(masks))==16,"route_tap_population")
    anchors=[("#if " if i==0 else "#elif ")+prior.condition(names,mask)+"\n" for i,mask in enumerate(masks)]
    need(all(original.count(a)==1 for a in anchors),"route_tap_branch_anchors")
    positions=[original.index(a) for a in anchors];need(positions==sorted(positions),"route_tap_branch_anchors")
    tail='\n#else\n#include "UnityCG.cginc"\nfloat4 gt_vs_main(float4 p:POSITION):SV_POSITION {return UnityObjectToClipPos(p);}'
    need(original.count(tail)==1,"route_tap_branch_anchors")
    end=original.index(tail);need(end>positions[-1],"route_tap_branch_anchors")
    bodies={m:original[positions[i]+len(anchors[i]):positions[i+1]-1 if i+1<len(masks) else end] for i,m in enumerate(masks)}
    projected=add_gate.projected
    need(projected.discard_unmapped(projected.base.wrapper(names,bodies))==original,"route_tap_branch_inverse")
    tagged={};table=[]
    for m in masks:
        tagged[m],row=route_sample_tap(bodies[m],prop,m);table.append(row)
    new=projected.discard_unmapped(projected.base.wrapper(names,tagged))
    prop_edit='Properties {\n'+ROUTE_MODE+' ("GT shared array route witness", Float) = 0'
    name=re.match(r'^Shader "[^"\n]+"',raw)
    need(name is not None and ROUTE_MODE not in raw,"route_tap_shader_name")
    new_name='Shader "Hidden/GT/SharedArrayRouteWitness"'
    changed=witness.once(witness.once(witness.once(raw,original,new),"Properties {",prop_edit),name[0],new_name)
    need(witness.once(witness.once(witness.once(changed,new,original),prop_edit,"Properties {"),new_name,name[0])==raw,"route_tap_shader_inverse")
    return changed,table,new

def route_tap_summary(cfg,er):
    table=cfg["route_tap_table"];sites={r["mask"]:r["sites"] for r in table}
    need(len(table)==len(sites)==16 and all(type(k) is int and 0<=k<32 and type(v) is int and 0<=v<=32 for k,v in sites.items()),"route_tap_table")
    phases=er["phases"];need([p["name"] for p in phases]==["before","corrected","restored"],"route_tap_phase")
    counts=Counter();selected=Counter();observed=set()
    for p in phases:
        for m,r in zip(cfg["materials"],p["material_draws"],strict=True):
            taps=r["route_taps"];need(type(taps) is list and len(taps)==int(p["name"]=="corrected"),"route_tap_population")
            if not taps:continue
            t=taps[0]
            need(all(t[k] is True for k in ("saved_exact","slots_exact","red_exact","green_exact","restored_exact")) and type(t["keywords_stable"]) is bool,"route_tap_clone_identity")
            normal=shared_views(t["normal"]);base=shared_views(r["baseline"])
            need(len(t["views"])==3,"route_tap_view_population")
            for n,b,v in zip(normal,base,t["views"],strict=True):
                need(all(type(v[k]) is int and 0<=v[k]<=128*128 for k in ("red_tag_pixels","green_tag_pixels","common_tag_pixels","hit_pixels","endpoint_matches")),"route_tap_counts")
                need(v["endpoint_matches"]<=v["hit_pixels"]<=v["common_tag_pixels"]<=min(v["red_tag_pixels"],v["green_tag_pixels"]),"route_tap_counts")
                buckets=v["routes"];need(type(buckets) is list and len(buckets)<=16 and len({q["mask"] for q in buckets})==len(buckets),"route_tap_counts")
                for q in buckets:
                    need(q["mask"] in sites and q["sites"]==sites[q["mask"]] and type(q["pixels"]) is int and type(q["hits"]) is int and
                        0<=q["hits"]<=q["pixels"]<=128*128 and (q["sites"]>0 or q["hits"]==0),"route_tap_counts")
                need(sum(q["pixels"] for q in buckets)==v["common_tag_pixels"] and sum(q["hits"] for q in buckets)==v["hit_pixels"],"route_tap_counts")
                valid=n==b and n["nonfinite"]==0 and n["visible"]>0 and t["keywords_stable"]
                calibrated=valid and v["common_tag_pixels"]>0
                counts["views"]+=1;counts["normal_exact_views"]+=int(valid);counts["common_route_tag_views"]+=int(calibrated)
                if calibrated:
                    observed.update(q["mask"] for q in buckets)
                    counts["tag_pixels"]+=v["common_tag_pixels"];counts["sample_hit_pixels"]+=v["hit_pixels"]
                    counts["sample_endpoint_matches"]+=v["endpoint_matches"]
                    counts["route_no_static_sample_pixels"]+=sum(q["pixels"] for q in buckets if q["sites"]==0)
                    counts["sample_hit_views"]+=int(v["hit_pixels"]>0)
                    counts["sample_endpoint_exact_views"]+=int(v["hit_pixels"]>0 and v["hit_pixels"]==v["endpoint_matches"])
                    if m["selected"]:selected["tag_pixels"]+=v["common_tag_pixels"];selected["hit_pixels"]+=v["hit_pixels"];selected["endpoint_matches"]+=v["endpoint_matches"]
    need(counts["views"]==42,"route_tap_view_population")
    return dict(status=ROUTE_TAP_STATUS,base_route_static_site_histogram=dict(Counter(str(v) for v in sites.values())),
        base_route_array_declarations=sum(r["declaration"] is True for r in table),base_route_tap_counts=dict(counts),
        base_route_tap_distinct_observed_routes=len(observed),base_route_tap_selected_pair_counts=dict(selected),
        original_shader_resource_contribution_verified=False,shared_renderer_actual_draws_verified=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False,legacy_strict_gate_passed=False,production_admission_blocked=True)

def alpha_causal_summary(cfg,er):
    # Only the authenticated Mesh/Material pairing is eligible. All counts
    # originate from private, coordinate-matched float readbacks.
    fields=("native_hit_pixels","zero_witness_pixels","one_witness_pixels","positive_pixels",
        "natural_valid_pixels","natural_changed_pixels","natural_rgb_changed_pixels","natural_all_changed_pixels",
        "opaque_valid_pixels","opaque_rgb_changed_pixels","encoded_alpha_valid_pixels","encoded_alpha_changed_pixels")
    totals=Counter();views=0;fully_calibrated=0
    need(sum(m["selected"] is True for m in cfg["materials"])==1,"alpha_causal_selected_population")
    need([p["name"] for p in er["phases"]]==["before","corrected","restored"],"alpha_causal_phase")
    for p in er["phases"]:
        for m,r in zip(cfg["materials"],p["material_draws"],strict=True):
            for t in r["route_taps"]:
                rows=t["alpha_causal"]
                need(type(rows) is list and len(rows)==int(p["name"]=="corrected" and m["selected"]),"alpha_causal_population")
                if not rows:continue
                c=rows[0]
                need(all(c[k] is True for k in ("native_exact","restored_exact","keywords_stable")) and
                    shared_views(c["restored"])==shared_views(t["normal"])==shared_views(r["baseline"]),"alpha_causal_restore")
                need(type(c["views"]) is list and len(c["views"])==len(t["views"])==3,"alpha_causal_views")
                for v,prior_view in zip(c["views"],t["views"],strict=True):
                    need(set(v)==set(fields) and all(type(v[k]) is int and 0<=v[k]<=128*128 for k in fields),"alpha_causal_counts")
                    n,z,o,pos,nv,nc,nrgb,allc,ov,oc,av,ac=(v[k] for k in fields)
                    need(pos<=min(z,o) and max(z,o)<=n<=prior_view["hit_pixels"] and
                        nrgb<=nc<=nv<=pos and nc<=allc and oc<=ov<=pos and ac<=av<=pos,"alpha_causal_conservation")
                    # No inference from pixels where either forced endpoint
                    # is not observed (e.g. an earlier discard).
                    full=n>0 and n==prior_view["hit_pixels"]==pos==nv==ov==av
                    fully_calibrated+=int(full);views+=1
                    totals.update(v)
    need(views==3,"alpha_causal_views")
    if fully_calibrated!=3:
        classification="INCONCLUSIVE_POSITIVE_OR_OUTPUT_COVERAGE"
    elif totals["natural_changed_pixels"]>0:
        classification="SAMPLE_ALPHA_AFFECTS_ISOLATED_FRAMEBUFFER"
    elif totals["natural_all_changed_pixels"]>0:
        classification="INCONCLUSIVE_CHANGE_OUTSIDE_CALIBRATED_PIXELS"
    elif totals["opaque_rgb_changed_pixels"]>0 or totals["encoded_alpha_changed_pixels"]>0:
        classification="INSTRUMENTED_FRAGMENT_OUTPUT_SENSITIVE_NORMAL_FRAMEBUFFER_INVARIANT"
    else:
        classification="NO_SAMPLE_ALPHA_EFFECT_IN_SELECTED_CALIBRATED_CONTEXT"
    return dict(status=ALPHA_CAUSAL_STATUS,selected_alpha_intervention_views=views,
        selected_alpha_fully_calibrated_views=fully_calibrated,selected_alpha_intervention_counts=dict(totals),
        selected_alpha_intervention_classification=classification,
        original_shader_resource_contribution_verified=False,original_game_runtime_verified=False,
        white_mesh_repair_verified=False,legacy_strict_gate_passed=False,production_admission_blocked=True)

SHARED_CHECKPOINTS=frozenset(("initial","array_identity","array_readback","texture_stage","defaults_create",
    "material_stage","material_phase_import","material_slots","material_serialized_object",
    "numeric_input","numeric_serialized","numeric_property_index","numeric_flags","numeric_range","numeric_getters",
    "numeric_getter_liveness","numeric_legacy_getter","numeric_typed_getter","numeric_default_getter",
    "material_draw_scene_reset","material_draw_scene_rebind",
    "setter_clone_create","setter_fresh_create","setter_clone_initial","setter_clone_write","setter_clone_read",
    "setter_fresh_write","setter_fresh_read","setter_clone_restore","setter_clone_restore_read",
    "setter_original_read","setter_original_observe","setter_original_compare","setter_range_prediction",
    "setter_color_prediction","material_post_probe_identity","shader_errors","complete",
    "identity_after_import","identity_after_slots","identity_after_numeric_read","identity_before_setter",
    "identity_after_clone_create","identity_after_fresh_create","identity_after_clone_write","identity_after_fresh_write",
    "identity_after_clone_restore","identity_after_original_observe","identity_after_setter_dispose",
    "color_path_getters","color_path_vector_set","identity_after_color_path_getters","identity_after_color_path_vector","color_gpu_import","color_gpu_witness","identity_after_color_gpu","material_draw_calibration","identity_before_material_draw","material_draw_baseline","material_draw_color_a","material_draw_color_b","material_draw_color_restore","identity_after_material_draw","material_draw_direct","identity_after_direct_draw","material_draw_array_controls","material_draw_array_red","material_draw_array_green","material_draw_array_restore","route_tap_import","route_tap_clone","route_tap_normal","route_tap_red","route_tap_green","route_tap_restore","route_tap_alpha_intervention","route_tap_alpha_restore","identity_after_route_tap",*KEYWORD_OPERATIONS))
SHARED_PHASES=frozenset(("initial","source_array","texture_import","material_import","before","corrected","restored","complete"))
SAFE_EXCEPTION_TYPES=frozenset(("Exception","InvalidOperationException","ArgumentException","ArgumentOutOfRangeException",
    "IndexOutOfRangeException","NullReferenceException","IOException","UnityException","MissingReferenceException",
    "InvalidCastException","NotSupportedException","ObjectDisposedException"))
def safe_shared_progress(er,run_id):
    if type(er) is not dict or er.get("run_id")!=run_id:
        return {"receipt_state":"missing_or_unbound"}
    def safe_choice(v,allowed):
        return v if type(v) is str and v in allowed else "unknown"
    def bounded(v,maximum):
        return v if type(v) is int and 0<=v<=maximum else None
    phases=[]
    raw=er.get("phases")
    if type(raw) is list and len(raw)<=3:
        for p in raw:
            if type(p) is not dict:continue
            phases.append(dict(name=safe_choice(p.get("name"),SHARED_PHASES),
                materials=bounded(p.get("materials"),14),
                numeric_rows=bounded(len(p["numbers"]),748) if type(p.get("numbers")) is list else None,
                setter_rows=bounded(len(p["setter_rows"]),748) if type(p.get("setter_rows")) is list else None,
                material_draws=bounded(len(p["material_draws"]),14) if type(p.get("material_draws")) is list else None))
    identity={}
    if er.get("identity_observed") is True:
        identity=dict(checkpoint=safe_choice(er.get("identity_checkpoint"),SHARED_CHECKPOINTS),
            checks=bounded(er.get("identity_checks"),20000))
        for k in ("yaml_exact","meta_exact","keywords_exact","material_exact","shader_exact","instancing_exact","dirty_unchanged"):
            v=er.get("identity_"+k)
            identity[k]=v if type(v) is bool else None
    lifetime={}
    for k in ("scene_rebound","default_material_created_after_calibration","getter_material_alive","getter_defaults_alive","getter_shader_same"):
        v=er.get(k);lifetime[k]=v if type(v) is bool else None
    lifetime["default_liveness_checks"]=bounded(er.get("default_liveness_checks"),2244)
    return dict(receipt_state="present",phase=safe_choice(er.get("phase"),SHARED_PHASES),identity=identity,lifetime=lifetime,
        checkpoint=safe_choice(er.get("checkpoint"),SHARED_CHECKPOINTS),
        failure_category=safe_choice(er.get("failure_category"),SAFE_EXCEPTION_TYPES|{""}),
        attempted_setters=bounded(er.get("attempted_setters"),2244),
        completed_setters=bounded(er.get("completed_setters"),2244),phase_progress=phases)

def read_shared_progress(a):
    p=a.draw_private/"shared-array-editor.json"
    try:
        if p.is_symlink() or p.stat().st_size>16*1024*1024:
            return {"receipt_state":"unavailable"}
        return safe_shared_progress(json.loads(p.read_text()),a.run_id)
    except (OSError,ValueError):
        return {"receipt_state":"unavailable"}

def verify(a,out):
    # Record allowlisted progress before upstream verification can reject a failed editor.
    out["shared_editor_progress"]=read_shared_progress(a)
    try:
        partial=json.loads((a.draw_private/"shared-array-editor.json").read_text())
        if partial.get("run_id")==a.run_id:
            out.update(keyword_read_summary(partial["phases"],complete=False))
    except (OSError,ValueError,KeyError,TypeError):
        out["keyword_read_partial_unavailable"]=True
    add_gate.verify(a,out)
    need(out["status"]==add_gate.STATUS,"prior_selected_draw")
    p=a.draw_private;sc=json.loads((p/"shared-array-config.json").read_text())
    fc=json.loads((p/"full-candidate-config.json").read_text());cfg=json.loads((p/"expected.json").read_text())
    need(sc["run_id"]==fc["run_id"]==cfg["run_id"]==a.run_id and sc["shader_sha"]==fc["sha"] and sc["array_guid"]==cfg["array_guid"],"shared_candidate_binding")
    er=json.loads((p/"shared-array-editor.json").read_text())
    legacy=summarize(sc,er)
    # Omit the new private per-property bit rows from all public aggregates.
    legacy["editor_phase_counts"]=[{k:v for k,v in row.items() if k not in ("numbers","setter_rows","keyword_reads","material_draws")} for row in legacy["editor_phase_counts"]]
    out.update(legacy)
    numeric=numeric_summary(sc,er)
    out.update(numeric)
    setter=setter_summary(sc,er,numeric)
    out.update(setter)
    kw=keyword_read_summary(er["phases"],complete=True)
    out.update(kw)
    if kw["keyword_read_transitions_observed"]:
        # Do not turn the known original identity failure into a strict pass.
        out.update(status=KEYWORD_STATUS if setter["status"]==CAUSAL_STATUS else "INCONCLUSIVE_SHARED_ARRAY_READ_KEYWORD_TRANSITIONS",
            legacy_strict_gate_passed=False,shared_array_runtime_pptr_correction_verified=False,
            runtime_numeric_repair_verified=False,production_admission_blocked=True)
    need(out["status"]==KEYWORD_STATUS,"color_prior_gate")
    color_result=color_path_summary(sc,er)
    need(all(p["counts"]["mismatch_rows"]==8 and p["counts"]["control_rows"]==1 and
        p["counts"]["noncolor_empty_lists"]==2 for p in color_result["color_path_phase_counts"]),"color_path_prior_population")
    out.update(color_result)
    need(out["status"]==COLOR_STATUS,"gpu_prior_color_gate")
    raw=(p/fc["shader_blob"]).read_bytes();gpu=uniform_witness_shader(raw.decode("utf-8"),sc["gpu_names"]).encode("utf-8")
    need(draw.sha(raw)==fc["sha"] and draw.sha(gpu)==sc["gpu_shader_sha"] and
        (a.unity_project/"Assets/GTDraw/Shared/ColorUniformWitness.shader").read_bytes()==gpu,"gpu_witness_hash")
    out.update(gpu_color_summary(sc,er))
    need(out["status"]==GPU_STATUS,"shared_draw_prior_gpu_gate")
    need(er.get("scene_rebound") is True and er.get("default_material_created_after_calibration") is True and
        er.get("getter_material_alive") is True and er.get("getter_defaults_alive") is True and er.get("getter_shader_same") is True and
        er.get("default_liveness_checks")==3*407,"shared_draw_lifetime_gate")
    out.update(material_draw_summary(sc,er))
    out.update(array_direct_draw_summary(sc,er))
    need(out["status"]==ARRAY_DRAW_STATUS,"route_tap_prior_gate")
    rc=json.loads((p/"engine-route-config.json").read_text())
    rs,rt,_=route_tap_shader(raw.decode("utf-8"),fc,rc,cfg["selected_property"])
    need(rt==sc["route_tap_table"] and draw.sha(rs.encode("utf-8"))==sc["route_tap_sha"] and
        (a.unity_project/"Assets/GTDraw/Shared/ArrayRouteWitness.shader").read_bytes()==rs.encode("utf-8"),"route_tap_hash")
    out.update(route_tap_summary(sc,er))
    out.update(alpha_causal_summary(sc,er))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan","out","draw-private","unity-project"):
        p.add_argument("--"+n,type=Path,required=n in ("out","draw-private","unity-project"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="authenticate",production=False,android_device=False,XAPK=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False)
    try:
        if a.mode=="stage":stage(a,out)
        else:verify(a,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_type=type(e).__name__)
        if str(e) in ("payload_receipt","standalone_material_document","material_single_byte","material_byte_inverse",
            "same_export_instance","source_candidate_identity","same_cohort_census","shared_slot_identity","shared_material_shape",
            "shared_array_identity","shared_material_meta","shared_texture_type","shared_int_unimplemented","shared_instancing_schema",
            "shared_material_population","shared_texture_importer","shared_existing_texture_identity","shared_texture_population","source_resource_drift",
            "editor","private_guard","run_identity","actual_full_import","editor_controls","full_candidate_hash","prior_selected_draw","shared_candidate_binding","shared_run_identity","shared_config_population","shared_config_slots","shared_phase_population",
            "prior_numeric_failure","prior_numeric_classification","source_property_schema","setter_baseline","setter_shader_schema","setter_row_population","setter_bits","setter_original_mutated","setter_positive_controls","keyword_read_population","keyword_step_population","keyword_second_pass","keyword_delta_schema","prior_color_diagnosis","prior_gpu_color_diagnosis","prior_material_draw_diagnosis","prior_array_draw_diagnosis","prior_route_tap_diagnosis","route_tap_edit_overlap","route_tap_inverse","route_tap_identifier","route_tap_sample_methods","route_tap_declaration","route_tap_nested","route_tap_fragment_entry","route_tap_fragment_target","route_tap_population","route_tap_branch_anchors","route_tap_branch_inverse","route_tap_shader_name","route_tap_shader_inverse","route_tap_shared_property","route_tap_path","route_tap_prior_gate","route_tap_hash","route_tap_table","route_tap_phase","route_tap_clone_identity","route_tap_view_population","route_tap_counts","array_draw_control_payload","array_draw_population","array_draw_clear_relation","array_draw_control_identity","shared_draw_image_schema","shared_draw_view_population","shared_draw_geometry_control","shared_draw_material_population","shared_draw_clone_identity","shared_draw_color_population","shared_draw_clear_relation","shared_draw_color_identity","shared_draw_phase_population","shared_draw_prior_gpu_gate","shared_draw_lifetime_gate","gpu_source_shader_hash","gpu_property_envelope","gpu_witness_path","gpu_clone_identity","gpu_bit_binding","gpu_control","gpu_row_population","gpu_prior_color_gate","gpu_witness_hash","color_prior_gate","color_path_population","color_path_list_schema","color_path_unexpected_noncolor","color_path_color_cardinality","color_path_bits_schema","color_path_count_conservation","color_path_prior_population","color_path_bits","color_path_saved_schema","numeric_source_bits","numeric_json_bits","numeric_serialized_schema","numeric_property_type","numeric_getter_schema",
            "numeric_material_population","numeric_row_population","numeric_legacy_conservation","numeric_count_conservation"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_SHARED_ARRAY_MATERIALS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",ROUTE_TAP_STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
