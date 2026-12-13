#!/usr/bin/env python3
"""One original scene MeshRenderer->MeshFilter->Mesh and Material joined to
one authenticated export, then fixed-camera Vulkan Editor A/B/A draw.
No game scene, original PC pixels, Android device or player claim.
"""
import argparse,contextlib,json,shutil,re
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_material_import as imp
from scripts import gt_p05_top_weighted_residual_same_export_material as same
from scripts import gt_p05_weighted_same_export_shader_priority as priority
from scripts import gt_verify_original_mesh_export as mesh
from scripts.restore_builtin_shaders import exported_shader_identity
need=imp.need
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-material-import-actual-49105171919.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05TopMeshDrawProbe.cs")
SIZE=192

def previous():
    imp.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49105171919 and r["head"]=="dfa54c80513108d19f090789b2dd011eb4d72726" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"import_receipt")
    need(q["all_imported_identity_and_saved_values_match"] and q["shader_guid_fileid_matches"]==1 and q["shader_errors"]==0 and q["totals"]==dict(identityMatches=3,shaderMatches=3,floats=87,colors=12,uv=9,boundTextures=6,nullTextures=3) and q["source_stage"]["same_export_guid_verified"] and q["source_stage"]["source_scene_slots"]==10721 and q["staged_files_missing_after_editor"]==q["staged_files_changed_by_editor"]==0,"import_scope")
    return q

def dummy_rename(data):
    text=data.decode("utf-8-sig")
    name=exported_shader_identity(text)
    need(bool(name) and "DummyShaderTextExporter" in text,"raw_dummy")
    # Change exactly the original declaration name, retaining the dummy body.
    matches=list(re.finditer(r'(?m)^Shader[ \t]+"([^"\r\n]+)"',text))
    need(len(matches)==1 and matches[0][1]==name,"dummy_declaration")
    m=matches[0];a,b=m.span(1);new="Hidden/GT/P05OriginalDummyControl"
    out=text[:a]+new+text[b:]
    need(exported_shader_identity(out)==new and out[:a]+name+out[a+len(new):]==text,"dummy_rename")
    return out.encode()

