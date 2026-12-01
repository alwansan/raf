"""Original rank2 shader admission and real Material PNG/native A/B/A.
No scene activation, player, dummy, private selector, or fallback route.
All source bytes, names, and editor receipts remain runner-private.
"""
import argparse,json,re,struct,tempfile
from pathlib import Path
from tools.gt_distinct_rank_mip_import import audit as mip
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_distinct_active_rank_recovery import audit as prior
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from scripts import gt_original_921_all_variants as variants
from scripts import gt_original_921_keyword_routes as routes
from scripts import gt_original_921_shaderlab as shaderlab
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
import hashlib

COUNTS=candidate.COUNTS
TOPOLOGY=candidate.TOPOLOGY
MODES=("ForwardBase","ForwardAdd","Deferred","ShadowCaster")
PRAGMAS=("multi_compile_fwdbase","multi_compile_fwdadd_fullshadows","multi_compile_prepassfinal","multi_compile_shadowcaster")
STATUS="OBSERVED_DISTINCT_RANK2_MATERIAL_NATIVE_ABA"
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46546398398.json")
need=base.need
FALSE=dict(mip.FALSE,original_material_runtime_pointer_verified=False,original_material_pointer_conversion_verified=False,
    unity_shader_import_verified=False,all_source_variants_registered=False,original_runtime_keyword_selection_verified=False,
    original_shader_program_installed=False,original_shader_full_equivalence_verified=False,original_renderer_draw_verified=False)

def history():
    d=json.loads(HISTORY.read_text());r=d["actual_report"]
    need(d["run"]==46546398398 and d["head"]=="526e098ebb424faacb286ecb050bced53a7825b6" and d["conclusion"]==d["actual_plan_conclusion"]==d["runner_conclusion"]=="success"
        and r["status"]==mip.STATUS and r["source_lower_levels"]==30 and r["lower_samples"]==1407
        and r["lower_png_vs_native_different_samples"]==352 and r["lower_levels_with_differences"]==22
        and r["all_three_source_native_lower_mips_sampled_and_exact"] is True and r["all_three_png_meta_and_gpu_rollback_exact"] is True
        and r["protected_export_bytes_unchanged"] is True and r["original_renderer_draw_verified"] is False,"prior_mip_receipt")

