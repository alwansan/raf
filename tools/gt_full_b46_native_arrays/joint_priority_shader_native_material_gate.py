"""Priority exact-source pair Unity binary diagnostic (private only).

Select exact complete pass cohorts by original renderer-slot weight, not names
or export GUID across runs. Already-proved baseline Shader48 excluded. If no
whole pass fits, choose original pairs without inventing a missing stage.
Translation/ABI are isolated host proof, never an actual game shader claim.
"""
import argparse,contextlib,json,tempfile,unittest,hashlib,os,re
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_shader_audit as shader
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_shader_closure as closure
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_array_varying_ab as ab
from tools.gt_full_b46_native_arrays import direct_array_combined_pin_witness as pin
from tools.gt_full_b46_native_arrays import shader_translation as tr
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts import gt_zip2_payloads as zip2
from scripts.gt_original_921_keyword_routes import keyword_routes,shaderlab_layout
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import direct_array_projected_unity_stage as markers
from tools.gt_full_b46_native_arrays import direct_array_projected_unity_audit as binary

MAX_PROGRAMS=256
MAX_ROWS=512
MAX_CODE_BYTES=96*1024**2
MAX_PASSES=4
# The prior selector caps are frozen for deterministic receipt replay.
# The residual selection is a single, separately bounded full inventory.
MAX_REMAINING_PROGRAMS=512
MAX_REMAINING_ROWS=512
MAX_REMAINING_PASSES=29
MAX_COMBINED=256
def need(ok,code):gate.need(ok,code)

def selection(cohort,weights):
    # cohort maps shader -> (rows,codes,pairs). Select at most four entire
    # source pass populations, including unpaired stages. No stage is inferred.
    selected={};allcodes={};seen_passes=0;rows_count=0;byte_count=0
    for key in sorted(cohort,key=lambda k:(-weights[k],k)):
        rows,codes,pairs=cohort[key]
        scopes=sorted({r[:2] for r in rows})
        for scope in scopes:
            local={r for r in rows if r[:2]==scope}
            if not any(v in local and f in local for v,f in pairs):continue
            ids={rows[r][2] for r in local}
            new={x:codes[x] for x in ids if x not in allcodes}
            need(all(x not in allcodes or allcodes[x]==codes[x] for x in ids),"priority_program_identity")
            n=sum(map(len,new.values()))
            if seen_passes==MAX_PASSES or rows_count+len(local)>MAX_ROWS or len(allcodes)+len(new)>MAX_PROGRAMS or byte_count+n>MAX_CODE_BYTES:continue
            selected.setdefault(key,set()).update(local);allcodes.update(new);seen_passes+=1;rows_count+=len(local);byte_count+=n
    mode="whole_source_passes"
    if not selected:
        mode="bounded_exact_pairs"
        for key in sorted(cohort,key=lambda k:(-weights[k],k)):
            rows,codes,pairs=cohort[key]
            for v,f in sorted(pairs,key=lambda z:tuple(str(x) for k in z for x in k)):
                local={v,f};ids={rows[r][2] for r in local}
                new={x:codes[x] for x in ids if x not in allcodes}
                n=sum(map(len,new.values()))
                if rows_count+2>MAX_ROWS or len(allcodes)+len(new)>MAX_PROGRAMS or byte_count+n>MAX_CODE_BYTES:continue
                need(not (local&selected.get(key,set())),"priority_pair_alias")
                selected.setdefault(key,set()).update(local);allcodes.update(new);rows_count+=2;byte_count+=n
            if selected:break
    need(selected and 0<len(allcodes)<=MAX_PROGRAMS and rows_count<=MAX_ROWS and byte_count<=MAX_CODE_BYTES,"priority_selection")
    need({cohort[k][0][r][2] for k,rs in selected.items() for r in rs}==set(allcodes),"priority_code_partition")
    return selected,allcodes,mode,seen_passes