def stage(a):
    import UnityPy
    from yaml import YAMLError
    old=previous();captured=[];original=same.audit_target
    def capture(args,cap,prior_raw,groups):
        q=original(args,cap,prior_raw,groups)
        target=same.top.select_target(same.top.previous()["anonymous_priority"][0],groups,cap["names"],cap["source"],prior_raw["anonymous_raw_dummy_shader_priority"])
        selected={k:cap["joins"][k][1] for k,v in cap["shader_of"].items() if v==target}
        need(len(selected)==3 and len(set(selected.values()))==3,"selected_materials")
        captured.append(selected)
        return q
    with patch.object(same,"audit_target",side_effect=capture):s=imp.stage(a)
    need(len(captured)==1 and s["selected_materials"]==3 and s["exact_material_values_replay"] and s["original_shader_name_sha_verified"] and s["same_export_guid_verified"] and s["source_asset_inventory_unchanged"] and s["distinct_texture_guids"]==4,"material_stage")
    selected=captured[0]
    mr=(a.probe/"GTMaterialRequests.json").read_bytes();need(imp.digest(mr)==s["request_sha256"],"material_request")
    req=json.loads(mr);need({(m["fileId"],m["guid"]) for m in req["materials"]}==set(selected.values()),"material_request")
    dep=priority.dep;pins=dep.zip2.manifest(a.checkout)
    paths={o:a.source/o for o in dep.OWNERS};paths.update({o:a.supplemental/o for o in dep.SUPPLEMENTAL})
    trace=json.loads(priority.pixels.bounded_snapshot(a.trace,64*1024**2))
    mt=json.loads(priority.pixels.bounded_snapshot(a.mesh_trace,64*1024**2))
    traced=mesh.trace_meshes(mt,trace["export_instance"],set(paths))
    guids={r["export"]["guid"] for r in traced.values() if r["exportable"] is True and mesh.HEX32.fullmatch(r["export"]["guid"])}
    targets=mesh.index_project(a.project,guids)
    examined=Counter();chosen=None
    for owner in sorted(priority.SCENES):
        path=paths[owner];need(dep.zip2.fingerprint(path)==pins["Raft_Data/"+owner][1:],"owner_pin")
        env=UnityPy.load(str(path));objects=env.file.objects;tables={owner:[x.path for x in env.file.externals]}
        filters={}
        for obj in objects.values():
            if obj.type.name!="MeshFilter":continue
            try:
                t=obj.read_typetree(check_read=False);go=dep.typed_pointer(t["m_GameObject"])
                if go[0]==0 and go[1]>0:filters.setdefault(go[1],[]).append(t)
            except (ValueError,KeyError,TypeError):continue
        for pid,obj in sorted(objects.items()):
            if obj.type.name!="MeshRenderer":continue
            try:
                r=obj.read_typetree(check_read=False)
                if not r.get("m_Enabled") or len(r["m_Materials"])!=1:continue
                mk,_=dep.resolve(owner,dep.typed_pointer(r["m_Materials"][0]),tables)
                if mk not in selected:continue
                examined["selected_single_slot_mesh_renderers"]+=1
                go=dep.typed_pointer(r["m_GameObject"])
                if go[0]!=0 or go[1] not in objects or objects[go[1]].type.name!="GameObject" or len(filters.get(go[1],[]))!=1:continue
                g=objects[go[1]].read_typetree(check_read=False)
                if not g.get("m_IsActive"):continue
                mkey,_=dep.resolve(owner,dep.typed_pointer(filters[go[1]][0]["m_Mesh"]),tables)
                if mkey not in traced or mkey[0] not in paths:continue
                row=traced[mkey]
                if row["exportable"] is not True:continue
                p=row["export"];guid=p["guid"];fid=p["file_id"];asset=targets.get(guid)
                if asset is None or p["type"] not in (2,3) or type(fid) is not int or fid==0:continue
                src=paths[mkey[0]];need(dep.zip2.fingerprint(src)==pins["Raft_Data/"+mkey[0]][1:],"mesh_owner_pin")
                menv=env if mkey[0]==owner else UnityPy.load(str(src))
                mo=menv.file.objects.get(mkey[1])
                if mo is None or mo.type.name!="Mesh":continue
                tree=mo.read_typetree()
                sub=tree["m_SubMeshes"]
                if len(sub)!=1 or sub[0]["topology"]!=0 or not 3<=sub[0]["indexCount"]<=300000 or not 3<=tree["m_VertexData"]["m_VertexCount"]<=100000:continue
                expected=mesh.source_geometry(tree,a.supplemental,pins,set())
                actual=mesh.export_geometry(asset,fid)
                mismatch,_=mesh.compare_geometry(expected,actual)
                examined["geometry_compared"]+=1
                if mismatch:examined["geometry_mismatch"]+=1;continue
                if asset.stat().st_size>128*1024*1024:continue
                need(dep.zip2.fingerprint(src)==pins["Raft_Data/"+mkey[0]][1:],"mesh_owner_changed")
                chosen=(asset,guid,fid,expected,selected[mk]);break
            except (ValueError,KeyError,TypeError,IndexError,OSError,YAMLError):
                examined["candidate_decode_or_join_blocked"]+=1
        need(dep.zip2.fingerprint(path)==pins["Raft_Data/"+owner][1:],"owner_changed")
        if chosen:break
    need(chosen is not None,"no_exact_source_mesh_renderer")
    asset,guid,fid,geo,mat=chosen
    base=priority.full.inventory(a.project)
    added=[]
    for p in (asset,asset.with_suffix(".asset.meta")):
        rel=imp.safe_file(a.project,p);dst=a.probe/rel;need(not dst.exists(),"mesh_copy_collision")
        dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
        need(dst.read_bytes()==p.read_bytes(),"mesh_copy_bytes")
        added.append(dict(path=rel,sha256=imp.digest(dst.read_bytes())))
    shaderpath=req["shaderPath"]
    dummy=dummy_rename((a.project/shaderpath).read_bytes())
    dp=a.probe/"Assets/GTOriginalDummyControl.shader";need(not dp.exists(),"dummy_collision");dp.write_bytes(dummy)
    reqm=[m for m in req["materials"] if (m["fileId"],m["guid"])==mat]
    need(len(reqm)==1,"material_match")
    m=reqm[0]
    request=dict(meshPath=added[0]["path"],meshGuid=guid,meshFileId=fid,vertexCount=geo["vertex_count"],indexCount=geo["submesh_ranges"][0][1],materialPath=m["path"],materialGuid=m["guid"],materialFileId=m["fileId"],shaderPath=shaderpath,shaderGuid=req["shaderGuid"],shaderFileId=req["shaderFileId"],dummyPath="Assets/GTOriginalDummyControl.shader",width=SIZE,height=SIZE,files=req["files"]+added+[dict(path="Assets/GTOriginalDummyControl.shader",sha256=imp.digest(dummy))])
    data=json.dumps(request,sort_keys=True,separators=(",",":")).encode()
    (a.probe/"GTMeshDrawRequest.json").write_bytes(data)
    (a.probe/"Assets/Editor/P05TopMaterialImportProbe.cs").unlink()
    shutil.copyfile(EDITOR,a.probe/"Assets/Editor/P05TopMeshDrawProbe.cs")
    need(priority.full.inventory(a.project)==base,"export_unchanged")
    return dict(status="STAGED_P05_TOP_ORIGINAL_MESH_DRAW",prior_material_import_run=49105171919,same_export_material_and_mesh_trace=True,source_renderer_meshfilter_material_join=True,source_mesh_geometry_exact=True,source_asset_inventory_unchanged=True,selected_original_meshes=1,selected_original_materials=1,original_vertex_count=request["vertexCount"],original_index_count=request["indexCount"],source_submeshes=1,examined=dict(examined),material_stage=s,baseline_dummy_declaration_only_rename=True,request_sha256=imp.digest(data),width=SIZE,height=SIZE,authored_camera_lighting=True,game_scene=False,production=False,game=False,device=False,XAPK=False)

