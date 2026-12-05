"""Stage the same-export exact native texture/material identity join.
The generated source assets, source IDs, GUIDs and raw mip bytes stay private.
The already proved PNG semantics is not a native raw-payload readback.
"""
import argparse,contextlib,hashlib,json,unittest
from pathlib import Path
from collections import Counter,defaultdict
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_texture_closure as textures
from tools.gt_full_b46_native_arrays import original_array_expanded_inputs as expanded
from tools.gt_full_b46_native_arrays import original_array_single_pass_stage as draw
from tools.gt_full_b46_native_arrays.flagged_remaining_draw_stage import verified_remaining_ranges
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from scripts import gt_zip2_payloads as zip2
from scripts.gt_verify_original_mesh_export import source_byte_array
from scripts import gt_verify_original_mesh_export as mesh_geometry
from scripts.compare_exported_mesh_geometry import load_mesh_yaml
from tools.gt_full_b46_native_arrays.flagged_export_mesh_closure import compare_record
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.gt_material_route_values import normalize as normalize_numeric
from tools.gt_full_b46_native_arrays.flagged_export_empty_keyword_repair import keyword_state

def need(ok,code):gate.need(ok,code)
def sha(raw):return hashlib.sha256(raw).hexdigest()

def slot_record(name,pointer,uv,targets):
    fid,guid,kind=pointer
    need(type(name) is str and bool(name) and uv is not None and len(uv)==4,"join_slot")
    if fid==0:
        need(guid==gate.ZERO and kind==0,"join_null_slot")
        i=-1
    else:
        need(kind in (2,3) and (guid,fid) in targets,"join_target_slot")
        i=targets[(guid,fid)]
    return dict(name=name,textureIndex=i,pointerType=kind,uv=list(uv))


def stage_meshes(folder,plan,rt,project,materials,texture_cfg,shader):
    normalized=gate.source_scope(plan["rows"])
    meshkeys={row[2] for row in normalized}
    traced,bad,_=gate.trace_index(rt,{43},meshkeys)
    need(not bad and len(traced)==len(set(traced.values()))==130,"join_mesh_trace")
    paths=probe.file_index(project,{v[0] for v in traced.values()})
    mids={key:i for i,key in enumerate(sorted({tuple(x["material"]) for x in plan["rows"]}))}
    xids={key:i for i,key in enumerate(sorted(meshkeys))}
    used={m["guid"] for m in materials}|{t["guid"] for t in texture_cfg}|{shader["guid"]}
    need(len(used)==66 and not used&{v[0] for v in traced.values()} and len({v[0] for v in traced.values()})==130,"join_mesh_identity")
    result=[]
    for key in sorted(meshkeys):
        i=xids[key];g,fid=traced[key];path,_=paths[g]
        need(path.suffix.lower()==".asset" and fid!=0,"join_mesh_identity")
        raw=native.snapshot(path,16*1024*1024);meta=native.snapshot(path.with_name(path.name+".meta"),4*1024*1024)
        # Existing strict geometry parser proves a standalone typed Mesh43 document.
        read_mesh_geometry(raw,fid)
        (folder/("mesh-%03d.asset"%i)).write_bytes(raw)
        (folder/("mesh-%03d.asset.meta"%i)).write_bytes(meta)
        result.append(dict(index=i,guid=g,fileId=fid,sha256=sha(raw),metaSha256=sha(meta)))
    links=[dict(meshIndex=xids[row[2]],materialIndex=mids[row[3][1:]]) for row in normalized]
    need(len(links)==630 and len({(x["meshIndex"],x["materialIndex"]) for x in links})==130,"join_mesh_links")
    return result,links

def read_mesh_geometry(raw,fid):
    tree=load_mesh_yaml(mesh_geometry.full_mesh_document_body(raw.decode("utf-8-sig"),fid),document_body=True)
    vertex=mesh_geometry.hex_payload(tree["m_VertexData"]["_typelessdata"])
    mesh_geometry.require_inline_export_storage(tree,vertex)
    index=mesh_geometry.hex_payload(tree["m_IndexBuffer"])
    return mesh_geometry.geometry(tree,vertex,index,exported=True),len(vertex),len(index)