def engine_declarations(raw,packet,passes):
    matches=list(re.finditer(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",raw))
    need(len(matches)==len(packet)==len(passes)==4,"pass_population")
    chunks=[];pos=0;spec=[]
    for i,(m,row,p) in enumerate(zip(matches,packet,passes,strict=True)):
        need((row["subshader"],row["pass"])==(p["subshader"],p["pass"])==(0,i),"pass_identity")
        tags=p["original_state"]["m_Tags"]["tags"]
        modes=[v for k,v in tags if k.casefold()=="lightmode"]
        need(len(modes)==1 and modes[0].casefold()==MODES[i].casefold(),"pass_lightmode")
        block=m[1];names={x["name"] for x in row["keyword_universe"]}
        need(block.count("#pragma fragment gt_fs_main\n")==1 and "#pragma multi_compile" not in block
            and block.count("#error Unmapped_original_keyword_set")==1,"engine_declaration_anchor")
        pragmas=["#pragma "+PRAGMAS[i]]
        if names.intersection(("FOG_LINEAR","FOG_EXP","FOG_EXP2")):pragmas.append("#pragma multi_compile_fog")
        if "INSTANCING_ON" in names:pragmas.append("#pragma multi_compile_instancing")
        new=block.replace("#pragma fragment gt_fs_main\n","#pragma fragment gt_fs_main\n"+"\n".join(pragmas)+"\n",1)
        chunks.extend([raw[pos:m.start(1)],new]);pos=m.end(1)
        keys=shaderlab.engine_route_keys(row,i,MODES)
        need(len(keys)==COUNTS[i] and len(set(keys))==len(keys),"engine_route_population")
        spec.append(dict(mode=MODES[i],variants=[dict(keywords=list(k)) for k in keys]))
    chunks.append(raw[pos:]);result="".join(chunks)
    need("GT_ORIGINAL_921_" not in result and result.count("#error Unmapped_original_keyword_set")==4
        and pass_coverage(result)["passes_with_complete_program"]==4,"engine_no_fallback_route")
    # Canonical LightMode spelling for all four source-proved modes. No pass,
    # material, keyword predicates or program bodies are changed.
    for mode in MODES:
        pattern=r'(?i)"lightmode"\s*=\s*"'+mode+r'"'
        result,n=re.subn(pattern,'"LightMode" = "'+mode+'"',result)
        need(n==1,"pass_lightmode_text")
    return result,spec

def recover(a,sh,load,tmp,out):
    obj=load(sh[0]).objects.get(sh[1])
    need(obj is not None and obj.type.name=="Shader","source_shader_class")
    tree=obj.read_typetree();parsed=tree["m_ParsedForm"]
    need(parsed["m_Name"]==variants.SOURCE_PROFILES["vegetation"][3],"source_shader_profile")
    ts=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(ts)==1,"source_program_table");table=ts[0]
    pairs,orphans,passes,unique=variants.enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,linker=linked_program,topology=TOPOLOGY)
    packet,stats=routes.keyword_routes(parsed,pairs,orphans,passes)
    need(tuple(stats["source_exact_keyword_routes_by_pass"])==COUNTS,"source_route_population")
    stage=tmp/"recovered"
    p=variants.stage_private(pairs,orphans,passes,unique,stage,translator=translate,source_parsed=parsed,shader="vegetation")
    need(p["all_distinct_original_D3D11_programs_translated"] is True,"source_program_translation")
    dirs={ident:"program-%03d"%i for i,ident in enumerate(unique)}
    for ident,name in dirs.items():
        need(hashlib.sha256((stage/name/"source.dxbc").read_bytes()).hexdigest()==ident[1],"source_program_bytes")
    param=variants.stage_parameter_records(pairs,orphans,passes,table,stage,dirs)
    need(param["original_variant_stages_with_parameter_records"]==74,"source_parameter_population")
    for row in packet:
        for route in row["routes"]:
            for s in ("vs","fs"):route[s]=dirs[route[s]]
    (stage/"original-private-keyword-routes.json").write_text(json.dumps(packet),encoding="utf8")
    layout,layout_stats=routes.shaderlab_layout(parsed,passes,expected_property_count=16)
    (stage/"original-private-layout.txt").write_text(layout,encoding="utf8")
    out.update(recovered_candidate_programs=58,recovered_candidate_parameter_records=74,original_layout_counts=layout_stats)
    out["phase"]="assemble_original_keyword_offline_candidate"
    raw=shaderlab.compose(stage,engine_keywords=False)
    mapped=candidate.remap_shader(raw,packet)
    need(pass_coverage(mapped)["passes_with_complete_program"]==4,"candidate_pass_coverage")
    # Rehydrate exact source programs for the new Unity import, not a second
    # offline 66-entry compilation or temporary Dummy marker transaction.
    out.update(phase="engine_declaration",rehydrated_source_programs=58,source_paired_routes=33,
        offline_entrypoint_regression_replayed=False)
    mapped,spec=engine_declarations(mapped,packet,passes)
    return mapped.encode("utf8"),spec


def blob(private,path,asset,guid,fid,name,data=None):
    raw=path.read_bytes() if data is None else data
    meta=path.with_name(path.name+".meta").read_bytes()
    need(0<len(raw)<=8*1024*1024 and 0<len(meta)<=4*1024*1024,"blob_extent")
    (private/(name+".bytes")).write_bytes(raw);(private/(name+".meta.bytes")).write_bytes(meta)
    return dict(asset_path=asset,blob=name+".bytes",meta_blob=name+".meta.bytes",sha256=base.digest(raw),
        meta_sha256=base.digest(meta),guid=guid,file_id=fid)

def uv_bits(uv):
    need(len(uv)==4,"uv_population")
    return [base.signed_binary32_transport(struct.unpack("<I",struct.pack("<f",x))[0]) for x in uv]

def patch_three(raw,guids):
    need(len(guids)==len(set(guids))==3,"material_patch_population")
    fixed=raw
    for g in guids:fixed=base.patch_texture_pointer(fixed,g,2800000)
    need(len(fixed)==len(raw) and sum(x!=y for x,y in zip(raw,fixed,strict=True))==3,"material_patch_bytes")
    return fixed

