"""WM01 exact corrected original PNG/meta import with Unity Android target.

Staging callback runs only inside the already proven full-B46 transaction.
Copies 283 recovered Texture2D and five source-proven Texture2DArray PNG/meta
pairs, without material/shader substitutions. Original files enter Assets
only in the privately logged Editor method. No native lower mip, actual
material binding, rendering or device verdict is inferred from import.
"""
import argparse
import contextlib
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
from tools.white_mesh_batch import inline_array_meta_repair as repair
from tools.gt_rank2_b46_provenance import audit as old
from scripts import verify_exported_material_texture_links as reg
from tools.gt_top_resource_closure import texture_observation

RECEIPT=Path("clients/WHITE_MESH/actual-47189399734.json")
PASS="OBSERVED_WM01_ORIGINAL_TEXTURE_IMPORT_ANDROID_TARGET"
SAFE=set(repair.SAFE)|{"actual_b46_receipt","private_project_path","import_source_scope","import_source_geometry",
    "import_file_identity","import_budget","import_receipt_population","import_run_id","import_editor_receipt",
    "import_identity_or_geometry","import_editor_exit","import_stage_hash","import_editor_environment"}

def need(ok,code):
    if not ok:raise ValueError(code)

def history():
    repair.history()
    r=json.loads(RECEIPT.read_text());v=r["verify"]
    need(r["run"]==47189399734 and r["job"]==144550358077
         and r["head"]=="5e15f0ab44dd58e6175d62b490287948eb9e8fc8" and r["conclusion"]=="success"
         and r["cleanup_success"] and v["full_b46_after_pass"] is True
         and v["full_b46_material_files"]==731 and v["full_b46_texture_slots"]==4263
         and v["full_b46_resolved_texture_refs"]==2121 and v["after"]["rejected_targets"]==0
         and v["exact_original_563_source_slots_after"] is True and v["inline_20_source_slots_after"] is True
         and v["source_top_layers_exact"]==30 and v["source_top_pixel_coordinates"]==31457280
         and v["changed_meta_files"]==5 and v["exact_export_rollback"] is True
         and v["source_bytes_reverified"] is True and v["guard_relaxed"] is False,
         "actual_b46_receipt")

def digest(path):
    h=sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024**2),b""):h.update(b)
    return h.hexdigest()

def safe_rel(p):
    return (type(p) is str and p.startswith("Assets/") and "\\" not in p
            and not any(x in ("",".","..") for x in p.split("/"))
            and p.lower().endswith(".png"))

def desc(t,cls):
    keys=("m_Width","m_Height","m_MipCount")
    values=[t.get(k) for k in keys]
    depth=1 if cls==28 else t.get("m_Depth")
    need(all(type(x) is int and 0<x<=16384 for x in (*values,depth)) and values[2]<=15,
         "import_source_geometry")
    return dict(width=values[0],height=values[1],mips=values[2],depth=depth)

def copy_input(a,out,src,w,tx,tex,candidates,ix):
    need(len(tex)==283 and len(candidates)==5,"import_source_scope")
    project=a.unity_project.absolute();private=a.private.absolute()
    need(not project.exists() and not private.exists() and project.parent==private.parent
         and project.name=="wm01-unity-project" and private.name=="wm01-unity-private",
         "private_project_path")
    root=private/"input";root.mkdir(parents=True)
    (project/"Assets/Editor").mkdir(parents=True)
    (project/"Packages").mkdir()
    (project/"ProjectSettings").mkdir()
    shutil.copyfile(Path(__file__).with_name("Wm01TextureImport.cs"),project/"Assets/Editor/Wm01TextureImport.cs")
    (project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    entries=[]
    for key in sorted(tex):
        row=tx[key];fid,g,kind=old.row_pointer(row)
        path,meta=ix[g]
        t=src.obj(key[1:],"Texture2D").read_typetree(check_read=False)
        entries.append((key,path,fid,g,kind,desc(t,28)))
    for c in candidates:
        key=c["key"];fid,g,kind=c["pointer"];path=c["path"].with_suffix("")
        t=src.obj(key[1:],"Texture2DArray").read_typetree(check_read=False)
        entries.append((key,path,fid,g,kind,desc(t,187)))
    need(len(entries)==288 and len({e[0] for e in entries})==288 and len({e[3] for e in entries})==288,
         "import_source_scope")
    rows=[];total=0;seen=set()
    for key,path,fid,g,kind,shape in entries:
        rel=path.relative_to(a.project).as_posix()
        need(safe_rel(rel) and rel.casefold() not in seen and not path.is_symlink(),"import_file_identity")
        seen.add(rel.casefold())
        mp=path.with_name(path.name+".meta");meta=reg.read(mp)
        need(reg.meta_identity(meta)==(g,False) and reg.is_texture(path,meta,fid)
             and fid==(2800000 if key[0]==28 else 18700000) and kind in (2,3),"import_file_identity")
        size=path.stat().st_size+mp.stat().st_size
        total+=size
        need(0<size<=256*1024**2 and total<=2*1024**3,"import_budget")
        dest=root/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,dest);shutil.copyfile(mp,dest.with_name(dest.name+".meta"))
        hs=digest(path);ms=digest(mp)
        need(digest(dest)==hs and digest(dest.with_name(dest.name+".meta"))==ms,"import_stage_hash")
        rows.append(dict(index=len(rows),path=rel,guid=g,file_id=fid,class_id=key[0],
                         png_sha=hs,meta_sha=ms,**shape))
    need(Counter(x["class_id"] for x in rows)=={28:283,187:5}
         and sum(x["depth"] for x in rows if x["class_id"]==187)==30,"import_source_scope")
    cfg=dict(schema=1,run_id=a.run_id,entries=rows)
    (private/"expected.json").write_text(json.dumps(cfg,sort_keys=True)+"\n")
    out.update(staged_original_texture2d=283,staged_original_arrays=5,staged_original_array_layers=30,
               staged_png_meta_bytes=total,private_stage_source_identity_verified=True)

