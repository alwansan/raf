"""Private reversible single-drawer counterfactual, not a production fix.
Only source-authenticated candidates with undeclared default Toggle names
may be tested. Original material/meta and candidate restored exactly."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import numpy as np
from tools.gt_top_engine_native_batch import audit as batch
from tools.gt_top_engine_native_cohort import audit as native
from tools.gt_top_engine_native_consumer import audit as consumer
need=native.need
digest=native.digest
dump=native.dump
HERE=Path(__file__).parent
STATUS="OBSERVED_REVERSIBLE_TOGGLE_DRAWER_COUNTERFACTUAL"
ORDINALS=(0,3,8,9)
AFFECTED=(True,False,True,False)
ARMS=("source","counterfactual","restored")
TOKEN=b"[Toggle] "
PAT=re.compile(rb"(?m)^(?:\[HideInInspector\] )?(\[Toggle\] )([A-Za-z_]\w*) \(")

def history():
    q=json.loads((consumer.SESSION/"actual-46394814608.json").read_text())
    need(q["run"]==46394814608 and q["head"]=="09a46b1f5579c565b25805c73ad46e044e3c7533"
         and q["status"]==batch.STATUS and q["keyword_added_operation_counts"]=={"after_render":5}
         and q["distinct_added_keyword_count"]==1 and q["actual_draw_cases_verified"]==7
         and q["strict_batch_accepted"] is False,"previous_origin_actual")
    affected=[x for x in q["cases"] if not x["completed"]]
    need(len(affected)==5 and all(len(x["identity_observation"]["added_keyword_classifications"])==1
         and x["identity_observation"]["added_keyword_classifications"][0]=={
         "candidate_keyword_overridable":None,"forwardbase_universe_member":False,
         "in_imported_candidate_keyword_space":False,"in_original_material_saved":False,
         "in_original_shader_declarations":False,"matches_original_toggle_convention":True,
         "source_paired_route_memberships":0,"source_pass_universe_memberships":0,"source_unpaired_vertex_memberships":0}
         for x in affected),"previous_origin_actual")
    return q

def alternatives(raw,decl,passes):
    forbidden=set(decl["names"])|{k for p in passes for k in p["universe"]}
    # Only accept an exact property line in the Properties block. Never alter
    # code, pass state, default values, property names, or the meta.
    end=raw.find(b"\nSubShader {")
    need(raw.startswith(b"Shader ") and end>0,"shader_property_boundary")
    result=[]
    for m in PAT.finditer(raw[:end]):
        prop=m[2].decode("ascii");name=prop.upper()+"_ON";pos=m.start(1)
        if name not in decl["toggle_convention_names"] or name in forbidden:continue
        patch=raw[:pos]+raw[pos+len(TOKEN):]
        need(raw[pos:pos+len(TOKEN)]==TOKEN and patch[:pos]+TOKEN+patch[pos:]==raw,"toggle_exact_deletion")
        result.append((prop,name,pos,patch))
    need(1<=len(result)<=8 and len({x[1] for x in result})==len(result),"toggle_candidate_population")
    return result

def stage(a,out):
    old=history();out["phase"]="source_batch_rejoin"
    prepared={};batch.stage(a,prepared)
    need(prepared["status"]=="PREPARED_ONLY" and prepared["selected_materials"]==12 and prepared["selected_texture2d"]==36
         and prepared["mapped_graph_exposure"]==535,"previous_selection_shape")
    cfg=json.loads((a.private/"input.json").read_text());spec=json.loads((a.private/"batch.json").read_text())
    need(len(spec["cases"])==len(cfg["materials"])==12,"previous_selection_shape")
    cases=[];materials=[]
    for i,(ordinal,affected) in enumerate(zip(ORDINALS,AFFECTED,strict=True)):
        c=spec["cases"][ordinal];m=cfg["materials"][ordinal];p=old["cases"][ordinal]
        need(c["case_index"]==p["case"]==ordinal and c["array_linked"]==p["array_linked"]
             and c["graph_count"]==p["graph_exposure"] and affected==not_completed(p),"previous_selection_shape")
        cases.append(dict(c,case_index=i,original_case_index=ordinal,expected_added=affected))
        materials.append(m)
    raw=(a.private/spec["candidate"]["blob"]).read_bytes()
    need(digest(raw)==spec["candidate"]["sha256"],"candidate_bytes")
    choices=[]
    for i,(prop,name,offset,patch) in enumerate(alternatives(raw,spec["source_declarations"],spec["source_passes"])):
        blob="counterfactual-%d.bytes"%i;(a.private/blob).write_bytes(patch)
        choices.append(dict(property=prop,keyword=name,blob=blob,sha256=digest(patch),offset=offset))
    deps={(s["guid"],s["file_id"],s["target_path"]) for m in materials for s in m["slots"] if s["cls"]==28}
    items=[x for x in cfg["items"] if (x["guid"],x["file_id"],x["asset_path"]) in deps]
    need(len(items)==len(deps) and 1<=len(items)<=12,"native_dependencies")
    keep={x["label"] for x in items};mkeep={m["label"] for m in materials}
    for x in cfg["items"]:
        if x["label"] not in keep:(a.private/x["raw_file"]).unlink()
    for m in cfg["materials"]:
        if m["label"] not in mkeep:
            for k in ("blob","meta_blob","original_blob"):(a.private/m[k]).unlink()
    for c in spec["cases"]:
        if c["case_index"] not in ORDINALS:
            for k in ("blob","meta_blob"):(a.private/c["mesh"][k]).unlink()
    cfg["items"]=items;cfg["materials"]=materials
    spec.update(cases=cases,planned_captures=48,texture_count=len(items),alternatives=choices)
    dump(a.private/"input.json",cfg);dump(a.private/"batch.json",spec)
    p=a.unity_project/"Assets/Editor/BatchConsumerValidation.cs";need(p.is_file(),"editor_stage")
    p.unlink();shutil.copyfile(HERE/"ToggleConsumerValidation.cs",a.unity_project/"Assets/Editor/ToggleConsumerValidation.cs")
    out.update(status="PREPARED_ONLY",phase="complete",selected_materials=4,selected_meshes=4,
               selected_array_materials=2,selected_nonarray_materials=2,selected_texture2d=len(items),selected_array=1,
               selected_mapped_graph_exposure=sum(x["graph_count"] for x in cases),candidate_drawer_alternatives=len(choices),
               planned_captures=48,planned_arms=3,prior_aggregate_selection_rejoined=True,
               cross_export_identity_hash_verified=False,temporary_diagnostic_metadata_change_only=True)

def not_completed(p):return p["completed"] is False

def verify(a,out):
    out["phase"]="receipts"
    state=native.base.private_receipt_state(a.private,a.run_id);out.update(state)
    need(state["receipt_readiness"]=="ready_for_receipt_validation","receipt_readiness")
    cfg=json.loads((a.private/"input.json").read_text());spec=json.loads((a.private/"batch.json").read_text())
    r=json.loads((a.private/"receipt.json").read_text());t=json.loads((a.private/"toggle-receipt.json").read_text())
    need(cfg["run_id"]==spec["run_id"]==r["run_id"]==t["run_id"]==a.run_id and r["private_guard"] is True
         and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["color_space"]=="Linear","run_identity")
    out["editor_phase"]=t["phase"] if t["phase"] in {"start","environment","guard","scene","dependencies","stage","source","counterfactual","restored","rollback","complete"} else "unobserved"
    if t.get("failure_category") in consumer.FAILURE_TYPES:out["editor_failure_category"]=t["failure_category"]
    out["editor_rollback_exact"]=t.get("rollback_exact") is True
    out["phase"]="native_identity"
    passed=Counter();failed=Counter()
    def check(label,fn):
        try:fn();passed[label]+=1;return True
        except Exception:failed[label]+=1;return False
    need(len(r["textures"])<=len(cfg["items"]) and len(cfg["materials"])==len(spec["cases"])==4,"case_population")
    for item,tr in zip(cfg["items"],r["textures"]):
        check("native_texture2d",lambda: native.verify_texture(a.unity_project,a.private,item,tr))
    if isinstance(r.get("array"),dict):check("native_array",lambda: native.verify_array(a.unity_project,a.private,cfg["array"],r["array"]))
    check("restored_candidate",lambda: batch.diskcheck(a,spec["candidate"]))
    for c in spec["cases"]:check("mesh_disk",lambda: batch.diskcheck(a,c["mesh"]))
    out.update(prerequisite_checks_passed=dict(passed),prerequisite_checks_failed=dict(failed))
    out["phase"]="counterfactual_receipts"
    arms=t.get("arms",[]);need(isinstance(arms,list) and len(arms)<=3,"arm_population")
    raw=(a.private/spec["candidate"]["blob"]).read_bytes()
    chosen=t.get("private_selected_keyword")
    choices=[x for x in spec["alternatives"] if x["keyword"]==chosen]
    choice=choices[0] if len(choices)==1 else None
    if choice is not None:
        patch=(a.private/choice["blob"]).read_bytes();pos=choice["offset"]
        need(digest(patch)==choice["sha256"] and raw[pos:pos+len(TOKEN)]==TOKEN
             and patch==raw[:pos]+raw[pos+len(TOKEN):],"toggle_exact_deletion")
    out["private_drawer_candidate_resolved"]=choice is not None
    rows=[];frames={};case_added={};armcounts=Counter()
    for j,arm in enumerate(arms):
        arm_name=ARMS[j];need(arm["label"]==arm_name and len(arm["cases"])<=4 and len(arm["materials"])<=4,"arm_population")
        expected_sha=choice["sha256"] if j==1 and choice else spec["candidate"]["sha256"]
        identity_ok=(arm.get("candidate_sha_before")==arm.get("candidate_sha_after")==expected_sha
             and arm.get("candidate_meta_before")==arm.get("candidate_meta_after")==spec["candidate"]["meta_sha256"]
             and arm.get("shader_identity") is True and arm.get("shader_supported") is True and arm.get("shader_passes")==4
             and arm.get("shader_errors")==0)
        space=arm.get("private_keyword_space",[]);local={k["name"]:k["overridable"] for k in space}
        need(len(local)==len(space) and all(type(x) is bool for x in local.values()),"keyword_space_schema")
        armrow=dict(arm=arm_name,shader_identity_exact=identity_ok,case_rows=[],
                    selected_drawer_attribute_observed=arm.get("selected_drawer_attribute_observed") is True,
                    selected_drawer_attribute_expected=arm.get("selected_drawer_attribute_expected") is True)
        rows.append(armrow)
        for i,cr in enumerate(arm["cases"]):
            sp=spec["cases"][i];m=cfg["materials"][i];need(cr["case_index"]==sp["case_index"]==i,"case_identity")
            row=dict(case=i,expected_source_addition=sp["expected_added"],mesh_bytes_exact=cr.get("mesh_bytes_exact") is True and cr.get("mesh_identity") is True)
            armrow["case_rows"].append(row)
            p=batch.case_progress(cr);row["identity_observation"]=p
            if p.get("keyword_checkpoint_complete"):
                p,names=batch.inspect_trace(cr,sp,spec,local);row["identity_observation"]=p;case_added[j,i]=names
            if i<len(arm["materials"]):
                def matcheck():
                    n=sum(s["cls"]==28 for s in m["slots"]);arr=sum(s["cls"]==187 for s in m["slots"])
                    exp=Counter(native=n,runtime_expected=n)
                    if arr:exp.update(array=arr,array_runtime_expected=arr)
                    if n+arr<6:exp["null"]=6-n-arr
                    need(native.verify_material(a.unity_project,a.private,m,arm["materials"][i])==exp,"runtime_material_links")
                row["material_links_exact"]=check("material_arm",matcheck)
            if cr.get("captures")==4:
                def drawcheck():
                    prefix=a.private/arm_name/("case-%02d-view-0-"%i)
                    f=[consumer.read(Path(str(prefix)+k+".f32")) for k in ("clear","control","source","repeat")]
                    metrics=batch.pixels(*f);need(metrics["source_contribution"]>0,"source_invisible")
                    frames[j,i]=f;row["pixel_metrics"]=metrics
                row["pixels_verified"]=check("pixel_arm",drawcheck)
            row["strict_draw_accepted"]=cr.get("phase")=="complete" and cr.get("keywords_unchanged") is True and cr.get("material_unchanged") is True
            armcounts[arm_name]+=int(row["strict_draw_accepted"])
        armrow["strict_cases"]=armcounts[arm_name]
    out.update(arms=rows,strict_cases_by_arm=dict(armcounts),actual_captures=4*len(frames),prerequisite_checks_passed=dict(passed),
               prerequisite_checks_failed=dict(failed),strict_original_batch_accepted=False,original_metadata_equivalence_counterfactual=False)
    out["phase"]="private_pixel_comparison"
    comparisons=[]
    for i in range(4):
        if not all((j,i) in frames for j in range(3)):continue
        baseline=frames[0,i];alt=frames[1,i];restored=frames[2,i]
        delta=lambda aa,bb:[int(np.any(x!=y,axis=2).sum()) for x,y in zip(aa,bb,strict=True)]
        comparisons.append(dict(case=i,baseline_counterfactual_changed_pixels=delta(baseline,alt),baseline_restored_changed_pixels=delta(baseline,restored)))
    out["pixel_comparisons"]=comparisons
    out["exact_counterfactual_pixel_cases"]=sum(not any(x["baseline_counterfactual_changed_pixels"]) for x in comparisons)
    out["exact_restored_pixel_cases"]=sum(not any(x["baseline_restored_changed_pixels"]) for x in comparisons)
    need(a.exit_code==0 and t["phase"]=="complete" and t["rollback_exact"] is True and choice is not None and len(rows)==3,"editor_completion")
    need(not failed and passed=={"native_texture2d":len(cfg["items"]),"native_array":1,"restored_candidate":1,"mesh_disk":4,"material_arm":12,"pixel_arm":12},"native_arm_identity")
    need(len(comparisons)==4 and all(x["shader_identity_exact"] and len(x["case_rows"])==4
         and x["selected_drawer_attribute_observed"] and x["selected_drawer_attribute_expected"] for x in rows),"arm_identity")
    for j,arm in enumerate(rows):
        for i,row in enumerate(arm["case_rows"]):
            expect=bool(AFFECTED[i] and j!=1);p=row["identity_observation"]
            need(row["mesh_bytes_exact"] and row["material_links_exact"] and row["pixels_verified"]
                 and p.get("initial_saved_keyword_set_exact") is True and p.get("all_repeated_keyword_reads_exact") is True
                 and p.get("net_removed")==0 and case_added.get((j,i))==({chosen} if expect else set())
                 and row["strict_draw_accepted"]== (not expect),"keyword_counterfactual")
            if expect:need(p.get("keyword_transitions")==[dict(step="after_render",view=0,added=1,removed=0,initial_added=1,initial_removed=0)],"keyword_counterfactual")
    need(out["exact_counterfactual_pixel_cases"]==out["exact_restored_pixel_cases"]==4,"counterfactual_pixel_drift")
    out.update(status=STATUS,phase="complete",diagnostic_only=True,toggle_drawer_causal_in_tested_context=True,
               tested_materials=4,affected_material_controls=2,stable_material_controls=2,
               original_shader_bytes_restored=True,original_shader_metadata_equivalence_counterfactual=False,
               original_keyword_names_exported=False,original_shader_full_equivalence_verified=False,
               engine_runtime_route_identity_verified=False,normal_vector_equivalence_verified=False,
               original_game_runtime_verified=False,white_mesh_repair_verified=False,
               source_paired_routes=33,source_vertex_only_routes_unresolved=8)

SAFE=set("""previous_origin_actual previous_selection_shape shader_property_boundary toggle_exact_deletion toggle_candidate_population candidate_bytes
native_dependencies editor_stage receipt_readiness run_identity case_population arm_population keyword_space_schema case_identity
runtime_material_links source_invisible editor_completion native_arm_identity arm_identity keyword_counterfactual counterfactual_pixel_drift""".split())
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
    dump(a.out,out);print("GT_NATIVE_TOGGLE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
