"""WM01 source-linked original Material saved-slot A/B/A on Unity Android target.

Stage exact 288 PNG/meta pairs with the successful import path. Also stage
only original Material files containing the selected 583 source slots and
same-export, source-proven Shader files when present. Other texture dependencies
are intentionally not supplied; never call the result full Material parity.
A without selected textures, B with exact textures, A2 after removal.
No substitute shader, renderer, runtime or device claim.
"""
import argparse
import contextlib
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import shutil
from tools.white_mesh_batch import android_texture_import as imp
from tools.white_mesh_batch import inline_array_meta_repair as repair
from tools.white_mesh_batch import large_provider_reexport as large
from tools.gt_rank2_b46_provenance import audit as old
from scripts import verify_exported_material_texture_links as reg

RECEIPT=Path("clients/WHITE_MESH/actual-47191478729.json")
PASS="OBSERVED_WM01_ANDROID_ORIGINAL_MATERIAL_SAVED_BINDING_ABA"
SAFE=set(imp.SAFE)|{"actual_import_receipt","binding_population","binding_source_slot","binding_file_scope",
    "binding_stage_sha","binding_receipt","binding_delta","binding_uv","binding_material_identity",
    "binding_files_unchanged","binding_rollback","binding_budget"}

def need(ok,code):
    if not ok:raise ValueError(code)

def history():
    imp.history()
    r=json.loads(RECEIPT.read_text());v=r["verify"]
    need(r["run"]==47191478729 and r["job"]==144562486833
         and r["head"]=="3323af46f78799665ecb4925799ae5ebb6deab49" and r["conclusion"]=="success"
         and r["cleanup_success"] and v["original_texture_import_verified"] is True
         and v["android_editor_target"] is True and v["android_vulkan_configured"] is True
         and v["imported_class_geometry_exact"]=={"28":283,"187":5}
         and v["imported_identity_exact"]==v["imported_source_geometry_exact"]==288
         and v["original_png_bytes_unchanged"]==v["original_meta_bytes_unchanged"]==288
         and v["source_mip_count_equal_by_class"]=={"28":283,"187":5}
         and v["source_lower_mip_bytes_verified"] is False
         and v["original_material_runtime_binding_verified"] is False,"actual_import_receipt")

def safe_rel(p):
    return (type(p) is str and p.startswith("Assets/") and "\\" not in p
            and not any(x in ("",".","..") for x in p.split("/"))
            and p.lower().endswith((".mat",".shader")))

def shader_pointer(project,path,fid):
    text=reg.read(path)
    heads=list(reg.HEADER.finditer(text))
    hits=[i for i,h in enumerate(heads) if int(h[1])==21 and int(h[2])==fid]
    if len(hits)!=1:return None
    i=hits[0];body=text[heads[i].end():heads[i+1].start() if i+1<len(heads) else len(text)]
    matches=re.findall(r"(?m)^  m_Shader:[ \t]*(\{[^\r\n{}]*\})[ \t]*$",body)
    if len(matches)!=1:return None
    try:return reg.pointer(matches[0])
    except reg.GuardError:return None

def shader_for(src,mrow,path,fid,shaders,targets):
    # Only exact source linkage and exact same-export shader asset.
    # Builtin, unavailable or unproved shader remains an observation, never a substitution.
    p=shader_pointer(None,path,fid)
    if p is None or p[2] not in (2,3) or p[1] not in targets:return None
    rows=shaders.get(p,[])
    if len(rows)!=1:return None
    row=rows[0];target,meta,folder=targets[p[1]]
    if folder or target.suffix.lower()!=".shader" or not row["exportable"]:return None
    try:
        owner,pid=old.row_source(mrow)
        t=src.obj((owner,pid),"Material").read_typetree()
        if src.resolve(owner,t["m_Shader"])!=old.row_source(row):return None
        if reg.meta_identity(meta)!=(p[1],False):return None
        return target,p
    except Exception:return None

