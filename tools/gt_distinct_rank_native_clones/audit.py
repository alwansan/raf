"""Non-destructive rank2 native Texture2D clone transaction, isolated Unity only.

Rejoin the exact 14 source materials, 42 textures and 57 incoming TexEnvs
from a fresh private export. Keep PNGs and original GUIDs; create separate
native GUIDs, change only the three proved texture pointers in each selected
Material copy. Actual saved source-chain GPU readback and A/B/A runtime
Material links. Original export is never opened by Unity or modified.
"""
import argparse,contextlib,json,re,tempfile,uuid
from collections import Counter
from pathlib import Path
from tools.gt_distinct_rank_extra_texture_refs import audit as extra
from tools.gt_distinct_rank_shared_texture_export import audit as shared
from tools.gt_distinct_rank_integration_scope import audit as scope
from tools.gt_distinct_rank_expanded_cohort import audit as exp
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_distinct_rank_material_admission import audit as adm
from tools.gt_distinct_rank_mip_import import audit as protected
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_engine_cohort_payload import mip_census as mip
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources,prestage
from tools.gt_shader_fanout import audit as fanout
from tools.gt_distinct_rank_candidate import audit as candidate
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.restore_builtin_shaders import exported_shader_identity

HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46599327485.json")
STATUS="OBSERVED_RANK2_NATIVE_CLONE_MATERIAL_ABA"
PRE="PREPARED_RANK2_NATIVE_CLONE_MATERIAL_ABA"
PHASES=("entry","environment","guard","stage","material_A","native_B","material_B","rollback_A","material_restored","complete")
need=base.need

def history():
    extra.history()
    h=json.loads(HISTORY.read_text());r=h["actual_report"]
    need(h["run"]==46599327485 and h["job"]==142476270156 and
        h["head"]=="f9c434a0ddd2ab0cec3a9adccb71ce8de802ab0a" and
        h["conclusion"]==h["plan_guard_conclusion"]==h["runner_guard_conclusion"]==h["documentation_plan_guard_conclusion"]=="success" and
        r["status"]==extra.STATUS and r["prior_extra_population_reproduced"] is True and
        r["all_additional_source_texenv_proved"] is True and r["additional_typed_occurrences"]==15 and
        r["typed_importer_pptrs"]==57 and r["importer_srgb_exact"]==42 and
        r["unclassified_ascii_occurrences"]==0 and r["binary_or_runtime_reference_closure_verified"] is False and
        r["integration_install_performed"] is False,"prior_extra_receipt")
    return r

def fresh_guids(occupied,n=42,factory=lambda:uuid.uuid4().hex):
    used=set(occupied);out=[]
    for i in range(n):
        g=factory()
        need(type(g) is str and re.fullmatch("[0-9a-f]{32}",g) and g!="0"*32 and g not in used,"clone_guid_collision")
        used.add(g);out.append(g)
    return out

def material_body(raw):
    s=raw.decode("utf-8-sig");heads=list(re.finditer(r"(?m)^---[^\n]*$",s))
    need(len(heads)==1,"selected_material_storage")
    m=fanout.HEAD.fullmatch(heads[0].group())
    need(m is not None and int(m[1])==21 and not m[3],"selected_material_storage")
    return fanout.integer(m[2]),candidate.typed_material(s[heads[0].end():])

