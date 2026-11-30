"""Bounded source-authenticated 124 Texture2D native install in disposable Unity.
Only aggregate counts leave CI. The original export and its .meta files are
read-only; no player, original code, or Android production deployment.
"""
import argparse
from collections import Counter,defaultdict
import json,math,re,struct,shutil
from pathlib import Path
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_engine_cohort_payload import mip_census as mip

STATUS="OBSERVED_FULL_NATIVE_TEXTURE2D_COHORT_INSTALL"
CLASSES=base.CLASSES
N=124
M=41
SOURCE_BYTES=232262504
SOURCE_MIPS=1378
need=base.need
digest=base.digest
dump=base.dump

def history():
    p=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46373184965.json").read_text())
    need(p["run"]==46373184965 and p["head"]=="5c36fb1345525a719bf3fde6c68c152f7fe1cf13" and p["artifact_digest_independently_verified"] is True
        and p["status"]==base.LINK_STATUS and p["original_material_pointer_conversion_verified"] is True
        and p["native_gpu_exact_samples"]==1407 and p["saved_pointer_expected_counts"]==[3,0,3,3]
        and p["runtime_pointer_expected_counts"]==[3,0,3,3],"prior_exact_material_link")
    base.prior();base.transaction_prior();base.saved_native_prior()

def patch_many(raw,guids):
    need(len(guids)==len(set(guids)) and len(guids)>0,"material_target_uniqueness")
    fixed=raw
    for g in guids:fixed=base.patch_texture_pointer(fixed,g,2800000)
    need(len(fixed)==len(raw) and sum(a!=b for a,b in zip(raw,fixed,strict=True))==len(guids),"material_exact_byte_count")
    return fixed

def signed_uv(uv):
    need(uv is not None and len(uv)==4 and all(type(x) in (float,int) and math.isfinite(x) for x in uv),"source_uv")
    return [base.signed_binary32_transport(struct.unpack("<I",struct.pack("<f",x))[0]) for x in uv]

def validate_plan(cfg):
    items=cfg["items"];materials=cfg["materials"]
    need(len(items)==N and [x["label"] for x in items]==["t%03d"%i for i in range(N)],"texture_population")
    need(len({x["guid"] for x in items})==len({x["asset_path"] for x in items})==N,"texture_target_alias")
    need(Counter(x["route_class"] for x in items)==dict(bc1_color=29,bc3_color=54,bc3_normal=41),"route_population")
    need(sum(x["source_bytes"] for x in items)==SOURCE_BYTES and sum(x["mips"] for x in items)==SOURCE_MIPS,"source_extent_population")
    by_guid={x["guid"]:x for x in items}
    need(len(materials)==M and [x["label"] for x in materials]==["m%03d"%i for i in range(M)]
         and len({x["guid"] for x in materials})==M and sum(x["graph_count"] for x in materials)==855,"material_population")
    counts=Counter();refs=[]
    for mat in materials:
        slots=mat["slots"];need(len(slots)==6 and len({x["name"] for x in slots})==6,"material_slot_shape")
        need(mat["patch_count"]==sum(s["cls"]==28 for s in slots),"material_patch_count")
        for s in slots:
            counts[s["cls"]]+=1
            need(len(s["uv_bits"])==4,"uv_population")
            if s["cls"]==28:
                x=by_guid[s["guid"]]
                need(s["file_id"]==2800000 and s["target_path"]==x["asset_path"],"material_target_join")
                refs.append(s["guid"])
            elif s["cls"]==187:
                need(s["file_id"]==18700000 and s["target_path"]=="","array_outside_scope")
            else:need(s["cls"]==0 and s["file_id"]==0 and s["guid"]=="" and s["target_path"]=="","null_slot_shape")
    need(counts=={0:108,28:124,187:14} and len(refs)==len(set(refs))==N and set(refs)==set(by_guid),"material_edge_population")

