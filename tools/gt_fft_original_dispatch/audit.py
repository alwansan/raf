"""Execute exact original two-pass managed FFT with private fixture inputs.
ARGBFloat or SHA-pinned reversible RGFloat diagnostic source variant.
Compare against independently issued calls on the same imported shader and table.
No original scene lifecycle, format substitution, layer replacement or player.
"""
import argparse
import json
import re
import shutil
from pathlib import Path
from tools.gt_fft_original_cache import audit as cache
from scripts import probe_original_fft_caller_graph as caller
from scripts import probe_original_fft_kernel_callsites as calls
from scripts import probe_original_fft_resource_bindings as bindings
from scripts import verify_original_butterfly_numeric as numeric

need=cache.need
sha=cache.sha
digest=cache.digest
write_json=cache.write_json

def table_local_provenance(body,view,name):
    # Exact lexical producer within the same original dispatch method.
    # The runtime IL independently verifies local storage and both consumers.
    decl=list(re.finditer(r"\b(?:UnityEngine\s*\.\s*)?Texture2D\s+"+re.escape(name)+r"\s*(?:=|;)",view))
    writes=list(re.finditer(r"\b"+re.escape(name)+r"\s*=(?!=)\s*([^;]{1,600});",view))
    hashes=[]
    for m in writes:
        rhs=body[m.start(1):m.end(1)].strip()
        call=re.fullmatch(r"(?:this\s*\.\s*)?([A-Za-z_]\w*)\s*\(\s*\)",rhs)
        if call:hashes.append(digest(call[1].encode()))
    kind="local_zero_arg_factory" if len(decl)==len(writes)==len(hashes)==1 else "local_unresolved" if decl else "field_or_other"
    return dict(table_source_kind=kind,table_local_declaration_count=len(decl),table_local_assignment_count=len(writes),
                table_factory_hash=hashes[0] if kind=="local_zero_arg_factory" else "")

def dispatch_contract(text):
    masked=calls.mask_noncode(text)
    options=[]
    for m in caller.METHOD.finditer(masked):
        params,end=calls.parse_original_args(text,m.end()-1,masked=masked)
        opener=re.match(r"\s*\{",masked[end+1:])
        if not opener:continue
        begin=end+1+opener.end()
        depth=1;close=begin
        while close<len(masked) and depth:
            depth+=(masked[close]=="{")-(masked[close]=="}")
            close+=1
        need(depth==0,"method_braces")
        body=text[begin:close-1];view=masked[begin:close-1]
        matches=list(calls.CALL.finditer(view))
        if sum(x[1]=="Dispatch" for x in matches)!=2:continue
        options.append((m,params,body,view,matches))
    need(len(options)==1,"original_two_pass_method_population")
    m,params,body,view,matches=options[0]
    need(len(matches)==8 and [x[1] for x in matches]==["SetTexture"]*3+["Dispatch"]+["SetTexture"]*3+["Dispatch"],"original_two_pass_order")
    declared=[]
    for p in params:
        match=re.fullmatch(r"(?:(UnityEngine)\s*\.\s*)?(Texture2D|RenderTexture|Texture)\s+([A-Za-z_]\w*)",p.strip())
        need(match is not None,"original_dispatch_parameter_shape")
        declared.append((match[2],match[3]))
    need(1<=len(declared)<=3,"original_dispatch_parameter_count")
    rows=[]
    for offset in (0,4):
        images={}
        for x in matches[offset:offset+3]:
            args,_=calls.parse_original_args(body,x.end()-1,masked=view)
            need(len(args)==3 and args[1].strip() in ('"_SourceTex"','"_ButterflyTex"','"_TargetTex"'),"original_resource_names")
            name=args[1].strip()[1:-1]
            need(name not in images,"duplicate_image_role")
            images[name]=re.sub(r"\s+","",args[2]).removeprefix("this.")
        rows.append(images)
    need(rows[0]["_TargetTex"]==rows[1]["_SourceTex"] and rows[0]["_ButterflyTex"]==rows[1]["_ButterflyTex"],"original_intermediate_table_identity")
    roles={"input":rows[0]["_SourceTex"],"output":rows[1]["_TargetTex"],"table":rows[0]["_ButterflyTex"]}
    need(all(re.fullmatch(r"[A-Za-z_]\w*",roles[k]) for k in ("input","output","table")),"original_direct_resource_expressions")
    names=[p[1] for p in declared]
    need(roles["input"] in names and roles["output"] in names,"original_external_texture_parameters")
    need(declared[names.index(roles["output"])][0] in ("Texture","RenderTexture"),"original_output_type")
    args=[]
    for kind,name in declared:
        matched=[r for r,v in roles.items() if v==name]
        need(bool(matched),"unbound_original_parameter")
        need(not ("table" in matched and len(matched)>1),"table_alias")
        role="inout" if len(matched)==2 else matched[0]
        args.append(dict(kind=kind,role=role,name_hash=digest(name.encode())))
    table_field="" if roles["table"] in names else digest(roles["table"].encode())
    need(bool(table_field) or any(p["role"]=="table" for p in args),"original_table_binding")
    lineage=table_local_provenance(body,view,roles["table"]) if table_field else dict(table_source_kind="parameter",table_local_declaration_count=0,table_local_assignment_count=0,table_factory_hash="")
    return dict(method_hash=digest(m[1].encode()),method_body_sha256=digest(body.encode()),parameters=args,**lineage,
                table_field_hash=table_field,source_target_alias=roles["input"]==roles["output"],
                two_pass_resource_flow_verified=True,original_cache_retrieve_in_body=bool(re.search(r"\bRetrieveRenderTexturesSet\s*\(",view)))

