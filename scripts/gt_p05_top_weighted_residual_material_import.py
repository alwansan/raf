#!/usr/bin/env python3
"""Private same-export original-name Shader and three original Material imports.
The full export stays read-only; stage only exact selected assets/metas and
their resolved external texture pointers, then inspect Unity imported objects.
No player, rendered pixels or runtime binding equivalence.
"""
import argparse,contextlib,json,shutil,hashlib,re
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_material_values as values
from scripts import gt_p05_top_weighted_residual_raw_install as raw
from scripts import gt_p05_top_weighted_residual_original_name_unity as nameproof
from scripts import gt_p05_top_weighted_residual_same_export_material as same
from scripts import gt_p05_weighted_same_export_shader_priority as priority
from scripts import b05_verify_material_texenv_bindings as tex
from scripts import b22_verify_material_scalars as scalars
from scripts import b44_verify_material_colors as colors
from scripts.restore_builtin_shaders import exported_shader_identity

need=raw.need
RECEIPT=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-original-name-unity-actual-49104221101.json")
VALUE=values.RAW.parent/"p05-top-weighted-residual-material-values-actual-49094044349.json"
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMaterialImportProbe.cs")
def digest(b):return hashlib.sha256(b).hexdigest()
def previous():
    st=nameproof.previous()
    r=json.loads(RECEIPT.read_text());q=r["observed"]
    need(r["run"]==49104221101 and r["head"]=="a89671ec30d29be8634884e3ab6ce702b069014e" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"name_receipt")
    need(q["original_name_compile_verified"] and q["declaration_only_module_parity"] and q["equal_debug_stripped_module_sets"]==58 and q["source_stage"]["shader_sha256"][1]==st["shader_sha256"][1] and q["source_stage"]["source_scene_slots"]==10721,"name_scope")
    return st,q["source_stage"],json.loads(VALUE.read_text())["observed"]

def safe_file(project,p):
    need(p.is_file() and not p.is_symlink() and p.is_relative_to(project/"Assets") and p.stat().st_size<=256*1024*1024 and p.stat().st_nlink==1,"asset_file")
    return p.relative_to(project).as_posix()

