"""WM01 exact source Shader48 fanout, complete C shader-only transaction and fresh Android gate.

Never transfer the demonstrated one-renderer pixel result to unrendered consumers.
Scope by immutable serialized owner/path ID, not shader name, topology or file name.
No player, permanent install, source payload publication or full-game claim.
"""
import argparse,contextlib,gc,json,math,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import active_scene_shader_draw as prior
from tools.white_mesh_batch import active_scene_distinct_shader as distinct
from tools.white_mesh_batch import active_scene_admitted_shader as aba
from tools.white_mesh_batch import all_owner_census as owners
from tools.white_mesh_batch import renderer_census as census
from tools.white_mesh_batch import large_provider_reexport as large
from tools.white_mesh_batch import additive_native as inventory
from tools.white_mesh_batch import array_flipbook_repair as replace
from tools.white_mesh_batch import android_texture_import as imp
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_shader_fanout import audit as fanout
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe
from tools.gt_distinct_rank_android_bundle import audit as bundle
from scripts import gt_zip2_payloads as zip2
from scripts import verify_exported_material_texture_links as reg
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.restore_builtin_shaders import exported_shader_identity

HISTORY=Path("clients/WHITE_MESH/actual-47214729532.json")
STAGED="OBSERVED_WM01_EXACT_SOURCE_SHADER_BATCH_TEMPORARY_ABA"
PASS="OBSERVED_WM01_EXACT_SOURCE_SHADER_BATCH_ANDROID_ADMITTED_ABA"
SAFE=set(prior.SAFE)|set(aba.SAFE)|set(owners.SAFE)|{"actual_draw_receipt","batch_source_identity","batch_stage_commitment",
    "batch_source_material_population","batch_material_export_links","batch_fanout_population","batch_shader_candidate",
    "batch_source_reverified","batch_scope_complete","batch_fresh_bundle"}

def need(ok,reason):
    if not ok:raise ValueError(reason)

def history():
    prior.history()
    h=old.load(HISTORY);s=h["stage"];v=h["verify"]
    need(h["run"]==47214729532 and h["job"]==144641114054
         and h["head"]=="d9bf80f27f744eb33d25d76a6443a824b6f5289e" and h["conclusion"]=="success" and h["cleanup_success"]
         and h["android_bundle"]["fresh_distinct_source_android_bundle_verified"] is True
         and s["distinct_source_texture_targets"]==6 and s["source_texture_top_pixel_observations"]=={"RAW_MATCH":3,"SOURCE_DECLARED_UNPACK_MATCH":3}
         and s["saved_nontexture_material_value_census"]["float"]["matched"]==25
         and s["saved_nontexture_material_value_census"]["color"]["matched"]==5
         and v["status"]==prior.PASS and v["actual_original_renderer_diagnostic_draw_verified"] is True
         and v["original_scene_shader_only_ABA_verified"] is True and v["same_run_distinct_android_bundle_admission_verified"] is True
         and v["editor_child_exit"]==0 and v["actual_capture_count"]==18
         and v["shader_changed_pixels_two_views"]==5209 and v["diagnostic_B_magenta_like_pixels"]==0
         and v["independent_staged_original_asset_bytes_exact_after"] is True
         and sum(x["B"]["chromatic"] for x in v["views"])==3927
         and all(x["A"]["chromatic"]==x["A2"]["chromatic"]==0 and x["exact_repeat"] and x["clear_exact"] and x["exact_pixel_rollback"] for x in v["views"])
         and v["original_game_runtime_verified"] is False,"actual_draw_receipt")

def collect_materials(paths,records,shader,out):
    import UnityPy
    keys=set();c=Counter()
    for name,path in paths.items():
        need(zip2.fingerprint(path)==tuple(records["Raft_Data/"+name][1:]),"batch_source_identity")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals]
        for pid,obj in f.objects.items():
            if obj.type.name!="Material":continue
            c["scanned_materials"]+=1
            try:
                t=obj.read_typetree(check_read=False);p=t["m_Shader"]
                key=resolve_pointer(name,ext,p)
                if key==shader:
                    keys.add((name,pid));c["exact_source_shader_materials"]+=1
                elif key is None:c["null_or_builtin_shader_pointer"]+=1
                else:c["other_source_shader_pointer"]+=1
            except Exception:c["shader_pointer_unproved"]+=1
        c["owners_scanned"]+=1
        del f,env;gc.collect()
    out["all_original_owner_material_census"]=dict(c)
    need(c["owners_scanned"]==82 and len(keys)==c["exact_source_shader_materials"]>0,"batch_source_material_population")
    return keys