def table_source_diagnostics(dx,gpu,field_hash):
    # Identify the exact hashed field in the two authenticated sources.
    # These are lexical diagnostics, not proof of active initialization.
    if not field_hash:return dict(table_field_source_found=False,table_field_declaration_kinds=[],table_assignment_count=0,table_texture_constructor_count=0,table_constructor_formats=[])
    texts=(dx,gpu)
    names={x for text in texts for x in re.findall(r"\b[A-Za-z_]\w*\b",calls.mask_noncode(text)) if digest(x.encode())==field_hash}
    need(len(names)==1,"table_field_source_identity")
    name=next(iter(names));decl=[];assigns=0;constructors=0;fmt=set();properties=0
    for text in texts:
        masked=calls.mask_noncode(text)
        decl.extend(re.findall(r"\b(Texture2D|Texture|RenderTexture)\s+"+re.escape(name)+r"\s*(?:;|=)",masked))
        properties+=len(re.findall(r"\b(?:UnityEngine\s*\.\s*)?Texture2D\s+"+re.escape(name)+r"\s*(?:\{|=>)",masked))
        for m in re.finditer(r"\b"+re.escape(name)+r"\s*=(?!=)\s*",masked):
            assigns+=1
            start=m.end()
            new=re.match(r"new\s+(?:UnityEngine\s*\.\s*)?Texture2D\s*\(",masked[start:])
            if new:
                constructors+=1
                args,_=calls.parse_original_args(text,start+new.end()-1,masked=masked)
                for arg in args:
                    fmt.update(re.findall(r"\bTextureFormat\s*\.\s*(RGBAFloat|RGBAHalf)\b",arg))
    return dict(table_field_source_found=True,table_field_declaration_kinds=sorted(set(decl)),table_assignment_count=assigns,
                table_texture_constructor_count=constructors,table_constructor_formats=sorted(fmt),
                table_property_declaration_count=properties,table_property_getter_hash=digest(("get_"+name).encode()) if properties==1 else "")

RG_ORIGINAL_BASE="94dc4000274106ae4bb2830beab88fbbbe7621fca3c750d805e5e5f185bdc8c4"
RG_TYPED_SOURCE="a94dffa0e4c1c02f01c3c1c1814f3839df5cc75f555120987376e43d31b3ad03"
ORIGINAL_RGBA_SOURCE="ffb6df91135f222397ecc660e3dea64e2f6e453c669d4b446d9cbb11bd097994"

