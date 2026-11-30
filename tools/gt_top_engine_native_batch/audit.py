"""Multi-material same-export native consumer integration, private Unity only.
No original assets/identifiers/pixel data are published. Distinct source-matched
representatives, not 855 actual renderer executions or production admission."""
import argparse
import copy
from collections import Counter,defaultdict
import json
from pathlib import Path
import shutil
import numpy as np
from tools.gt_top_engine_native_consumer import audit as previous
from tools.gt_top_engine_native_cohort import audit as native

STATUS="OBSERVED_BATCH_FIRST_DRAW_KEYWORD_ORIGIN"
need=native.need
digest=native.digest
dump=native.dump
HERE=Path(__file__).parent
MAX_PER_GROUP=6
MIN_PER_GROUP=4
CHECK_BUDGET=32

def history():
    previous.history()
    q=json.loads((previous.SESSION/"actual-46388391480.json").read_text())
    need(q["run"]==46388391480 and q["head"]=="9892ca5f112af3dd27b7320e8578fa98ed7161b0"
         and q["status"]==previous.FACTOR_STATUS and q["factor_contribution_classification"]=="alpha_only"
         and q["factor_alpha_edge_contribution_differences"]==19220 and q["factor_rgb_edge_contribution_differences"]==0
         and q["factor_gpu_samples"]==2132 and q["editor_captures"]==48 and q["prior_aggregate_shape_reproduced"]
         and q["fragment_discard_verified"] is False,"previous_factor_actual")
    b=json.loads((previous.SESSION/"actual-46390060873.json").read_text())
    need(b["run"]==46390060873 and b["head"]=="0923015b98aa2b833f4a761d02af41621c479427"
         and b["status"]=="INCONCLUSIVE" and b["actual_captures"]==144 and b["actual_draw_cases_verified"]==7
         and b["actual_materials_verified"]==b["actual_meshes_verified"]==12
         and b["case_failure_categories"]=={"InvalidOperationException":5}
         and b["failure_reason"]=="editor_completion","previous_batch_failure")
    d=json.loads((previous.SESSION/"actual-46393243695.json").read_text())
    need(d["run"]==46393243695 and d["head"]=="3d308a44c4196d5e1db17996afa4c8063adbab3b"
         and d["case_failure_checkpoints"]=={"keyword_final":5} and d["actual_draw_cases_verified"]==7
         and d["pixel_observation_cases"]==12 and d["keyword_transition_cases"]==5
         and d["initial_keyword_strict_gate_preserved"] is True,"previous_keyword_actual")

def key(m):
    return m["guid"],m["file_id"]

def groups(cfg,graphs,exclude_m,exclude_x):
    mat_by_key={key(m):m for m in cfg["materials"]}
    by_mat=defaultdict(list)
    for rk,(src,keys) in graphs.items():
        _,_,mk,xk=keys
        if mk not in exclude_m and xk not in exclude_x and mk in mat_by_key:
            by_mat[mk].append((rk,src,xk))
    result={0:[],1:[]}
    for mk,rows in by_mat.items():
        m=mat_by_key[mk];counts=Counter(s["cls"] for s in m["slots"])
        if len(m["slots"])!=6 or set(counts)-{0,28,187} or counts[28]<1 or counts[187]>1:continue
        result[counts[187]].append((m,sorted(rows)))
    for n in result:
        result[n].sort(key=lambda t:(-t[0]["graph_count"],t[1][0][1]))
    return result