def patch_clones(raw,mapping):
    need(len(mapping)==len(set(mapping.values()))==3 and not set(mapping)&set(mapping.values()),"clone_patch_population")
    _,old=material_body(raw)
    before=normalize_texenvs(old["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need(len(before)==4 and sum(p[0]==0 for p,uv in before.values())==1 and
         {p[1] for p,uv in before.values() if p[0]}==set(mapping),"clone_patch_slots")
    fixed=raw
    for old_guid,new_guid in sorted(mapping.items()):
        need(all(re.fullmatch("[0-9a-f]{32}",g) for g in (old_guid,new_guid)),"clone_patch_guid")
        need(len(re.findall(old_guid.encode(),fixed,re.I))==1 and new_guid.encode() not in fixed,"clone_patch_ambiguous")
        pat=rb"(?m)^([ \t]*m_Texture: \{fileID: 2800000, guid: )"+old_guid.encode()+rb", type: 3(\}[ \t]*\r?)$"
        fixed,n=re.subn(pat,lambda m:m[1]+new_guid.encode()+b", type: 2"+m[2],fixed)
        need(n==1 and len(fixed)==len(raw),"clone_patch_pointer")
    _,new=material_body(fixed)
    after=normalize_texenvs(new["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need(set(before)==set(after),"clone_patch_slots")
    for prop,(p,uv) in before.items():
        expected=(2800000,mapping[p[1]],2) if p[0] else p
        need(after[prop]==(expected,uv),"clone_patch_slots")
    return fixed

def stage(a,out):
    out["phase"]="prior_reference_and_observer_history"
    history()
    # Reuse the admission module's full receipt chain, including the successful
    # authored observer A/B/A, not just the probe's historical failures.
    observer=adm.observer_history()
    out["phase"]="source_stage_identity"
    need(not a.private.exists() and not a.unity_project.exists(),"fresh_private_stage")
    pre=json.loads(a.pre_receipt.read_text());packet=json.loads(a.plan.read_text())
    need(pre["status"]==shared.PRE and pre["source_targets"]==42,"prestage_receipt")
    src,sh,mat,tree,rows,source_docs,targets,known,plans,recomputed=shared.population(a,acquire=False)
    need(packet==recomputed,"source_stage_identity")
    out["phase"]="exact_source_export_rejoin"
    w,b,rt=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    exp.trace_contract.check(w,b,rt);mt=graph.trace_map(w,{21,48});tx=graph.trace_map(b,{28})
    sf,sg,kind=mt[(48,*sh)];need(sf==4800000 and kind=="3","shader_identity")
    files,_=fanout.registry.physical_entries(a.project/"Assets")
    docs=scope.shader_materials(a.project,files,sg);need(len(docs)==14,"material_census")
    linked,approved,mats,exact,errors=shared.identities(docs,src,sh,mt,tx,known,source_docs,targets)
    need(exact,"same_export_identity_join")
    idx=resources.file_index(a.project,{v[0] for v in linked.values()}|{sg})
    need(len(idx)==43 and idx[sg][0].suffix==".shader" and all(idx[v[0]][0].suffix.lower()==".png" for v in linked.values()),"export_storage")
    refs,snapshot=extra.audit_refs(files,{v[0]:idx[v[0]][0] for v in linked.values()},approved,docs,src,mt,tx,linked)
    need(refs["shared_source_texenv_plan_exact"] and refs["shared_source_texenv_occurrences"]==42 and
        refs["typed_importer_pptrs"]==57 and refs["additional_typed_occurrences"]==15 and
        refs["additional_consumer_source_status"]=={"source_texenv_exact":15} and
        refs["additional_distinct_targets"]==12 and refs["unclassified_ascii_occurrences"]==0 and
        refs["own_meta_declarations"]==42,"consumer_scope_drift")
    out.update(source_materials=14,source_texenv_slots=56,source_texture_targets=42,additional_preserved_consumer_edges=15,
        original_export_files_protected=len(snapshot),original_export_bytes_protected=refs["physical_bytes_scanned"])
    occupied=set()
    for p in files:
        if p.suffix==".meta":occupied.add(fanout.registry.meta_identity(fanout.snapshot(p,4*1024**2).decode("utf-8-sig"))[0])
    keys=sorted(linked);new_guids=fresh_guids(occupied,len(keys));i_by_key={k:i for i,k in enumerate(keys)}
    a.private.mkdir(mode=0o700);assets=a.unity_project/"Assets";ed=assets/"Editor";ed.mkdir(parents=True)
    out["phase"]="observer_source_construction"
    bc,rc=observer.observer_sources()
    need(rc.count("public static void Run(){")==1,"editor_anchor")
    (ed/"MipImportValidation.cs").write_text(bc)
    (ed/"Rank2MaterialAdmission.cs").write_text(rc.replace("public static void Run(){","public static void UnusedRankAdmissionRun(){"))
    (ed/"Rank2NativeClones.cs").write_bytes((HERE/"Rank2NativeClones.cs").read_bytes())
    (assets/"MipRead.compute").write_bytes((Path(base.__file__).parent/"MipRead.compute").read_bytes())
    for rel,data in {"Packages/manifest.json":b'{"dependencies":{}}\n',
        "ProjectSettings/ProjectVersion.txt":b"m_EditorVersion: 2021.3.45f2\n",
        "ProjectSettings/ProjectSettings.asset":b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTNativeClones\n  m_ActiveColorSpace: 1\n"}.items():
        p=a.unity_project/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    cfg=dict(run_id=a.run_id,items=[],native_items=[],materials=[],fixed_files=[],calibration=[],
        protected={p.relative_to(a.project).as_posix():d.hex() for p,d in snapshot.items()})
    out["phase"]="native_clone_source_chain_gpu_oracles"
    by_guid={};raw_rows={}
    for name,req in sorted(plans.items()):
        rec=src.records[prestage.exact_rel(name)]
        buf=mip.capture(a.original/"Raft_Data"/name,(rec[1],rec[2]),[(i_by_key[k],off,n) for k,off,n in req])
        for k,off,n in req:
            i=i_by_key[k];raw=bytes(buf.pop(i));t=src.obj(k,"Texture2D").read_typetree(check_read=False)
            width,height,mips,fmt=(t[x] for x in ("m_Width","m_Height","m_MipCount","m_TextureFormat"))
            route=base.route(fmt,t.get("m_LightmapFormat"),t.get("m_ColorSpace"))
            need(route in ("bc3_color","bc3_normal") and fmt==12 and 1<mips<=13 and max(width,height)<=4096 and
                t["m_CompleteImageSize"]==len(raw)==n,"native_source_chain")
            guid,fid=linked[k];path,meta=idx[guid];place,value=extra.srgb(meta)
            need(value is not None and value==t["m_ColorSpace"],"source_color_space")
            png=path.read_bytes();mb=path.with_name(path.name+".meta").read_bytes()
            names=(f"source{i}.raw",f"source{i}.png.bytes",f"source{i}.meta.bytes")
            for file,data in zip(names,(raw,png,mb),strict=True):(a.private/file).write_bytes(data)
            item=dict(label=f"clone{i}",format=12,width=width,height=height,mips=mips,srgb=t["m_ColorSpace"]==1,
                raw_file=names[0],raw_sha256=base.digest(raw),png_file=names[1],meta_file=names[2],
                png_sha256=base.digest(png),meta_sha256=base.digest(mb),asset_path=f"Assets/GTSource/{i}/texture.png",
                guid=guid,file_id=fid,source_sampler=base.source_sampler(t),material_link_enabled=False,
                levels=base.reference(raw,width,height,mips,fmt),source_route=route)
            raw_rows[i]=item;by_guid[guid]=i
    need(set(raw_rows)==set(range(42)) and Counter(x["source_route"] for x in raw_rows.values())=={"bc3_color":28,"bc3_normal":14},"native_source_chain")
    cfg["items"]=[raw_rows[i] for i in range(42)]
    cfg["native_items"]=[dict(x,guid=new_guids[i],asset_path=f"Assets/GTNative/{i}.png") for i,x in enumerate(cfg["items"])]
    for i,(fmt,srgb) in enumerate(((10,False),(12,True))):
        raw,cal=base.calibration(fmt,srgb);name=f"cal{i}.raw"
        (a.private/name).write_bytes(raw);cal.update(raw_file=name,raw_sha256=base.digest(raw));cfg["calibration"].append(cal)
    out["phase"]="rehydrate_source_shader_and_exact_material_copies"
    sp=idx[sg][0]
    with tempfile.TemporaryDirectory(prefix="gt-native-clones-",dir=a.out.parent) as tmp:
        raw,passes=adm.recover(a,sh,src.file,Path(tmp),out)
    need(exported_shader_identity(sp.read_text(encoding="utf-8-sig"))==exported_shader_identity(raw.decode()) is not None,"shader_name_identity")
    cfg["shader"]=adm.blob(a.private,sp,"Assets/GTLink/Shader/source.shader",sg,sf,"candidate",raw)
    for mi,(k,(path,ex)) in enumerate(sorted(docs.items())):
        need(path.suffix==".mat","selected_material_storage")
        old=path.read_bytes();fid,parsed=material_body(old)
        need(fid==k[1] and parsed==ex,"selected_material_storage")
        slots=[];mapping={}
        for prop,(ptr,uv) in sorted(normalize_texenvs(ex["m_SavedProperties"]["m_TexEnvs"],exported=True).items()):
            file_id,g,kind=ptr
            if file_id:
                need(file_id==2800000 and kind==3 and g in by_guid,"material_slot_identity")
                i=by_guid[g];mapping[g]=new_guids[i]
                slots.append(dict(name=prop,label=cfg["items"][i]["label"],is_null=False,uv_bits=adm.uv_bits(uv)))
            else:
                need(g=="0"*32 and kind==0,"material_slot_identity")
                slots.append(dict(name=prop,label="",is_null=True,uv_bits=adm.uv_bits(uv)))
        fixed=patch_clones(old,mapping)
        b=adm.blob(a.private,path,f"Assets/GTLink/Material/{mi}/material.mat",k[0],fid,f"material{mi}")
        fixed_file=f"material{mi}.fixed.bytes";(a.private/fixed_file).write_bytes(fixed)
        cfg["fixed_files"].append(fixed_file)
        cfg["materials"].append(dict(run_id=a.run_id,material=b,fixed_sha256=base.digest(fixed),
            saved_keywords=sorted(graph.keywords(ex)),slots=slots))
    need(len(cfg["materials"])==14 and sum(sum(not z["is_null"] for z in c["slots"]) for c in cfg["materials"])==42,"material_population")
    need(protected.protection_matches(a.project,cfg["protected"]),"original_export_changed")
    base.dump(a.private/"input.json",cfg)
    out.update(status=PRE,phase="complete",planned_native_clones=42,planned_material_copies=14,planned_changed_pptrs=42,
        original_png_guids_retained=True,independent_source_gpu_oracle_levels=sum(x["mips"] for x in cfg["items"]),
        native_clone_guid_collisions=0,additional_consumers_not_migrated=15)

def good_row(r):
    return adm.accepted_row(r)

def readback(item,row):
    need(row["label"]==item["label"] and row["raw_sha256"]==item["raw_sha256"] and row["native_identity_exact"] is True and
        row["sampler_exact"] is True and row["raw_exact"] is True and row["png_preserved"] is True,"native_clone_identity")
    return levels(item,row)

def levels(item,row):
    need(len(row["levels"])==len(item["levels"])==item["mips"],"level_population")
    points=0;bad=0
    for expected,actual in zip(item["levels"],row["levels"],strict=True):
        need(all(actual[k]==expected[k] for k in ("level","width","height")),"level_identity")
        points+=len(expected["points"]);bad+=sum(base.raw_match(actual["samples"],expected["expected"],item["srgb"]))
    return points,bad

def verify(a,out):
    out["phase"]="verify_original_export"
    cfg=json.loads((a.private/"input.json").read_text());need(cfg["run_id"]==a.run_id,"run_identity")
    actual_files,_=fanout.registry.physical_entries(a.project/"Assets")
    unchanged={p.relative_to(a.project).as_posix() for p in actual_files}==set(cfg["protected"]) and protected.protection_matches(a.project,cfg["protected"])
    out["original_export_bytes_unchanged"]=unchanged;need(unchanged,"original_export_changed")
    out["phase"]="verify_editor_receipt"
    state=base.private_receipt_state(a.private,a.run_id);out.update(state,unity_step_exit=a.exit_code)
    checkpoints=[]
    for p in PHASES:
        marker=a.private/("checkpoint-clone-"+p)
        if marker.is_file() and marker.read_text()==a.run_id+"\nclone-"+p+"\n":checkpoints.append(p)
    out["checkpoints"]=checkpoints
    child=a.private/"editor-exit-code";out["child_exit"]=int(child.read_text().strip()) if child.is_file() and child.read_text().strip() in ("0","1","2") else None
    need(state["receipt_readiness"]=="ready_for_receipt_validation","editor_receipt")
    r=json.loads((a.private/"receipt.json").read_text())
    need(r.get("run_id")==a.run_id and r.get("private_guard") is True and r.get("backend")=="Vulkan" and r.get("unity_version")=="2021.3.45f2","editor_receipt")
    if r.get("phase") in PHASES:out["editor_phase"]=r["phase"]
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","UnityException","NullReferenceException","FileNotFoundException","OutOfMemoryException"):out["editor_failure_category"]=r["failure_category"]
    for phase in ("a","b","restored"):
        values=r.get(phase) or []
        out[phase+"_materials_observed"]=len(values);out[phase+"_materials_accepted"]=sum(good_row(x) for x in values)
        out[phase+"_saved_uv_exact"]=sum(x.get("saved_uv_exact",0) for x in values)
        out[phase+"_saved_pointer_exact"]=sum(x.get("saved_pointer_exact",0) for x in values)
        out[phase+"_runtime_pointer_exact"]=sum(x.get("runtime_pointer_exact",0) for x in values)
    out.update(native_clones_observed=len(r.get("native") or []),rollback_files_exact=r.get("rollback_files_exact") is True,
        native_clones_removed=r.get("native_clones_removed") is True,
        original_pngs_preserved=r.get("original_pngs_preserved") is True,
        shader_errors=r.get("shader_errors"))
    need(checkpoints==list(PHASES) and out["child_exit"]==a.exit_code==0 and r.get("status")=="OBSERVED","editor_completion")
    need(len(r["calibration"])==len(cfg["calibration"])==2,"calibration_population")
    cal_points=0
    for item,row in zip(cfg["calibration"],r["calibration"],strict=True):
        p,b=levels(item,row);need(b==0,"calibration_oracle");cal_points+=p
    native=r["native"];need(len(native)==len(cfg["native_items"])==42,"native_population")
    points=0;bad=0
    for item,row in zip(cfg["native_items"],native,strict=True):
        p,b=readback(item,row);points+=p;bad+=b
    out.update(native_gpu_samples=points,native_gpu_mismatch_channels=bad,calibration_samples=cal_points,
        native_gpu_levels=sum(x["mips"] for x in cfg["native_items"]))
    need(bad==0 and all(out[p+"_materials_accepted"]==14 and out[p+"_runtime_pointer_exact"]==42 for p in ("a","b","restored"))
        and out["rollback_files_exact"] and out["native_clones_removed"] and out["original_pngs_preserved"] and r["shader_errors"]==0,"native_clone_transaction")
    out.update(status=STATUS,phase="complete",native_saved_clones_exact=42,selected_material_native_runtime_ptrs=42,
        original_png_guids_retained=True,additional_original_consumer_edges_preserved=15,cohort_private_runtime_links_verified=True)

SAFE={"prior_extra_receipt","clone_guid_collision","clone_patch_population","clone_patch_slots","clone_patch_guid","clone_patch_ambiguous","clone_patch_pointer",
      "selected_material_storage","fresh_private_stage","prestage_receipt","source_stage_identity","shader_identity","material_census",
      "same_export_identity_join","export_storage","consumer_scope_drift","editor_anchor","native_source_chain","source_color_space",
      "shader_name_identity","material_slot_identity","material_population","original_export_changed","native_clone_identity",
      "level_population","level_identity","run_identity","editor_receipt","editor_completion","calibration_population","calibration_oracle","native_population","native_clone_transaction"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","private","unity-project","out"):
        p.add_argument("--"+k,type=Path,required=k in ("private","unity-project","project","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=2);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",geometry_payload_comparison_replayed=False,original_payload_exported=False,
        original_identifiers_exported=False,original_game_runtime_verified=False,binary_or_runtime_reference_closure_verified=False,
        integration_install_performed=False,production=False,android_device=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with (a.out.parent/("gt-native-clones-"+a.mode+"-private.log")).open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"verify":verify}[a.mode](a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    base.dump(a.out,out);print("GT_DISTINCT_RANK_NATIVE_CLONES "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (PRE,STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