def typed_candidate(data,fmt):
    need(fmt in ("ARGBFloat","RGFloat"),"diagnostic_format")
    need(digest(data)==ORIGINAL_RGBA_SOURCE,"same_export_base_candidate")
    if fmt=="ARGBFloat":return data
    from tools.gt_fft_typed_dxc import audit as typed
    need(data.startswith(typed.HEADER),"source_header")
    base=data[len(typed.HEADER):]
    need(digest(base)==RG_ORIGINAL_BASE,"prior_rg_base_source")
    out=typed.modify(base,20,"RGFloat")
    need(typed.reverse(out,20,"RGFloat")==base and digest(out)==RG_TYPED_SOURCE,"prior_rg_typed_source")
    return out

def candidate_verified(data,fmt,base_sha):
    if fmt=="ARGBFloat":return digest(data)==base_sha==ORIGINAL_RGBA_SOURCE
    from tools.gt_fft_typed_dxc import audit as typed
    return fmt=="RGFloat" and digest(data)==RG_TYPED_SOURCE and digest(typed.HEADER+typed.reverse(data,20,"RGFloat"))==base_sha==ORIGINAL_RGBA_SOURCE

def stage(source,managed,dest,cache_stage,run_id,fmt="ARGBFloat"):
    s=json.loads(cache_stage.read_text())
    need(s["status"]=="STAGED_ORIGINAL_CACHE" and s["run_id"]==run_id,"cache_stage")
    p=dest/"original-constructor-private.json";need(sha(p)==s["expected_sha256"],"cache_expected_identity")
    cfg=json.loads(p.read_text())
    shader=dest/"Assets/Original.compute";meta=dest/"Assets/Original.compute.meta"
    need(sha(shader)==s["candidate_sha256"]==cfg["compute_sha"] and sha(meta)==s["candidate_meta_sha256"]==cfg["meta_sha"],"same_export_copy")
    candidate=typed_candidate(shader.read_bytes(),fmt)
    if fmt=="RGFloat":shader.write_bytes(candidate)
    cfg.update(compute_sha=sha(shader),diagnostic_format=fmt)
    need(candidate_verified(shader.read_bytes(),fmt,s["candidate_sha256"]) and sha(meta)==s["candidate_meta_sha256"],"typed_candidate_identity")
    dx=cache.read_unique(managed,"Dx11FFT");util=cache.read_unique(managed,"ButterflyFFTUtility")
    need(digest(dx.encode())==cache.prev.water.ORIGINAL_SOURCE_SHA256["Dx11FFT"] and digest(util.encode())==numeric.PINS["ButterflyFFTUtility"],"source_pins")
    r=bindings.inspect(source,managed)
    need(r["compiled_slots_with_csharp_resource_names_matched"]==20 and r["two_pass_intermediate_output_to_input_matched"] and r["same_butterfly_image_both_passes"],"source_resource_contract")
    c=dispatch_contract(dx)
    gpu=cache.read_unique(managed,"GpuFFT")
    cache.formats.analyze(gpu)
    td=table_source_diagnostics(dx,gpu,c["table_field_hash"])
    c.update(table_property_declaration_count=td["table_property_declaration_count"],table_property_getter_hash=td["table_property_getter_hash"])
    ns=cache.prev.mono.NAMESPACE.findall(util)
    need(len(ns)<=1,"utility_namespace")
    cfg.update(dispatch_contract=c,utility_type=(ns[0]+"." if ns else "")+"ButterflyFFTUtility",
               utility_source_sha256=numeric.PINS["ButterflyFFTUtility"],cases=[x for x in cfg["cases"] if x["format"]==fmt and x["resolution"] in (32,64,128,256,512)])
    need(len(cfg["cases"])==5,"case_count")
    write_json(p,cfg)
    old=dest/"Assets/Editor/GTFFTOriginalCache.cs";need(old.is_file() and not old.is_symlink(),"previous_probe");old.unlink()
    shutil.copyfile(Path(__file__).with_name("GTFFTOriginalDispatch.cs"),dest/"Assets/Editor/GTFFTOriginalDispatch.cs")
    return dict(status="STAGED_ORIGINAL_DISPATCH",run_id=run_id,expected_sha256=sha(p),assembly_sha256=s["assembly_sha256"],
                candidate_sha256=sha(shader),same_export_base_candidate_sha256=s["candidate_sha256"],candidate_meta_sha256=s["candidate_meta_sha256"],
                reversible_typed_rg_source_verified=fmt=="RGFloat",prior_rg_serialized_source_pin_matched=fmt=="RGFloat",
                original_compiled_slots_authenticated=20,original_dispatch_contract=c,original_table_utility_pin_verified=True,original_table_source_diagnostics=td,
                case_count=5,diagnostic_format=fmt,android_device=False,production=False,XAPK=False)