def material_join(a,out,src,w,keys,sk,groups,shader,*,scene_snapshot=None):
    # Match actual C YAML shader edges and original owner/path identity.
    mt=defaultdict(list)
    for row in w["objects"]:
        if row["class_id"]==21 and row["exportable"]:mt[old.row_source(row)].append(row)
    mapping={};counts=Counter();wanted=defaultdict(set)
    for k in sorted(keys):
        rs=mt.get(k,[])
        if len(rs)!=1:
            counts["not_in_C_or_ambiguous"]+=1;continue
        try:mk=census.export_key(old.row_pointer(rs[0]))
        except ValueError:counts["unexportable_C_pointer"]+=1;continue
        need(mk not in mapping,"batch_material_export_links")
        mapping[mk]=k;wanted[mk[0]].add(mk[1])
    docs=graph.actual_docs(a.project,wanted,scene_snapshot=scene_snapshot)
    proved={}
    for mk,k in mapping.items():
        if mk not in docs or docs[mk][0]!=21:
            counts["actual_C_material_unproved"]+=1;continue
        try:
            actual=graph.actual_key(docs[mk][1]["m_Shader"],mk[0])
        except ValueError:
            counts["actual_C_shader_pointer_unproved"]+=1;continue
        if actual!=sk:
            counts["actual_C_shader_pointer_drift"]+=1;continue
        need(src.resolve(k[0],src.obj(k,"Material").read_typetree(check_read=False)["m_Shader"])==shader,"batch_source_identity")
        proved[mk]=k;counts["exact_original_and_C_shader_links"]+=1
    out["C_source_material_join_counts"]=dict(counts)
    g=dict(groups).get(sk[0])
    need(g is not None and g["material_documents"]==len(proved)>0 and g["scene_slots"]>0,"batch_fanout_population")
    out["every_C_dummy_material_in_target_group_source_identity_exact"]=True
    return proved

def slot_census(a,out,src,proved,ptr,guid,mats):
    # Non-admitting diagnostics for other materials. A linked renderer can
    # still lack other inputs. Never describe a marker delta as visual parity.
    idx=probe.file_index(a.project,{k[0] for k in proved});docs={};targets=set();rows=[]
    for mk,k in sorted(proved.items()):
        try:
            path=idx[mk[0]][0]
            if path not in docs:docs[path]=old.material_slots(a.project,path.relative_to(a.project))
            ds=[d for d in docs[path] if d[:2]==(mk[1],mk[0])]
            need(len(ds)==1,"batch_material_export_links");d=ds[0]
            orig=normalize_texenvs(src.obj(k,"Material").read_typetree()["m_SavedProperties"]["m_TexEnvs"])
            exp={name:(i,p,uv) for i,(name,(p,uv)) in enumerate(d[2])}
            need(len(exp)==len(d[2]),"batch_material_export_links")
            rows.append((d,k,orig,exp));targets.update(p[1] for _,p,_ in exp.values() if p[0])
        except Exception:rows.append(None)
    ti=probe.file_index(a.project,targets);typed={};summary=Counter();materials=Counter()
    for row in rows:
        if row is None:materials["slot_document_unproved"]+=1;continue
        d,k,orig,exp=row;local=Counter()
        local["extra_export_slots"]=len(exp.keys()-orig.keys())
        for name,((f,p),uv) in orig.items():
            if name not in exp:local["missing_export_slot"]+=1;continue
            i,pp,eu=exp[name]
            if uv is None or eu is None or len(uv)!=4 or len(eu)!=4 or any(not math.isfinite(x) for x in (*uv,*eu)) or any(abs(x-y)>1e-6 for x,y in zip(uv,eu)):
                local["uv_unproved"]+=1;continue
            if p==0:
                local["null_exact" if pp[0]==0 else "null_drift"]+=1;continue
            try:
                label,tr=old.category(pp,ptr,guid)
                if tr is None or not tr["exportable"] or not old.prove_slot(src,mats,d,i,tr,pp):
                    local["source_pointer_unproved"]+=1;continue
            except Exception:
                local["source_pointer_unproved"]+=1;continue
            if pp not in typed:
                if pp[1] not in ti:typed[pp]="typed_target_missing"
                else:
                    path,meta=ti[pp[1]]
                    try:typed[pp]="source_pointer_uv_typed" if reg.is_texture(path,meta,pp[0]) else "typed_target_rejected"
                    except (ValueError,reg.GuardError):typed[pp]="typed_target_rejected"
            local[typed[pp]]+=1
        summary.update(local)
        good=local["null_exact"]+local["source_pointer_uv_typed"]==len(orig) and not local["extra_export_slots"]
        materials["all_saved_slot_links_and_uv_typed" if good else "additional_slot_closure_required"]+=1
    out["C_same_shader_material_texture_slot_census"]=dict(summary)
    out["C_same_shader_material_slot_closure_counts"]=dict(materials)