def audit_meshes(folder,plan):
    c=Counter();fields=Counter()
    for m in plan["meshes"]:
        name="mesh-%03d.asset"%m["index"];src=folder/name;dst=folder/"mesh-post-text"/name
        need(sha(src.read_bytes())==m["sha256"] and sha(src.with_name(src.name+".meta").read_bytes())==m["metaSha256"],"join_mesh_source")
        try:
            before,vb,ib=read_mesh_geometry(src.read_bytes(),m["fileId"])
            after,vba,iba=read_mesh_geometry(dst.read_bytes(),m["fileId"])
            diff,zeros=compare_record(before,after,mesh_geometry.compare_geometry)
            c.update({"source_vertex_bytes":vb,"source_index_bytes":ib,"actual_vertex_bytes":vba,"actual_index_bytes":iba,"signed_zero_bind_pose_components":zeros,"mesh_meta_exact":int(sha(dst.with_name(dst.name+".meta").read_bytes())==m["metaSha256"])})
            fields.update(diff);c["mesh_geometry_exact" if not diff else "mesh_geometry_drift"]+=1
        except (OSError,KeyError,TypeError,ValueError,OverflowError):
            c["mesh_geometry_unproved"]+=1
    need(c["mesh_geometry_exact"]+c["mesh_geometry_drift"]+c["mesh_geometry_unproved"]==130,"join_mesh_partition")
    return dict(c),dict(fields),c["mesh_geometry_exact"]==c["mesh_meta_exact"]==130 and c["source_vertex_bytes"]==c["actual_vertex_bytes"]==4415200 and c["source_index_bytes"]==c["actual_index_bytes"]==867894

