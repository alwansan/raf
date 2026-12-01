"""Distinct rank2 same-export texture-only native A/B/A; no shader or player."""
import argparse,json,re
from pathlib import Path
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_engine_cohort_payload import mip_census as mip
LABELS=("rank2_tex0","rank2_tex1","rank2_tex2")
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46543439262.json")
STATUS="OBSERVED_DISTINCT_RANK2_NATIVE_MIP_ABA"
need=base.need
FALSE=dict(production=False,android_device=False,XAPK=False,white_mesh_repair_verified=False,
    original_shader_program_installed=False,original_shader_full_equivalence_verified=False,
    original_renderer_draw_verified=False,original_game_runtime_verified=False,
    original_runtime_keyword_selection_verified=False,original_material_runtime_pointer_verified=False,
    original_material_pointer_conversion_verified=False,normal_vector_equivalence_verified=False,
    original_readability_policy_restored=False,original_identifiers_exported=False,
    original_pixels_or_payloads_exported=False,original_shader_or_dummy_imported=False)

def history():
    h=json.loads(HISTORY.read_text());p=h["prestage_report"];r=h["actual_report"]
    need(h["run"]==46543439262 and h["head"]=="028b46a8863f01c681c04262f4a0b3b0ac4bf7a7" and h["conclusion"]==h["plan_conclusion"]==h["runner_conclusion"]=="success"
        and p["source_payloads_authenticated"]==3 and len(p["source_texture_observations"])==3
        and all(x["source_format"]==12 and x["source_declared_mip_count"]==11 and x["mip_chain"]["decoded_lower_mips"]==10 for x in p["source_texture_observations"])
        and r["exact_active_graphs"]==2 and r["typed_material_values_exact"] is True and r["texture_edges_and_uv_exact"]==4
        and r["exact_or_source_declared_top_mips"]==3 and r["source_texture_full_mip_chain_import_verified"] is False,"prior_receipt")

def editor_source(text):
    # Reuse proven lifecycle/compute code only with exact anchors. Disable
    # all Material/Shader staging and use distinct anonymous labels.
    def once(old,new):
        nonlocal text
        need(text.count(old)==1,"editor_source_anchor")
        text=text.replace(old,new)
    lo=" static bool OriginalLinkMode(Item i){"
    hi=" static void NativeTransaction(Item i,string priv,string root,ComputeShader compute,Transaction tr){"
    need(text.count(lo)==text.count(hi)==1 and text.index(lo)<text.index(hi),"editor_source_anchor")
    text=text[:text.index(lo)]+''' static bool OriginalLinkMode(Item i){
   Need(i!=null&&!i.material_link_enabled&&(i.label=="calibration"||i.label=="rank2_tex0"||i.label=="rank2_tex1"||i.label=="rank2_tex2"));
   return false;
 }
'''+text[text.index(hi):]
    once('Need(i.label=="calibration"||i.label=="bc1_color"||i.label=="bc3_color"||i.label=="bc3_normal");',
         'Need(i.label=="calibration"||i.label=="rank2_tex0"||i.label=="rank2_tex1"||i.label=="rank2_tex2");')
    once('foreach(var item in cfg.items)Need(OriginalLinkMode(item));',
         'for(int n=0;n<cfg.items.Length;n++){var item=cfg.items[n];Need(item.label=="rank2_tex"+n&&!OriginalLinkMode(item));}')
    once('StageBlob(cfg.link_shader,root,priv);foreach(var item in cfg.items)StageBlob(item.material_link,root,priv);',
         'Need(!Directory.Exists(Path.Combine(root,"Assets","GTLink")));')
    once('r.phase="native_transaction";',
         '''r.phase="native_transaction";
     for(int n=0;n<cfg.items.Length;n++){
       var item=cfg.items[n];var row=r.items[n];
       Need(row.imported_width==item.width&&row.imported_height==item.height&&row.imported_mips==item.mips);
       foreach(var level in row.levels)Need(level.imported!=null&&level.imported.Length==level.native.Length);
     }''')
    return text

def protect(project,paths):
    from hashlib import sha256
    out={}
    for path in sorted(set(paths)):
        need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(project.resolve()),"protected_path")
        h=sha256()
        with path.open("rb") as f:
            for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
        out[path.relative_to(project).as_posix()]=h.hexdigest()
    return out
def protection_matches(project,expected):
    need(type(expected) is dict and bool(expected),"protected_population")
    return protect(project,[project/p for p in expected])==expected

