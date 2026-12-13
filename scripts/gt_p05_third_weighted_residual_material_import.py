#!/usr/bin/env python3
"""Rank-three one original Material: source/export value admission then isolated
Unity object import. Keep the complete native export read-only.
"""
import argparse,contextlib,json,shutil
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_third_weighted_residual_raw_install as install
from scripts import gt_p05_third_weighted_residual_same_export_material as same
from scripts import gt_p05_weighted_same_export_shader_priority as raw
from scripts import gt_p05_top_weighted_residual_material_values as values
from scripts import gt_p05_top_weighted_residual_material_import as top
from scripts.gt_p05_top_weighted_residual_material_values import map_delta,rgba_equal,uv_equal,classify_pointer
from scripts import b05_verify_material_texenv_bindings as tex
from scripts import b22_verify_material_scalars as scalars
from scripts import b44_verify_material_colors as colors
from scripts import gt_external_original_texture_links as external
from scripts.restore_builtin_shaders import exported_shader_identity

need=install.need
digest=top.digest
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-third-weighted-residual-raw-install-actual-49125056895.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05ThirdMaterialImportProbe.cs")

def previous():
    stage,property_proof=install.admission()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49125056895 and r["head"]=="12ca74e7e13999f4c7b64261c6cbb3a54f822636" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"install_receipt")
    need(q["exact_same_export_replay"] and q["original_guid_preserved"] and q["exact_compiled_candidate_bytes_installed"] and q["rollback_entire_asset_inventory_exact"] and q["selected_original_materials"]==1 and q["raw_dummy_after"]==785 and q["source_scene_slots"]==919 and q["source_all_owner_slots"]==923 and q["source_export_values_exact"],"install_scope")
    return stage,q