def stage(a,out):
    import UnityPy
    p=a.private.resolve();root=p/"export-input";project=p/"export-project"/"ExportedProject"
    packet=p/"unity-shader-admission";folder=packet/"native-join"
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["private_unity_admission_packet_prepared"] is True and prior["private_shader_candidate_graph_and_material_exact"] is True and prior["source_unchanged"] is True,"join_prior")
    known=zip2.manifest(a.zip2);plan=json.loads((p/"actual-export-plan.json").read_text())
    rels=set(plan["owners"])|set(plan["providers"])
    need(all(zip2.fingerprint(root/r)==(known[r][1],known[r][2]) for r in rels),"join_source_hash")
    w1=json.loads((p/"w1-private.json").read_text());b02=json.loads((p/"texture-private.json").read_text())
    need(w1["export_instance"]==b02["export_instance"],"join_trace_instance")
    keys={tuple(x) for x in plan["texture_targets"]};mats={tuple(x["material"]) for x in plan["rows"]}
    need(len(keys)==49 and len(mats)==16,"join_scope")
    groups=defaultdict(set);rows={};ranges=defaultdict(list)
    for owner,pid in keys:groups[owner].add(pid)
    for owner,pids in sorted(groups.items()):
        env=UnityPy.load(str(root/"Raft_Data"/owner))
        for pid in sorted(pids):
            o=env.file.objects.get(pid);need(o is not None and o.type.name in ("Texture2D","Texture2DArray"),"join_source_class")
            k=(owner,pid);t=o.read_typetree(check_read=False);kind=o.type.name
            rec=expanded.texture_record(t,kind,known)
            if kind=="Texture2DArray":
                _,inline=expanded.arrays.source_record(t,known);cls=187
            else:inline=source_byte_array(t["image data"]);cls=28
            if rec["provider"]:
                rel=rec["provider"];need(rel in plan["providers"],"join_provider")
                ranges[rel].append((k,rec["offset"],rec["bytes"]))
            rows[k]=(cls,rec,inline,draw.texture_config(t,rec,0),t["m_Name"])
        del env
    need(len(rows)==49 and sum(x[0]==28 for x in rows.values())==48,"join_source_scope")
    captures={}
    for rel,rs in ranges.items():
        rec=known[rel];captures.update(verified_remaining_ranges(root/rel,(rec[1],rec[2]),rs))
    traced,kinds=textures.trace_types(b02,{(v[0],*k) for k,v in rows.items()})
    mt,bad,_=gate.trace_index(w1,{21},{(21,*k) for k in mats})
    need(not bad and len(mt)==16 and len(set(mt.values())|set(traced.values()))==65,"join_identity")
    paths=probe.file_index(project,{x[0] for x in mt.values()}|{x[0] for x in traced.values()})
    folder.mkdir(mode=0o700)
    cfg=[];ids={};counts=Counter()
    for i,(key,(cls,rec,inline,q,name)) in enumerate(sorted(rows.items())):
        raw=bytes(captures.pop(key)) if key in captures else inline
        need(len(raw)==rec["bytes"],"join_payload_extent")
        guid,fid=traced[(cls,*key)];kind=kinds[(cls,*key)]
        need(fid==cls*100000 and kind in (2,3) and paths[guid][0].suffix.lower()==".png","join_texture_identity")
        need(type(name) is str and len(name)<=1024,"join_texture_name")
        q.update(index=i,guid=guid,fileId=fid,rawSha=sha(raw),name=name)
        (folder/("texture-%02d.raw"%i)).write_bytes(raw);cfg.append(q);ids[(guid,fid)]=i
        counts["source_bytes"]+=len(raw);counts["source_mip_extents"]+=q["mips"]*q["depth"]
    need(not captures and counts=={"source_bytes":128102208,"source_mip_extents":566},"join_payload_scope")
    materials=[];linked=set()
    for i,k in enumerate(sorted(mats)):
        guid,fid=mt[(21,*k)];path,_=paths[guid]
        need(path.suffix.lower()==".mat" and fid==2100000,"join_material_identity")
        tree=strict_mapping(probe.document(path,fid,21))
        need(set(tree)=={"Material"},"join_material_root")
        raw=native.snapshot(path,16*1024*1024);meta=native.snapshot(path.with_name(path.name+".meta"),4*1024*1024)
        slots=[]
        for name,(ptr,uv) in sorted(normalize_texenvs(tree["Material"]["m_SavedProperties"]["m_TexEnvs"],exported=True).items()):
            s=slot_record(name,ptr,uv,ids);slots.append(s)
            if s["textureIndex"]>=0:linked.add(s["textureIndex"]);counts["nonnull_slots"]+=1
            else:counts["null_slots"]+=1
        (folder/("material-%02d.mat"%i)).write_bytes(raw)
        (folder/("material-%02d.mat.meta"%i)).write_bytes(meta)
        _,_,valid,invalid=keyword_state(tree["Material"])
        need(not valid,"join_material_slot_scope")
        materials.append(dict(index=i,guid=guid,fileId=fid,sha256=sha(raw),metaSha256=sha(meta),slots=slots,valid=sorted(valid),invalid=sorted(invalid)))
    need(sum(len(m["invalid"]) for m in materials)==16,"join_material_slot_scope")
    need(len(linked)==49 and counts["nonnull_slots"]==64 and counts["null_slots"]==32,"join_material_slot_scope")
    shader=json.loads((packet/"compile-plan.json").read_text())["shaders"][0]
    need(shader["fileId"]==4800000 and sha((packet/"00.shader").read_bytes())==shader["sha256"] and sha((packet/"00.shader.meta").read_bytes())==shader["metaSha256"],"join_shader_identity")
    rt=json.loads((p/"renderer-private.json").read_text())
    need(rt["export_instance"]==w1["export_instance"] and prior["all_actual_export_mesh_geometry_exact"] is True and prior["all_native_graphs_exact"] is True,"join_mesh_prior")
    meshes,links=stage_meshes(folder,plan,rt,project,materials,cfg,shader)
    (folder/"texture-join-plan.json").write_text(json.dumps(dict(schema=1,shader=shader,textures=cfg,materials=materials,meshes=meshes,links=links)),encoding="utf-8")
    need(all(zip2.fingerprint(root/r)==(known[r][1],known[r][2]) for r in rels),"join_source_hash")
    out.update(status="STAGED_FLAGGED_SAME_EXPORT_NATIVE_TEXTURE_JOIN",phase="complete",source_unchanged=True,texture_count=49,material_count=16,mesh_count=130,link_count=630,**counts)


def classify_maps(before,after):
    shared=before.keys()&after.keys()
    exact=sum(before[k]==after[k] for k in shared)
    return dict(expected=len(before),observed=len(after),exact=exact,missing=len(before.keys()-after.keys()),extra=len(after.keys()-before.keys()),drift=len(shared)-exact)

def read_material(path,fid):
    tree=strict_mapping(probe.document(path,fid,21))
    need(set(tree)=={"Material"} and type(tree["Material"]) is dict,"join_material_root")
    return tree["Material"]

