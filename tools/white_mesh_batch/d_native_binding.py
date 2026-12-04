"""WM01 D native clone binding, isolated original materials and source payloads.

A/B/A compares the same recovered shader with original imported PNG pointers,
then authenticated full-chain native clones, then original pointers. No
renderer, game runtime, export installation, original payload publication,
or modification of the actual exported project.
"""
import argparse,contextlib,json,re,math
from pathlib import Path
from collections import Counter,defaultdict
from tools.white_mesh_batch import active_scene_native_mip as native
from tools.white_mesh_batch import d_multi_dependency as multi
from tools.gt_distinct_rank_native_clones import audit as clones
from tools.gt_distinct_rank_material_admission import audit as adm
d=native.d;old=d.old;probe=d.probe;graph=d.graph;bundle=d.bundle
need=d.need
PRE="PREPARED_WM01_D_NATIVE_BINDING"
PASS="OBSERVED_WM01_D_NATIVE_BINDING_ABA"
SAFE=set(native.SAFE)|set(multi.SAFE)|{"binding_previous_material_failure","binding_material_document","pointer_integer","pointer_shape","pointer_guid","saved_keyword_schema_unobserved","selected_material_storage","material_slot_order_drift","material_doc_identity","material_meta_identity","typed_material_root","local_document_duplicate_or_invalid_key","material_saved_properties","binding_previous_trace_failure","binding_target_population","binding_source_join","binding_pointer_shape","binding_pointer_occurrences","binding_pointer_delta","binding_material_identity","binding_uv_drift","binding_shader_identity","binding_png_identity","binding_editor_anchor","binding_rollback","binding_phase_population","binding_phase_row","binding_candidate_commitment","binding_source_inventory","binding_gpu_oracle","binding_native_population","binding_guid_collision"}