def remaining_cohort(cohort,chosen):
    # Remove all rows belonging to prior selected source pass scopes.
    # Keep stage/program identities private, and count shared program bytes separately.
    result={}
    for k,(rows,codes,pairs) in cohort.items():
        excluded={r[:2] for r in chosen.get(k,set())}
        remaining={r:v for r,v in rows.items() if r[:2] not in excluded}
        if not remaining:continue
        ids={v[2] for v in remaining.values()}
        result[k]=(remaining,{i:codes[i] for i in ids},[(v,f) for v,f in pairs if v in remaining and f in remaining])
    return result

def translated(codes,root):
    root.mkdir(mode=0o700)
    dirs={k:root/("program-%03d"%i) for i,k in enumerate(sorted(codes))}
    def one(k):
        try:
            dirs[k].mkdir(mode=0o700);need(hashlib.sha256(codes[k]).hexdigest()==k[1],"priority_program_hash")
            return k,tr.state_of(abi.translate(codes[k],k[0],dirs[k]),k,codes[k])
        except Exception:return k,tr.STATES[4]
    with ThreadPoolExecutor(max_workers=2) as workers:results=dict(workers.map(one,sorted(codes)))
    need(set(results)==set(codes),"priority_translation_partition")
    return dirs,results

def prepare_priority(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["prior_selected_630_graph_exact"] is True,"priority_prior")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"]
    need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"priority_instance")
    mats={tuple(k) for k in plan["targets"] if k[0]==21}
    keys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    need(len(mats)==203 and len(keys)==11,"priority_scope")
    bindings={}
    for k,t,ext in payload.source_trees(root,known,mats):
        need(t is not None,"priority_material_tree")
        s=resolve_pointer(k[1],ext,t["m_Shader"]);bindings[k]=(48,*s) if s else None
    _,weights,unresolved=shader.consumer_weights(plan["origin_edges"],mats,bindings,keys)
    maps,bad,aliases=link.target_maps(((mt,{48}),),keys);kinds=shader.trace_kind(mt,keys,maps)
    paths=probe.file_index(project,{v[0] for k,v in maps.items() if k not in aliases})
    previous={(48,*row["shader"]) for row in old["rows"]}
    need(len(previous)==1,"priority_baseline_scope")
    cohort={};trees={};stats=Counter();dummy_weight=0
    out["phase"]="exact_dummy_identity"
    for k,t,_ in payload.source_trees(root,known,keys):
        need(t is not None,"priority_shader_tree")
        if k not in maps or k in aliases:stats["non_native_trace"]+=1;continue
        g,fid=maps[k];path,meta=paths[g]
        need(shader.importer_state(path,meta,fid,kinds[k]),"priority_shader_importer")
        q=closure.inspect_text(t["m_ParsedForm"],native.snapshot(path,32*1024**2).decode("utf-8-sig"))
        if q["shader_export_classification"]!="DUMMY_SHADERLAB_EXPORT":stats["not_dummy"]+=1;continue
        dummy_weight+=weights[k];stats["dummy"]+=1
        if k in previous:stats["prior_baseline_shader_excluded"]+=1;continue
        sub,n,rows,codes,pairs=direct.program_inventory(t)
        tables=[abi.records(parts) for platform,parts in abi.decoded_platforms(t) if platform==4]
        need(len(tables)==1,"priority_program_table")
        cohort[k]=(rows,codes,pairs);trees[k]=(t["m_ParsedForm"],tables[0])
    need(stats["dummy"]==8 and dummy_weight==9090 and cohort,"priority_dummy_scope")
    previous_actual=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-expanded-shader-priority-recovery-actual-47488588727.json").read_text())
    o=previous_actual["observed"]
    need(previous_actual["actual_run"]==47488588727 and o["source_unchanged"] is True and o["complete_selected_pass_abi_count"]==4 and o["stage_abi_states"]=={"complete":74} and o["combined_pair_counts"]=={"attempted":8,"exact_pair_cpu_vulkan_interface":8},"next_prior_receipt")
    prior_chosen,prior_codes,prior_mode,prior_passes=selection(cohort,weights)
    need(prior_mode=="whole_source_passes" and prior_passes==o["selected_whole_source_passes"]==4 and sum(map(len,prior_chosen.values()))==o["selected_stage_rows"]==74 and len(prior_codes)==o["selected_programs"]==58 and sum(map(len,prior_codes.values()))==o["selected_program_bytes"]==249164 and len(prior_chosen)==o["selected_shaders"]==1 and sum(weights[k] for k in prior_chosen)==o["source_shader_renderer_weight"]==5883,"next_prior_selection_drift")
    r=json.loads(Path("clients/GT/sessions/20261129-top-material-engine-context/flagged-expanded-shader-remaining-cohorts-actual-47496018504.json").read_text())
    need(r["actual_run"]==47496018504 and r["observed"]["all_dummy_source_stage_abi_exact_across_three_receipts"] is True and r["observed"]["all_dummy_source_stage_rows"]==488 and r["observed"]["all_dummy_distinct_programs"]==363,"unity_prior_residual")
    key=next(iter(prior_chosen));rows,codes,pairs=cohort[key];parsed,table=trees[key]
    need(set(rows)==prior_chosen[key] and len(pairs)==33 and len(rows)-2*len(pairs)==8 and len(parsed["m_SubShaders"])==1 and len(parsed["m_SubShaders"][0]["m_Passes"])==4 and all(x["m_Type"]==0 for x in parsed["m_SubShaders"][0]["m_Passes"]),"unity_exact_source_scope")
    pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
    packet,_=keyword_routes(parsed,pairlist,orphans,passes);routes=candidate.exact_route_pairs(parsed,rows,pairs,packet)
    need(list(routes)==[(0,i) for i in range(4)] and sum(map(len,routes.values()))==33 and len(orphans)==8,"unity_pair_scope")
    assets=a.project/"Assets"/"GTPrivateArray";need(a.project.is_dir() and a.editor_private.is_dir() and not assets.exists() and not (a.editor_private/"compile-plan.json").exists(),"unity_private_destination")
    assets.mkdir(mode=0o700);out["phase"]="source_layout"
    try:
        layout,_=shaderlab_layout(parsed,passes,expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    except ValueError as ex:
        # Only a bounded token-shaped rejection category may reach public logs.
        reason=ex.args[0] if len(ex.args)==1 and type(ex.args[0]) is str and re.fullmatch(r"original_[a-z0-9_]{1,80}",ex.args[0]) else "source_layout_unproved"
        out["layout_rejection"]=reason
        raise ValueError("unity_source_layout")
    counts=Counter();pass_codes=[];expected=[]
    with tempfile.TemporaryDirectory(prefix="priority-unity-private-",dir=p) as tmp:
        work=Path(tmp);out["phase"]="translate_required_programs"
        dirs,results=translated(prior_codes,work/"programs")
        need(all(v==tr.STATES[0] for v in results.values()),"unity_translation")
        out["phase"]="compose_exact_pairs";cache={}
        for scope,group in routes.items():
            texts=[];exp=[]
            for j,(v,f) in enumerate(group):
                _,text,original=ab.pair_sources(parsed,table,rows,v,f,dirs,codes,cache)
                spans,_=pin.combined_pin_spans(text,original)
                need(len(spans)==sum(map(len,original)),"unity_source_pins")
                text=markers.marked(text,scope[1],j)
                with tempfile.TemporaryDirectory(prefix="pair-",dir=work) as d:
                    _,vs,_=pin.compile_one(text,1,Path(d),"expected-vs")
                    _,fs,_=pin.compile_one(text,0,Path(d),"expected-fs")
                need(set(vs)==original[0] and set(fs)==original[1] and all(vs.get(k)==t for k,t in fs.items()),"unity_source_interface")
                exp.append(dict(vertex_outputs=vs,fragment_inputs=fs));texts.append(text)
                counts["paired_routes"]+=1;counts["expected_locations"]+=len(vs)+len(fs)
            pass_codes.append(texts);expected.append(exp)
        out["phase"]="wrapper"
        wrapper=candidate.wrap(layout,pass_codes);raw=wrapper.encode("utf8")
        need(len(markers.MARKER.findall(wrapper))==len(set(markers.MARKER.findall(wrapper)))==33 and counts["paired_routes"]==33,"unity_marker_scope")
        (assets/"00.shader").write_bytes(raw)
        item=dict(asset="Assets/GTPrivateArray/00.shader",sha256=hashlib.sha256(raw).hexdigest(),routes=[len(x) for x in pass_codes],subPassCounts=[4],consumers=5883,expected_interfaces=expected,guid=maps[key][0],fileId=maps[key][1])
        (a.editor_private/"compile-plan.json").write_text(json.dumps(dict(schema=1,shaders=[item])),encoding="utf8")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"priority_source_hash")
    out.update(status="STAGED_PRIORITY_EXACT_PAIR_UNITY_WRAPPER",phase="complete",source_unchanged=True,shader_count=1,source_passes=4,source_stage_rows=74,exact_source_pair_routes=33,unpaired_source_stage_rows_not_projected=8,source_renderer_weight=5883,expected_interface_locations=counts["expected_locations"],private_diagnostic_selectors_only=True)