def post_text_audit(folder,plan,r,subfolder="post-text"):
    counts=Counter();keys=("m_Floats","m_Colors","m_Ints")
    for m in plan["materials"]:
        name="material-%02d.mat"%m["index"]
        source=folder/name;actual=folder/subfolder/name
        try:
            b=read_material(source,m["fileId"]);a=read_material(actual,m["fileId"])
            counts["typed_documents"]+=1
            counts["meta_exact"]+=int(sha(actual.with_name(actual.name+".meta").read_bytes())==m["metaSha256"])
        except (OSError,KeyError,TypeError,ValueError,OverflowError):
            counts["documents_unproved"]+=1;continue
        try:
            bn=normalize_numeric(b,exported=True);an=normalize_numeric(a,exported=True)
            exact=True
            for key,kind in zip(keys,("float","color","int")):
                result=classify_maps(bn[key],an[key])
                counts.update({kind+"_"+k:v for k,v in result.items()})
                exact &= not (result["missing"] or result["extra"] or result["drift"])
            counts["numeric_materials_exact"]+=int(exact)
        except (KeyError,TypeError,ValueError,OverflowError):counts["numeric_unproved"]+=1
        try:
            _,_,bv,bi=keyword_state(b);_,_,av,ai=keyword_state(a)
            counts.update({"source_valid":len(bv),"actual_valid":len(av),"source_invalid":len(bi),"actual_invalid":len(ai),"valid_exact_materials":int(bv==av),"invalid_exact_materials":int(bi==ai),"keyword_materials_exact":int((bv,bi)==(av,ai)),"invalid_extra":len(ai-bi),"invalid_missing":len(bi-ai),"invalid_retained":len(bi&ai)})
        except (KeyError,TypeError,ValueError):counts["keyword_unproved"]+=1
        try:
            bs=normalize_texenvs(b["m_SavedProperties"]["m_TexEnvs"],exported=True);az=normalize_texenvs(a["m_SavedProperties"]["m_TexEnvs"],exported=True)
            counts["texenv_expected"]+=len(bs);counts["texenv_observed"]+=len(az)
            counts["texenv_missing"]+=len(bs.keys()-az.keys());counts["texenv_extra"]+=len(az.keys()-bs.keys())
            for n in bs.keys()&az.keys():
                ptr,uv=bs[n];fid,guid,kind=ptr
                want=(fid,guid,2) if fid else (0,gate.ZERO,0)
                ap,au=az[n]
                if ap==want and probe.uv_equal(uv,au):counts["texenv_exact"]+=1
                else:counts["texenv_drift"]+=1
            counts["texenv_materials_exact"]+=int(bs.keys()==az.keys() and all(az[n][0]==((bs[n][0][0],bs[n][0][1],2) if bs[n][0][0] else (0,gate.ZERO,0)) and probe.uv_equal(bs[n][1],az[n][1]) for n in bs))
        except (KeyError,TypeError,ValueError,OverflowError):counts["texenv_unproved"]+=1
    exact=(counts["typed_documents"]==counts["meta_exact"]==counts["numeric_materials_exact"]==counts["keyword_materials_exact"]==counts["texenv_materials_exact"]==16 and counts["float_expected"]==counts["float_exact"]==736 and counts["color_expected"]==counts["color_exact"]==116 and counts["int_expected"]==counts["int_exact"]==0 and counts["source_valid"]==counts["actual_valid"]==0 and counts["source_invalid"]==counts["actual_invalid"]==16 and counts["texenv_expected"]==counts["texenv_exact"]==96)
    return dict(counts),exact


def classify_keyword_sets(valid,invalid,observed_valid,observed_invalid,enabled,shader_space):
    extra=observed_invalid-invalid;missing=invalid-observed_invalid
    return dict(valid_exact=int(valid==observed_valid),enabled_exact=int(valid==enabled),invalid_exact=int(invalid==observed_invalid),invalid_extra=len(extra),invalid_missing=len(missing),invalid_retained=len(invalid&observed_invalid),extra_declared_by_shader=len(extra&shader_space),extra_not_declared_by_shader=len(extra-shader_space),extra_enabled=len(extra&enabled))

def keyword_probe(folder,plan,run_id,name):
    p=json.loads((folder/name).read_text());need(p["runId"]==run_id and len(p["rows"])==16,"join_editor_guard")
    def strings(x):
        need(type(x) is list and all(type(v) is str and v for v in x) and len(set(x))==len(x),"join_editor_counts")
        return set(x)
    space=strings(p["shaderSpace"]);c=Counter()
    for i,(m,row) in enumerate(zip(plan["materials"],p["rows"])):
        need(m["index"]==row["index"]==i and type(row["available"]) is bool,"join_editor_counts")
        if not row["available"]:c["unavailable"]+=1;continue
        c["available"]+=1
        c.update(classify_keyword_sets(strings(m["valid"]),strings(m["invalid"]),strings(row["valid"]),strings(row["invalid"]),strings(row["enabled"]),space))
    return dict(c)

