"""Original GpuFFT private cache retrieval and original allocator evidence.
The source-pinned original DLL runs unchanged; no authored fallback allocation.
No dispatch, water component lifecycle, player or cache lifetime claim.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from tools.gt_fft_original_constructor import audit as prev
from scripts import probe_original_fft_cache_dataflow as cache
from scripts import probe_original_fft_kernel_callsites as calls
from scripts import probe_original_fft_target_formats as formats

need=prev.need
sha=prev.sha
digest=prev.digest
write_json=prev.write_json
FORMATS={"RGHalf":"R16G16_SFloat","RGFloat":"R32G32_SFloat","ARGBHalf":"R16G16B16A16_SFloat","ARGBFloat":"R32G32B32A32_SFloat"}

def read_unique(root,name):
    p=list(root.rglob(name+".cs"))
    need(len(p)==1 and p[0].is_file() and not p[0].is_symlink() and p[0].stat().st_size<750000,"source_population")
    return p[0].read_text(encoding="utf-8-sig").replace("\r\n","\n")

def allocation_route(dx,gpu,source):
    # Choose only a parameterless, RenderTexture-returning original set member
    # actually invoked by the exact original FFT source. No guessed accessor.
    references=set(re.findall(r"\b(?:this\s*\.\s*)?_RenderTexturesSet\s*\.\s*([A-Za-z_]\w*)\s*\(\s*\)",calls.mask_noncode(dx)+"\n"+calls.mask_noncode(gpu)))
    code=calls.mask_noncode(source)
    declarations=set(re.findall(r"\b(?:public|internal|private|protected)\s+(?:(?:new|virtual|override|sealed)\s+)*(?:UnityEngine\s*\.\s*)?RenderTexture\s+([A-Za-z_]\w*)\s*\(\s*\)\s*\{",code))
    matches=sorted(references&declarations)
    need(len(matches)<=1,"allocator_ambiguous")
    return dict(allocator_name_hash=digest(matches[0].encode()) if matches else "",
                allocator_source_call_matched=bool(matches),zero_arg_cache_call_candidates=len(references),
                zero_arg_texture_methods=len(declarations),matched_allocator_count=len(matches))

def source_calls(dx,gpu):
    # Accept only direct accesses on the original cache field. Bound simple
    # literal arguments; nonliteral or unsupported access remains diagnostic.
    result={}
    for source in (dx,gpu):
        code=calls.mask_noncode(source)
        for match in re.finditer(r"\b_RenderTexturesSet\s*(?:\.\s*([A-Za-z_]\w*)\s*|(?=\[))",code):
            name=match[1];pos=match.end()
            if pos<len(code) and code[pos]=="(":
                args,_=calls.parse_original_args(source,pos)
                if len(args)==1 and not args[0].strip():args=[]
                names=[name];raw=args
            elif name is None and pos<len(code) and code[pos]=="[":
                close=code.find("]",pos+1)
                if close<0:continue
                names=["get_Item"];raw=[source[pos+1:close]]
            elif name is not None:
                names=["get_"+name];raw=[]
            else:continue
            if len(raw)>2:continue
            vals=[];kinds=[]
            for arg in raw:
                x=arg.strip()
                if x in ("true","false"):vals.append(1 if x=="true" else 0);kinds.append("bool")
                elif re.fullmatch(r"-?(?:0|[1-9]\d{0,5})",x):vals.append(int(x));kinds.append("int")
                else:break
            if len(vals)!=len(raw):continue
            for n in names:
                key=(digest(n.encode()),tuple(vals),tuple(kinds))
                result[key]=dict(name_hash=key[0],args=vals,kinds=kinds)
    need(len(result)<=24,"source_call_population")
    return [result[k] for k in sorted(result)]

def stage(managed,dest,constructor_stage,run_id):
    s=json.loads(constructor_stage.read_text())
    need(s["status"]=="STAGED_ORIGINAL_CONSTRUCTOR" and s["run_id"]==run_id,"constructor_stage")
    p=dest/"original-constructor-private.json"
    need(sha(p)==s["expected_sha256"],"constructor_expected_identity")
    cfg=json.loads(p.read_text())
    dx=read_unique(managed,"Dx11FFT");gpu=read_unique(managed,"GpuFFT");source=read_unique(managed,"RenderTexturesCache")
    need(digest(dx.encode())==prev.water.ORIGINAL_SOURCE_SHA256["Dx11FFT"],"derived_pin")
    formats.analyze(gpu);proof=cache.source_contract(source)
    route=allocation_route(dx,gpu,source)
    candidates=source_calls(dx,gpu)
    need(len(candidates)==1 and candidates[0]["name_hash"]=="637925d2246106b8f38672c511827527f293226bddbe8bc9115fa0dee782ee42" and candidates[0]["args"]==[],"observed_original_cache_call_identity")
    cfg.update(cache_field_hash=digest(b"_RenderTexturesSet"),cache_retrieve_hash=digest(b"RetrieveRenderTexturesSet"),
               source_candidates=candidates,**route)
    write_json(p,cfg)
    # Keep the previous exact import and constructor setup, replacing only
    # the authored probe with this extended diagnostic.
    old=dest/"Assets/Editor/GTFFTOriginalConstructor.cs"
    need(old.is_file() and not old.is_symlink(),"previous_probe")
    old.unlink()
    shutil.copyfile(Path(__file__).with_name("GTFFTOriginalCache.cs"),dest/"Assets/Editor/GTFFTOriginalCache.cs")
    return dict(status="STAGED_ORIGINAL_CACHE",run_id=run_id,expected_sha256=sha(p),assembly_sha256=s["assembly_sha256"],
                candidate_sha256=s["candidate_sha256"],candidate_meta_sha256=s["candidate_meta_sha256"],
                cache_source_sha256=proof["source_sha256"],original_cache_source_verified=True,
                original_retrieve_source_verified=True,**route,source_call_candidate_count=len(candidates),source_call_candidates=candidates,original_return_wrapper_probe=True,case_count=len(cfg["cases"]),dispatch_executed=False,
                production=False,android_device=False,XAPK=False)

def verify(dest,s,outcome,run_id):
    result=dict(status="INCONCLUSIVE",run_id=run_id,editor_outcome=outcome,dispatch_executed=False,
                original_water_caller_executed=False,water_rendering_verified=False,production=False,android_device=False,XAPK=False)
    try:
        need(s["status"]=="STAGED_ORIGINAL_CACHE" and s["run_id"]==run_id,"stage")
        p=dest/"original-constructor-private.json";need(sha(p)==s["expected_sha256"],"expected_sha")
        cfg=json.loads(p.read_text())
        result.update(original_dll_bytes_unchanged=sha(dest/"original-managed-private.dll")==s["assembly_sha256"]==cfg["assembly_sha"],
                      compute_source_unchanged=sha(dest/"Assets/Original.compute")==s["candidate_sha256"],
                      compute_meta_bytes_unchanged=sha(dest/"Assets/Original.compute.meta")==s["candidate_meta_sha256"],
                      original_allocator_source_call_matched=cfg["allocator_source_call_matched"])
        native=dest/"editor-exit-code";mark=dest/"editor-run-marker"
        result["native_editor_exit"]=int(native.read_text()) if native.is_file() else None
        result["native_run_marker_matched"]=mark.is_file() and mark.read_text().strip()==run_id
        p=dest/"cache-receipt.json";need(p.is_file(),"managed_receipt_missing")
        j=json.loads(p.read_text());need(j["run_id"]==run_id,"editor_run");result["editor_receipt"]=j
        rows=j["cases"];need(len(rows)<=20,"receipt_extent")
        count=0
        result["original_cache_retrieval_cases_verified"]=0
        result["original_gpu_texture_cases_verified"]=0
        result["observed_texture_cases"]=sum(row["texture_observed"] for row in rows)
        for row,expect in zip(rows,cfg["cases"]):
            need(all(row[k]==v for k,v in expect.items()),"case_source_contract")
            need(row["shader_field_matched"] and row["cache_retrieved"] and row["cache_original_type"] and row["cache_retrieve_executed"],"cache_identity")
            result["original_cache_retrieval_cases_verified"]+=1
            if row["texture_observed"]:
                need(row["texture_created"] and row["width"]==row["height"]==2*row["resolution"] and row["depth"]==0 and row["enable_random_write"] and not row["srgb"] and row["actual_format"]==row["format"] and row["graphics_format"]==FORMATS[row["format"]],"actual_render_texture")
                need(row["original_allocator_called"] and row["allocator_il_field_call_verified"] and row["allocator_source_arguments_verified"] and row["allocator_return_type_exact"],"allocation_origin")
                need(row["texture_origin"]=="direct_return" or (row["texture_origin"]=="original_return_fields" and row["return_wrapper_original_type"] and row["return_texture_unique_count"]==1 and 1<=row["return_texture_field_depth"]<=3),"returned_texture_origin")
                count+=1
                result["original_gpu_texture_cases_verified"]=count
        result["original_cache_retrieval_cases_verified"]=len(rows)
        result["original_gpu_texture_cases_verified"]=count
        need(j["original_assembly_loaded"] and j["constructor_il_nonempty"] and j["same_export_reference_resolved"] and j["vulkan"],"editor_identity")
        need(j["status"]=="PASS" and len(rows)==count==20 and j["il_verified_allocator_routes"]==1,"allocation_population")
        need(all(result[k] for k in ("original_dll_bytes_unchanged","compute_source_unchanged","compute_meta_bytes_unchanged","native_run_marker_matched")) and result["native_editor_exit"]==0 and outcome=="success","editor_boundary")
        result.update(status="OBSERVED_ORIGINAL_CACHE_ALLOCATION",original_cache_retrieval_verified=True,original_actual_render_texture_formats_verified=True,original_allocator_il_field_call_verified=True,original_returned_texture_proven=True)
    except Exception as e:
        result["failure_type"]=type(e).__name__
        if isinstance(e,ValueError) and re.fullmatch(r"[a-z_]+",str(e)):result["failure_reason"]=str(e)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("stage","verify"))
    for key in ("managed","dest","constructor-stage","stage-report","out"):p.add_argument("--"+key,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome",default="")
    a=p.parse_args()
    if a.action=="stage":result=stage(a.managed,a.dest,a.constructor_stage,a.run_id)
    else:result=verify(a.dest,json.loads(a.stage_report.read_text()),a.outcome,a.run_id)
    write_json(a.out,result);print("GT_FFT_ORIGINAL_CACHE_"+a.action.upper()+" "+json.dumps(result,sort_keys=True))
    return 0 if result["status"] in ("STAGED_ORIGINAL_CACHE","OBSERVED_ORIGINAL_CACHE_ALLOCATION") else 2
if __name__=="__main__":raise SystemExit(main())