from types import SimpleNamespace
import shutil
from tools.gt_full_b46_native_arrays import flagged_expanded_material_pointer_repair as repair

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")

def stage(a,out):
    prior=json.loads((BASE/"flagged-expanded-material-pointer-repair-actual-47502215693.json").read_text())
    pr=prior["observed"]
    need(prior["actual_run"]==47502215693 and pr["actual_material_texture_links_verified"] is True and pr["all_507_source_usage_metadata_exact"] is True and pr["post_text_saved_numeric_and_keyword_values_exact"] is True and pr["actual_all_material_shader_identities_exact"] is True,"joint_prior_material")
    previous=json.loads((BASE/"joint-priority-shader-native-material-actual-47504811337.json").read_text())
    old=previous["observed"]
    need(previous["actual_run"]==47504811337 and previous["job_conclusion"]=="failure" and old["rejection"]=="joint_compiler_guard" and old["actual_material_texture_links_verified"] is True and old["jointMaterialAllSlotsExact"]==3 and old["jointDeclaredTextureLinksExact"]==old["jointDeclaredUvExact"]==15,"joint_prior_guard_rejection")
    kw=json.loads((BASE/"expanded-material-keyword-route-census-actual-47502902527.json").read_text())
    u=json.loads((BASE/"flagged-priority-shader-unity-modules-actual-47497802312.json").read_text())
    need(kw["actual_run"]==47502902527 and kw["observed"]["source_material_scope"]=={"materials":53,"renderer_slots":9090} and u["actual_run"]==47497802312 and u["observed"]["all_33_exact_source_pair_unity_interfaces_verified"] is True,"joint_prior_shader")
    native_stage={};out["phase"]="native_material_stage"
    repair.stage(a,native_stage)
    need(native_stage["status"]=="STAGED_EXPANDED_MATERIAL_POINTER_REPAIR" and native_stage["source_unchanged"] is True and native_stage["native_candidate_count"]==507 and native_stage["material_count"]==201 and native_stage["material_counts"]["nonnull_slots"]==602,"joint_native_stage")
    folder=a.private/"expanded-native-join";pp=folder/"texture-join-plan.json"
    plan=json.loads(pp.read_text())
    out["phase"]="priority_wrapper_stage";shader_stage={}
    with tempfile.TemporaryDirectory(prefix="joint-priority-wrapper-",dir=a.private) as d:
        temp=Path(d);project=temp/"project";priv=temp/"private"
        project.mkdir();(project/"Assets").mkdir();priv.mkdir()
        args=SimpleNamespace(zip2=a.zip2,private=a.private,receipt=a.receipt,project=project,editor_private=priv)
        prepare_priority(args,shader_stage)
        need(shader_stage["status"]=="STAGED_PRIORITY_EXACT_PAIR_UNITY_WRAPPER" and shader_stage["source_unchanged"] is True and shader_stage["exact_source_pair_routes"]==33 and shader_stage["expected_interface_locations"]==402,"joint_shader_stage")
        cp=json.loads((priv/"compile-plan.json").read_text())
        need(cp["schema"]==1 and len(cp["shaders"])==1,"joint_compile_plan")
        item=cp["shaders"][0]
        matches=[x for x in plan["shaders"] if (x["guid"],x["fileId"])==(item["guid"],item["fileId"])]
        need(len(matches)==1 and item["fileId"]==4800000,"joint_shader_identity")
        target=matches[0];idx=target["index"]
        source=folder/("shader-%03d.shader"%idx)
        raw=(project/item["asset"]).read_bytes()
        need(hashlib.sha256(raw).hexdigest()==item["sha256"] and zip2.fingerprint(source)[1]==target["assetSha"] and target["assetSha"]!=item["sha256"] and zip2.fingerprint(source.with_name(source.name+".meta"))[1]==target["metaSha"],"joint_shader_packet")
        bound=[m for m in plan["materials"] if (m["shaderGuid"],m["shaderFileId"])==(item["guid"],item["fileId"])]
        need(0<len(bound)<=53 and all(m["exportSlotsExact"] for m in bound),"joint_bound_materials")
        # The exact unmodified original export and packet remain as private
        # witnesses. Only the diagnostic shader asset bytes are substituted.
        shutil.copyfile(pp,folder/"original-texture-join-plan.json")
        shutil.copyfile(source,folder/"original-priority.shader")
        source.write_bytes(raw);target["assetSha"]=item["sha256"]
        plan.update(jointShaderIndex=idx,jointMaterialCount=len(bound),jointSlotCount=sum(len(m["slots"]) for m in bound),jointNonNullCount=sum(s["textureIndex"]>=0 for m in bound for s in m["slots"]))
        item["asset"]="Assets/GTNativeShaders/shader-%03d.shader"%idx
        (folder/"joint-compile-plan.json").write_text(json.dumps(cp),encoding="utf8")
        pp.write_text(json.dumps(plan,allow_nan=False,separators=(",",":")),encoding="utf8")
    out.update(native_stage)
    out.update(status="STAGED_JOINT_PRIORITY_SHADER_NATIVE_MATERIALS",phase="complete",joint_shader_count=1,joint_material_count=plan["jointMaterialCount"],joint_slot_count=plan["jointSlotCount"],joint_nonnull_count=plan["jointNonNullCount"],joint_renderer_slot_weight=5883,joint_source_pair_routes=33,joint_source_passes=4,joint_expected_locations=402,joint_unpaired_source_stages_excluded=8,private_diagnostic_selectors_only=True)