def stage(a,out):
    history();candidate.history()
    # The preceding gate's stage reauthenticates the same three exact source
    # chains and PNG/meta files, but no previous Unity sampling is repeated.
    prep={};mip.stage(a,prep);need(prep["status"]=="PREPARED_ONLY","mip_private_stage")
    cfg=json.loads((a.private/"input.json").read_text())
    out.update(phase="same_export_candidate_rejoin",exact_active_graphs=2,source_texture_chains=3)
    sh,selected,load,trace=prior.selected_graphs(a,prior.history(),out)
    c=selected[0];mk=c["export_keys"][2];tree=c["material"]
    plan=json.loads(a.plan.read_text())
    need(tuple(plan["shader"])==sh and {tuple(tuple(v) for v in row) for row in plan["selected"]}=={x["source_keys"] for x in selected},"graph_rejoin")
    mt=graph.trace_map(json.loads(a.w1.read_text()),{21,48})
    sf,sg,kind=mt[(48,*sh)];need(sf==4800000 and kind=="3","shader_identity")
    paths=resources.file_index(a.project,{mk[0],sg});need(set(paths)=={mk[0],sg},"export_identity")
    mp,sp=paths[mk[0]][0],paths[sg][0]
    need(mp.suffix==".mat" and sp.suffix==".shader","export_storage")
    exp=candidate.typed_material(resources.document(mp,mk[1],21))
    saved=sorted(graph.keywords(tree));need(saved==sorted(graph.keywords(exp)),"saved_keywords")
    need(all(v["status"]=="MATCH" for v in candidate.value_observations(tree,exp).values()),"material_values")
    tex=normalize_texenvs(exp["m_SavedProperties"]["m_TexEnvs"],exported=True);by_guid={x["guid"]:x for x in cfg["items"]}
    slots=[]
    for name,(ptr,uv) in sorted(tex.items()):
        fid,guid,kind=ptr
        if fid==0:
            need(guid=="0"*32 and kind==0,"null_pointer")
            slots.append(dict(name=name,is_null=True,uv_bits=uv_bits(uv)))
        else:
            need(fid==2800000 and kind==3 and guid in by_guid,"saved_texture_pointer")
            slots.append(dict(name=name,is_null=False,uv_bits=uv_bits(uv),label=by_guid[guid]["label"]))
    need(len(slots)==4 and sum(x["is_null"] for x in slots)==1 and {x["label"] for x in slots if not x["is_null"]}==set(mip.LABELS),"material_slots")
    out["phase"]="rehydrate_original_candidate"
    with tempfile.TemporaryDirectory(prefix="gt-rank2-admission-",dir=a.out.parent) as tmp:
        raw,passes=recover(a,sh,load,Path(tmp),out)
    old=sp.read_bytes().decode("utf-8-sig")
    need("//DummyShaderTextExporter" in old and "//DummyShaderTextExporter" not in raw.decode()
        and exported_shader_identity(old)==exported_shader_identity(raw.decode()) is not None,"shader_name_identity")
    spec=dict(run_id=a.run_id,items=cfg["items"],passes=passes,slots=slots,saved_keywords=saved,protected=cfg["protected"])
    spec["shader"]=blob(a.private,sp,"Assets/GTLink/Shader/"+sp.name,sg,sf,"candidate",raw)
    spec["material"]=blob(a.private,mp,"Assets/GTLink/Material/"+mp.name,mk[0],mk[1],"original-material")
    original=mp.read_bytes();fixed=patch_three(original,list(by_guid))
    (a.private/"native-material.bytes").write_bytes(fixed)
    spec["fixed_sha256"]=base.digest(fixed)
    # A/B/A operates on private COPIES only. No original exported file is changed.
    cs=a.unity_project/"Assets/Editor/MipImportValidation.cs";text=cs.read_text()
    need(text.count("public static class MipImportValidation")==1 and text.count("public static void Run(){")==1,"editor_anchor")
    cs.write_text(text.replace("public static class MipImportValidation","public static partial class MipImportValidation").replace("public static void Run(){","public static void UnusedTextureOnlyRun(){"))
    (cs.parent/"Rank2MaterialAdmission.cs").write_bytes((Path(__file__).parent/"Rank2MaterialAdmission.cs").read_bytes())
    base.dump(a.private/"binding.json",spec)
    need(mip.protection_matches(a.project,cfg["protected"]),"protected_export_changed")
    out.update(status="PREPARED_ONLY",phase="complete",source_passes=4,source_paired_routes=33,source_properties=16,
        selected_saved_texture_slots=4,planned_type_byte_changes=3,original_material_and_keywords_unchanged=True,
        original_export_protected=True,private_selector_free=True,unmapped_keyword_routes_fail_closed=True,
        original_source_programs_rehydrated=True,previous_gpu_mip_experiment_replayed=False)

def accepted_row(row):
    return (type(row) is dict and all(row.get(k) is True for k in ("material_identity","shader_identity","material_file_exact","meta_exact","keywords_exact"))
            and row.get("slots")==4 and row.get("saved_uv_exact")==4 and row.get("saved_pointer_exact")==4 and row.get("runtime_pointer_exact")==3)