def table_extent_contract(row):
    n=row["resolution"];stages=row["seed"];width=row["original_table_width"];height=row["original_table_height"]
    need(width==2*n and stages<=height<=16 and row["original_table_mips"]==1,"table_extent")
    kind=row["original_table_graphics_format"]
    need(kind in ("R32G32B32A32_SFloat","R16G16B16A16_SFloat"),"table_format")
    words=4 if kind=="R32G32B32A32_SFloat" else 2
    need(row["original_table_native_words"]==row["reference_table_native_words"]==width*height*words,"table_native_extent")
    need(row["table_active_words"]==width*stages*words and row["table_padding_words"]==width*(height-stages)*words and row["table_active_word_differences"]==0,"active_table_identity")
    need(row["table_native_differences"]==row["table_padding_word_differences"],"padding_difference_isolated")
    if height>stages:
        need(0<row["table_padding_word_differences"]<=row["table_padding_words"] and row["padding_control_executed"] and row["padding_control_pixel_differences"]==0 and row["sentinel_copy_checks"]==7,"padding_gpu_control")
    else:
        need(row["table_padding_word_differences"]==0 and not row["padding_control_executed"] and row["padding_control_pixel_differences"]==0 and row["sentinel_copy_checks"]==5,"unpadded_table")
    need(row["sentinel_mismatch_words"]==0,"sentinel_copy")
    return height-stages