def stage(a,out):
    from tools.gt_top_engine_cohort_payload import audit as payload
    from tools.gt_top_engine_projected_cohort import audit as cohort
    from tools.gt_top_engine_export_transaction import audit as tx
    from tools.gt_top_original_renderer import probe as graph
    from tools.gt_top_resource_closure import probe as resources,prestage
    from scripts import gt_particle108_source_pixel_parity as pixels
    from scripts.gt_particle108_local_texture_document import strict_mapping
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    history();payload.history()
    need(not a.unity_project.exists() and not a.private.exists(),"fresh_private_stage")
    need(shutil.disk_usage(a.unity_project.parent).free>=3*1024**3,"private_stage_disk")
    plan=json.loads(a.plan.read_text());rp=json.loads(a.resource_plan.read_text());shader=tuple(plan["shader"])
    source,objects,weights,freq=payload.source_population(a,shader)
    need(rp["schema"]==1 and tuple(rp["shader"])==shader and len(rp["items"])==125 and
         {(tuple(x["key"]),x["cls"]) for x in rp["items"]}==set(objects.items()),"prepared_population")
    w,b,r=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    need(w["schema_version"]==b["schema_version"]==r["schema_version"]==1 and graph.GUID.fullmatch(w["export_instance"]) and
         w["export_instance"]==b["export_instance"]==r["export_instance"],"same_export_instance")
    mt=graph.trace_map(w,{21,48});rr=graph.trace_map(r,{23,33,43});trace=graph.trace_map(b,set(prestage.TYPES.values()))
    sg=graph.native_key(mt[(48,*shader)]);need(sg[1]==4800000 and mt[(48,*shader)][2]=="3","shader_trace_identity")
    candidates,_=graph.source_candidates(a.original,shader,mt,rr)
    graphs,mats,_=tx.exact_graphs(a.project,candidates,sg[0])
    safe,resource_hashes=cohort.census(a,candidates,graphs,mats,b)
    need(safe["all_cohort_material_values_exact"] and safe["all_cohort_saved_texenv_edges_exact"] and
         safe["unique_typed_texture_edge_identities"]==125 and safe["source_texture_target_alias_conflicts"]==0 and
         safe["physical_target_classifications"]=={"array_grid_incomplete":1,"texture2d_importer_identity":124},"cohort_join")
    mat_hashes=tx.file_snapshot(a.project,graphs)
    out.update(phase="collect_authenticated_ranges",exact_graphs=855,exact_materials=41)
    rows=[];requests=defaultdict(list);trees={};pins=pixels.authenticated_provider_pins(a.manifest)
    for key,cls in sorted(objects.items()):
        if cls!=28:continue
        obj=source.obj(key,"Texture2D");t=obj.read_typetree(check_read=False);tex=obj.read()
        label=base.route(t.get("m_TextureFormat"),t.get("m_LightmapFormat"),t.get("m_ColorSpace"))
        fmt=t["m_TextureFormat"];w,h,n=t["m_Width"],t["m_Height"],t["m_MipCount"]
        need(label in CLASSES and n>=2 and max(w,h)<=base.LIMIT and t.get("m_TextureDimension")==2 and
             t.get("m_ImageCount")==1 and t.get("m_MipsStripped",0) in (None,0),"source_texture_descriptor")
        layout=mip.layout(w,h,n,fmt);name=prestage.stream_extent(t);sd=t["m_StreamData"];raw=tex.m_StreamData
        need(name is not None and name in pins and raw.path==sd["path"] and raw.offset==sd["offset"] and raw.size==sd["size"] and
             len(tex.image_data)==0 and raw.size==t["m_CompleteImageSize"]==sum(x[3] for x in layout) and
             raw.offset>=0 and raw.offset+raw.size<=pins[name][0],"source_stream_descriptor")
        ptr=trace[(28,*key)];exp=graph.native_key(ptr)
        need(exp[1]==2800000 and ptr[2]=="3","original_texture_export_anchor")
        i=len(rows);token="t%03d"%i
        rows.append((token,key,exp,t,label,raw.size))
        requests[name].append((token,raw.offset,raw.size))
    need(len(rows)==N and sum(x[5] for x in rows)==SOURCE_BYTES and sum(x[3]["m_MipCount"] for x in rows)==SOURCE_MIPS,"source_extent_population")
    targets=resources.file_index(a.project,{x[2][0] for x in rows}|{x[0] for x in mats.values()}|{sg[0]})
    a.private.mkdir(mode=0o700);assets=a.unity_project/"Assets";assets.mkdir(parents=True)
    here=Path(__file__).parent;old=here.parent/"gt_top_engine_mip_import"
    (assets/"Editor").mkdir()
    text=(old/"MipImportValidation.cs").read_text()
    marker="public static class MipImportValidation {"
    need(text.count(marker)==1,"shared_editor_anchor")
    (assets/"Editor/MipImportValidation.cs").write_text(text.replace(marker,"public static partial class MipImportValidation {"))
    (assets/"Editor/MipCohortValidation.cs").write_bytes((here/"MipCohortValidation.cs").read_bytes())
    (assets/"MipRead.compute").write_bytes((old/"MipRead.compute").read_bytes())
    for rel,data in {"Packages/manifest.json":b'{"dependencies":{}}\n',
        "ProjectSettings/ProjectVersion.txt":b"m_EditorVersion: 2021.3.45f2\n",
        "ProjectSettings/ProjectSettings.asset":b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTNativeCohort\n  m_ActiveColorSpace: 1\n"}.items():
        f=a.unity_project/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
    cfg=dict(run_id=a.run_id,items=[],materials=[],calibration=[])
    for i,(fmt,srgb) in enumerate(((10,False),(12,True))):
        raw,row=base.calibration(fmt,srgb);name="cal%d.raw"%i
        row.update(raw_file=name,raw_sha256=digest(raw),material_link_enabled=False)
        (a.private/name).write_bytes(raw);cfg["calibration"].append(row)
    out.update(phase="capture_authenticated_provider",texture_routes=dict(Counter(x[4] for x in rows)),
               source_bytes=SOURCE_BYTES,source_mips=SOURCE_MIPS)
    providers=0
    for name,ranges in requests.items():
        directory=source.stream(name)
        captured=mip.capture(directory/name,pins[name],ranges)
        providers+=1
        for token,_,_ in ranges:
            raw=captured.pop(token);(a.private/(token+".raw")).write_bytes(raw)
    out.update(phase="stage_exact_native_plans",authenticated_providers=providers)
    by_source={}
    for token,key,(guid,fid),t,label,size in rows:
        path,_=targets[guid]
        need(path.suffix.lower()==".png" and not path.is_symlink() and path.with_name(path.name+".meta").is_file(),"original_png_identity")
        raw=(a.private/(token+".raw")).read_bytes()
        need(len(raw)==size and type(t.get("m_IsReadable")) in (bool,int),"raw_chain_or_readability")
        w,h,n,fmt=t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"]
        name=t["m_Name"];need(type(name) is str,"source_texture_name")
        item=dict(label=token,route_class=label,format=fmt,srgb=t["m_ColorSpace"]==1,width=w,height=h,mips=n,
            raw_file=token+".raw",raw_sha256=digest(raw),source_bytes=size,asset_path="Assets/GTNative/"+token+"/"+path.with_suffix(".asset").name,
            guid=guid,file_id=fid,levels=base.reference(raw,w,h,n,fmt),source_sampler=base.source_sampler(t),
            source_name=name,source_readable=bool(t["m_IsReadable"]),material_link_enabled=False)
        cfg["items"].append(item);by_source[key]=item
    def blob(path,token,asset_path,guid,fid,fixed=None):
        original=path.read_bytes();meta=path.with_name(path.name+".meta").read_bytes()
        data=original if fixed is None else fixed
        need(0<len(original)<=16*1024*1024 and 0<len(meta)<=256*1024,"asset_blob_extent")
        for suff,value in ((".bytes",data),(".meta.bytes",meta),(".original.bytes",original)):
            (a.private/(token+suff)).write_bytes(value)
        return dict(asset_path=asset_path,blob=token+".bytes",meta_blob=token+".meta.bytes",sha256=digest(data),
                    meta_sha256=digest(meta),original_blob=token+".original.bytes",original_sha256=digest(original),guid=guid,file_id=fid)
    sp=targets[sg[0]][0];need(sp.suffix.lower()==".shader" and b"DummyShaderTextExporter" in sp.read_bytes(),"dummy_shader_context")
    cfg["shader"]=blob(sp,"shader","Assets/GTLink/Shader/"+sp.name,sg[0],sg[1])
    out.update(phase="stage_41_materials")
    for i,(matkey,dest) in enumerate(sorted(mats.items())):
        token="m%03d"%i;path=targets[dest[0]][0]
        need(path.suffix.lower()==".mat" and dest[1]==2100000,"original_material_anchor")
        original=source.obj(matkey,"Material").read_typetree(check_read=False)
        before=normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"])
        body=resources.document(path,dest[1],21);actual=strict_mapping(body)["Material"]
        after=normalize_texenvs(actual["m_SavedProperties"]["m_TexEnvs"],exported=True)
        slots=[];guids=[]
        for name in sorted(before):
            status,edge=cohort.slot(before[name],after[name],matkey[0],dest[0],source,trace)
            need(status in ("null_exact","typed_exact"),"source_material_edge")
            slot=dict(name=name,uv_bits=signed_uv(before[name][1]),guid="",file_id=0,cls=0,target_path="")
            if edge is not None:
                src,exp,kind,cls=edge;need(kind==3,"source_pointer_type")
                slot.update(guid=exp[0],file_id=exp[1],cls=cls)
                if cls==28:
                    item=by_source[src];need(exp==(item["guid"],item["file_id"]),"material_target_join")
                    slot["target_path"]=item["asset_path"];guids.append(exp[0])
                else:need(cls==187 and exp[1]==18700000,"array_outside_scope")
            slots.append(slot)
        fixed=patch_many(path.read_bytes(),guids) if guids else path.read_bytes()
        row=blob(path,token,"Assets/GTLink/Materials/"+token+"/"+path.name,dest[0],dest[1],fixed)
        row.update(label=token,graph_count=freq[matkey],slots=slots,patch_count=len(guids),shader_guid=sg[0],shader_file_id=sg[1])
        cfg["materials"].append(row)
    validate_plan(cfg)
    need(all(tx.sha_file(p)==s for p,s in resource_hashes.items()) and tx.file_snapshot(a.project,graphs)==mat_hashes,"original_export_unchanged")
    dump(a.private/"input.json",cfg)
    out.update(status="PREPARED_ONLY",phase="complete",planned_native_assets=N,planned_materials=M,planned_pointer_edits=N,
               exact_null_slots=108,excluded_array_slots=14,original_export_files_unchanged=True,
               source_assets_outside_unity_until_private_guard=True,original_source_readability_policy_recorded=True)

def verify_file(project,priv,x,t):
    p=project/x["asset_path"];mp=p.with_name(p.name+".meta")
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=64*1024*1024 and mp.is_file() and not mp.is_symlink()
         and 0<mp.stat().st_size<=256*1024,"native_files_present")
    raw=p.read_bytes();meta=mp.read_bytes()
    need(digest(raw)==t["asset_sha256"] and digest(meta)==t["meta_sha256"],"native_file_digest")
    text=meta.decode("utf-8-sig")
    need(re.findall(r"(?m)^guid: ([0-9a-f]{32})\r?$",text)==[x["guid"]] and
         len(re.findall(r"(?m)^NativeFormatImporter:[ \t]*\r?$",text))==1 and
         re.findall(r"(?m)^  mainObjectFileID: ([0-9]+)\r?$",text)==[str(x["file_id"])] and
         re.search(r"(?m)^TextureImporter:",text) is None,"native_file_meta")
    need(digest((priv/x["raw_file"]).read_bytes())==x["raw_sha256"],"source_private_raw_digest")