def stage(a):
    old,prior=previous()
    need(json.loads(a.staged.read_text())==old,"native_stage")
    restored=a.candidate.read_bytes()
    need(digest(restored)==old["shader_sha256"][0] and b"//DummyShaderTextExporter" not in restored,"candidate_sha")
    captured=[];orig=same.audit_target
    def capture(args,cap,prior_raw,groups):
        q=orig(args,cap,prior_raw,groups)
        audit=install.selected_values(args,cap,prior_raw,groups)
        target=same.top.select_target(same.top.previous()["anonymous_priority"][2],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
        selected={cap["joins"][k][1] for k,v in cap["shader_of"].items() if v==target}
        p=cap["shaders"][raw.short(target)]
        need(len(selected)==1 and p[0]==4800000 and p[2]=="3" and all(cap["actual"][d]==p for d in selected),"selected_identity")
        captured.append((selected,p,cap["names"][target],audit))
        return q
    before=raw.full.inventory(a.project)
    with patch.object(same,"audit_target",side_effect=capture):q=same.actual(a)
    need(q==prior["same_export_join"] and len(captured)==1 and raw.full.inventory(a.project)==before,"exact_same_export_replay")
    selected,ptr,name,audit=captured[0]
    need(audit==prior["source_value_audit"],"exact_prior_value_audit_replay")
    totals=audit["saved_value_totals"];pp=audit["texture_pointer_partition"]
    # Admit only all exact source/export values and fully authenticated texture
    # pointers. No mismatch is hidden by creating expectations from export.
    good=all(x["source"]==x["export"]==x["compared"] and x["missing"]==x["extra"]==x["mismatches"]==0 for x in totals.values())
    good=good and all(not n or k in ("null_exact","exact_external_trace_meta") for k,n in pp.items())
    good=good and pp.get("null_exact",0)+pp.get("exact_external_trace_meta",0)==totals["texture_uv"]["source"]
    if not good:
        return dict(status="BLOCKED_P05_THIRD_MATERIAL_SOURCE_EXPORT_VALUES",source_value_audit=audit,source_asset_inventory_unchanged=True,production=False,game=False,device=False,XAPK=False)
    mats,_,metas=values.private_docs(a.project,selected)
    need(not a.probe.exists() and not a.probe.is_symlink() and a.probe.parent.is_dir(),"probe_path")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.probe/d).mkdir(parents=True,exist_ok=False)
    copied={}
    def copy(p,override=None):
        rel=top.safe_file(a.project,p);data=p.read_bytes() if override is None else override
        if rel in copied:
            need(copied[rel]==digest(data) and (a.probe/rel).read_bytes()==data,"copy_collision");return rel
        dst=a.probe/rel;need(not dst.exists(),"destination_collision");dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data);copied[rel]=digest(data)
        return rel
    def asset(guid):
        need(len(metas.get(guid,[]))==1,"unique_meta")
        m=metas[guid][0];p=m.with_suffix("");need(m.is_file() and p.is_file(),"asset_pair");return p,m
    sh,meta=asset(ptr[1]);need(sh.suffix==".shader" and exported_shader_identity(sh.read_text(encoding="utf-8-sig"))==exported_shader_identity(restored.decode("utf-8"))==name and b"//DummyShaderTextExporter" in sh.read_bytes(),"raw_shader")
    shaderpath=copy(sh,restored);copy(meta)
    requests=[];texture_guids=set();counts=[]
    for fid,g in sorted(selected):
        m,meta=asset(g);need(m.suffix==".mat" and len(list(colors.ALL_HEADER.finditer(m.read_text(encoding="utf-8-sig"))))==1,"single_material_asset")
        mp=copy(m);copy(meta);saved=mats[(fid,g)]["m_SavedProperties"]
        numeric=scalars.normalize({k:list(saved[k].items()) if isinstance(saved[k],dict) else saved[k] for k in ("m_Floats","m_Ints")},exported=True)
        rgba=colors.normalize_colors(saved["m_Colors"],exported=True);slots=tex.normalize_texenvs(saved["m_TexEnvs"],exported=True)
        ts=[]
        for prop,(p,uv) in sorted(slots.items()):
            need(uv is not None,"uv")
            if p[0]:
                need(p[2] in (2,3) and p[1] not in {tex.ZERO_GUID,*tex.ENGINE},"texture_pointer")
                t,tm=asset(p[1]);need(t.suffix.lower() in (".png",".tga",".jpg",".jpeg",".exr",".hdr",".asset",".cubemap",".dds",".tif",".tiff",".bmp",".psd"),"texture_extension")
                copy(t);copy(tm);texture_guids.add(p[1])
            ts.append(dict(name=prop,guid=p[1],fileId=p[0],uv=list(uv)))
        row=dict(path=mp,guid=g,fileId=fid,floats=[dict(name=k,bits="%08x"%x) for k,x in sorted(numeric["m_Floats"].items())],ints=[dict(name=k,value=x) for k,x in sorted(numeric["m_Ints"].items())],colors=[dict(name=k,rgba=list(x)) for k,x in sorted(rgba.items())],textures=ts)
        requests.append(row);counts.append(dict(identityMatches=1,shaderMatches=1,floats=len(row["floats"]),ints=len(row["ints"]),colors=len(row["colors"]),uv=len(ts),boundTextures=sum(t["fileId"]!=0 for t in ts),nullTextures=sum(t["fileId"]==0 for t in ts)))
    need(len(requests)==1 and len(copied)==4+2*len(texture_guids) and len(copied)<=512,"copy_population")
    expected={k:sum(x[k] for x in counts) for k in counts[0]}
    need(expected==dict(identityMatches=1,shaderMatches=1,floats=totals["float32"]["source"],ints=totals["int32"]["source"],colors=totals["color"]["source"],uv=totals["texture_uv"]["source"],boundTextures=pp.get("exact_external_trace_meta",0),nullTextures=pp.get("null_exact",0)),"request_population")
    request=dict(shaderPath=shaderpath,shaderGuid=ptr[1],shaderFileId=ptr[0],materials=requests,files=[dict(path=k,sha256=v) for k,v in sorted(copied.items())])
    data=json.dumps(request,sort_keys=True,separators=(",",":")).encode();need(len(data)<=1024*1024,"request_extent")
    (a.probe/"GTMaterialRequests.json").write_bytes(data)
    shutil.copyfile(EDITOR,a.probe/"Assets/Editor/P05ThirdMaterialImportProbe.cs")
    (a.probe/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.probe/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    need(raw.full.inventory(a.project)==before and all(digest((a.probe/k).read_bytes())==v for k,v in copied.items()),"source_inventory")
    return dict(status="STAGED_P05_THIRD_ORIGINAL_MATERIAL_IMPORT",prior_raw_install_run=49125056895,exact_material_source_export_values=True,original_shader_name_sha_verified=True,same_export_guid_verified=True,source_asset_inventory_unchanged=True,selected_materials=1,distinct_texture_guids=len(texture_guids),copied_asset_meta_files=len(copied),source_value_audit=audit,expected_by_material=counts,expected_totals=expected,source_scene_slots=919,source_all_owner_slots=923,request_sha256=digest(data),production=False,game=False,device=False,XAPK=False)

def verify(a):
    previous();st=json.loads(a.staged.read_text())
    need(st["status"]=="STAGED_P05_THIRD_ORIGINAL_MATERIAL_IMPORT" and st["same_export_guid_verified"] and st["selected_materials"]==1 and st["exact_material_source_export_values"],"stage_receipt")
    data=(a.probe/"GTMaterialRequests.json").read_bytes();need(digest(data)==st["request_sha256"],"request_sha");req=json.loads(data)
    r=json.loads((a.probe/"ProbeResults/gt-material-import.json").read_text())
    need(r["unityVersion"]=="2021.3.45f2" and r["requestSha256"]==st["request_sha256"] and r["androidVulkanOnly"] and 0<r["preImportFilesMatched"]<=st["copied_asset_meta_files"],"editor_scope")
    need(r["shaderGuidMatches"] in (0,1) and r["shaderSupportedByEditor"] in (True,False) and len(r["materials"])==1,"editor_population")
    keys=list(st["expected_totals"]);totals={k:0 for k in keys}
    for x,e in zip(r["materials"],st["expected_by_material"],strict=True):
        need(all(type(x[k]) is int and 0<=x[k]<=e[k] for k in keys),"editor_counts")
        for k in keys:totals[k]+=x[k]
    need([x["ordinal"] for x in r["materials"]]==list(range(1)),"editor_ordinals")
    complete=r["complete"] and r["shaderGuidMatches"]==1 and r["shaderErrors"]==0 and r["preImportFilesMatched"]==st["copied_asset_meta_files"] and totals==st["expected_totals"] and all(x["loaded"] and x["savedPropertyPopulationMatches"] and not x["exception"] for x in r["materials"])
    drift=sum(digest((a.probe/f["path"]).read_bytes())!=f["sha256"] for f in req["files"] if (a.probe/f["path"]).is_file())
    missing=sum(not (a.probe/f["path"]).is_file() for f in req["files"])
    return dict(status="OBSERVED_P05_THIRD_ORIGINAL_MATERIAL_IMPORT",source_stage=st,unity_version=r["unityVersion"],android_vulkan_only=True,shader_guid_fileid_matches=r["shaderGuidMatches"],shader_errors=r["shaderErrors"],shader_supported_by_editor=r["shaderSupportedByEditor"],material_imports=r["materials"],totals=totals,all_imported_identity_and_saved_values_match=complete,staged_files_changed_by_editor=drift,staged_files_missing_after_editor=missing,editor_entry_files_matched=r["preImportFilesMatched"],editor_import_only=True,original_texture_payload_equivalence_verified=False,original_default_texture_evaluated=False,runtime_shader_keyword_mapping_verified=False,runtime_uniform_upload_verified=False,postrestorer_recount_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();install.selftest();values.selftest()
    need(scalars._float_bits(1.0)==0x3f800000,"float_control")
    print("GT_P05_THIRD_MATERIAL_IMPORT_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","candidate","staged","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.probe.is_absolute() and not a.out.exists() and not a.out.is_relative_to(a.probe),"paths")
        with (a.out.parent/("gt-p05-material-import-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_THIRD_MATERIAL_IMPORT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
        if q["status"].startswith("BLOCKED_"):raise SystemExit(2)
    except Exception as e:
        allowed={"install_receipt","install_scope","native_stage","candidate_sha","selected_join","selected_identity","exact_same_export_replay","exact_prior_value_audit_replay","source_value_population","texture_partition","probe_path","copy_collision","destination_collision","unique_meta","asset_pair","raw_shader","single_material_asset","uv","texture_pointer","texture_extension","copy_population","request_population","request_extent","source_inventory","stage_receipt","request_sha","editor_scope","editor_population","editor_counts","editor_ordinals","paths"}
        print("GT_P05_THIRD_MATERIAL_IMPORT_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
