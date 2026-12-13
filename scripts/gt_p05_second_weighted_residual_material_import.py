#!/usr/bin/env python3
"""Rank-two five original Materials: source/export value admission then isolated
Unity object import. Keep the complete native export read-only.
"""
import argparse,contextlib,json,shutil
from collections import Counter,defaultdict
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_raw_install as install
from scripts import gt_p05_second_weighted_residual_same_export_material as same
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
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-raw-install-actual-49115798745.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05SecondMaterialImportProbe.cs")

def previous():
    stage,prior=install.admission()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49115798745 and r["head"]=="2c182512a043094ac1639cefa092c4d5fc754df7" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"install_receipt")
    need(q["exact_same_export_replay"] and q["original_guid_preserved"] and q["exact_compiled_candidate_bytes_installed"] and q["rollback_entire_asset_inventory_exact"] and q["selected_original_materials"]==5 and q["raw_dummy_after"]==781 and q["source_scene_slots"]==1772,"install_scope")
    return stage,prior

def selected_values(a,cap,prior_raw,groups):
    import UnityPy
    target=same.top.select_target(same.top.previous()["anonymous_priority"][1],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
    chosen={k:cap["joins"][k][1] for k,v in cap["shader_of"].items() if v==target}
    need(len(chosen)==5 and len(set(chosen.values()))==5 and all(k is not None for k in chosen.values()),"selected_join")
    mats,local,metas=values.private_docs(a.project,set(chosen.values()))
    pins=raw.dep.zip2.manifest(a.checkout)
    paths={o:a.source/o for o in raw.dep.OWNERS};paths.update({o:a.supplemental/o for o in raw.dep.SUPPLEMENTAL})
    trace=json.loads(raw.pixels.bounded_snapshot(a.trace,64*1024**2));trace_mats,texture_trace=external.trace_targets(trace)
    verified_types={}
    rows=[];totals=defaultdict(Counter);pointers=Counter()
    def source_texture(key):
        if key is None or key[0] not in paths:return None
        if key in verified_types:return verified_types[key]
        path=paths[key[0]];need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"texture_owner_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(key[1])
        cls=external.TYPES.get(obj.type.name) if obj is not None else None
        need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"texture_owner_changed")
        verified_types[key]=cls;return cls
    for key,dst in sorted(chosen.items()):
        need(trace_mats.get(raw.short(key),())[:2]==dst,"selected_material_trace")
        path=paths[key[0]];need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"material_owner_pin")
        env=UnityPy.load(str(path));obj=env.file.objects.get(key[1]);need(obj is not None and obj.type.name=="Material","source_material_class")
        before=obj.read_typetree(check_read=False)["m_SavedProperties"];after=mats[dst]["m_SavedProperties"]
        tables={key[0]:[x.path for x in env.file.externals]}
        src_color=colors.normalize_colors(before["m_Colors"]);dst_color=colors.normalize_colors(after["m_Colors"],exported=True)
        numeric=scalars.normalize(before)
        numeric_after=scalars.normalize({k:list(after[k].items()) if isinstance(after[k],dict) else after[k] for k in ("m_Floats","m_Ints")},exported=True)
        src_tex=tex.normalize_texenvs(before["m_TexEnvs"]);dst_tex=tex.normalize_texenvs(after["m_TexEnvs"],exported=True)
        need(all(len(x)<=4096 for x in (src_color,numeric["m_Floats"],numeric["m_Ints"],src_tex)),"source_value_population")
        q={"color":map_delta(src_color,dst_color,rgba_equal),"float32":map_delta(numeric["m_Floats"],numeric_after["m_Floats"],lambda x,y:x==y),"int32":map_delta(numeric["m_Ints"],numeric_after["m_Ints"],lambda x,y:x==y),"texture_uv":map_delta(src_tex,dst_tex,lambda x,y:uv_equal(x[1],y[1]))}
        pc=Counter()
        for name,(ptr,uv) in src_tex.items():
            if name not in dst_tex:pc["missing_slot"]+=1;continue
            actual,_=dst_tex[name]
            target_key,_=raw.dep.resolve(key[0],ptr,tables)
            cls=source_texture(target_key) if ptr[1] else None
            rec=texture_trace.get(raw.short(target_key)) if target_key is not None else None
            if ptr[1] and (cls is None or rec is None or rec[0]!=cls):
                pc["unproven_source_class_or_trace"]+=1;continue
            expected=rec[1] if rec else None
            meta_exists=bool(expected and len(metas.get(expected[1],()))==1 and metas[expected[1]][0].with_suffix("").is_file())
            pc[classify_pointer(ptr,actual,dst[1],expected,local.get((actual[0],dst[1])),cls,meta_exists)]+=1
        pc["extra_slot"]=len(dst_tex.keys()-src_tex.keys())
        need(sum(v for k,v in pc.items() if k!="extra_slot")==len(src_tex),"texture_partition")
        for k,v in q.items():totals[k].update(v)
        pointers.update(pc)
        rows.append(dict(**q,texture_pointer_partition=dict(pc)))
        need(raw.dep.zip2.fingerprint(path)==pins["Raft_Data/"+key[0]][1:],"material_owner_changed")
    return dict(status="OBSERVED_P05_SECOND_MATERIAL_VALUE_AND_TEXTURE_TRACE",selected_source_materials=5,source_scene_slots=1772,source_all_owner_slots=1772,saved_value_totals={k:dict(v) for k,v in totals.items()},texture_pointer_partition=dict(pointers),anonymous_material_observations=sorted(rows,key=lambda x:json.dumps(x,sort_keys=True)),
        color_tolerance="rel2e-6_abs2e-5",uv_tolerance="rel1e-6_abs1e-6",float32_bits_compared=True,texture_pointer_trace_and_physical_meta_only=True,texture_payload_or_imported_object_identity_verified=False,source_default_texture_evaluated=False,original_runtime_keyword_mapping_verified=False,postrestorer_dummy_status_verified=False,raw_export_only=True,original_identifiers_published=False,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)


