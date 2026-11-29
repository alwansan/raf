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
from tools.gt_top_engine_full_vertexlight_add_gate import audit as add_gate
from tools.gt_top_engine_projected_cohort import audit as cohort
from tools.gt_top_engine_export_transaction import audit as tx
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources,prestage,selected_material_reference as ref
from tools.gt_top_resource_closure import selected_original_draw as draw
from tools.gt_top_engine_route_draw import audit as prior
from tools.gt_top_engine_route_witness import audit as witness
from scripts import gt_material_route_values as values
from scripts import gt_particle108_local_texture_document as native
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs

STATUS="OBSERVED_SHARED_NATIVE_ARRAY_MATERIAL_POINTER_COHORT"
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
    add_gate.stage(a,out)
    out.update(status="INCONCLUSIVE",phase="shared_array_material_population")
    p=a.draw_private;cfg=json.loads((p/"expected.json").read_text())
    fc=json.loads((p/"full-candidate-config.json").read_text())
    plan=json.loads(a.plan.read_text());shader=tuple(plan["shader"])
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
        numbers.extend(dict(name=n,kind="float",value=[draw.float_from_bits(v)]) for n,v in sorted(normalized["m_Floats"].items()))
        numbers.extend(dict(name=n,kind="color",value=[draw.float_from_bits(x) for x in v]) for n,v in sorted(normalized["m_Colors"].items()))
        need(type(original["m_EnableInstancingVariants"]) in (bool,int),"shared_instancing_schema")
        rows.append(dict(path="Assets/GTDraw/Shared/Materials/"+str(idx)+".mat",guid=dest[0],file_id=dest[1],
            before_blob=blob+".before",before_sha=draw.sha(raw),after_blob=blob+".after",after_sha=draw.sha(fixed),
            meta_blob=blob+".meta",meta_sha=draw.sha(meta_bytes),slots=slots,numbers=numbers,
            array_property=prop,instancing=bool(original["m_EnableInstancingVariants"]),graph_count=freq[key],selected=key==selected))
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
    private=dict(run_id=a.run_id,shader_sha=fc["sha"],array_guid=cfg["array_guid"],materials=rows,assets=assets)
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

def verify(a,out):
    add_gate.verify(a,out)
    need(out["status"]==add_gate.STATUS,"prior_selected_draw")
    p=a.draw_private;sc=json.loads((p/"shared-array-config.json").read_text())
    fc=json.loads((p/"full-candidate-config.json").read_text());cfg=json.loads((p/"expected.json").read_text())
    need(sc["run_id"]==fc["run_id"]==cfg["run_id"]==a.run_id and sc["shader_sha"]==fc["sha"] and sc["array_guid"]==cfg["array_guid"],"shared_candidate_binding")
    er=json.loads((p/"shared-array-editor.json").read_text())
    out.update(summarize(sc,er))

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
            "prior_selected_draw","shared_candidate_binding","shared_run_identity","shared_config_population","shared_config_slots","shared_phase_population"):
            out["failure_reason"]=str(e)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_TOP_ENGINE_SHARED_ARRAY_MATERIALS "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