def stage_binding(a,out,src,w,tx,tex,candidates,ix):
    imp.copy_input(a,out,src,w,tx,tex,candidates,ix)
    private=a.private;root=private/"input"
    cfg=json.loads((private/"expected.json").read_text())
    tindex={(e["file_id"],e["guid"]):e["index"] for e in cfg["entries"]}
    selected={old.row_pointer(tx[k]):(k,tx[k]) for k in tex}
    for c in candidates:selected[c["pointer"]]=(c["key"],tx[c["key"]] if c["key"] in tx else None)
    # The fifth inline target wasn't in the baseline tx dictionary. Resolve
    # every selected pointer by the exact same B trace, not by a name.
    _,ptr,guid,mats=large.indexes(a)
    for p,(k,row) in list(selected.items()):
        label,tr=old.category(p,ptr,guid)
        need(tr is not None and tr["exportable"] and (tr["class_id"],*old.row_source(tr))==k
             and (p[0],p[1]) in tindex,"binding_source_slot")
        selected[p]=(k,tr)
    need(len(selected)==288,"binding_population")
    _,targets,_,_=repair.scan(a.project)
    shaders=defaultdict(list)
    for tr in w["objects"]:
        if tr["class_id"]==48:shaders[old.row_pointer(tr)].append(tr)
    files={};materials=[];slots=[];sourcekeys=Counter();total=0
    def copy(path):
        nonlocal total
        rel=path.relative_to(a.project).as_posix()
        need(safe_rel(rel) and not path.is_symlink(),"binding_file_scope")
        if rel in files:return rel
        need(rel.casefold() not in {x.casefold() for x in files},"binding_file_scope")
        mp=path.with_name(path.name+".meta");dst=root/rel
        need(not dst.exists() and not mp.is_symlink(),"binding_file_scope")
        total+=path.stat().st_size+mp.stat().st_size
        need(len(files)<1000 and total<=256*1024**2,"binding_budget")
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,dst);shutil.copyfile(mp,dst.with_name(dst.name+".meta"))
        hs=imp.digest(path);ms=imp.digest(mp)
        need(imp.digest(dst)==hs and imp.digest(dst.with_name(dst.name+".meta"))==ms,"binding_stage_sha")
        files[rel]=dict(path=rel,sha=hs,meta_sha=ms)
        return rel
    for path in sorted(p for p in reg.physical_entries(a.project/"Assets")[0] if p.suffix.lower()==".mat"):
        docs=old.material_slots(a.project,path.relative_to(a.project))
        for doc in docs:
            fid,g,entries=doc
            targets_here=[(i,n,p,uv) for i,(n,(p,uv)) in enumerate(entries) if p in selected]
            if not targets_here:continue
            need(len(mats.get((fid,g),[]))==1,"binding_source_slot")
            mr=mats[(fid,g)][0];mk=old.row_source(mr)
            rel=copy(path);mi=len(materials)
            shader=shader_for(src,mr,path,fid,shaders,targets)
            sr=dict(shader_path="",shader_guid="",shader_file_id=0)
            if shader:
                sp,pp=shader;sr=dict(shader_path=copy(sp),shader_guid=pp[1],shader_file_id=pp[0])
            materials.append(dict(index=mi,path=rel,guid=g,file_id=fid,**sr))
            for si,name,p,uv in targets_here:
                key,tr=selected[p]
                need(uv is not None and old.prove_slot(src,mats,doc,si,tr,p),"binding_source_slot")
                sk=(*mk,name,*key)
                need(sk not in sourcekeys,"binding_source_slot")
                sourcekeys[sk]=1
                slots.append(dict(index=len(slots),material_index=mi,texture_index=tindex[p[:2]],name=name,uv=list(uv)))
    p=json.loads(a.plan.read_text());baseline=Counter({tuple(row[:-1]):row[-1] for row in p["baseline"]})
    need(len(slots)==583 and len(sourcekeys)==583 and sum(baseline.values())==563
         and all(sourcekeys[k]==n for k,n in baseline.items())
         and len({x["texture_index"] for x in slots})==288,"binding_population")
    (private/"binding.json").write_text(json.dumps(dict(schema=1,run_id=a.run_id,files=list(files.values()),
                    materials=materials,slots=slots),sort_keys=True)+"\n")
    # Replace only the authored Editor script; all original input files unchanged.
    shutil.copyfile(Path(__file__).with_name("Wm01MaterialBinding.cs"),a.unity_project/"Assets/Editor/Wm01TextureImport.cs")
    out.update(staged_exact_material_slots=583,staged_material_objects=len(materials),
               staged_material_files=sum(p.endswith(".mat") for p in files),
               staged_source_proven_shader_files=sum(p.endswith(".shader") for p in files),
               staged_materials_with_source_proven_export_shader=sum(bool(x["shader_path"]) for x in materials),
               staged_material_shader_bytes=total,source_slot_uv_proven=583)