def audit(a,out):
    s=json.loads(a.receipt.read_text());need(s["status"]=="STAGED_JOINT_PRIORITY_SHADER_NATIVE_MATERIALS" and s["joint_source_pair_routes"]==33 and s["joint_renderer_slot_weight"]==5883,"joint_stage_receipt")
    # Preserve the exact independently audited texture/material proof.
    repair.audit(a,out)
    out["phase"]="joint_shader_audit"
    folder=a.private/"native-join";plan=json.loads((folder/"texture-join-plan.json").read_text())
    original=json.loads((folder/"original-texture-join-plan.json").read_text())
    cp=json.loads((folder/"joint-compile-plan.json").read_text());item=cp["shaders"][0]
    idx=plan["jointShaderIndex"];target=plan["shaders"][idx]
    need(cp["schema"]==1 and len(cp["shaders"])==1 and target["guid"]==item["guid"] and target["fileId"]==item["fileId"]==4800000 and target["assetSha"]==item["sha256"],"joint_shader_identity")
    old=original["shaders"][idx]
    need(zip2.fingerprint(folder/"original-priority.shader")[1]==old["assetSha"] and old["assetSha"]!=target["assetSha"] and old["metaSha"]==target["metaSha"],"joint_original_shader_unchanged")
    # Only the one shader body and authored joint-plan counters can differ.
    base=dict(plan);base["shaders"]=[dict(x) for x in plan["shaders"]];base["shaders"][idx]["assetSha"]=old["assetSha"]
    for k in ("jointShaderIndex","jointMaterialCount","jointSlotCount","jointNonNullCount"):base.pop(k)
    need(base==original,"joint_original_plan_unchanged")
    asset="Assets/GTNativeShaders/shader-%03d.shader"%idx
    need(item["asset"]==asset and zip2.fingerprint(a.project/asset)[1]==item["sha256"] and zip2.fingerprint(Path(str(a.project/asset)+".meta"))[1]==target["metaSha"],"joint_actual_asset")
    r=json.loads((a.private/"expanded-native-result.json").read_text())
    bound=[m for m in plan["materials"] if (m["shaderGuid"],m["shaderFileId"])==(item["guid"],item["fileId"])]
    n=len(bound);slots=sum(len(m["slots"]) for m in bound);nn=sum(v["textureIndex"]>=0 for m in bound for v in m["slots"])
    need(n==s["joint_material_count"]==plan["jointMaterialCount"] and slots==s["joint_slot_count"]==plan["jointSlotCount"] and nn==s["joint_nonnull_count"]==plan["jointNonNullCount"],"joint_bound_materials")
    fields="jointShaderImported jointShaderNoErrors jointMaterialsAttempted jointMaterialIdentityExact jointMaterialShaderExact jointMaterialAllSlotsExact jointDeclaredTextureSlots jointDeclaredTextureLinksExact jointDeclaredUvExact jointUndeclaredSavedTextureSlots".split()
    for k in fields:
        need(type(r[k]) is int and r[k]>=0,"joint_editor_count");out[k]=r[k]
    need(r["jointShaderNoErrors"]<=r["jointShaderImported"]<=1 and r["jointMaterialAllSlotsExact"]<=r["jointMaterialShaderExact"]<=r["jointMaterialsAttempted"]<=n and r["jointMaterialIdentityExact"]<=r["jointMaterialsAttempted"] and r["jointDeclaredTextureSlots"]+r["jointUndeclaredSavedTextureSlots"]<=slots and r["jointDeclaredTextureLinksExact"]<=r["jointDeclaredTextureSlots"] and r["jointDeclaredUvExact"]<=r["jointDeclaredTextureSlots"],"joint_editor_count")
    linked=(out["actual_material_texture_links_verified"] is True and out["actual_all_material_shader_identities_exact"] is True and r["jointShaderNoErrors"]==r["jointShaderImported"]==1 and r["jointMaterialsAttempted"]==r["jointMaterialIdentityExact"]==r["jointMaterialShaderExact"]==r["jointMaterialAllSlotsExact"]==n and r["jointDeclaredTextureLinksExact"]==r["jointDeclaredUvExact"]==r["jointDeclaredTextureSlots"] and r["jointDeclaredTextureSlots"]+r["jointUndeclaredSavedTextureSlots"]==slots)
    # A later compiler guard failure must not erase the completed native
    # material-to-restored-shader observation.
    out.update(joint_material_count=n,joint_slot_count=slots,joint_nonnull_count=nn,joint_renderer_slot_weight=5883,joint_original_export_shader_unchanged=True,joint_materials_linked_to_restored_shader_exact=linked,joint_compiler_guard_verified=False,joint_33_exact_unity_interfaces_verified=False,joint_import_and_compiler_verified=False)
    jr=json.loads((folder/"joint-compiler-result.json").read_text())
    need(jr["runId"]==a.run_id and jr["unityVersion"]=="2021.3.45f2" and jr["guardVerified"] is True and jr["vulkan"] is True and jr["planScope"] is True and len(jr["rows"])==1,"joint_compiler_guard")
    out["joint_compiler_guard_verified"]=True
    row=jr["rows"][0];routes=item["routes"];ex=item["expected_interfaces"]
    need(len(routes)==len(ex)==4 and sum(routes)==33 and all(len(e)==v for e,v in zip(ex,routes,strict=True)) and row["shaderIndex"]==0 and row["expectedPasses"]==4 and row["expectedRoutes"]==33,"joint_compiler_scope")
    keys=[(j,k) for j,nr in enumerate(routes) for k in range(nr)]
    counts=Counter();states=Counter();seen=set()
    need(len(row["routes"])==row["visitedRoutes"]<=33,"joint_compiler_scope")
    with tempfile.TemporaryDirectory(prefix="joint-unity-binary-",dir=a.private) as d:
        for (j,k),q in zip(keys,row["routes"]):
            need((q["pass"],q["ordinal"])==(j,k) and all(type(q[t]) is bool for t in ("preprocessSuccess","markerExact","compileSuccess","errors","exception")),"joint_route_identity")
            if not(q["preprocessSuccess"] and q["markerExact"] and q["compileSuccess"] and not q["errors"] and not q["exception"] and q["bytes"]):
                states["compile_or_marker_unproved"]+=1;continue
            f=folder/("combined-00-%02d-%04d.bin"%(j,k))
            need(f.is_file() and not f.is_symlink() and f.stat().st_size==q["bytes"] and 0<q["bytes"]<=16*1024*1024 and f.name not in seen,"joint_binary_identity")
            raw=f.read_bytes();need(hashlib.sha256(raw).hexdigest()==q["sha256"],"joint_binary_digest")
            seen.add(f.name);state,c=binary.inspect(raw,a.decoder,Path(d),ex[j][k]);states[state]+=1;counts.update(c)
    states["route_not_visited"]+=33-len(row["routes"])
    need(sum(states.values())==33 and seen=={x.name for x in folder.glob("combined-*.bin")},"joint_binary_partition")
    compiler=(jr["phase"]=="complete" and all(row[k] is True for k in ("identity","imported","serializedScope","complete")) and row["importHasError"] is False and row["actualPasses"]==4 and states["unity_pair_exact_source_interface"]==33 and counts["validated_combined_modules"]==66 and counts["vertex_exact_location_types"]+counts["fragment_exact_location_types"]==402)
    out.update(status="OBSERVED_JOINT_PRIORITY_SHADER_NATIVE_MATERIALS",phase="complete",joint_material_count=n,joint_slot_count=slots,joint_nonnull_count=nn,joint_renderer_slot_weight=5883,joint_route_module_states=dict(states),joint_interface_counts=dict(counts),joint_original_export_shader_unchanged=True,joint_materials_linked_to_restored_shader_exact=linked,joint_33_exact_unity_interfaces_verified=compiler,joint_import_and_compiler_verified=linked and compiler,joint_unpaired_source_stages_excluded=8,private_diagnostic_selectors_only=True,original_runtime_keyword_route_verified=False,whole_program_equivalence_verified=False,actual_android_rendering_verified=False)