def stage(a,out):
    from tools.gt_distinct_rank_texture_closure import audit as closure
    from tools.gt_distinct_active_rank_recovery import audit as prior
    from tools.gt_distinct_rank_candidate import audit as candidate
    from tools.gt_top_resource_closure import probe as resources
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    history();closure.history()
    need(not a.private.exists() and not a.unity_project.exists(),"fresh_private_stage")
    pre=json.loads(a.pre_receipt.read_text());plan=json.loads(a.plan.read_text())
    need(pre["status"]==closure.STATUS_PRE and pre["source_payloads_authenticated"]==3 and pre["source_top_mips_decoded"]==3
        and plan["schema"]==1 and len(plan["targets"])==3 and len({tuple(x["key"]) for x in plan["targets"]})==3,"source_plan")
    out["phase"]="same_export_graph_rejoin"
    sh,selected,_,trace=prior.selected_graphs(a,prior.history(),out)
    expected={tuple(tuple(v) for v in row) for row in plan["selected"]}
    need(tuple(plan["shader"])==sh and {c["source_keys"] for c in selected}==expected and len(selected)==2,"selected_graphs")
    c=selected[0];mk=c["export_keys"][2];mat=c["source_keys"][2][1:];tree=c["material"]
    need(tuple(plan["material"])==mat and all(x["export_keys"][2]==mk for x in selected),"material_identity")
    source=closure.SelectedSource(a);targets=closure.texture_targets(source,mat,tree)
    need(set(targets)=={tuple(x["key"]) for x in plan["targets"]},"source_plan")
    mp=resources.file_index(a.project,{mk[0]})[mk[0]][0]
    exp=candidate.typed_material(resources.document(mp,mk[1],21))
    need(all(v["status"]=="MATCH" for v in candidate.value_observations(tree,exp).values()),"material_values")
    before=normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"]);after=normalize_texenvs(exp["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need(set(before)==set(after) and len(before)==4,"material_edges")
    linked={}
    for name in sorted(before):
        item=resources.check_texture_slot(before[name],after[name],mat[0],mk[0],source.resolve,trace)
        if item is not None:
            key,ptr,kind=item
            need(key not in linked and ptr[1]==2800000 and kind==3,"texture_identity")
            linked[key]=ptr
    need(set(linked)==set(targets) and len({v[0] for v in linked.values()})==3,"material_edges")
    # Protect full bytes, including material PPtrs, UV and saved keywords.
    # Do not import the original Material or any placeholder shader.
    guids={v[0] for x in selected for v in x["export_keys"]}|{p[0] for p in linked.values()}
    shader=exp.get("m_Shader")
    need(type(shader) is dict and shader.get("fileID")==4800000 and type(shader.get("guid")) is str,"material_shader_pointer")
    guids.add(shader["guid"])
    files=resources.file_index(a.project,guids);need(set(files)==guids,"protected_population")
    snapshot=protect(a.project,[p for path,_ in files.values() for p in (path,path.with_name(path.name+".meta"))])
    out.update(phase="private_full_chain_stage",typed_material_values_exact=True,texture_edges_and_uv_exact=4,
        protected_export_file_count=len(snapshot),selected_material_not_imported=True)
    a.private.mkdir(mode=0o700);assets=a.unity_project/"Assets";(assets/"Editor").mkdir(parents=True)
    template=Path(base.__file__).parent
    (assets/"Editor/MipImportValidation.cs").write_text(editor_source((template/"MipImportValidation.cs").read_text()))
    (assets/"MipRead.compute").write_bytes((template/"MipRead.compute").read_bytes())
    for rel,data in {"Packages/manifest.json":b'{"dependencies":{}}\n',
        "ProjectSettings/ProjectVersion.txt":b"m_EditorVersion: 2021.3.45f2\n",
        "ProjectSettings/ProjectSettings.asset":b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTDistinctRankMip\n  m_ActiveColorSpace: 1\n"}.items():
        f=a.unity_project/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
    cfg=dict(run_id=a.run_id,items=[],calibration=[],protected=snapshot)
    for i,(fmt,srgb) in enumerate(((10,False),(12,True))):
        raw,row=base.calibration(fmt,srgb);name="cal%d.raw"%i
        row.update(raw_file=name,raw_sha256=base.digest(raw),material_link_enabled=False)
        (a.private/name).write_bytes(raw);cfg["calibration"].append(row)
    routes=[]
    for i,item in enumerate(sorted(plan["targets"],key=lambda x:x["index"])):
        need(item["index"]==i and item["payload_sha256"] is not None,"source_plan")
        key=tuple(item["key"]);t,tex,raw,storage=closure.payload(a,source,key,acquire=False)
        need(base.digest(raw)==item["payload_sha256"],"source_payload")
        w,h,n,fmt=(t[k] for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat"))
        route=base.route(fmt,t.get("m_LightmapFormat"),t.get("m_ColorSpace"))
        need((w,h,n,fmt)==(1024,1024,11,12) and route in ("bc3_color","bc3_normal") and t.get("m_MipsStripped",0) in (0,None)
            and t.get("m_TextureDimension")==2 and t.get("m_ImageCount")==1 and t.get("m_CompleteImageSize")==len(raw)==sum(x[3] for x in mip.layout(w,h,n,fmt)),"source_chain")
        guid,fid=linked[key];path,meta=files[guid]
        need(path.suffix.lower()==".png" and len(re.findall(r"(?m)^TextureImporter:[ \t]*$",meta))==1,"png_importer")
        png=path.read_bytes();mb=path.with_name(path.name+".meta").read_bytes()
        names=("source%d.raw"%i,"source%d.png.bytes"%i,"source%d.meta.bytes"%i)
        for name,data in zip(names,(raw,png,mb),strict=True):(a.private/name).write_bytes(data)
        cfg["items"].append(dict(label=LABELS[i],source_route=route,format=fmt,srgb=t["m_ColorSpace"]==1,
            width=w,height=h,mips=n,raw_file=names[0],raw_sha256=base.digest(raw),png_file=names[1],meta_file=names[2],
            png_sha256=base.digest(png),meta_sha256=base.digest(mb),asset_path="Assets/GTSource/%d/"%i+path.name,
            guid=guid,file_id=fid,levels=base.reference(raw,w,h,n,fmt),source_sampler=base.source_sampler(t),material_link_enabled=False))
        routes.append(route)
    need(sorted(routes)==["bc3_color","bc3_color","bc3_normal"] and protection_matches(a.project,snapshot),"source_route_or_protection")
    base.dump(a.private/"input.json",cfg)
    out.update(status="PREPARED_ONLY",phase="complete",source_chains=3,source_lower_levels=30,
        same_export_material_and_graph_bytes_unchanged=True,source_assets_outside_unity_until_private_guard=True)

def snapshot_proof(private,t):
    label=t.get("label")
    if label=="calibration":return base.snapshot_proof(private,t)
    need(label in LABELS,"transaction_population")
    p=private/f"saved-{label}.asset.bytes";m=private/f"saved-{label}.meta.bytes"
    need(p.is_file() and m.is_file() and not p.is_symlink() and not m.is_symlink()
        and 0<p.stat().st_size<=64*1024*1024 and 0<m.stat().st_size<=256*1024,"native_snapshot")
    raw=m.read_bytes();body=raw.decode("utf-8-sig")
    return dict(saved_asset_snapshot_sha_match=base.digest(p.read_bytes())==t.get("saved_asset_sha256"),
        saved_meta_snapshot_sha_match=base.digest(raw)==t.get("saved_meta_sha256"),
        saved_native_meta_guid_match=re.findall(r"(?m)^guid: ([0-9a-f]{32})\r?$",body)==[t.get("guid")],
        saved_native_meta_schema_match=len(re.findall(r"(?m)^NativeFormatImporter:[ \t]*\r?$",body))==1 and re.search(r"(?m)^TextureImporter:",body) is None,
        saved_native_meta_main_id_match=re.findall(r"(?m)^  mainObjectFileID: ([0-9]+)\r?$",body)==[str(t.get("file_id"))])

def lower_observation(x,b,t):
    # A=actual imported PNG, B=persisted source-native, A'=restored PNG.
    need(x["label"]==b["label"]==t["label"] and t.get("material_link_requested") is False,"transaction_population")
    count,bad=base.check_native(x,b)
    need(bad==0 and b["guid"]==x["guid"] and b["file_id"]==x["file_id"] and b["texture_importer"] is True,"native_or_import_identity")
    need((b["imported_width"],b["imported_height"],b["imported_mips"])==(x["width"],x["height"],x["mips"]),"imported_mip_geometry")
    need(t["phase"]=="complete" and t["guid"]==x["guid"] and t["file_id"]==x["file_id"] and t["raw_sha256"]==x["raw_sha256"],"native_transaction_identity")
    need(all(t[k]==x[k] for k in ("width","height","mips","format","srgb")) and
        all(t.get(k) is True for k in base.TRANSACTION_FIELDS) and base.storage_identity(t) and
        all(base.sampler_fields(x,t).values()) and t["deleted_guid_lookup"] in ("empty","cached_deleted_path"),"native_transaction_storage")
    need(len(x["levels"])==len(b["levels"])==len(t["levels"])==11,"level_population")
    pixels=changed=levels=0
    for i,(er,br,tr) in enumerate(zip(x["levels"],b["levels"],t["levels"],strict=True)):
        need(er["level"]==i and (er["level"],er["width"],er["height"])==(br["level"],br["width"],br["height"])==(tr["level"],tr["width"],tr["height"]),"level_identity")
        need(base.raw_match(tr["saved"],er["expected"],x["srgb"])==[0,0,0,0] and base.exact_samples(br["native"],tr["saved"]) and
            base.exact_samples(br["imported"],tr["restored"]),"native_or_rollback_sample_drift")
        if i:
            pixels+=len(er["expected"])//4;d,_=base.diff(br["imported"],tr["saved"]);changed+=d;levels+=int(d>0)
    need(pixels>0,"empty_lower_population")
    return dict(target=x["label"],source_route=x["source_route"],source_levels=11,lower_levels=10,
        lower_samples=pixels,lower_png_vs_native_different_samples=changed,lower_levels_with_differences=levels,
        native_oracle_samples=count,source_native_lower_sample_differences=0,rollback_exact_all_levels=True,
        native_guid_and_local_file_id_exact=True,source_sampler_exact=True,source_raw_chain_exact=True,
        imported_format_match=b["imported_format"]==x["format"],imported_srgb_match=b["imported_srgb"]==x["srgb"],
        native_storage_identity_verified=True,temporary_readable=True)

def verify(a,out):
    out.update(phase="editor_receipt",unity_step_exit=a.exit_code)
    state=base.private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation","editor_receipt")
    cfg=json.loads((a.private/"input.json").read_text());r=json.loads((a.private/"receipt.json").read_text())
    if r.get("phase") in ("start","environment","guard","calibration","authored_lifecycle","stage","compare","native_transaction","complete"):out["editor_phase"]=r["phase"]
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException"):out["editor_failure_category"]=r["failure_category"]
    out["native_transaction_checkpoints"]=[q for t in r.get("transactions",[]) if (q:=base.safe_checkpoint(t,LABELS)) is not None]
    out["protected_export_bytes_unchanged"]=protection_matches(a.project,cfg["protected"])
    need(out["protected_export_bytes_unchanged"],"protected_export_changed")
    need(a.exit_code==0 and r["status"]=="OBSERVED" and cfg["run_id"]==r["run_id"]==a.run_id and
        r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["color_space"]=="Linear" and r["private_guard"] is True,"editor_receipt")
    need(len(cfg["calibration"])==len(r["calibration"])==2,"calibration_population")
    cal=0
    for x,y in zip(cfg["calibration"],r["calibration"],strict=True):
        n,bad=base.check_native(x,y);need(bad==0,"calibration_oracle");cal+=n
    need(cal==170,"calibration_population")
    r["authored_transaction"]["snapshot_proof"]=snapshot_proof(a.private,r["authored_transaction"])
    base.verify_authored_lifecycle(cfg,r)
    need([x["label"] for x in cfg["items"]]==[x["label"] for x in r["items"]]==[x["label"] for x in r["transactions"]]==list(LABELS),"transaction_population")
    need(not (a.unity_project/"Assets/GTLink").exists() and all(not x["material_link_enabled"] for x in cfg["items"]),"unexpected_material_import")
    rows=[]
    for x,b,t in zip(cfg["items"],r["items"],r["transactions"],strict=True):
        p=a.unity_project/x["asset_path"];m=p.with_name(p.name+".meta")
        need(p.is_file() and m.is_file() and base.digest(p.read_bytes())==x["png_sha256"] and base.digest(m.read_bytes())==x["meta_sha256"] and
            not p.with_suffix(".asset").exists() and not p.with_suffix(".asset.meta").exists(),"png_meta_rollback")
        t["snapshot_proof"]=snapshot_proof(a.private,t)
        rows.append(lower_observation(x,b,t))
    out.update(status=STATUS,phase="complete",calibration_pixels=cal,authored_lifecycle_verified=True,rows=rows,
        source_chains=3,source_lower_levels=30,lower_samples=sum(x["lower_samples"] for x in rows),
        lower_png_vs_native_different_samples=sum(x["lower_png_vs_native_different_samples"] for x in rows),
        lower_levels_with_differences=sum(x["lower_levels_with_differences"] for x in rows),
        all_three_source_native_lower_mips_sampled_and_exact=True,all_three_png_meta_and_gpu_rollback_exact=True,
        protected_material_and_graph_including_saved_keywords_unchanged=True,temporary_native_assets_removed=True)

SAFE={"prior_receipt","editor_source_anchor","protected_path","protected_population","fresh_private_stage","source_plan","selected_graphs","material_identity","material_values","material_edges","texture_identity","material_shader_pointer","source_payload","source_chain","png_importer","source_route_or_protection","transaction_population","native_snapshot","native_or_import_identity","imported_mip_geometry","native_transaction_identity","native_transaction_storage","level_population","level_identity","native_or_rollback_sample_drift","empty_lower_population","editor_receipt","protected_export_changed","calibration_population","calibration_oracle","unexpected_material_import","png_meta_rollback"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for name in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","unity-project","private","out"):
        p.add_argument("--"+name,type=Path,required=name in ("project","unity-project","private","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=0)
    a=p.parse_args();out=dict(status="INCONCLUSIVE",phase="start",**FALSE)
    try:(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else base.reason(e))
    base.dump(a.out,out);print("GT_DISTINCT_RANK_MIP_IMPORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