def transaction(a,out,sk,raw,pre,groups,root,*,scene_snapshot=None):
    idx=probe.file_index(a.project,{sk[0]});target,meta=idx[sk[0]]
    need(sk[1]==4800000 and target.suffix==".shader","shader_transaction_target")
    oldraw=target.read_bytes();text=oldraw.decode("utf-8-sig")
    need("//DummyShaderTextExporter" in text and "DummyShaderTextExporter" not in raw.decode("utf8")
         and exported_shader_identity(text)==exported_shader_identity(raw.decode("utf8")),"batch_shader_candidate")
    before=inventory.inventory(a.project);rel=target.relative_to(a.project).as_posix()
    backup=root/"before.shader";new=root/"candidate.shader";backup.write_bytes(oldraw);new.write_bytes(raw)
    out["phase"]="shader_only_transaction"
    try:
        replace.replace_exact(target,new)
        after=inventory.inventory(a.project)
        need(aba.exact_other_assets(before,after,rel) and target.read_bytes()==raw,"shader_transaction_inventory")
        post,pg=fanout.scan(a.project,scene_snapshot=scene_snapshot)
        out["C_exact_shader_marker_delta"]=aba.validate_delta(pre,groups,post,pg,sk[0])
        out.update(shader_only_change_verified=True,original_shader_guid_and_meta_exact=True,
                   other_asset_files_protected=len(before[0])-1,unrelated_dummy_group_links_exact=True)
    finally:
        if target.read_bytes()!=oldraw:replace.replace_exact(target,backup)
        need(inventory.inventory(a.project)==before,"shader_transaction_rollback")
        end,eg=fanout.scan(a.project,scene_snapshot=scene_snapshot)
        need(end==pre and eg==groups,"shader_transaction_rollback")
        out["C_full_asset_and_fanout_rollback_exact"]=True