def verify_texture(project,priv,x,t):
    need(t["label"]==x["label"] and t["phase"]=="complete","native_receipt_identity")
    row=t["row"]
    need(row["guid"]==x["guid"] and row["file_id"]==x["file_id"] and
         all(t.get(k) is True for k in ("persistent","main_asset","main_type","main_object","path_exact","name_exact","readable","sampler_exact"))
         and t["importer_kind"] in ("native_format","generic_asset"),"native_saved_identity")
    need(all(base.sampler_fields(x,{"saved_sampler":t["saved_sampler"]}).values()),"native_sampler_bits")
    n,b=base.check_native(x,row)
    need(n==sum(len(l["points"]) for l in x["levels"]) and b==0,"native_gpu_oracle")
    verify_file(project,priv,x,t)
    return dict(route=x["route_class"],mips=x["mips"],samples=n,source_bytes=x["source_bytes"],source_readable=x["source_readable"])

def verify_material(project,priv,m,t):
    need(t["label"]==m["label"] and t["phase"]=="complete" and all(t.get(k) is True for k in ("material_identity","shader_identity","file_exact","meta_exact")),"material_identity")
    p=project/m["asset_path"];mp=p.with_name(p.name+".meta")
    raw=(priv/m["original_blob"]).read_bytes();fixed=(priv/m["blob"]).read_bytes()
    need(digest(raw)==m["original_sha256"] and digest(fixed)==m["sha256"] and digest(p.read_bytes())==m["sha256"] and digest(mp.read_bytes())==m["meta_sha256"],"material_file_exact")
    guids=[s["guid"] for s in m["slots"] if s["cls"]==28]
    need((patch_many(raw,guids) if guids else raw)==fixed and len(guids)==m["patch_count"],"material_exact_byte_count")
    need(len(t["slots"])==len(m["slots"])==6,"material_slot_population")
    counts=Counter()
    for s,o in zip(m["slots"],t["slots"],strict=True):
        need(o["cls"]==s["cls"] and o["entries"]==1 and o["uv_exact"] is True,"material_slot_identity")
        if s["cls"]==28:
            need(o["pointer"]=="expected" and o["runtime"] in ("expected","undeclared","not_texture_property"),"material_native_pointer")
            counts["native"]+=1;counts["runtime_"+o["runtime"]]+=1
        elif s["cls"]==187:
            need(o["pointer"]=="excluded_unstaged","array_outside_scope");counts["array_excluded"]+=1
        else:
            need(o["pointer"]=="null","material_null_pointer");counts["null"]+=1
    return counts

