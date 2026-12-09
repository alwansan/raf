"""One known-white reduced scene: regress the expanded 692-key catalog against
historical 564-key color evidence. Reuse deterministic sample3 source packet
selection; render only case1, not the already tested nonwhite cohort.

Historical comparison is summary-level, not cross-run raw pixel identity.
No production, full-game, phone, or original-lighting admission.
"""
import argparse,json,unittest
from pathlib import Path
from collections import defaultdict
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_expanded_692_scene_trial as trial
from tools.white_mesh_batch import wm01_cohort_keyword_domain as domain

aba=trial.aba;full=trial.full;tx=trial.tx;need=trial.need;load=trial.load;sha=trial.sha
ROOT=trial.ROOT;P=trial.P;census=domain.census
CASE=1
HISTORICAL=Path("clients/WHITE_MESH/actual-48166512587-attempt2.json")
STAGE="PREPARED_WM01_EXPANDED_692_KNOWN_WHITE_REGRESSION"
STATUS="OBSERVED_WM01_EXPANDED_692_KNOWN_WHITE_REGRESSION"

def history():
    trial.history()
    p=load(HISTORICAL)
    need((p["run_id"],p["attempt"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48166512587,2,147843317448,"6882fd019d4bbd8323ac150f536eabf8808e88df","success",115,35))
    s=p["stage"];v=p["observation"]
    need(s["sample_index"]==3 and s["scenes"]==3 and s["textures"]==3 and s["private_files"]==20 and s["candidate_keys"]==564 and s["source_rehash_gate_passed"] and s["same_instance_source_shader_bound"])
    need(p["bundle_verify"]["same_run_semantic_layout_cases"]==3 and p["bundle_verify"]["strict_original_geometry_admitted"] is False)
    need(v["conservative_white_to_chromatic_positions"]==243 and v["game_runtime"] is v["white_mesh_repair_verified"] is False)
    r=p["raster"][CASE]
    need(r["case_index"]==CASE and r["status"]=="OBSERVED_NEW_MATERIAL_SHADER_ANDROID_RASTER_ABA" and r["exact_repeat_rollback"] and r["all_bindings_stable"] and r["android_mesh_api_layout_exact"] and r["candidate_no_magenta"])
    need([x["baseline"]["exact_white"] for x in r["views"]]==[67,182])
    need([x["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"] for x in r["views"]]==[67,167])
    need(all(x["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION" for x in r["views"]))
    return r

def prepare_candidate(private,parsed,table,distinct,matches,hits,details,names,flags,passes,rows,projection,progress,built):
    d=private["data"];m=d["material"];src=details["source"];key=tuple(m["source_shader"])
    need(sha(src.obj(key,"Shader").get_raw_data())==m["source_shader_sha256"])
    known=details["known_ordered"];need(len(known)==5 and all(r[1]==key for r in known))
    need(tuple(m["keywords"])==known[0][2])
    plan=defaultdict(set);members=[]
    def collect(pi,mk,vk,fk):plan[pi].add((vk,fk));members.append((pi,mk,vk,fk))
    full.expansion.prior.gaps.inspect(matches,hits,details,names,flags,passes,rows,projection,progress,witness_hook=collect)
    need(len(members)==len(set(members))==160 and [len(plan.get(i,())) for i in range(7)]==full.EXTRA)
    saved=[frozenset(i for i,n in enumerate(names) if n in known[j][2]) for j in (0,4)]
    progress["phase"]="prepare_expanded_candidate_for_historical_white_case"
    full.prepare(parsed,table,distinct,rows,saved,built,plan)
    packet=load(P/"input.json");packet["run_id"]=d["run_id"];(P/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    raw=(P/"candidate.shader").read_bytes();need(sha(raw)==packet["sha256"])
    aba.route.route_specs(packet,full.COUNTS,full.ADDED)
    guid=sha(("wm01-expanded-white-regression:"+m["source_shader_sha256"]+":"+sha(raw)).encode())[:32]
    rel="Assets/Wm01ExpandedWhiteRegression.shader"
    need(guid not in private["occupied"] and rel.casefold() not in private["paths"] and (rel+".meta").casefold() not in private["paths"])
    need(guid.encode() not in (ROOT/"payload"/m["path"]).read_bytes().lower())
    (ROOT/"candidate-binding-private.json").write_text(json.dumps(dict(run_id=d["run_id"],source=dict(owner=key[0],path_id=key[1],raw_sha256=m["source_shader_sha256"]),candidate_sha256=sha(raw),scene_input_sha256=sha((ROOT/"input.json").read_bytes()),guid=guid,path=rel,namespace_screened=True),sort_keys=True)+"\n")

def stage(a,o):
    history();old=tx.identity_plan;captured={};built={};private={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def inspect(project,w,t,key,matches,hits,stats,details,progress):
            q=aba.packet_capture(cfg,src,chosen,project,w,t,key,matches,hits,stats,details,progress,{},capture_only=True)
            need(q["new_transaction_sample_index"]==3 and q["new_transaction_scenes"]==3 and q["new_transaction_files"]==20 and q["new_transaction_textures"]==3)
            d=load(ROOT/"input.json");need(d["run_id"]==cfg.run_id and len(d["files"])==20 and len(d["textures"])==3 and len(d["scenes"])==3)
            d.update(expanded_692_trial=True,known_white_regression=True,known_white_historical_run=48166512587)
            (ROOT/"input.json").write_text(json.dumps(d,sort_keys=True)+"\n")
            snap=tx.transfer.inventory(project);idx=tx.transfer.meta_index(project,*snap)
            private.update(data=d,occupied=set(idx)|{s["scene_guid"] for s in d["scenes"]}|set(aba.baseline.RESERVED_META_GUIDS),paths={k.casefold() for k in (*snap[0],*snap[1])}|{f["path"].casefold() for f in d["files"]})
            extra=domain.inspect(project,w,t,key,matches,hits,stats,details,progress,program_hook=lambda *p:prepare_candidate(private,*p,built))
            need(not set(q)&set(extra) and tx.transfer.inventory(project)==snap)
            return q|extra
        captured.update(census.observe(src,chosen,o,inspect));o["phase"]="inherited_source_rehash";return base
    try:
        need(not ROOT.exists() and not P.exists());tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and built["full_candidate_keys"]==692)
        d=private["data"];need(d["run_id"]==a.run_id and d["known_white_regression"])
        f=dict(built,status="PREPARED_WM01_EXPANDED_692_UNITY_IMPORT",phase="complete",run_id=a.run_id,source_rehash_gate_passed=True)
        a.out.with_name("full-stage.json").write_text(json.dumps(f,sort_keys=True)+"\n")
        s=dict(status="PREPARED_NEW_MATERIAL_SHADER_TRANSACTION_SOURCE",phase="complete",run_id=a.run_id,source_rehash_gate_passed=True,same_instance_source_shader_bound=True,candidate_keys=692,namespace_screened=True,scenes=3,textures=3,private_files=20,expanded_692_trial=True,known_white_regression=True)
        a.out.with_name("expanded-source.json").write_text(json.dumps(s,sort_keys=True)+"\n")
        o.update(status=STAGE,phase="complete",source_rehash_gate_passed=True,inventory_unchanged=True,known_white_sample_index=3,known_white_case_index=CASE,known_white_historical_run=48166512587,expanded_candidate_keys=692,expanded_scene_count=3,expanded_scene_private_files=20,expanded_scene_textures=3)
    finally:tx.identity_plan=old

def compare(old,new):
    need(old["case_index"]==new["case_index"]==CASE and new["status"]=="OBSERVED_NEW_MATERIAL_SHADER_ANDROID_RASTER_ABA")
    need(new["expanded_692_trial"] is True and new["candidate_keys"]==692 and new["android_runtime_draw_verified"] and new["android_mesh_api_layout_exact"] and new["exact_repeat_rollback"] and new["all_bindings_stable"])
    need(new["game_runtime"] is new["physical_phone"] is new["white_mesh_repair_verified"] is False)
    need((new["private_frames"],new["actual_scene_loads"],new["actual_exposed_slots_exact"],new["android_layout_observations"])==(48,3,27,6))
    need(new["backend"]==old["backend"]=="Vulkan" and new["guest_api"]==old["guest_api"]==30 and new["device_family"]==old["device_family"]=="lavapipe")
    need([v["view"] for v in new["views"]]==[0,1] and len(old["views"])==2)
    rows=[]
    for a,b in zip(old["views"],new["views"],strict=True):
        x,y=a["coverage"],b["coverage"]
        baseline=a["baseline"]==b["baseline"] and all(x[k]==y[k] for k in ("baseline_union","baseline_background_dependent_union","baseline_black_on_black_recovered","baseline_white_on_white_recovered"))
        oldn=x["baseline_white_to_candidate_chromatic_same_pixel"];newn=y["baseline_white_to_candidate_chromatic_same_pixel"]
        safe=(b["classification"]=="WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION" and b["repeat_and_rollback_exact"] and y["dual_background_union_mask_equal"] and b["candidate"]["magenta_like"]==0 and y["baseline_white_to_candidate_black_same_pixel"]==y["baseline_white_to_candidate_unobserved"]==0)
        rows.append(dict(view=b["view"],baseline_summary_equal=baseline,historical_exact_white=a["baseline"]["exact_white"],current_exact_white=b["baseline"]["exact_white"],historical_white_to_chromatic=oldn,current_white_to_chromatic=newn,delta=newn-oldn,stable_color_evidence=safe,classification=b["classification"]))
    comparable=all(r["baseline_summary_equal"] for r in rows)
    passes=comparable and all(r["stable_color_evidence"] and r["delta"]>=0 for r in rows)
    return dict(views=rows,baseline_summary_equal=comparable,white_to_chromatic_nonregression=passes,historical_white_to_chromatic=sum(r["historical_white_to_chromatic"] for r in rows),current_white_to_chromatic=sum(r["current_white_to_chromatic"] for r in rows),cross_run_pixel_identity_verified=False,actual_engine_selected_modules_verified=False,regression_classification="COUNT_LEVEL_NONREGRESSION" if passes else "COLOR_EVIDENCE_REGRESSION_OR_LOSS" if comparable else "BASELINE_SUMMARY_NOT_COMPARABLE")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","compare"))
    for k in ("manifest","tool","raster","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    try:
        old=history()
        if a.mode=="stage":stage(a,o)
        else:
            r=load(a.raster);need(r["run_id"]==a.run_id)
            o.update(compare(old,r),status=STATUS,phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_EXPANDED_WHITE_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in (STAGE,STATUS) else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        import copy
        old=history();new=copy.deepcopy(old);new.update(expanded_692_trial=True,candidate_keys=692)
        return old,new
    def test_comparable_count_nonregression_not_pixel_identity(self):
        a,b=self.fixture();q=compare(a,b)
        self.assertTrue(q["white_to_chromatic_nonregression"]);self.assertFalse(q["cross_run_pixel_identity_verified"])
        self.assertEqual(q["current_white_to_chromatic"],234)
    def test_detect_loss_despite_same_baseline(self):
        a,b=self.fixture();b["views"][1]["coverage"]["baseline_white_to_candidate_chromatic_same_pixel"]-=1
        self.assertEqual(compare(a,b)["regression_classification"],"COLOR_EVIDENCE_REGRESSION_OR_LOSS")
    def test_changed_baseline_not_comparable(self):
        a,b=self.fixture();b["views"][0]["baseline"]["exact_white"]-=1
        self.assertEqual(compare(a,b)["regression_classification"],"BASELINE_SUMMARY_NOT_COMPARABLE")

if __name__=="__main__":raise SystemExit(main())