def stage(a,out):
    history()
    st=old.load(a.stage_receipt);p=old.load(a.private/"c-plan.json")
    c=old.load(a.bundle_private/"wm01-stage.json");s=old.load(a.bundle_private/"source.json")
    key=tuple(p["shader"]);raw=(a.bundle_private/"candidate.shader").read_bytes()
    need(st["status"]==distinct.STAGED and st["distinct_shader_fresh_candidate_staged"] is True
         and st["source_pass_modes_exact"] and st["original_C_source_bytes_reverified"]
         and p["run_id"]==c["run_id"]==a.run_id and key==(s["owner"],s["path_id"])
         and c["shader_sha"]==bundle.digest(raw) and c["source_sha"]==imp.digest(a.bundle_private/"source.json")
         and c["engine_sha"]==imp.digest(a.bundle_private/"engine.json"),"batch_stage_commitment")
    src=candidate.Frozen(a);w,ptr,guid,mats=large.indexes(a)
    trace=graph.trace_map(old.load(a.renderer_trace),{23,33,43})
    mt=graph.trace_map(w,{21,48});sk=census.export_key(mt[(48,*key)])
    need(s["owner_sha256"]==src.records["Raft_Data/"+key[0]][2],"batch_source_identity")
    src.obj(key,"Shader")
    pre,groups=fanout.scan(a.project)
    with tempfile.TemporaryDirectory(prefix="wm01-batch-private-",dir=a.out.parent) as td:
        root=Path(td)
        paths,records=owners.acquire(a,src,root,out)
        keys=collect_materials(paths,records,key,out)
        need(tuple(p["candidate"]["material"]) in keys,"batch_source_material_population")
        out["phase"]="exact_source_C_join"
        proved=material_join(a,out,src,w,keys,sk,groups,key)
        linked=set(proved.values())
        scope={k:(None,0,"source_linked_export_shader" if k in linked else "source_shader_not_in_C") for k in keys}
        baseline=dict(scanned=0,matching=0,used=set(),states=Counter())
        for label,names in (("scenes",owners.SCENES),("resource_templates",owners.RESOURCES)):
            group=owners.new_group()
            for name in names:
                owners.scan_owner(name,paths[name],records,scope,trace,group,paths,baseline)
                out[label]=owners.safe_group(group)
            need(group["counts"]["serialized_owners_scanned"]==len(names),"batch_scope_complete")
        out["resource_template_activity_is_not_runtime_activity"]=True
        out["phase"]="same_shader_texture_closure"
        slot_census(a,out,src,proved,ptr,guid,mats)
        transaction(a,out,sk,raw,pre,groups,root)
    need(large.stage_inventory(a,src)==dict(p["before_source"],**p["additions"]),"batch_source_reverified")
    out.update(status=STAGED,phase="complete",exact_source_shader_scope_census_complete=True,
               original_C_source_bytes_reverified=True,marker_delta_is_not_visual_equivalence=True)
    # Same-run fresh bundle verification must succeed before the final PASS.
    proof=dict(schema=1,run_id=a.run_id,shader_sha=c["shader_sha"],stage_report_sha=bundle.digest(bundle.packed(out)))
    (a.bundle_private/"wm01-batch-stage.json").write_bytes(bundle.packed(proof))

def verify(a,out):
    history();c=prior.bind_fresh(a,out);proof=old.load(a.bundle_private/"wm01-batch-stage.json")
    r=old.load(a.batch_receipt)
    need(proof==dict(schema=1,run_id=a.run_id,shader_sha=c["shader_sha"],stage_report_sha=bundle.digest(bundle.packed(r)))
         and r["status"]==STAGED and r["exact_source_shader_scope_census_complete"] is True
         and r["every_C_dummy_material_in_target_group_source_identity_exact"] is True
         and r["shader_only_change_verified"] is True and r["C_full_asset_and_fanout_rollback_exact"] is True
         and r["original_C_source_bytes_reverified"] is True,"batch_stage_commitment")
    out.update(status=PASS,phase="complete",fresh_distinct_candidate_android_bundle_and_exact_batch_ABA_verified=True,
               exact_C_shader_marker_delta=r["C_exact_shader_marker_delta"],source_scene_consumer_counts=r["scenes"],
               source_resource_template_consumer_counts=r["resource_templates"],
               C_same_shader_material_slot_closure_counts=r["C_same_shader_material_slot_closure_counts"],
               C_full_asset_and_fanout_rollback_exact=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","private","stage-receipt","batch-receipt","bundle-private","bundle-receipt","out"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_game_runtime_verified=False,android_device=False,
             original_payload_exported=False,original_identifiers_exported=False,production=False,XAPK=False,
             new_batch_renderer_draw_verified=False,original_shader_installed_in_production=False,
             guard_relaxed=False,resource_template_activity_is_not_runtime_activity=True)
    try:
        with (a.out.parent/("wm01-shader-batch-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,out)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure";out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_SHADER_BATCH_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==(STAGED if a.mode=="stage" else PASS) else 2
if __name__=="__main__":raise SystemExit(main())