def patch(raw,mapping):
    """Only exact Texture2D importer PPtr lines may change; preserve all other bytes."""
    need(bool(mapping) and len(set(mapping.values()))==len(mapping) and not set(mapping)&set(mapping.values())
         and all(re.fullmatch("[0-9a-f]{32}",g) and g!="0"*32 for g in (*mapping,*mapping.values())),"binding_pointer_shape")
    fid,doc=clones.material_body(raw)
    before=d.normalize_texenvs(doc["m_SavedProperties"]["m_TexEnvs"],exported=True)
    pointers=Counter(p[1] for p,uv in before.values() if p[0])
    need(set(pointers)==set(mapping) and all(p[0]==2800000 and p[2]==3 for p,uv in before.values() if p[0]),"binding_pointer_shape")
    fixed=raw
    for g,h in sorted(mapping.items()):
        pattern=rb"(?m)^([ \t]*m_Texture: \{fileID: 2800000, guid: )"+g.encode()+rb", type: 3(\}[ \t]*\r?)$"
        need(h.encode() not in fixed,"binding_guid_collision")
        fixed,n=re.subn(pattern,lambda m:m[1]+h.encode()+b", type: 2"+m[2],fixed)
        need(n==pointers[g],"binding_pointer_occurrences")
    ef,parsed=clones.material_body(fixed)
    after=d.normalize_texenvs(parsed["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need(ef==fid and len(raw)==len(fixed) and set(before)==set(after),"binding_pointer_delta")
    for name,(p,uv) in before.items():
        need(after[name]==((2800000,mapping[p[1]],2) if p[0] else p,uv),"binding_pointer_delta")
    # Reverse only the changed PPtr grammar and independently require byte identity.
    rev=fixed
    for g,h in sorted(mapping.items()):
        pattern=rb"(?m)^([ \t]*m_Texture: \{fileID: 2800000, guid: )"+h.encode()+rb", type: 2(\}[ \t]*\r?)$"
        rev,n=re.subn(pattern,lambda m:m[1]+g.encode()+b", type: 3"+m[2],rev)
        need(n==pointers[g],"binding_pointer_occurrences")
    need(rev==raw,"binding_pointer_delta")
    return fixed,sum(pointers.values())

def texture_trace(w,b,targets,out):
    """W1 contains the exportable flag. B02 deliberately has only exportable
    Texture2D lineage and can omit that flag. First verify exact same-instance
    cross-trace population and typed pointers, then select from W1 only."""
    old.trace_indexes(w,b)
    return d.selected_trace(w,{(28,*k) for k in targets},w1=True,out=out,label="binding_texture_trace")

def failed_history():
    h=old.load(Path("clients/WHITE_MESH/actual-47248292778.json"));r=h["binding_stage"]
    need(h["run"]==47248292778 and h["head"]=="fe37dd284cd7e890f82c5a7170da28e9bdf69660" and h["conclusion"]=="failure"
         and r["failure_type"]=="KeyError" and r["binding_selected_trace"]["uniquely_traced_keys"]==6
         and r["source_texture_targets"]==12 and r["source_mip_levels"]==134 and r["source_chain_extent_exact"],"binding_previous_trace_failure")

def failed_material_history():
    h=old.load(Path("clients/WHITE_MESH/actual-47250855437.json"));r=h["binding_stage"]
    need(h["run"]==47250855437 and h["job"]==144765891141 and h["head"]=="b76a05441c1e02291c15e8e4d4f9f9cb5553e206" and h["conclusion"]=="failure"
         and r["phase"]=="binding_material_stage" and r["failure_type"]=="ValueError" and r["binding_selected_trace"]["uniquely_traced_keys"]==6
         and r["binding_texture_trace"]["uniquely_traced_keys"]==12 and r["source_mip_levels"]==134,"binding_previous_material_failure")

def material_documents(path,mk,project):
    """The graph reader uses BaseLoader strings; typed value/UV parser uses
    SafeLoader numeric scalars. Never pass typed integer PPtr to graph.actual_key."""
    fid,typed=clones.material_body(path.read_bytes())
    docs=graph.actual_docs(project,{mk[0]:{mk[1]}})
    need(fid==mk[1] and mk in docs and docs[mk][0]==21,"binding_material_document")
    return typed,docs[mk][1]

def stage(a,out):
    multi.history();failed_history();failed_material_history();before=d.batch.inventory.inventory(a.project)
    native.stage(a,out)
    cfg=old.load(a.private/"input.json");p=old.load(a.plan_private/"d-plan.json");src=d.candidate.Frozen(a)
    inv=d.large.stage_inventory(a,src);need(inv==dict(p["before"],**p["additions"]),"binding_source_inventory")
    w,ptr,guid,mats=d.large.indexes(a)
    targets=sorted({tuple(k) for k in p["textures"]});materials=sorted({tuple(k) for k in p["materials"]})
    shader=tuple(p["shader"]);need(len(targets)==12 and len(materials)==5,"binding_target_population")
    mt=d.selected_trace(w,{(21,*k) for k in materials}|{(48,*shader)},w1=True,out=out,label="binding_selected_trace")
    out["phase"]="binding_texture_trace";tx=texture_trace(w,old.load(a.b02),targets,out);mt.update(tx)
    need(len(set(mt.values()))==len(mt),"binding_target_population")
    out["phase"]="binding_png_stage"
    sk=mt[(48,*shader)];ix=probe.file_index(a.project,{v[0] for v in mt.values()})
    need(len(ix)==18,"binding_target_population")
    occupied=set()
    for f in d.fanout.registry.physical_entries(a.project/"Assets")[0]:
        if f.suffix==".meta":occupied.add(d.fanout.registry.meta_identity(d.fanout.snapshot(f,4*1024**2).decode("utf-8-sig"))[0])
    new=clones.fresh_guids(occupied,12);by_guid={}
    for i,k in enumerate(targets):
        g,fid=mt[(28,*k)];path,meta=ix[g];item=cfg["items"][i]
        need(fid==2800000 and path.suffix.lower()==".png" and d.reg.is_texture(path,meta,fid),"binding_png_identity")
        t=src.obj(k,"Texture2D").read_typetree(check_read=False)
        need(t["m_Width"]==item["width"] and t["m_ColorSpace"]==int(item["srgb"]),"binding_png_identity")
        from tools.gt_distinct_rank_extra_texture_refs import audit as extra
        _,srgb=extra.srgb(meta);need(srgb==t["m_ColorSpace"],"binding_png_identity")
        raw=path.read_bytes();mb=path.with_name(path.name+".meta").read_bytes()
        need(0<len(raw)<=128*1024**2 and 0<len(mb)<=256*1024,"binding_png_identity")
        pn=f"source{i}.png.bytes";mn=f"source{i}.meta.bytes";(a.private/pn).write_bytes(raw);(a.private/mn).write_bytes(mb)
        item.update(guid=g,file_id=fid,png_file=pn,meta_file=mn,png_sha256=bundle.digest(raw),meta_sha256=bundle.digest(mb),asset_path=f"Assets/GTSource/{i}/texture.png")
        by_guid[g]=(i,k)
    need(len(by_guid)==12,"binding_target_population")
    cfg["native_items"]=[dict(x,guid=new[i],asset_path=f"Assets/GTNative/{i}.png") for i,x in enumerate(cfg["items"])]
    out["phase"]="binding_shader_stage";sp=ix[sk[0]][0];raw=(a.bundle_private/"candidate.shader").read_bytes();c=old.load(a.bundle_private/"wm01-stage.json")
    need(sk[1]==4800000 and sp.suffix==".shader" and c["run_id"]==a.run_id and bundle.digest(raw)==c["shader_sha"]==p["candidate_sha"]
         and "DummyShaderTextExporter" in sp.read_text() and clones.exported_shader_identity(raw.decode())==clones.exported_shader_identity(sp.read_text()) is not None,"binding_shader_identity")
    cfg["shader"]=adm.blob(a.private,sp,"Assets/GTLink/Shader/source.shader",sk[0],sk[1],"candidate",raw)
    out["phase"]="binding_material_stage";cfg["materials"]=[];cfg["fixed_files"]=[];used=set();counts=Counter()
    for i,k in enumerate(materials):
        out.update(phase="binding_material_document",material_ordinal=i,completed_materials=len(cfg["materials"]))
        mk=mt[(21,*k)];path=ix[mk[0]][0];data=path.read_bytes();doc,link=material_documents(path,mk,a.project);fid=mk[1]
        need(path.suffix==".mat" and graph.actual_key(link["m_Shader"],mk[0])==sk,"binding_material_identity")
        out["phase"]="binding_material_values"
        original=src.obj(k,"Material").read_typetree()
        need(src.resolve(k[0],original["m_Shader"])==shader and sorted(graph.keywords(original))==sorted(graph.keywords(link)) and all(x["status"]=="MATCH" for x in d.candidate.value_observations(original,doc).values()),"binding_material_identity")
        out["phase"]="binding_material_slots"
        ds=[x for x in old.material_slots(a.project,path.relative_to(a.project)) if x[:2]==(mk[1],mk[0])]
        need(len(ds)==1,"binding_material_identity");md=ds[0]
        orig=d.normalize_texenvs(original["m_SavedProperties"]["m_TexEnvs"])
        need(set(orig)=={n for n,_ in md[2]} and len(orig)==len(md[2]),"binding_source_join")
        slots=[];mapping={}
        for j,(name,(pp,uv)) in enumerate(md[2]):
            (of,op),ou=orig[name]
            need(uv is not None and ou is not None and len(uv)==len(ou)==4 and all(math.isfinite(x) for x in (*uv,*ou)) and all(abs(x-y)<=1e-6 for x,y in zip(uv,ou)),"binding_uv_drift")
            if not pp[0]:
                need(pp==(0,d.reg.ZERO,0) and of==op==0,"binding_source_join")
                slots.append(dict(name=name,label="",is_null=True,uv_bits=adm.uv_bits(uv)));counts["null"]+=1
            else:
                g=pp[1];need(pp[0]==2800000 and pp[2]==3 and g in by_guid,"binding_pointer_shape")
                ix0,tk=by_guid[g];_,tr=old.category(pp,ptr,guid)
                need(tr is not None and tr["exportable"] and tr["class_id"]==28 and old.row_source(tr)==tk and old.prove_slot(src,mats,md,j,tr,pp),"binding_source_join")
                mapping[g]=new[ix0];used.add(ix0)
                slots.append(dict(name=name,label=cfg["items"][ix0]["label"],is_null=False,uv_bits=adm.uv_bits(uv)));counts["nonnull"]+=1
        out["phase"]="binding_material_patch";fixed,n=patch(data,mapping);counts["changed"]+=n
        b=adm.blob(a.private,path,f"Assets/GTLink/Material/{i}/material.mat",mk[0],fid,f"material{i}")
        fn=f"material{i}.fixed.bytes";(a.private/fn).write_bytes(fixed)
        cfg["fixed_files"].append(fn);cfg["materials"].append(dict(run_id=a.run_id,material=b,fixed_sha256=bundle.digest(fixed),saved_keywords=sorted(graph.keywords(link)),slots=slots))
    out.update(completed_materials=len(cfg["materials"]),planned_slot_counts=dict(counts))
    need(counts=={"nonnull":29,"null":16,"changed":29} and used==set(range(12)),"binding_target_population")
    out["phase"]="binding_editor_stage";ed=a.unity_project/"Assets/Editor"
    b=(ed/"MipImportValidation.cs").read_text();anchor="public string label,raw_file,raw_sha256,png_file,meta_file,asset_path,guid;"
    need(b.count(anchor)==1,"binding_editor_anchor")
    (ed/"MipImportValidation.cs").write_text(b.replace(anchor,anchor[:-1]+",png_sha256,meta_sha256;"))
    (ed/"WM01NativeMip.cs").unlink()
    for f in ("Wm01DNativeBindingObserver.cs","Wm01DNativeBinding.cs"):(ed/f).write_bytes(Path(__file__).with_name(f).read_bytes())
    (a.private/"input.json").write_bytes(bundle.packed(cfg))
    need(d.batch.inventory.inventory(a.project)==before and d.large.stage_inventory(a,src)==inv,"binding_source_inventory")
    out.update(status=PRE,phase="complete",planned_materials=5,planned_native_clones=12,planned_nonnull_edges=29,planned_null_edges=16,exact_material_pointer_only_delta=True,original_pngs_retained=True,original_export_unchanged=True)

def verify(a,out):
    multi.history();failed_history();failed_material_history();v=old.load(a.D_verify);cfg=old.load(a.private/"input.json");c=old.load(a.bundle_private/"wm01-D-stage.json")
    shader=old.load(a.bundle_private/"wm01-stage.json")
    need(v["status"]==d.PASS and v["same_run_distinct_android_bundle_admission_verified"] and cfg["run_id"]==c["run_id"]==shader["run_id"]==a.run_id and cfg["D_report_sha"]==c["report_sha"] and cfg["shader"]["sha256"]==shader["shader_sha"],"binding_candidate_commitment")
    state=native.base.private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation","native_D_editor_guard")
    r=old.load(a.private/"receipt.json");out["editor_phase"]=r.get("phase") if r.get("phase") in clones.PHASES else "unknown"
    out["editor_failure_category"]=r.get("failure_category") if r.get("failure_category") in {"InvalidOperationException","IOException","UnityException","ArgumentException","NullReferenceException","FileNotFoundException"} else None
    need(r["run_id"]==a.run_id and r["private_guard"] is True and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2","native_D_editor_receipt")
    out["phase_observations"]={}
    for phase in ("a","b","restored"):
        rows=r.get(phase,[]);summary=Counter(observed=len(rows))
        for m,x in zip(cfg["materials"],rows):
            n=len(m["slots"]);nn=sum(not s["is_null"] for s in m["slots"])
            accepted=all(x.get(k) is True for k in ("material_identity","shader_identity","material_file_exact","meta_exact","keywords_exact")) and x["slots"]==x["saved_pointer_exact"]==x["saved_uv_exact"]==n and x["expected_nonnull"]==x["runtime_pointer_exact"]==nn
            summary["accepted"]+=accepted;summary["saved_pointer_exact"]+=x["saved_pointer_exact"];summary["saved_uv_exact"]+=x["saved_uv_exact"];summary["runtime_pointer_exact"]+=x["runtime_pointer_exact"]
        out["phase_observations"][phase]=dict(summary)
    out.update(native_observed=len(r.get("native",[])),rollback_files_exact=r.get("rollback_files_exact") is True,native_clones_removed=r.get("native_clones_removed") is True,original_pngs_preserved=r.get("original_pngs_preserved") is True)
    need(len(r["calibration"])==len(cfg["calibration"])==2,"binding_gpu_oracle")
    cal=[native.compare(x,y,False) for x,y in zip(cfg["calibration"],r["calibration"],strict=True)]
    vals=[]
    for x,y in zip(cfg["native_items"],r["native"]):
        need(all(y[k] is True for k in ("native_identity_exact","sampler_exact","raw_exact","png_preserved")),"binding_native_population")
        vals.append(native.compare(x,y,False))
    out.update(native_gpu_points=sum(x[0] for x in vals),native_gpu_mismatch_channels=sum(x[1] for x in vals),calibration_points=sum(x[0] for x in cal),calibration_mismatch_channels=sum(x[1] for x in cal))
    need(r["status"]=="OBSERVED" and (a.private/"editor-exit-code").read_text().strip()=="0" and r["shader_errors"]==0 and len(r["native"])==len(cfg["native_items"])==12,"binding_native_population")
    need(all(x=={"observed":5,"accepted":5,"saved_pointer_exact":45,"saved_uv_exact":45,"runtime_pointer_exact":29} for x in out["phase_observations"].values()),"binding_phase_row")
    need(out["native_gpu_points"]==6524 and out["native_gpu_mismatch_channels"]==out["calibration_mismatch_channels"]==0,"binding_gpu_oracle")
    need(out["rollback_files_exact"] and out["native_clones_removed"] and out["original_pngs_preserved"],"binding_rollback")
    for phase in clones.PHASES:need((a.private/("checkpoint-clone-"+phase)).read_text()==a.run_id+"\nclone-"+phase+"\n","binding_phase_population")
    out.update(status=PASS,phase="complete",native_material_rebinding_verified=True,native_source_targets=12,source_mip_levels=sum(x["mips"] for x in cfg["native_items"]),same_run_D_Android_shader_gate=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","plan-private","bundle-private","D-receipt","D-verify","private","unity-project","out"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",native_material_rebinding_verified=False,original_game_runtime_verified=False,android_device=False,production=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.out.parent/("wm01-D-binding-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_D_NATIVE_BINDING_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(PRE if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