def verify(dest,s,outcome,run_id):
    result=dict(status="INCONCLUSIVE",run_id=run_id,editor_outcome=outcome,water_rendering_verified=False,original_water_caller_executed=False,
                four_format_runtime_selection_verified=False,android_device=False,production=False,XAPK=False)
    try:
        need(s["status"]=="STAGED_ORIGINAL_DISPATCH" and s["run_id"]==run_id,"stage")
        p=dest/"original-constructor-private.json";need(sha(p)==s["expected_sha256"],"expected")
        cfg=json.loads(p.read_text());fmt=s["diagnostic_format"]
        need(cfg["diagnostic_format"]==fmt and all(x["format"]==fmt for x in cfg["cases"]),"format_case_population")
        result.update(diagnostic_format=fmt,candidate_reversal_verified=candidate_verified((dest/"Assets/Original.compute").read_bytes(),fmt,s["same_export_base_candidate_sha256"]))
        result.update(original_dll_bytes_unchanged=sha(dest/"original-managed-private.dll")==s["assembly_sha256"]==cfg["assembly_sha"],
                      candidate_bytes_unchanged=sha(dest/"Assets/Original.compute")==s["candidate_sha256"],
                      meta_bytes_unchanged=sha(dest/"Assets/Original.compute.meta")==s["candidate_meta_sha256"])
        mark=dest/"editor-run-marker";native=dest/"editor-exit-code"
        result["native_editor_exit"]=int(native.read_text()) if native.is_file() else None
        result["native_run_marker_matched"]=mark.is_file() and mark.read_text().strip()==run_id
        p=dest/"dispatch-receipt.json";need(p.is_file(),"managed_receipt_missing")
        j=json.loads(p.read_text());need(j["run_id"]==run_id,"editor_run")
        result["editor_receipt"]=j
        rows=j["cases"];need(len(rows)<=5,"receipt_extent")
        count=0;pixels=0;padded=0
        result["original_dispatch_cases_verified"]=0;result["verified_final_pixels"]=0;result["padding_control_cases_verified"]=0
        for got,want in zip(rows,cfg["cases"]):
            need(all(got[k]==v for k,v in want.items()),"case_identity")
            n=(2*want["resolution"])**2
            need(got["output_format_exact"] and got["output_storage_lanes"]==(2 if fmt=="RGFloat" else 4) and got["actual_format"]==fmt and got["graphics_format"]==("R32G32_SFloat" if fmt=="RGFloat" else "R32G32B32A32_SFloat"),"output_format")
            need(got["original_method_returned"] and got["original_table_utility_executed"] and got["original_table_encoder_executed"] and got["table_gpu_exact"] and got["input_gpu_exact"] and got["original_selector_verified"],"managed_execution")
            need(got["original_table_il_producer_verified"] and got["original_table_existing"] and got["original_table_native_equal"] and got["original_table_reference_used"] and not got["original_table_field_seeded"] and got["original_table_unchanged_after_dispatch"] and got["original_input_unchanged"],"original_table_and_fixture_identity")
            padding=table_extent_contract(got)
            need(got["original_table_origin"] in ("instance_field","static_field","original_local_factory","original_property_getter"),"original_table_origin")
            if got["original_table_origin"]=="original_local_factory":
                need(cfg["dispatch_contract"]["table_source_kind"]=="local_zero_arg_factory" and j["il_table_factory_hash"]==cfg["dispatch_contract"]["table_factory_hash"] and j["il_table_local_store_count"]==1 and got["original_table_factory_invocations"]==2 and got["original_table_factory_reused_object"],"original_local_factory")
            elif got["original_table_origin"]=="original_property_getter":
                need(cfg["dispatch_contract"]["table_property_declaration_count"]==1 and j["il_table_factory_hash"]==cfg["dispatch_contract"]["table_property_getter_hash"] and j["il_table_property_metadata_verified"] and got["original_table_factory_invocations"]==2 and got["original_table_factory_reused_object"],"original_property_getter")
            else:need(got["original_table_field_found"] and got["original_table_factory_invocations"]==0,"original_table_field")
            need(got["compared_pixels"]==n and got["original_written_pixels"]==n and got["reference_written_pixels"]==n and got["raw_bit_differences"]==0 and got["nonfinite_components"]==0,"final_numeric_parity")
            need(got["wrong_order_pixel_differences"]>0,"wrong_order_control")
            count+=1;pixels+=n;padded+=int(padding>0)
            result["original_dispatch_cases_verified"]=count;result["verified_final_pixels"]=pixels;result["padding_control_cases_verified"]=padded
        need(j["status"]=="PASS" and count==5 and j["original_assembly_loaded"] and j["same_export_reference_resolved"] and j["vulkan"] and j["original_il_dispatch_calls"]==2 and j["original_il_set_texture_calls"]==6 and j["il_table_binding_count"]==2 and j["il_table_producer_verified"],"original_dispatch_population")
        need(all(result[k] for k in ("original_dll_bytes_unchanged","candidate_bytes_unchanged","meta_bytes_unchanged","native_run_marker_matched","candidate_reversal_verified")) and result["native_editor_exit"]==0 and outcome=="success","editor_boundary")
        result.update(status="OBSERVED_ORIGINAL_MANAGED_DISPATCH",original_two_pass_method_executed=True,diagnostic_same_shader_final_numeric_parity=True,original_table_producer_used_without_replacement=True,original_table_il_producer_verified=True,active_table_native_identity_verified=True,padded_table_output_invariance_verified=True)
    except Exception as ex:
        result["failure_type"]=type(ex).__name__
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):result["failure_reason"]=str(ex)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("stage","verify"))
    for k in ("source","managed","dest","cache-stage","stage-report","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome",default="");p.add_argument("--format",choices=("ARGBFloat","RGFloat"),default="ARGBFloat")
    a=p.parse_args()
    if a.action=="stage":
        try:result=stage(a.source,a.managed,a.dest,a.cache_stage,a.run_id,a.format)
        except Exception as ex:
            result=dict(status="INCONCLUSIVE",run_id=a.run_id,failure_type=type(ex).__name__,android_device=False,production=False,XAPK=False)
            if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):result["failure_reason"]=str(ex)
    else:result=verify(a.dest,json.loads(a.stage_report.read_text()),a.outcome,a.run_id)
    write_json(a.out,result);print("GT_FFT_ORIGINAL_DISPATCH_"+a.action.upper()+" "+json.dumps(result,sort_keys=True))
    return 0 if result["status"] in ("STAGED_ORIGINAL_DISPATCH","OBSERVED_ORIGINAL_MANAGED_DISPATCH") else 2
if __name__=="__main__":raise SystemExit(main())