def stage(a):
    old,prior=previous()
    need(json.loads(a.staged.read_text())==old,"native_stage")
    restored=a.candidate.read_bytes()
    need(digest(restored)==old["shader_sha256"][0] and b"//DummyShaderTextExporter" not in restored,"candidate_sha")
    captured=[];orig=same.audit_target
    def capture(args,cap,prior_raw,groups):
        q=orig(args,cap,prior_raw,groups)
        audit=selected_values(args,cap,prior_raw,groups)
        target=same.top.select_target(same.top.previous()["anonymous_priority"][1],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
        selected={cap["joins"][k][1] for k,v in cap["shader_of"].items() if v==target}
        p=cap["shaders"][raw.short(target)]
        need(len(selected)==5 and p[0]==4800000 and p[2]=="3" and all(cap["actual"][d]==p for d in selected),"selected_identity")
        captured.append((selected,p,cap["names"][target],audit))
        return q
    before=raw.full.inventory(a.project)
    with patch.object(same,"audit_target",side_effect=capture):q=same.actual(a)
    need(q==prior and len(captured)==1 and raw.full.inventory(a.project)==before,"exact_same_export_replay")
    selected,ptr,name,audit=captured[0]
    totals=audit["saved_value_totals"];pp=audit["texture_pointer_partition"]
    # Admit only all exact source/export values and fully authenticated texture
    # pointers. No mismatch is hidden by creating expectations from export.
    good=all(x["source"]==x["export"]==x["compared"] and x["missing"]==x["extra"]==x["mismatches"]==0 for x in totals.values())
    good=good and all(not n or k in ("null_exact","exact_external_trace_meta") for k,n in pp.items())
    good=good and pp.get("null_exact",0)+pp.get("exact_external_trace_meta",0)==totals["texture_uv"]["source"]
    if not good:
        return dict(status="BLOCKED_P05_SECOND_MATERIAL_SOURCE_EXPORT_VALUES",source_value_audit=audit,source_asset_inventory_unchanged=True,production=False,game=False,device=False,XAPK=False)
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
    need(len(requests)==5 and len(copied)==12+2*len(texture_guids) and len(copied)<=512,"copy_population")
    expected={k:sum(x[k] for x in counts) for k in counts[0]}
    need(expected==dict(identityMatches=5,shaderMatches=5,floats=totals["float32"]["source"],ints=totals["int32"]["source"],colors=totals["color"]["source"],uv=totals["texture_uv"]["source"],boundTextures=pp.get("exact_external_trace_meta",0),nullTextures=pp.get("null_exact",0)),"request_population")
    request=dict(shaderPath=shaderpath,shaderGuid=ptr[1],shaderFileId=ptr[0],materials=requests,files=[dict(path=k,sha256=v) for k,v in sorted(copied.items())])
    data=json.dumps(request,sort_keys=True,separators=(",",":")).encode();need(len(data)<=1024*1024,"request_extent")
    (a.probe/"GTMaterialRequests.json").write_bytes(data)
    shutil.copyfile(EDITOR,a.probe/"Assets/Editor/P05SecondMaterialImportProbe.cs")
    (a.probe/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.probe/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    need(raw.full.inventory(a.project)==before and all(digest((a.probe/k).read_bytes())==v for k,v in copied.items()),"source_inventory")
    return dict(status="STAGED_P05_SECOND_ORIGINAL_MATERIAL_IMPORT",prior_raw_install_run=49115798745,exact_material_source_export_values=True,original_shader_name_sha_verified=True,same_export_guid_verified=True,source_asset_inventory_unchanged=True,selected_materials=5,distinct_texture_guids=len(texture_guids),copied_asset_meta_files=len(copied),source_value_audit=audit,expected_by_material=counts,expected_totals=expected,source_scene_slots=1772,source_all_owner_slots=1772,request_sha256=digest(data),production=False,game=False,device=False,XAPK=False)

def verify(a):
    previous();st=json.loads(a.staged.read_text())
    need(st["status"]=="STAGED_P05_SECOND_ORIGINAL_MATERIAL_IMPORT" and st["same_export_guid_verified"] and st["selected_materials"]==5 and st["exact_material_source_export_values"],"stage_receipt")
    data=(a.probe/"GTMaterialRequests.json").read_bytes();need(digest(data)==st["request_sha256"],"request_sha");req=json.loads(data)
    r=json.loads((a.probe/"ProbeResults/gt-material-import.json").read_text())
    need(r["unityVersion"]=="2021.3.45f2" and r["requestSha256"]==st["request_sha256"] and r["androidVulkanOnly"] and 0<r["preImportFilesMatched"]<=st["copied_asset_meta_files"],"editor_scope")
    need(r["shaderGuidMatches"] in (0,1) and r["shaderSupportedByEditor"] in (True,False) and len(r["materials"])==5,"editor_population")
    keys=list(st["expected_totals"]);totals={k:0 for k in keys}
    for x,e in zip(r["materials"],st["expected_by_material"],strict=True):
        need(all(type(x[k]) is int and 0<=x[k]<=e[k] for k in keys),"editor_counts")
        for k in keys:totals[k]+=x[k]
    need([x["ordinal"] for x in r["materials"]]==list(range(5)),"editor_ordinals")
    complete=r["complete"] and r["shaderGuidMatches"]==1 and r["shaderErrors"]==0 and totals==st["expected_totals"] and all(x["loaded"] and x["savedPropertyPopulationMatches"] and not x["exception"] for x in r["materials"])
    drift=sum(digest((a.probe/f["path"]).read_bytes())!=f["sha256"] for f in req["files"] if (a.probe/f["path"]).is_file())
    missing=sum(not (a.probe/f["path"]).is_file() for f in req["files"])
    return dict(status="OBSERVED_P05_SECOND_ORIGINAL_MATERIAL_IMPORT",source_stage=st,unity_version=r["unityVersion"],android_vulkan_only=True,shader_guid_fileid_matches=r["shaderGuidMatches"],shader_errors=r["shaderErrors"],shader_supported_by_editor=r["shaderSupportedByEditor"],material_imports=r["materials"],totals=totals,all_imported_identity_and_saved_values_match=complete,staged_files_changed_by_editor=drift,staged_files_missing_after_editor=missing,editor_entry_files_matched=r["preImportFilesMatched"],editor_import_only=True,original_texture_payload_equivalence_verified=False,original_default_texture_evaluated=False,runtime_shader_keyword_mapping_verified=False,runtime_uniform_upload_verified=False,postrestorer_recount_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();install.selftest();values.selftest()
    need(scalars._float_bits(1.0)==0x3f800000,"float_control")
    print("GT_P05_SECOND_MATERIAL_IMPORT_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","supplemental","checkout","project","trace","source-report","shape-report","candidate","staged","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.probe.is_absolute() and not a.out.exists() and not a.out.is_relative_to(a.probe),"paths")
        with (a.out.parent/("gt-p05-material-import-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_MATERIAL_IMPORT_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
        if q["status"].startswith("BLOCKED_"):raise SystemExit(2)
    except Exception as e:
        allowed={"install_receipt","install_scope","native_stage","candidate_sha","selected_join","selected_identity","exact_same_export_replay","source_value_population","texture_partition","probe_path","copy_collision","destination_collision","unique_meta","asset_pair","raw_shader","single_material_asset","uv","texture_pointer","texture_extension","copy_population","request_population","request_extent","source_inventory","stage_receipt","request_sha","editor_scope","editor_population","editor_counts","editor_ordinals","paths"}
        print("GT_P05_SECOND_MATERIAL_IMPORT_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