def pixels(data,bg):
    need(len(data)==len(bg)==SIZE*SIZE*4,"readback_extent")
    coverage=[];white=[];magenta=[];chromatic=[]
    for i in range(0,len(data),4):
        c=data[i:i+3];b=bg[i:i+3];hit=max(abs(x-y) for x,y in zip(c,b))>4
        coverage.append(hit);white.append(hit and min(c)>=245)
        magenta.append(hit and c[0]>=245 and c[2]>=245 and c[1]<=20)
        chromatic.append(hit and max(c)-min(c)>=15)
    return coverage,white,magenta,chromatic

def compare(bg,a,b,a2):
    ca,wa,ma,cha=pixels(a,bg);cb,wb,mb,chb=pixels(b,bg);cc,_,_,_=pixels(a2,bg)
    overlap=[x and y for x,y in zip(ca,cb)]
    changed=sum(overlap[i//4] and max(abs(a[i+j]-b[i+j]) for j in range(3))>4 for i in range(0,len(a),4))
    return dict(baseline_covered=sum(ca),restored_covered=sum(cb),overlap_covered=sum(overlap),baseline_white=sum(wa),restored_white=sum(wb),baseline_magenta=sum(ma),restored_magenta=sum(mb),baseline_chromatic=sum(cha),restored_chromatic=sum(chb),overlap_rgb_changed=changed,baseline_repeat_byte_exact=a==a2,baseline_repeat_coverage_exact=ca==cc,baseline_white_to_restored_nonwhite_overlap=sum(x and w and not z for x,w,z in zip(overlap,wa,wb)))

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_ORIGINAL_MESH_DRAW" and s["source_mesh_geometry_exact"] and s["source_renderer_meshfilter_material_join"],"stage_receipt")
    raw=(a.probe/"GTMeshDrawRequest.json").read_bytes();need(imp.digest(raw)==s["request_sha256"],"request_sha")
    req=json.loads(raw);r=json.loads((a.probe/"ProbeResults/gt-mesh-draw.json").read_text())
    need(r["requestSha256"]==s["request_sha256"] and r["unityVersion"]=="2021.3.45f2" and r["softwareVulkan"] and r["linear"] and r["identityMatches"] and r["meshShapeMatches"] and r["complete"] and r["views"]==3 and r["draws"]==12,"editor_receipt")
    rows=[]
    for i in range(3):
        reads=[(a.probe/"ProbeResults"/("view-%d-%s.rgba"%(i,k))).read_bytes() for k in ("clear","a","b","a2")]
        rows.append(dict(view_ordinal=i,**compare(*reads)))
    valid=[x for x in rows if x["overlap_covered"]>=32 and x["baseline_repeat_byte_exact"] and x["baseline_magenta"]==x["restored_magenta"]==0]
    white=[x for x in valid if x["baseline_white_to_restored_nonwhite_overlap"]>=32]
    unchanged=sum((a.probe/f["path"]).is_file() and imp.digest((a.probe/f["path"]).read_bytes())==f["sha256"] for f in req["files"])
    return dict(status="OBSERVED_P05_TOP_ORIGINAL_MESH_DRAW",source_stage=s,unity_version=r["unityVersion"],software_vulkan_editor=True,linux_editor_not_android=True,linear_color=True,original_mesh_material_object_identity_verified=True,views=rows,draw_count=12,valid_overlap_views=len(valid),baseline_white_to_nonwhite_views=len(white),restored_color_change_observed=any(x["overlap_rgb_changed"]>=32 for x in valid),all_staged_files_unchanged=unchanged==len(req["files"]),staged_files_compared=len(req["files"]),original_pc_pixel_equivalence_verified=False,original_texture_payload_equivalence_verified=False,original_game_camera_lighting_verified=False,game_scene=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous()
    bg=bytes([7,11,19,255])*(SIZE*SIZE)
    a=bytearray(bg);b=bytearray(bg);a[:4]=bytes([255,255,255,255]);b[:4]=bytes([33,70,90,255])
    q=compare(bg,a,b,a)
    need(q["baseline_covered"]==q["restored_covered"]==q["overlap_covered"]==q["baseline_white_to_restored_nonwhite_overlap"]==q["overlap_rgb_changed"]==1 and q["baseline_repeat_byte_exact"] and q["restored_chromatic"]==1,"pixel_control")
    need(dummy_rename(b'Shader "Fixture" { // DummyShaderTextExporter\n}').startswith(b'Shader "Hidden/GT/P05OriginalDummyControl"'),"dummy_control")
    print("GT_P05_TOP_MESH_DRAW_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("source","supplemental","checkout","project","trace","mesh-trace","source-report","shape-report","candidate","staged","probe","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.probe.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-mesh-draw-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_MESH_DRAW_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"import_receipt","import_scope","raw_dummy","dummy_declaration","dummy_rename","selected_materials","material_stage","material_request","owner_pin","owner_changed","mesh_owner_pin","mesh_owner_changed","no_exact_source_mesh_renderer","mesh_copy_collision","mesh_copy_bytes","dummy_collision","material_match","export_unchanged","readback_extent","stage_receipt","request_sha","editor_receipt","paths"}
        print("GT_P05_TOP_MESH_DRAW_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