def verify(a,out):
    out.update(phase="verify_receipt",unity_step_exit=a.exit_code)
    state=base.private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation",state["receipt_readiness"])
    cfg=json.loads((a.private/"input.json").read_text());r=json.loads((a.private/"receipt.json").read_text())
    validate_plan(cfg)
    need(cfg["run_id"]==r["run_id"]==a.run_id and r.get("private_guard") is True,"run_identity")
    out["editor_phase"]=r.get("phase") if r.get("phase") in ("start","environment","guard","calibration","native_install","stage_materials","material_readback","complete") else "unobserved"
    out["editor_texture_receipts"]=len(r.get("textures",[]));out["editor_material_receipts"]=len(r.get("materials",[]))
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","ArgumentNullException","IOException","FileNotFoundException","UnityException","NullReferenceException","MissingReferenceException"):
        out["editor_failure_category"]=r["failure_category"]
    need(r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["color_space"]=="Linear","editor_environment")
    need(len(r["calibration"])==len(cfg["calibration"])==2,"calibration_population")
    n=0
    for x,y in zip(cfg["calibration"],r["calibration"],strict=True):
        k,b=base.check_native(x,y);need(b==0,"calibration_oracle");n+=k
    out["calibration_samples"]=n
    counts=Counter();failures=Counter();metrics=Counter();routes=defaultdict(Counter)
    textures=r["textures"];materials=r["materials"]
    need(len(textures)<=N and len(materials)<=M,"receipt_population")
    for x,t in zip(cfg["items"],textures):
        try:
            z=verify_texture(a.unity_project,a.private,x,t);counts["native_verified"]+=1
            for k in ("mips","samples","source_bytes"):metrics[k]+=z[k];routes[z["route"]][k]+=z[k]
            routes[z["route"]]["textures"]+=1
            metrics["source_readable"]+=int(z["source_readable"])
        except (base.Failure,ValueError,KeyError,TypeError,OSError) as exc:
            failures[reason(exc)]+=1
    for x,t in zip(cfg["materials"],materials):
        try:
            z=verify_material(a.unity_project,a.private,x,t);counts.update(z);counts["materials_verified"]+=1
            metrics["renderer_graphs_verified"]+=x["graph_count"]
        except (base.Failure,ValueError,KeyError,TypeError,OSError) as exc:
            failures[reason(exc)]+=1
    out.update(verified_counts=dict(counts),verified_metrics=dict(metrics),verified_routes={k:dict(v) for k,v in routes.items()},failed_gates=dict(failures))
    need(a.exit_code==0 and r["status"]=="OBSERVED" and r["phase"]=="complete","editor_receipt")
    need(len(textures)==N and len(materials)==M and counts["native_verified"]==N and counts["materials_verified"]==M and not failures,"all_native_material_gates")
    need(counts["native"]==N and counts["null"]==108 and counts["array_excluded"]==14 and metrics["renderer_graphs_verified"]==855
         and metrics["mips"]==SOURCE_MIPS and metrics["source_bytes"]==SOURCE_BYTES,"verified_population")
    sh=cfg["shader"];p=a.unity_project/sh["asset_path"];mp=p.with_name(p.name+".meta")
    need(digest(p.read_bytes())==sh["sha256"] and digest(mp.read_bytes())==sh["meta_sha256"],"dummy_shader_file_exact")
    out.update(status=STATUS,phase="complete",all_124_original_native_chains_verified=True,all_124_saved_material_edges_verified=True,
               all_41_materials_verified=True,original_array_slots_excluded=14,original_array_verified=False,
               original_readability_policy_restored=False,original_shader_verified=False,material_link_context="same_export_dummy_only",
               original_game_runtime_verified=False,normal_vector_equivalence_verified=False,white_mesh_repair_verified=False,
               original_identifiers_exported=False,original_pixels_or_payloads_exported=False)