def audit(a,out):
    staged=json.loads(a.receipt.read_text());need(staged["phase"]=="complete" and staged["source_unchanged"] is True and staged["texture_count"]==49 and staged["material_count"]==16,"join_stage")
    folder=a.private/"native-join"
    plan=json.loads((folder/"texture-join-plan.json").read_text())
    r=json.loads((a.private/"native-texture-join-result.json").read_text())
    need(r["runId"]==a.run_id and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] is True and r["vulkan"] is True,"join_editor_guard")
    # All published fields are authored fixed counters, flags and phase enums.
    for k in ("textureAssets","textureReadbacks","textureBytes","mipExtents","samplerReadbacks","textureIdentityReadbacks","materialAssets","materialIdentityReadbacks","materialShaderMatches","materialNonnullMatches","materialNullMatches","materialUvMatches","materialSerializedUnchanged","materialMetaUnchanged","sourceType2","sourceType3","canonicalType2","canonicalType3","canonicalTypeDrift","canaryExact","baselineNull","baselineWrong","baselineSerializedExact","baselineSerializedNull","baselineSerializedWrong","baselineSerializedUnavailable","repairPatchedSlots","repairMaterialAssets","repairMaterialIdentity","repairShaderMatches","repairNonnullMatches","repairNullMatches","repairUvMatches","repairMetaMatches","freshPathsVerified","repairInputsWritten","repairImportsObserved","postTextDocuments","postTextIdentity","postTextShader","postTextMeta","postTextNonnull","postTextNull","postTextUv","keywordRepairEligible","keywordRepairWrites","keywordRepairDocuments","keywordRepairIdentity","keywordRepairShader","keywordRepairMeta","keywordRepairNonnull","keywordRepairNull","keywordRepairUv","meshInputsWritten","meshIdentityReadbacks","meshMetaMatches","meshTextDocuments","meshTextIdentity","meshTextMeta","linkCanaryCreated","linkCanaryReopened","linkCanaryMeshExact","linkCanaryMaterialExact","linkCanaryShaderExact","finalMaterialIdentity","finalMaterialShader","finalMaterialMeta","finalMaterialNonnull","finalMaterialNull","finalMaterialUv"):
        need(type(r[k]) is int and r[k]>=0,"join_editor_counts");out[k]=r[k]
    need(r["phase"] in ("guard","shader","create_native","rejoin_identity","readback","reference_canary","candidate","candidate_fresh_paths","candidate_write","candidate_stop_editing","candidate_refresh","candidate_readback","post_text_serialize","post_text_reimport","post_text_readback","keyword_restore_write","keyword_restore_serialize","keyword_restore_reimport","keyword_restore_readback","mesh_stage","mesh_import","mesh_serialize","mesh_readback","link_canary_save","link_canary_reopen","mesh_final_materials","complete"),"join_editor_phase")
    out["editor_phase"]=r["phase"]
    out["shader_identity_verified"]=r["shaderIdentity"] is True
    out["editor_source_packet_unchanged"]=r["sourcePacketUnchanged"] is True
    need(r["failureCategory"] in ("none","io","access","contract","argument","other"),"join_editor_phase");out["failure_category"]=r["failureCategory"]
    need(sha((folder/"texture-join-plan.json").read_bytes())==r["planSha"] and all(sha((folder/("texture-%02d.raw"%q["index"])).read_bytes())==q["rawSha"] for q in plan["textures"]),"join_source_packet")
    unchanged=all(sha((folder/("material-%02d.mat"%m["index"])).read_bytes())==m["sha256"] and sha((folder/("material-%02d.mat.meta"%m["index"])).read_bytes())==m["metaSha256"] for m in plan["materials"])
    need(unchanged,"join_source_packet");out["source_packet_unchanged"]=unchanged
    full=(r["nativeReadbackCompleted"] is True and r["textureAssets"]==r["textureReadbacks"]==r["textureIdentityReadbacks"]==r["samplerReadbacks"]==49 and r["textureBytes"]==128102208 and r["mipExtents"]==566 and unchanged)
    edges=(r["materialAssets"]==r["materialIdentityReadbacks"]==r["materialShaderMatches"]==r["materialSerializedUnchanged"]==r["materialMetaUnchanged"]==16 and r["materialNonnullMatches"]==64 and r["materialNullMatches"]==32 and r["materialUvMatches"]==96)
    for k in ("canaryComplete","repairAttempted","repairInputOnlyTypeChanged"):
        need(type(r[k]) is bool,"join_editor_counts");out[k]=r[k]
    if r["canaryComplete"]:
        need(r["canaryExact"]==64 and r["sourceType2"]+r["sourceType3"]==64 and r["canonicalType2"]+r["canonicalType3"]==64 and 0<=r["canonicalTypeDrift"]<=64,"join_editor_counts")
    if r["phase"]=="complete":
        need(r["canaryComplete"] and r["sourceType3"]==r["canonicalType2"]==r["canonicalTypeDrift"]==64 and r["freshPathsVerified"]==r["repairInputsWritten"]==r["repairImportsObserved"]==16,"join_editor_counts")
    if r["repairAttempted"]:
        need(r["repairInputOnlyTypeChanged"] and r["repairPatchedSlots"]==r["canonicalTypeDrift"] and r["repairPatchedSlots"]>0,"join_editor_counts")
    repaired=(full and r["candidateLinked"] is True and r["freshPathsVerified"]==r["repairInputsWritten"]==r["repairImportsObserved"]==16 and r["repairAttempted"] and r["repairInputOnlyTypeChanged"] and r["repairMaterialAssets"]==r["repairMaterialIdentity"]==r["repairShaderMatches"]==r["repairMetaMatches"]==16 and r["repairNonnullMatches"]==64 and r["repairNullMatches"]==32 and r["repairUvMatches"]==96)
    post_exact=False
    if r["postTextComplete"] is True:
        need(r["postTextDocuments"]==16,"join_editor_counts")
        counts,semantic_exact=post_text_audit(folder,plan,r);out["post_text_counts"]=counts
        post_exact=(semantic_exact and repaired and r["phase"]=="complete" and r["sourcePacketUnchanged"] is True and r["postTextIdentity"]==r["postTextShader"]==r["postTextMeta"]==16 and r["postTextNonnull"]==64 and r["postTextNull"]==32 and r["postTextUv"]==96)
    for flag,name in (("keywordProbeBefore","keyword-before-text.json"),("keywordProbeAfter","keyword-after-text.json")):
        if r[flag] is True:out[flag]=keyword_probe(folder,plan,a.run_id,name)
    repaired_keywords=False
    if r["keywordRepairComplete"] is True:
        need(r["keywordRepairDocuments"]==16 and r["keywordRepairEligible"]==r["keywordRepairWrites"]>0,"join_editor_counts")
        kc,ke=post_text_audit(folder,plan,r,"keyword-repair-text");out["keyword_repair_text_counts"]=kc
        kp=keyword_probe(folder,plan,a.run_id,"keyword-repair-state.json");out["keyword_repair_editor_counts"]=kp
        repaired_keywords=(ke and kp.get("available")==kp.get("valid_exact")==kp.get("enabled_exact")==kp.get("invalid_exact")==16 and repaired and r["phase"]=="complete" and r["sourcePacketUnchanged"] is True and r["keywordRepairIdentity"]==r["keywordRepairShader"]==r["keywordRepairMeta"]==16 and r["keywordRepairNonnull"]==64 and r["keywordRepairNull"]==32 and r["keywordRepairUv"]==96)
    need(len(plan["meshes"])==130 and len(plan["links"])==630 and all(sha((folder/("mesh-%03d.asset"%m["index"])).read_bytes())==m["sha256"] and sha((folder/("mesh-%03d.asset.meta"%m["index"])).read_bytes())==m["metaSha256"] for m in plan["meshes"]),"join_mesh_source")
    geometry_exact=False;link_exact=False;final_exact=False
    if r["meshAdmissionComplete"] is True:
        mc,fields,geometry_exact=audit_meshes(folder,plan);out["mesh_counts"]=mc;out["mesh_field_drift_counts"]=fields
        geometry_exact=geometry_exact and r["meshInputsWritten"]==r["meshIdentityReadbacks"]==r["meshMetaMatches"]==r["meshTextDocuments"]==r["meshTextIdentity"]==r["meshTextMeta"]==130
    if r["linkCanaryComplete"] is True:
        link_exact=r["linkCanaryCreated"]==r["linkCanaryReopened"]==r["linkCanaryMeshExact"]==r["linkCanaryMaterialExact"]==r["linkCanaryShaderExact"]==630
    if r["finalMaterialComplete"] is True:
        fc,fe=post_text_audit(folder,plan,r,"mesh-final-materials");out["final_material_counts"]=fc
        fk=keyword_probe(folder,plan,a.run_id,"mesh-final-keywords.json");out["final_keyword_counts"]=fk
        final_exact=fe and fk.get("available")==fk.get("valid_exact")==fk.get("enabled_exact")==fk.get("invalid_exact")==16 and r["finalMaterialIdentity"]==r["finalMaterialShader"]==r["finalMaterialMeta"]==16 and r["finalMaterialNonnull"]==64 and r["finalMaterialNull"]==32 and r["finalMaterialUv"]==96
    out.update(status="OBSERVED_FLAGGED_GENUINE_MESH_MATERIAL_ADMISSION",phase="complete",native_raw_mip_chain_and_sampler_exact=full,prior_baseline_replayed=False,private_type_only_candidate_links_exact=repaired,private_invalid_keyword_repair_exact=repaired_keywords,full_post_import_saved_numeric_and_keyword_gate_verified=post_exact or repaired_keywords,actual_mesh_geometry_exact=geometry_exact,authored_prefab_reference_canary_exact=link_exact,final_material_closure_exact=final_exact,scoped_admission_exact=geometry_exact and link_exact and final_exact and repaired_keywords and r["phase"]=="complete" and r["sourcePacketUnchanged"] is True,source_renderer_identity_or_scene_import_verified=False,isolated_unity_project=True,original_engine_route_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_keyword_delta(self):
        c=classify_keyword_sets(set(),{"ORIGINAL"},{"ACTIVE"},{"OLD","NEW"},{"ACTIVE"},{"NEW"})
        self.assertEqual((c["invalid_missing"],c["invalid_extra"],c["extra_declared_by_shader"],c["extra_not_declared_by_shader"],c["valid_exact"],c["enabled_exact"]),(1,2,1,1,0,0))
    def test_classify_saved_rows(self):
        self.assertEqual(classify_maps({"a":1,"b":2,"c":3},{"a":1,"b":9,"d":4}),dict(expected=3,observed=3,exact=1,missing=1,extra=1,drift=1))
        self.assertEqual(classify_maps({},{}),dict(expected=0,observed=0,exact=0,missing=0,extra=0,drift=0))
    def test_pointer_type_preserved(self):
        g="1"*32;targets={(g,2800000):4}
        for k in (2,3):self.assertEqual(slot_record("a",(2800000,g,k),(1,1,0,0),targets)["pointerType"],k)
        self.assertEqual(slot_record("a",(0,gate.ZERO,0),(1,1,0,0),{})["pointerType"],0)
        with self.assertRaises(ValueError):slot_record("a",(2800000,g,1),(1,1,0,0),targets)
    def test_exact_slots(self):
        g="1"*32;self.assertEqual(slot_record("a",(2800000,g,3),(1,1,0,0),{(g,2800000):4})["textureIndex"],4)
        self.assertEqual(slot_record("a",(0,gate.ZERO,0),(1,1,0,0),{})["textureIndex"],-1)
        with self.assertRaises(ValueError):slot_record("a",(2800000,g,3),(1,1,0,0),{})
        with self.assertRaises(ValueError):slot_record("a",(0,g,3),(1,1,0,0),{})
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--zip2",type=Path);p.add_argument("--run-id")
    a=p.parse_args();out=dict(status="INCONCLUSIVE_FLAGGED_NATIVE_TEXTURE_JOIN",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/("native-join-"+a.mode+".log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            {"stage":stage,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and isinstance(ex.args[0],str) and ex.args[0] in {"join_prior","join_source_hash","join_trace_instance","join_scope","join_source_class","join_provider","join_source_scope","join_identity","join_payload_extent","join_texture_identity","join_texture_name","join_payload_scope","join_material_identity","join_material_root","join_material_slot_scope","join_shader_identity","join_stage","join_editor_guard","join_editor_counts","join_editor_phase","join_source_packet","join_slot","join_null_slot","join_target_slot"}:out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_NATIVE_TEXTURE_JOIN "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