def stage(a,out):
    history()
    repair.verify(a,out,on_admitted=stage_binding)
    need(out["full_b46_after_pass"] and out["exact_export_rollback"] and out["source_bytes_reverified"]
         and out["staged_exact_material_slots"]==583,"binding_population")
    out.update(status="OBSERVED_WM01_MATERIAL_BINDING_STAGE",unity_executed=False)

def summarize(cfg,receipt,out):
    need(cfg["schema"]==receipt["schema"]==1 and receipt["run_id"]==cfg["run_id"],"binding_receipt")
    rows=cfg["slots"];phases=receipt["phases"]
    need(len(rows)==583 and [x["index"] for x in rows]==list(range(583))
         and [x["name"] for x in phases]==["A","B","A2"],"binding_population")
    stats={}
    for phase in phases:
        obs=phase["rows"]
        need(len(obs)==583 and [x["index"] for x in obs]==list(range(583)),"binding_population")
        c=Counter()
        for row in obs:
            for field in ("material_exact","unique_slot","uv_exact","null_reference","exact_reference",
                          "shader_exact","declared","api_exact","api_uv_exact"):
                c[field]+=row.get(field) is True
        stats[phase["name"]]=dict(c)
    out["actual_saved_slot_observations"]=stats
    out["material_objects"]=len(cfg["materials"])
    out["original_material_and_shader_bytes_unchanged"]=receipt["original_files_unchanged"] is True
    out["selected_textures_removed_after"]=receipt["textures_removed"] is True
    for name in ("A","B","A2"):
        s=stats[name]
        need(s["material_exact"]==s["unique_slot"]==583,"binding_material_identity")
        need(s["uv_exact"]==583,"binding_uv")
    need(stats["A"]["null_reference"]==stats["A2"]["null_reference"]==583
         and stats["B"]["exact_reference"]==583 and stats["B"]["null_reference"]==0,"binding_delta")
    need(out["original_material_and_shader_bytes_unchanged"] and out["selected_textures_removed_after"],"binding_rollback")
    out.update(saved_material_source_binding_aba_verified=True,
               exact_saved_texture_binding_slots=583,source_shader_declared_api_exact_slots=stats["B"]["api_exact"],
               source_shader_declared_api_uv_exact_slots=stats["B"]["api_uv_exact"])

def verify(a,out):
    history();imp.verify(a,out)
    cfg=json.loads((a.private/"binding.json").read_text());r=json.loads((a.private/"binding-receipt.json").read_text())
    need(cfg["run_id"]==a.run_id,"binding_receipt")
    summarize(cfg,r,out)
    for x in cfg["files"]:
        need(safe_rel(x["path"]),"binding_file_scope")
        p=a.private/"input"/x["path"]
        need(imp.digest(p)==x["sha"] and imp.digest(p.with_name(p.name+".meta"))==x["meta_sha"],"binding_stage_sha")
    out.update(status=PASS,phase="complete",private_original_material_inputs_unchanged=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","plan","out","private","unity-project"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",saved_material_source_binding_aba_verified=False,
             original_texture_import_verified=False,unity_executed=False,source_lower_mip_bytes_verified=False,
             original_material_runtime_binding_verified=False,original_game_runtime_verified=False,
             android_device=False,production=False,XAPK=False,original_identifiers_exported=False,
             original_payload_exported=False,guard_relaxed=False)
    try:
        with (a.out.parent/("wm01-binding-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_MATERIAL_BINDING_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PASS if a.mode=="verify" else "OBSERVED_WM01_MATERIAL_BINDING_STAGE") else 2
if __name__=="__main__":raise SystemExit(main())