def stage(a):
    old,st,expected=previous()
    need(json.loads(a.staged.read_text())==old,"native_stage")
    neutral=a.candidate.read_bytes();need(digest(neutral)==old["shader_sha256"][1],"candidate_sha")
    captured=[];orig=same.audit_target
    def capture(args,cap,prior_raw,groups):
        q=orig(args,cap,prior_raw,groups)
        target=same.top.select_target(same.top.previous()["anonymous_priority"][0],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
        selected={cap["joins"][k][1] for k,v in cap["shader_of"].items() if v==target}
        p=cap["shaders"][priority.short(target)]
        need(len(selected)==3 and p[0]==4800000 and p[2]=="3" and all(cap["actual"][d]==p for d in selected),"selected_identity")
        captured.append((selected,p,cap["names"][target]))
        return q
    before=priority.full.inventory(a.project)
    with patch.object(same,"audit_target",side_effect=capture):q=values.actual(a)
    need(q==expected and len(captured)==1,"value_replay")
    selected,ptr,name=captured[0];mats,_,metas=values.private_docs(a.project,selected)
    need(not a.probe.exists() and not a.probe.is_symlink() and a.probe.parent.is_dir(),"probe_path")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.probe/d).mkdir(parents=True,exist_ok=False)
    copied={}
    def copy(p,override=None):
        rel=safe_file(a.project,p)
        source=p.read_bytes();data=source if override is None else override
        if rel in copied:
            need(copied[rel]==digest(data) and (a.probe/rel).read_bytes()==data,"copy_collision")
            return rel
        out=a.probe/rel;need(not out.exists(),"destination_collision")
        out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data);copied[rel]=digest(data)
        return rel
    def asset(guid):
        need(len(metas.get(guid,[]))==1,"unique_meta");m=metas[guid][0];p=m.with_suffix("")
        need(m.is_file() and p.is_file(),"asset_pair")
        return p,m
    sh,meta=asset(ptr[1]);need(sh.suffix==".shader" and exported_shader_identity(sh.read_text(encoding="utf-8-sig"))==name and b"//DummyShaderTextExporter" in sh.read_bytes(),"raw_shader")
    restored=raw.rename_only(neutral,name);need(digest(restored)==st["shader_sha256"][0],"original_name_sha")
    shaderpath=copy(sh,restored);copy(meta)
    requests=[];texture_guids=set()
    for fid,g in sorted(selected):
        m,meta=asset(g)
        need(m.suffix==".mat" and len(list(colors.ALL_HEADER.finditer(m.read_text(encoding="utf-8-sig"))))==1,"single_material_asset")
        mp=copy(m);copy(meta)
        material=mats[(fid,g)];saved=material["m_SavedProperties"]
        floats=scalars.normalize({k:list(saved[k].items()) if isinstance(saved[k],dict) else saved[k] for k in ("m_Floats","m_Ints")},exported=True)
        rgba=colors.normalize_colors(saved["m_Colors"],exported=True)
        slots=tex.normalize_texenvs(saved["m_TexEnvs"],exported=True)
        need((len(floats["m_Floats"]),len(floats["m_Ints"]),len(rgba),len(slots))==(29,0,4,3),"saved_population")
        ts=[]
        for prop,(p,uv) in sorted(slots.items()):
            need(uv is not None,"uv")
            if p[0]:
                need(p[2] in (2,3) and p[1] not in {tex.ZERO_GUID,*tex.ENGINE},"texture_pointer")
                t,tm=asset(p[1]);need(t.suffix.lower() in (".png",".tga",".jpg",".jpeg",".exr",".hdr",".asset",".cubemap",".dds",".tif",".tiff",".bmp",".psd"),"texture_extension")
                copy(t);copy(tm);texture_guids.add(p[1])
            ts.append(dict(name=prop,guid=p[1],fileId=p[0],uv=list(uv)))
        need(sum(t["fileId"]!=0 for t in ts)==2,"material_texture_scope")
        requests.append(dict(path=mp,guid=g,fileId=fid,floats=[dict(name=k,bits="%08x"%v) for k,v in sorted(floats["m_Floats"].items())],colors=[dict(name=k,rgba=list(v)) for k,v in sorted(rgba.items())],textures=ts))
    need(len(requests)==3 and 1<=len(texture_guids)<=6 and len(copied)==8+2*len(texture_guids),"copy_population")
    request=dict(shaderPath=shaderpath,shaderGuid=ptr[1],shaderFileId=ptr[0],materials=requests,files=[dict(path=k,sha256=v) for k,v in sorted(copied.items())])
    data=json.dumps(request,sort_keys=True,separators=(",",":")).encode()
    (a.probe/"GTMaterialRequests.json").write_bytes(data)
    shutil.copyfile(EDITOR,a.probe/"Assets/Editor/P05TopMaterialImportProbe.cs")
    (a.probe/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.probe/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    need(priority.full.inventory(a.project)==before and all(digest((a.probe/k).read_bytes())==v for k,v in copied.items()),"source_inventory")
    return dict(status="STAGED_P05_TOP_ORIGINAL_MATERIAL_IMPORT",prior_original_name_run=49104221101,exact_material_values_replay=True,original_shader_name_sha_verified=True,same_export_guid_verified=True,source_asset_inventory_unchanged=True,selected_materials=3,distinct_texture_guids=len(texture_guids),copied_asset_meta_files=len(copied),expected_bound_texture_slots=6,expected_null_texture_slots=3,expected_color_values=12,expected_float_values=87,expected_uv_values=9,source_scene_slots=10721,source_all_owner_slots=10724,request_sha256=digest(data),production=False,game=False,device=False,XAPK=False)

def verify(a):
    previous();st=json.loads(a.staged.read_text())
    need(st["status"]=="STAGED_P05_TOP_ORIGINAL_MATERIAL_IMPORT" and st["same_export_guid_verified"] and st["selected_materials"]==3,"stage_receipt")
    data=(a.probe/"GTMaterialRequests.json").read_bytes();need(digest(data)==st["request_sha256"],"request_sha")
    req=json.loads(data)
    r=json.loads((a.probe/"ProbeResults/gt-material-import.json").read_text())
    need(r["unityVersion"]=="2021.3.45f2" and r["requestSha256"]==st["request_sha256"] and r["androidVulkanOnly"] and 0<r["preImportFilesMatched"]<=st["copied_asset_meta_files"],"editor_scope")
    need(r["shaderGuidMatches"] in (0,1) and r["shaderSupportedByEditor"] in (True,False),"shader_result")
    need(len(r["materials"])==3 and [x["ordinal"] for x in r["materials"]]==[0,1,2],"material_population")
    for x in r["materials"]:
        need(x["identityMatches"] in (0,1) and x["shaderMatches"] in (0,1) and all(type(x[k]) is int and 0<=x[k]<=n for k,n in (("floats",29),("colors",4),("uv",3),("boundTextures",2),("nullTextures",1))),"editor_counts")
    totals={k:sum(x[k] for x in r["materials"]) for k in ("identityMatches","shaderMatches","floats","colors","uv","boundTextures","nullTextures")}
    complete=r["complete"] and r["shaderGuidMatches"]==1 and r["shaderErrors"]==0 and totals==dict(identityMatches=3,shaderMatches=3,floats=87,colors=12,uv=9,boundTextures=6,nullTextures=3) and all(x["loaded"] and x["savedPropertyPopulationMatches"] and not x["exception"] for x in r["materials"])
    drift=sum(digest((a.probe/f["path"]).read_bytes())!=f["sha256"] for f in req["files"] if (a.probe/f["path"]).is_file())
    missing=sum(not (a.probe/f["path"]).is_file() for f in req["files"])
    return dict(status="OBSERVED_P05_TOP_ORIGINAL_MATERIAL_IMPORT",source_stage=st,unity_version=r["unityVersion"],android_vulkan_only=True,shader_guid_fileid_matches=r["shaderGuidMatches"],shader_errors=r["shaderErrors"],shader_supported_by_editor=r["shaderSupportedByEditor"],
        material_imports=r["materials"],totals=totals,all_imported_identity_and_saved_values_match=complete,staged_files_changed_by_editor=drift,staged_files_missing_after_editor=missing,
        editor_entry_files_matched=r["preImportFilesMatched"],editor_import_only=True,original_texture_payload_equivalence_verified=False,original_default_texture_evaluated=False,runtime_shader_keyword_mapping_verified=False,runtime_uniform_upload_verified=False,postrestorer_recount_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();values.selftest()
    assert digest(b"abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert scalars._float_bits(1.0)==0x3f800000
    print("GT_P05_TOP_MATERIAL_IMPORT_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","candidate","staged","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.probe.is_absolute() and not a.out.exists() and not a.out.is_relative_to(a.probe),"paths")
        with (a.out.parent/("gt-p05-material-import-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_MATERIAL_IMPORT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"name_receipt","name_scope","asset_file","native_stage","candidate_sha","selected_identity","value_replay","probe_path","copy_collision","destination_collision","unique_meta","asset_pair","raw_shader","original_name_sha","single_material_asset","saved_population","uv","texture_pointer","texture_extension","material_texture_scope","copy_population","source_inventory","stage_receipt","request_sha","editor_scope","shader_result","material_population","editor_counts","paths"}
        print("GT_P05_TOP_MATERIAL_IMPORT_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