def stage(a,out):
    history()
    repair.verify(a,out,on_admitted=copy_input)
    need(out["full_b46_after_pass"] and out["exact_export_rollback"] and out["source_bytes_reverified"]
         and out["staged_original_texture2d"]==283 and out["staged_original_arrays"]==5,"import_source_scope")
    out.update(status="OBSERVED_WM01_ANDROID_IMPORT_INPUT_STAGE",unity_executed=False)

def summarize(cfg,receipt,out):
    need(cfg["schema"]==1 and receipt["schema"]==1 and receipt["run_id"]==cfg["run_id"],"import_run_id")
    rows=cfg["entries"];obs=receipt["rows"]
    need(receipt["android_target"] is True and receipt["private_guard"] is True
         and receipt["vulkan_only"] is True,"import_editor_environment")
    out.update(android_editor_target=True,android_vulkan_configured=True,unity_executed=True,
               editor_phase=receipt.get("phase") if receipt.get("phase") in ("start","import","observe","complete") else "unknown")
    need(len(rows)==len(obs)==288 and [r["index"] for r in rows]==list(range(288))
         and [r["index"] for r in obs]==list(range(288)),"import_receipt_population")
    counts=Counter();classes=Counter();formats=Counter();source_mips=Counter()
    for e,v in zip(rows,obs,strict=True):
        cls=str(e["class_id"])
        identity=v.get("identity_exact") is True and v.get("class_exact") is True
        geom=(v.get("width"),v.get("height"),v.get("depth"))==(e["width"],e["height"],e["depth"])
        counts["identity"]+=identity;counts["geometry"]+=geom
        counts["importer"]+=v.get("importer_exact") is True
        counts["png_bytes"]+=v.get("png_bytes_exact") is True
        counts["meta_bytes"]+=v.get("meta_bytes_exact") is True
        if identity and geom and v.get("importer_exact") is True:classes[cls]+=1
        if v.get("mips")==e["mips"]:source_mips[cls]+=1
        fmt=v.get("format")
        if type(fmt) is int and 0<=fmt<=65535:formats[str(fmt)]+=1
    out.update(imported_identity_exact=counts["identity"],imported_source_geometry_exact=counts["geometry"],
               texture_importer_shape_exact=counts["importer"],original_png_bytes_unchanged=counts["png_bytes"],
               original_meta_bytes_unchanged=counts["meta_bytes"],imported_class_geometry_exact=dict(classes),
               source_mip_count_equal_by_class=dict(source_mips),imported_texture_format_counts=dict(formats))
    need(classes=={"28":283,"187":5} and counts["png_bytes"]==288 and receipt["phase"]=="complete",
         "import_identity_or_geometry")

def verify(a,out):
    history();root=a.private
    cfg=json.loads((root/"expected.json").read_text())
    need(cfg["run_id"]==a.run_id and (root/"editor-output-private").read_text().strip()==a.run_id,"import_run_id")
    need((root/"editor.log").is_file(),"import_editor_receipt")
    receipt=json.loads((root/"receipt.json").read_text())
    summarize(cfg,receipt,out)
    for e in cfg["entries"]:
        need(safe_rel(e["path"]),"import_file_identity")
        p=root/"input"/e["path"];m=p.with_name(p.name+".meta")
        need(digest(p)==e["png_sha"] and digest(m)==e["meta_sha"],"import_stage_hash")
    out["private_original_inputs_unchanged"]=True
    need((root/"editor-exit-code").read_text().strip()=="0","import_editor_exit")
    out.update(status=PASS,phase="complete",original_texture_import_verified=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","plan","out","private","unity-project"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_texture_import_verified=False,unity_executed=False,
             source_lower_mip_bytes_verified=False,original_material_runtime_binding_verified=False,
             original_game_runtime_verified=False,android_device=False,production=False,XAPK=False,
             original_identifiers_exported=False,original_payload_exported=False,guard_relaxed=False)
    try:
        with (a.out.parent/("wm01-import-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:
        out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure"
        out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_ANDROID_TEXTURE_IMPORT_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PASS if a.mode=="verify" else "OBSERVED_WM01_ANDROID_IMPORT_INPUT_STAGE") else 2
if __name__=="__main__":raise SystemExit(main())