class Controls(unittest.TestCase):
    def test_prior_original_plan_repair_scope(self):
        g="a"*32
        plan={"shaders":[{"guid":g,"assetSha":"a","metaSha":"m"}],"materials":[{"shaderGuid":g}]}
        updated=json.loads(json.dumps(plan));updated["shaders"][0]["assetSha"]="b"
        self.assertNotEqual(plan,updated)
        updated["shaders"][0]["assetSha"]="a"
        self.assertEqual(plan,updated)
    def test_compiler_interface(self):
        self.assertEqual(binary.compare({3:"vec4"},{3:"vec4"},{"vertex_outputs":{"3":"vec4"},"fragment_inputs":{"3":"vec4"}})[0],"unity_pair_exact_source_interface")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("stage","audit"))
    for k in ("private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    for k in ("zip2","project","decoder"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run-id");a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_JOINT_PRIORITY_SHADER_NATIVE_MATERIALS",phase="start",original_payload_exported=False,original_identifiers_exported=False,production=False,device=False,XAPK=False,original_runtime_keyword_route_verified=False)
    try:
        with (a.private/("joint-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"stage":stage,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproved"
        out["status"]="INCONCLUSIVE_JOINT_PRIORITY_SHADER_NATIVE_MATERIALS"
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and ex.args[0] in ("joint_prior_material","joint_prior_guard_rejection","joint_prior_shader","joint_native_stage","joint_shader_stage","joint_compile_plan","joint_shader_identity","joint_shader_packet","joint_bound_materials","joint_stage_receipt","joint_original_shader_unchanged","joint_original_plan_unchanged","joint_actual_asset","joint_editor_count","joint_compiler_guard","joint_compiler_scope","joint_route_identity","joint_binary_identity","joint_binary_digest","joint_binary_partition"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print("GT_JOINT_PRIORITY_SHADER_NATIVE_MATERIALS "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