SAFE_REASONS=set("""prior_exact_material_link fresh_private_stage private_stage_disk prepared_population same_export_instance shader_trace_identity cohort_join source_texture_descriptor source_stream_descriptor original_texture_export_anchor source_extent_population source_uv raw_chain_or_readability original_png_identity source_texture_name shared_editor_anchor asset_blob_extent dummy_shader_context original_material_anchor source_material_edge source_pointer_type array_outside_scope original_export_unchanged material_target_uniqueness material_pointer_byte material_exact_byte_count texture_population texture_target_alias route_population material_population material_slot_shape material_patch_count uv_population material_target_join null_slot_shape material_edge_population native_files_present native_file_digest native_file_meta source_private_raw_digest native_receipt_identity native_saved_identity native_sampler_bits native_gpu_oracle native_identity level_population level_identity readback_population nonfinite_or_out_of_range_read material_identity material_file_exact material_slot_population material_slot_identity material_native_pointer material_null_pointer editor_environment calibration_population calibration_oracle receipt_population editor_receipt all_native_material_gates verified_population dummy_shader_file_exact run_identity editor_guard_missing editor_receipt_missing private_input_missing editor_guard_run_mismatch""".split())
def reason(exc):
    return str(exc) if isinstance(exc,base.Failure) and str(exc) in SAFE_REASONS else "other_or_schema_failure"

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for name in ("original","manifest","project","w1","b02","renderer-trace","plan","resource-plan","unity-project","private","out"):
        p.add_argument("--"+name,type=Path,required=name in ("unity-project","private","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=0)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="start",production=False,android_device=False,XAPK=False,white_mesh_repair_verified=False)
    try:(stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:out.update(status="INCONCLUSIVE",failure_type=type(exc).__name__,failure_reason=reason(exc))
    dump(a.out,out);print("GT_NATIVE_COHORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