def mesh_blob(a,source,idx,rev,xk,i):
    from scripts import gt_verify_original_mesh_export as geo
    p=idx[xk[0]][0]
    need(p.suffix==".asset" and 0<p.stat().st_size<=64*1024*1024,"mesh_extent")
    tree=source.obj(rev[xk],"Mesh").read_typetree()
    name,_,size=geo.source_stream_descriptor(tree["m_StreamData"])
    if size and not (a.original/"Raft_Data"/name).is_file():raise ValueError("stream_not_prepared")
    src=geo.source_geometry(tree,a.original/"Raft_Data",source.records,set())
    exp=geo.export_geometry(p,xk[1]);diff,_=geo.compare_geometry(src,exp)
    need(not diff,"geometry_drift")
    n=src["vertex_count"];vb,vs=src["vertex_buffer"];ib,ix=src["index_buffer"]
    streams={c[0] for c in src["vertex_channels"] if c[3]}
    need(n>0 and vb>0 and vb%n==0 and ib>0 and len(src["submesh_ranges"])==1
         and src["submesh_ranges"][0][2]==0 and streams=={0} and src["index_format"] in (0,1),"mesh_descriptor")
    raw=p.read_bytes();meta=p.with_name(p.name+".meta").read_bytes();need(0<len(meta)<=256*1024,"mesh_extent")
    token="batch-mesh-%02d"%i
    row=dict(asset_path="Assets/GTLink/Mesh/Batch%02d.asset"%i,blob=token+".bytes",meta_blob=token+".meta.bytes",
             sha256=digest(raw),meta_sha256=digest(meta),guid=xk[0],file_id=xk[1])
    (a.private/row["blob"]).write_bytes(raw);(a.private/row["meta_blob"]).write_bytes(meta)
    return dict(mesh=row,vertex_count=n,vertex_bytes=vb,vertex_sha=vs,index_bytes=ib,index_sha=ix,
                index_format=src["index_format"],mesh_stride=vb//n,source_geometry_exact=True)

def stage(a,out):
    from tools.gt_top_original_renderer import probe as graph
    from tools.gt_top_engine_export_transaction import audit as tx
    from tools.gt_top_engine_full_candidate import audit as shader
    from tools.gt_top_engine_cohort_payload.audit import FrozenSource
    from tools.gt_top_resource_closure import probe as resources
    history()
    need(a.private.name=="gt-mip-import-private" and a.unity_project.name=="gt-mip-import-project"
         and a.private.resolve().parent==a.unity_project.resolve().parent,"disposable_scope")
    out["phase"]="same_export_native_plan";native.stage(a,{})
    cfg=json.loads((a.private/"input.json").read_text());plan=json.loads(a.plan.read_text());sk=tuple(plan["shader"])
    w,r=[json.loads(p.read_text()) for p in (a.w1,a.renderer_trace)]
    mt=graph.trace_map(w,{21,48});rt=graph.trace_map(r,{23,33,43})
    prior_m=graph.native_key(mt[(21,*plan["material"])]);prior_x=graph.native_key(rt[(43,*plan["mesh"])])
    previous.select(cfg,prior_m)
    out["phase"]="rejoin_previous_selection_for_exclusion"
    pre={}
    m0,_,mesh0,_=previous.choose_distinct(a,cfg,sk,mt,rt,prior_m,prior_x,pre)
    need(m0["graph_count"]==24 and pre["distinct_eligible_materials"]==27 and pre["distinct_eligible_renderer_graphs"]==224
         and pre["distinct_mesh_checks"]==1,"previous_selection_shape")
    for field in ("blob","meta_blob"):(a.private/mesh0[field]).unlink()
    excluded_m={prior_m,key(m0)};excluded_x={prior_x,key(mesh0)}
    candidates,_=graph.source_candidates(a.original,sk,mt,rt)
    graphs,matmap,_=tx.exact_graphs(a.project,candidates,cfg["shader"]["guid"])
    source_keys={}
    for src,_,keys,tree in candidates:
        if src in matmap and keys[2]==matmap[src]:
            ks=sorted(graph.keywords(tree));need(source_keys.setdefault(src,ks)==ks,"saved_keyword_identity")
    need(set(source_keys)==set(matmap),"saved_keyword_identity")
    g=groups(cfg,graphs,excluded_m,excluded_x)
    wanted={x for rows in g.values() for _,entries in rows for _,_,x in entries}
    rev={}
    for k,p in rt.items():
        if k[0]!=43 or (p[1],p[0]) not in wanted:continue
        dest=graph.native_key(p);need(dest not in rev,"mesh_trace_alias");rev[dest]=k[1:]
    need(set(rev)==wanted,"mesh_trace_alias")
    idx=resources.file_index(a.project,{x[0] for x in wanted})
    source=FrozenSource(a);used=set(excluded_x);cases=[];materials=[];rejections=Counter();checks=Counter();selected=Counter()
    out.update(phase="select_representative_meshes",eligible_array_materials=len(g[1]),eligible_nonarray_materials=len(g[0]))
    for group in (1,0):
        seen=set()
        for m,rows in g[group]:
            if selected[group]>=MAX_PER_GROUP or checks[group]>=CHECK_BUDGET:break
            for _,src,xk in rows:
                if xk in seen or xk in used:continue
                if checks[group]>=CHECK_BUDGET:break
                seen.add(xk);checks[group]+=1
                need(matmap[src]==key(m),"material_graph_join")
                try:row=mesh_blob(a,source,idx,rev,xk,len(cases))
                except Exception as e:
                    reason=str(e);rejections[reason if reason in {"stream_not_prepared","mesh_extent","mesh_descriptor","geometry_drift"} else "source_or_export_mesh_unavailable"]+=1
                    continue
                row.update(case_index=len(cases),material_label=m["label"],graph_count=m["graph_count"],array_linked=bool(group),source_saved_keywords=source_keys[src])
                cases.append(row);materials.append(m);used.add(xk);selected[group]+=1
                break
    out.update(selected_array_materials=selected[1],selected_nonarray_materials=selected[0],
               mesh_checks_array=checks[1],mesh_checks_nonarray=checks[0],mesh_rejections=dict(rejections))
    old_batch=json.loads((previous.SESSION/"actual-46393243695.json").read_text())
    need(all(selected[g]==6 for g in (0,1)) and [(x["array_linked"],x["graph_count"]) for x in cases]==[(x["array_linked"],x["graph_exposure"]) for x in old_batch["cases"]],"prior_batch_selection_shape")
    need(len({key(m) for m in materials})==len({key(c["mesh"]) for c in cases})==len(cases),"distinct_population")
    out["phase"]="paired_candidate_stage"
    b=copy.copy(a);b.draw_private=a.private/"paired-source-private";b.unity_project=a.private/"paired-source-project"
    source_passes=[];declarations={}
    def observe(i,row,bodies,parsed,passes):
        need(i==len(source_passes),"source_keyword_packet")
        source_passes.append(dict(universe=[k["name"] for k in row["keyword_universe"]],paired=[k["enabled"] for k in row["routes"]],orphan=row["unmatched_vertex_keywords"]))
        if i==0:
            declarations["names"]=list(parsed["m_KeywordNames"])
            toggles=[]
            for prop in parsed["m_PropInfo"]["m_Props"]:
                for attr in prop["m_Attributes"]:
                    if attr=="Toggle":toggles.append(prop["m_Name"].upper()+"_ON")
                    elif attr.startswith("Toggle(") and attr.endswith(")"):toggles.append(attr[7:-1])
            declarations["toggle_convention_names"]=sorted(set(toggles))
    derived={};shader.stage(b,derived,route_observer=observe)
    need(len(source_passes)==4 and [len(p["paired"]) for p in source_passes]==[8,13,8,4] and sum(len(p["orphan"]) for p in source_passes)==8,"source_keyword_packet")
    ex=json.loads((b.draw_private/"expected.json").read_text());fc=json.loads((b.draw_private/"full-candidate-config.json").read_text())
    need(derived["status"]=="PREPARED_ONLY" and derived["compiled_original_route_entries"]==66
         and derived["source_pairs"]==33 and derived["private_selector_free"] is True
         and fc["run_id"]==ex["run_id"]==cfg["run_id"]==a.run_id and fc["route_counts"]==[8,13,8,4]
         and ex["shader_guid"]==cfg["shader"]["guid"] and (ex["mesh_guid"],ex["mesh_id"])==prior_x
         and all(m["shader_guid"]==ex["shader_guid"] for m in materials),"candidate_identity")
    raw=(b.draw_private/fc["shader_blob"]).read_bytes();old=(a.private/cfg["shader"]["blob"]).read_bytes()
    need(digest(raw)==fc["sha"] and digest(old)==cfg["shader"]["sha256"],"candidate_bytes")
    tx.checked_candidate(old,raw)
    candidate=dict(cfg["shader"],blob="batch-candidate.bytes",sha256=digest(raw));(a.private/candidate["blob"]).write_bytes(raw)
    shutil.copyfile(b.unity_project/"Assets/GTDrawControl.shader",a.unity_project/"Assets/GTDrawControl.shader")
    shutil.copyfile(HERE/"BatchConsumerValidation.cs",a.unity_project/"Assets/Editor/BatchConsumerValidation.cs")
    deps={(s["guid"],s["file_id"],s["target_path"]) for m in materials for s in m["slots"] if s["cls"]==28}
    items=[x for x in cfg["items"] if (x["guid"],x["file_id"],x["asset_path"]) in deps]
    need(len(items)==len(deps)==36 and all(x["source_readable"] is False for x in items),"native_dependencies")
    arr=cfg["array"]
    need(all((s["guid"],s["file_id"],s["target_path"])==(arr["guid"],arr["file_id"],arr["asset_path"])
             for m in materials for s in m["slots"] if s["cls"]==187),"native_dependencies")
    keep={x["label"] for x in items};mkeep={x["label"] for x in materials}
    for x in cfg["items"]:
        if x["label"] not in keep:(a.private/x["raw_file"]).unlink()
    for x in cfg["materials"]:
        if x["label"] not in mkeep:
            for k in ("blob","meta_blob","original_blob"):(a.private/x[k]).unlink()
    cfg["items"]=items;cfg["materials"]=materials
    spec=dict(run_id=a.run_id,candidate=candidate,cases=cases,planned_captures=len(cases)*4,texture_count=len(items),source_passes=source_passes,source_declarations=declarations)
    dump(a.private/"input.json",cfg);dump(a.private/"batch.json",spec)
    shutil.rmtree(b.draw_private);shutil.rmtree(b.unity_project)
    out.update(status="PREPARED_ONLY",phase="complete",selected_materials=len(cases),selected_meshes=len(cases),
               mapped_graph_exposure=sum(x["graph_count"] for x in cases),actual_original_renderer_draws=0,
               selected_texture2d=len(items),selected_array=1,planned_captures=len(cases)*4,
               source_paired_routes=33,source_vertex_only_routes_unresolved=8,private_selector_free=True,
               previous_selection_rules_excluded=True,cross_export_identity_hash_verified=False,
               prior_batch_selection_shape_matched=True,planned_first_draw_keyword_origin=True)

def pixels(clear,control,source,repeat):
    need(all(x.shape==clear.shape and np.isfinite(x).all() for x in (clear,control,source,repeat)),"pixel_shape")
    need(np.array_equal(clear,np.broadcast_to(clear[0,0],clear.shape)),"clear_not_uniform")
    need(np.array_equal(source,repeat),"source_repeat_mismatch")
    visible=previous.changed(source,clear);ctrl=previous.changed(control,clear)
    need(ctrl.any(),"control_not_visible")
    rgb=source[:,:,:3];spread=np.max(rgb,axis=2)-np.min(rgb,axis=2)
    white=np.all((rgb>=.95)&(rgb<=1.05),axis=2);black=np.max(np.abs(rgb),axis=2)<=.02
    magenta=(rgb[:,:,0]>=.9)&(rgb[:,:,1]<=.1)&(rgb[:,:,2]>=.9)
    return dict(source_contribution=int(visible.sum()),control_contribution=int(ctrl.sum()),
                overlap=int((visible&ctrl).sum()),outside_control=int((visible&~ctrl).sum()),
                near_white=int((visible&white).sum()),near_black=int((visible&black).sum()),
                magenta_like=int((visible&magenta).sum()),chromatic=int((visible&(spread>.04)).sum()))

def diskcheck(a,row):
    p=a.unity_project/row["asset_path"]
    need(digest(p.read_bytes())==row["sha256"]==digest((a.private/row["blob"]).read_bytes())
         and digest(p.with_name(p.name+".meta").read_bytes())==row["meta_sha256"]
         ==digest((a.private/row["meta_blob"]).read_bytes()),"disk_identity")

KEY_STEPS=("initial","after_setup","after_clear","after_control","after_enable","after_assignment","after_render","after_readback","after_repeat","final")
CASE_CHECKPOINTS=set(KEY_STEPS)|{"none","setup","capture_clear","capture_control","capture_source","capture_repeat",
    "forward_path","keyword_final","material_disk_final","capture_population","all_checkpoint_identity","cleanup",
    "mesh_identity","material_identity","complete"}
EXPECTED_STEPS=[(s,-1 if s in ("initial","after_setup","final") else 0) for s in KEY_STEPS]
def keyword_set(names):
    need(isinstance(names,list) and len(names)<=512 and all(type(x) is str and 0<len(x)<=256 for x in names) and len(set(names))==len(names),"keyword_name_schema")
    return set(names)
def case_progress(cr):
    result={}
    if cr.get("checkpoint") in CASE_CHECKPOINTS:result["checkpoint"]=cr["checkpoint"]
    if cr.get("failure_category") in previous.FAILURE_TYPES:result["failure_category"]=cr["failure_category"]
    for k in ("forward_views","captures"):
        v=cr.get(k)
        if type(v) is int and 0<=v<=(1 if k=="forward_views" else 4):result[k]=v
    for k in ("keywords_unchanged","material_unchanged","keyword_final_observed","disk_final_observed","material_identity"):
        if type(cr.get(k)) is bool:result[k]=cr[k]
    steps=cr.get("key_steps",[])
    good=isinstance(steps,list) and len(steps)<=len(EXPECTED_STEPS)
    if good:
        for i,s in enumerate(steps):
            if not isinstance(s,dict) or (s.get("step"),s.get("view"))!=EXPECTED_STEPS[i]:
                good=False;break
            if any(type(s.get(k)) is not int or not 0<=s[k]<=512 for k in ("added","removed","initial_added","initial_removed","count")):
                good=False;break
            if any(type(s.get(k)) is not bool for k in ("disk_exact","material_identity","shader_identity","read_repeat_exact")):
                good=False;break
    result["keyword_trace_schema_valid"]=good
    if good:
        result["keyword_checkpoint_count"]=len(steps)
        result["keyword_checkpoint_complete"]=len(steps)==len(EXPECTED_STEPS)
        result["keyword_transitions"]=[{k:s[k] for k in ("step","view","added","removed","initial_added","initial_removed")}
                                       for s in steps if s["added"] or s["removed"]]
        result["all_checkpoint_disk_identity"]=bool(steps) and all(s["disk_exact"] for s in steps)
        result["all_checkpoint_object_identity"]=bool(steps) and all(s["material_identity"] and s["shader_identity"] for s in steps)
        result["all_repeated_keyword_reads_exact"]=bool(steps) and all(s["read_repeat_exact"] for s in steps)
    return result

def classify_keyword(name,saved,source,passes,local):
    # No private string is returned, including names or hashes.
    return dict(in_original_material_saved=name in saved,in_original_shader_declarations=name in source["names"],
                matches_original_toggle_convention=name in source["toggle_convention_names"],
                in_imported_candidate_keyword_space=name in local,
                candidate_keyword_overridable=local.get(name),
                source_pass_universe_memberships=sum(name in p["universe"] for p in passes),
                source_paired_route_memberships=sum(name in k for p in passes for k in p["paired"]),
                source_unpaired_vertex_memberships=sum(name in k for p in passes for k in p["orphan"]),
                forwardbase_universe_member=name in passes[0]["universe"])

def inspect_trace(cr,sp,spec,local):
    p=case_progress(cr)
    need(p.get("keyword_checkpoint_complete") and p.get("all_checkpoint_disk_identity")
         and p.get("all_checkpoint_object_identity") and p.get("all_repeated_keyword_reads_exact"),"keyword_trace_incomplete")
    steps=cr["key_steps"];sets=[keyword_set(x["private_names"]) for x in steps]
    initial=sets[0];prior=initial
    for s,now in zip(steps,sets,strict=True):
        need((s["count"],s["added"],s["removed"],s["initial_added"],s["initial_removed"])==
             (len(now),len(now-prior),len(prior-now),len(now-initial),len(initial-now)),"keyword_delta_mismatch")
        prior=now
    saved=keyword_set(sp["source_saved_keywords"])
    added=sets[-1]-initial;removed=initial-sets[-1]
    additions=[classify_keyword(n,saved,spec["source_declarations"],spec["source_passes"],local) for n in sorted(added)]
    p.update(initial_saved_keyword_set_exact=initial==saved,final_saved_keyword_set_exact=sets[-1]==saved,
             initial_runtime_added_vs_saved=len(initial-saved),initial_runtime_missing_vs_saved=len(saved-initial),
             final_runtime_added_vs_saved=len(sets[-1]-saved),final_runtime_missing_vs_saved=len(saved-sets[-1]),
             net_added=len(added),net_removed=len(removed),added_keyword_classifications=additions)
    return p,added

def verify(a,out):
    out["phase"]="private_receipt"
    state=native.base.private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation","receipt_readiness")
    cfg=json.loads((a.private/"input.json").read_text());spec=json.loads((a.private/"batch.json").read_text())
    r=json.loads((a.private/"receipt.json").read_text());c=json.loads((a.private/"batch-receipt.json").read_text())
    need(cfg["run_id"]==spec["run_id"]==r["run_id"]==c["run_id"]==a.run_id and r["private_guard"] is True
         and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["color_space"]=="Linear","run_identity")
    phases={"start","environment","guard","scene","native_dependencies","stage","shader","cases","complete"}
    out["editor_phase"]=c["phase"] if c["phase"] in phases else "unobserved"
    if c.get("failure_category") in previous.FAILURE_TYPES:out["editor_failure_category"]=c["failure_category"]
    count=len(spec["cases"]);need(count==12 and len(cfg["materials"])==count and len(c["cases"])<=count,"case_population")
    out["phase"]="prerequisites";passed=Counter();failed=Counter()
    def check(name,fn):
        try:fn();passed[name]+=1;return True
        except Exception:failed[name]+=1;return False
    for item,t in zip(cfg["items"],r["textures"]):
        check("native_texture2d",lambda: native.verify_texture(a.unity_project,a.private,item,t))
    if isinstance(r.get("array"),dict):check("native_array",lambda: native.verify_array(a.unity_project,a.private,cfg["array"],r["array"]))
    if c.get("shader_identity"):check("candidate",lambda: diskcheck(a,spec["candidate"]))
    out.update(prerequisite_checks_passed=dict(passed),prerequisite_checks_failed=dict(failed))
    out["phase"]="per_case_receipts";rows=[];all_slots=Counter();categories=Counter();checkpoints=Counter();origins=Counter();added_names=set()
    space=c.get("private_keyword_space",[])
    local={k["name"]:k["overridable"] for k in space}
    need(len(local)==len(space) and keyword_set(list(local))==set(local) and all(type(x) is bool for x in local.values()),"keyword_space_schema")
    for i,(sp,m) in enumerate(zip(spec["cases"],cfg["materials"],strict=True)):
        row=dict(case=i,array_linked=sp["array_linked"],graph_exposure=sp["graph_count"],
                 mesh_bytes_exact=False,material_links_exact=False,completed=False)
        rows.append(row)
        if i>=len(c["cases"]):continue
        cr=c["cases"][i]
        need(cr["case_index"]==sp["case_index"]==i and sp["material_label"]==m["label"] and sp["source_geometry_exact"] is True,"case_identity")
        progress=case_progress(cr);row["identity_observation"]=progress
        if progress.get("keyword_checkpoint_complete"):
            progress,names=inspect_trace(cr,sp,spec,local);row["identity_observation"]=progress;added_names.update(names)
            for edge in progress["keyword_transitions"]:
                if edge["added"]:origins[edge["step"]]+=1
        if cr.get("failure_category") in previous.FAILURE_TYPES:
            categories[cr["failure_category"]]+=1
            checkpoints[progress.get("checkpoint","unobserved")]+=1
        row["mesh_bytes_exact"]=cr.get("mesh_identity") is True and cr.get("mesh_bytes_exact") is True and check("mesh",lambda: diskcheck(a,sp["mesh"]))
        if i<len(r["materials"]):
            def matcheck():
                slots=native.verify_material(a.unity_project,a.private,m,r["materials"][i])
                n=sum(x["cls"]==28 for x in m["slots"]);arr=sum(x["cls"]==187 for x in m["slots"])
                exp=Counter(native=n,runtime_expected=n)
                if arr:exp.update(array=arr,array_runtime_expected=arr)
                if n+arr<6:exp["null"]=6-n-arr
                need(slots==exp,"runtime_material_links")
                all_slots.update(slots)
            row["material_links_exact"]=check("material",matcheck)
        row["capture_count"]=cr["captures"] if type(cr.get("captures")) is int and 0<=cr["captures"]<=4 else 0
        row["completed"]=cr.get("phase")=="complete" and all(cr.get(k) is True for k in ("material_identity","material_unchanged","keywords_unchanged","keyword_final_observed","disk_final_observed")) and row["capture_count"]==4 and cr.get("forward_views")==1 and progress.get("keyword_checkpoint_complete") is True and progress.get("all_checkpoint_disk_identity") is True and progress.get("all_checkpoint_object_identity") is True
        # Pixel evidence remains a separate observation, even on a failed identity gate.
        if row["capture_count"]!=4:continue
        def drawcheck():
            results=[]
            for v in range(1):
                stem="case-%02d-view-%d-"%(i,v)
                results.append(pixels(*(previous.read(a.private/(stem+k+".f32")) for k in ("clear","control","source","repeat"))))
            row.update({k:sum(x[k] for x in results) for k in results[0]})
            row["visible_views"]=sum(x["source_contribution"]>0 for x in results)
            row["repeat_exact_views"]=1
        row["pixels_verified"]=check("pixel_observation",drawcheck)
        if row["completed"] and row["pixels_verified"]:passed["draw"]+=1
    accepted=[x for x in rows if x["completed"] and x.get("pixels_verified")]
    observed=[x for x in rows if x.get("pixels_verified")]
    out.update(cases=rows,case_failure_categories=dict(categories),case_failure_checkpoints=dict(checkpoints),keyword_added_operation_counts=dict(origins),distinct_added_keyword_count=len(added_names),prerequisite_checks_passed=dict(passed),prerequisite_checks_failed=dict(failed),
               pixel_observation_cases=len(observed),identity_rejected_pixel_observation_cases=len(observed)-len(accepted),
               keyword_transition_cases=sum(bool(x.get("identity_observation",{}).get("keyword_transitions")) for x in rows),
               initial_keyword_strict_gate_preserved=True,prior_batch_selection_shape_matched=True,
               actual_materials_verified=passed["material"],actual_meshes_verified=passed["mesh"],actual_draw_cases_verified=passed["draw"],
               material_runtime_links=dict(all_slots),actual_captures=sum(x.get("capture_count",0) for x in rows),
               visible_materials=sum(x.get("visible_views",0)>0 for x in accepted),
               pixel_observation_visible_cases=sum(x.get("visible_views",0)>0 for x in observed),
               mapped_graph_exposure=sum(x["graph_exposure"] for x in rows),actual_original_renderer_draws=0,
               near_white_pixels=sum(x.get("near_white",0) for x in accepted),near_black_pixels=sum(x.get("near_black",0) for x in accepted),
               magenta_like_pixels=sum(x.get("magenta_like",0) for x in accepted),chromatic_pixels=sum(x.get("chromatic",0) for x in accepted),
               observed_near_white_pixels=sum(x.get("near_white",0) for x in observed),observed_near_black_pixels=sum(x.get("near_black",0) for x in observed),
               observed_magenta_like_pixels=sum(x.get("magenta_like",0) for x in observed),observed_chromatic_pixels=sum(x.get("chromatic",0) for x in observed))
    # Diagnostic completion is separate from the original strict acceptance.
    # A nonzero Unity exit is expected if the five strict keyword gates fail again.
    need(c.get("scene_before_source_load") is True and c.get("shader_identity") is True and c.get("shader_supported") is True
         and c.get("shader_passes")==4 and c.get("shader_errors")==0,"editor_completion")
    need(not failed and passed=={"native_texture2d":36,"native_array":1,"candidate":1,"mesh":count,"material":count,"draw":7,"pixel_observation":count},"batch_identity")
    need(all(x["mesh_bytes_exact"] and x["material_links_exact"] and x.get("pixels_verified") and x.get("identity_observation",{}).get("all_repeated_keyword_reads_exact") for x in rows)
         and out["actual_captures"]==spec["planned_captures"]==48,"batch_capture_population")
    need(out["pixel_observation_visible_cases"]==12,"batch_invisible_material")
    rejected=[x for x in rows if not x["completed"]]
    old=json.loads((previous.SESSION/"actual-46393243695.json").read_text())
    need([x["case"] for x in rejected]==[x["case"] for x in old["cases"] if not x["completed"]]
         and checkpoints=={"keyword_final":5} and len(rejected)==5
         and all(x["identity_observation"]["net_added"]==1 and x["identity_observation"]["net_removed"]==0
                 and len(x["identity_observation"]["keyword_transitions"])==1 for x in rejected)
         and all(x["identity_observation"]["net_added"]==x["identity_observation"]["net_removed"]==0 for x in accepted)
         and sum(origins.values())==5,"prior_keyword_transition_not_reproduced")
    out.update(status=STATUS,phase="complete",source_paired_routes=33,source_vertex_only_routes_unresolved=8,
               diagnostic_only=True,strict_batch_accepted=False,strict_batch_failed_cases=5,
               original_shader_full_equivalence_verified=False,engine_runtime_route_identity_verified=False,
               normal_vector_equivalence_verified=False,actual_representative_material_mesh_draws=count,
               authored_scene_context_only=True,color_target_contribution_only=True,
               original_keyword_names_exported=False,source_keyword_membership_not_runtime_route_proof=True)

SAFE=set("""previous_factor_actual previous_batch_failure previous_keyword_actual saved_keyword_identity source_keyword_packet keyword_name_schema keyword_trace_incomplete keyword_delta_mismatch keyword_space_schema prior_keyword_transition_not_reproduced prior_batch_selection_shape disposable_scope previous_selection_shape mesh_trace_alias material_graph_join representative_mesh_population distinct_population
candidate_identity candidate_bytes native_dependencies receipt_readiness run_identity case_population case_identity editor_completion batch_identity batch_capture_population batch_invisible_material
mesh_extent mesh_descriptor geometry_drift stream_not_prepared disk_identity runtime_material_links pixel_shape clear_not_uniform source_repeat_mismatch control_not_visible""".split())
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","resource-plan","unity-project","private","out"):
        p.add_argument("--"+k,type=Path,required=k in ("unity-project","private","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=0);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",production=False,android_device=False,XAPK=False,
             original_game_runtime_verified=False,white_mesh_repair_verified=False,production_admission_blocked=True,
             original_identifiers_exported=False,original_pixels_or_payloads_exported=False,full_cohort_storage_replay=False)
    try:(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:
        s=str(e);out.update(status="INCONCLUSIVE",failure_reason=s if s in SAFE else native.reason(e))
    dump(a.out,out);print("GT_NATIVE_BATCH "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