def verify(a,out):
    out.update(phase="receipt",unity_step_exit=a.exit_code)
    state=base.private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation","editor_receipt")
    cfg=json.loads((a.private/"binding.json").read_text());r=json.loads((a.private/"receipt.json").read_text())
    phases=("start","environment","guard","shader_import","variant_registration","material_A","native_B","material_B","rollback_A","complete")
    if r.get("phase") in phases:out["editor_phase"]=r["phase"]
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException"):out["editor_failure_category"]=r["failure_category"]
    need(cfg["run_id"]==r.get("run_id")==a.run_id and r.get("private_guard") is True and r.get("backend")=="Vulkan" and r.get("unity_version")=="2021.3.45f2","editor_receipt")
    out.update(shader_guid_identity=r.get("shader_identity") is True,shader_supported=r.get("shader_supported") is True,
        shader_passes=r.get("shader_passes") if r.get("shader_passes") in range(0,17) else None,
        shader_properties=r.get("shader_properties") if r.get("shader_properties") in range(0,1001) else None,
        shader_errors=r.get("shader_errors") if r.get("shader_errors") in range(0,10001) else None,
        exact_A=accepted_row(r.get("a")),exact_B=accepted_row(r.get("b")),exact_A_restored=accepted_row(r.get("restored")),
        native_raw_guid_sampler_exact=r.get("native_exact") if r.get("native_exact") in range(4) else None,
        native_removed=r.get("native_removed") is True,rollback_files_exact=r.get("rollback_files_exact") is True)
    prs=r.get("passes",[]);variant_rows=[]
    for i,x in enumerate(prs[:4]):
        if x.get("mode")!=MODES[i]:break
        row={k:x.get(k) for k in ("requested","admitted","contained","rejected","duplicate")}
        if not all(type(v) is int and 0<=v<=COUNTS[i] for v in row.values()):break
        variant_rows.append(dict(mode=MODES[i],**row))
    out["variant_registration"]=variant_rows
    all_variants=len(variant_rows)==4 and all(x["requested"]==x["admitted"]==x["contained"]==COUNTS[i] and x["rejected"]==x["duplicate"]==0 for i,x in enumerate(variant_rows))
    out["all_source_variants_registered"]=all_variants
    out["protected_export_bytes_unchanged"]=mip.protection_matches(a.project,cfg["protected"])
    need(out["protected_export_bytes_unchanged"],"protected_export_changed")
    # Independently verify copied shader/material/meta and original PNG files.
    for x in (cfg["shader"],cfg["material"]):
        p=a.unity_project/x["asset_path"];m=p.with_name(p.name+".meta")
        need(p.is_file() and m.is_file() and base.digest(p.read_bytes())==x["sha256"] and base.digest(m.read_bytes())==x["meta_sha256"],"rollback_files")
    for x in cfg["items"]:
        p=a.unity_project/x["asset_path"];m=p.with_name(p.name+".meta")
        need(p.is_file() and m.is_file() and base.digest(p.read_bytes())==x["png_sha256"] and base.digest(m.read_bytes())==x["meta_sha256"]
            and not p.with_suffix(".asset").exists() and not p.with_suffix(".asset.meta").exists(),"rollback_files")
    need(a.exit_code==0 and r["status"]=="OBSERVED" and out["shader_guid_identity"] and out["shader_supported"] and out["shader_passes"]==4
        and out["shader_properties"]==16 and out["shader_errors"]==0,"shader_import")
    need(out["exact_A"] and out["exact_B"] and out["exact_A_restored"] and out["native_raw_guid_sampler_exact"]==3
        and out["native_removed"] and out["rollback_files_exact"],"material_aba")
    need(r.get("changed_type_bytes")==3,"material_patch_bytes")
    out.update(status=STATUS,phase="complete",unity_shader_import_verified=True,original_material_runtime_pointer_verified=True,
        original_material_pointer_conversion_verified=True,material_type_bytes_changed=3,original_material_runtime_keywords_exact=True,
        original_saved_uv_slots_exact=4,source_shader_variant_registration_only=True,source_native_raw_texture_identity_verified=True,
        original_scene_draw_verified=False,original_readability_policy_restored=False,all_source_variants_registered=all_variants)

SAFE={"prior_mip_receipt","pass_population","pass_identity","pass_lightmode","engine_declaration_anchor","engine_route_population","engine_no_fallback_route","pass_lightmode_text","blob_extent","uv_population","material_patch_population","material_patch_bytes","mip_private_stage","graph_rejoin","shader_identity","export_identity","export_storage","saved_keywords","material_values","null_pointer","saved_texture_pointer","material_slots","shader_name_identity","editor_anchor","protected_export_changed","editor_receipt","rollback_files","shader_import","material_aba"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for name in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","unity-project","private","out"):
        p.add_argument("--"+name,type=Path,required=name in ("project","unity-project","private","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=0)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="start",**FALSE)
    try:(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else base.reason(e))
    base.dump(a.out,out);print("GT_DISTINCT_RANK_MATERIAL_ADMISSION "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
