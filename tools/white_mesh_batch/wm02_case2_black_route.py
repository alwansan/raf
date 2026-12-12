"""Targeted cause discriminator for the measured case2 white-to-black result.
Capture the second diagnostic view, not the empty first view. Compare all
48 frame bytes across layer-off/on and historical counts; no repair claim.
"""
import argparse,contextlib,json,subprocess,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm02_active_batch_trial as trial
from tools.white_mesh_batch import wm02_active_batch_ledger as ledger
from tools.white_mesh_batch import wm02_guest_route_transport as route
from tools.white_mesh_batch import wm02_guest_route_windows as windows
from tools.white_mesh_batch import wm02_active_guest_transport as guest
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior

need=trial.need;load=trial.load
CASE=2;TRIAL=2;VIEW=1

def history():
    p=load(Path("clients/WHITE_MESH/actual-48352227530.json"));r=ledger.reconcile_first_actual(p)
    q=load(Path("clients/WHITE_MESH/actual-48358319096.json"));v=q["observation"]
    need((q["run_id"],q["job_id"],q["head_sha"],q["conclusion"],q["successful_steps"],q["authored_controls"])==
         (48358319096,148497587132,"5793f4c1f992cabf525373146e93e1566702c9b3","success",7,5))
    need(q["cleanup_success"] and v["actual_batch_reconciled"] and all(v[k]==x for k,x in r.items()))
    need(p["plan_observation"]["selected_ordinals"]==[1,2,5])
    a=p["case_observations"][TRIAL-1];need(a["ordinal"]==CASE)
    g=a["guest"];guest.admission(a["verify"],"48352227530-1")
    need(g["status"]==guest.STATUS and g["phase"]=="complete" and g["private_frames"]==48 and not g["android_runtime_draw_verified"])
    rows=g["views"];need(rows[0]["coverage"]["baseline_union"]==rows[0]["coverage"]["candidate_union"]==0)
    c=rows[VIEW]["coverage"]
    need(rows[VIEW]["baseline"]["exact_white"]==c["baseline_union"]==c["candidate_union"]==c["baseline_white_to_candidate_black_same_pixel"]==440)
    need(c["candidate_black_on_black_recovered"]==440 and c["dual_background_union_mask_equal"] and not c["baseline_white_to_candidate_unobserved"])
    need(rows[VIEW]["candidate"]["exact_white"]==rows[VIEW]["candidate"]["chromatic"]==0)
    return p["stage_observation"],g

def actual_history():
    history()
    p=load(Path("clients/WHITE_MESH/actual-48358788589.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48358788589,148499261519,"54e61d634e6341b7c57920a040e62ee7b8cfc5a6","success",7,4))
    need(p["cleanup_success"] and q["status"]=="AUTHORED_WM02_CASE2_BLACK_ROUTE_CONTROLS" and q["controls"]==4 and q["errors"]==q["failures"]==0 and not q["actual_route_capture"])

def stage_player(out):
    history();route.actual_history();route.stage(out,view_index=VIEW)
    p=out/prior.PLAYER;s=p.read_text()
    s=prior.replace(s,'x.textures.Length==3&&x.materials[0].slots.Length==5','x.textures.Length==2&&x.materials[0].slots.Length==5')
    s=prior.replace(s,'q.case_index==0','q.case_index==2')
    p.write_text(s);subprocess.run(["bash","-n",str(out/prior.TRANSPORT)],check=True)

def scope_gate(a):
    old,g=history();s,i=trial.case_projection(a);need(i==CASE and a.trial==TRIAL)
    # Compare safe scope before projecting to a per-case packet.
    now=load(a.stage);ledger.compare_scope(old,now,"48352227530-1",a.run_id)
    need(s["wm02_active_packet_texture_count"]==2 and s["wm02_active_packet_depth"]==10)
    need(load(a.bundle_verify)["case_index"]==load(a.aba_prepare)["case_index"]==CASE)
    return g

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage_view_one_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"stage";stage_player(p);s=(p/prior.PLAYER).read_text()
            self.assertIn('if(v==1&&bg=="black"){',s);self.assertNotIn('if(v==0&&bg=="black"){',s)
            self.assertIn("q.case_index==2",s);self.assertIn("x.textures.Length==2&&x.materials[0].slots.Length==5",s)
            self.assertIn("stream.Length==48L*Size*Size*4",s)
    def test_old_default_unchanged(self):
        s=windows.player_source()
        self.assertIn('if(v==0&&bg=="black"){',s);self.assertIn("q.case_index==0",s)
        with self.assertRaises(ValueError):windows.player_source(view_index=2)
    def test_scope_historical_black_not_invisible(self):
        _,g=history();v=g["views"][1]
        self.assertEqual(v["coverage"]["candidate_union"],440)
        self.assertEqual(v["coverage"]["candidate_black_on_black_recovered"],440)
        self.assertEqual(v["candidate"]["contribution"],0)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage-player","prepare","verify"))
    for k in ("out","stage","plan","guest","observed","bundle-verify","aba-prepare","build","thread","apk","decoder","player-stage","layer"):
        p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");p.add_argument("--trial",type=int,default=TRIAL);modes=p.add_mutually_exclusive_group();modes.add_argument("--binding-inventory",action="store_true");modes.add_argument("--uniform-metadata",action="store_true");modes.add_argument("--uniform-metadata-structure",action="store_true");modes.add_argument("--ubo-layout-boundary",action="store_true");a=p.parse_args()
    if a.ubo_layout_boundary:need(a.mode=="verify")
    inventory=None;previous=None;metadata=None;callback=None
    if a.binding_inventory or a.uniform_metadata or a.uniform_metadata_structure or a.ubo_layout_boundary:
        need(a.mode!="controls")
        from tools.white_mesh_batch import wm02_case2_binding_inventory as inventory
        previous=inventory.actual_history();callback=inventory.audit
        if a.uniform_metadata or a.uniform_metadata_structure or a.ubo_layout_boundary:
            from tools.white_mesh_batch import wm02_case2_uniform_metadata as metadata
            metadata.actual_history();callback=metadata.audit
            if a.uniform_metadata_structure:
                metadata.revised_history();callback=metadata.audit_with_structure
            if a.ubo_layout_boundary:
                from tools.white_mesh_batch import wm02_ubo_boundary_sidecar as boundary
                metadata.revised_history();callback=boundary.audit_case2
    if a.mode=="stage-player":actual_history();stage_player(a.player_stage);return 0
    if a.mode=="prepare":actual_history();scope_gate(a);route.prepare(a,case_index=CASE);return 0
    q=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,case_index=CASE,actual_guest_draw=False,actual_route_capture=False,original_engine_selection_verified=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False,original_payload_exported=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        q.update(status="AUTHORED_WM02_CASE2_BLACK_ROUTE_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures))
    else:
        try:
            actual_history();g=scope_gate(a)
            if a.ubo_layout_boundary:
                s=load(a.stage)
                need(s.get("wm02_ubo_boundary_retained") is True and s.get("wm02_ubo_boundary_routes")==31 and s.get("wm02_ubo_boundary_reflections")==124)
            with (a.guest/"case2-route-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                route.verify(a,q,case_index=CASE,view_index=VIEW,historical=g,audit=callback)
            q["actual_route_capture"]=q["actual_candidate_pair_observed"]
            q["historical_white_to_black_reproduced"]=q["baseline_white_positions"]==q["candidate_black_positions"]==440
            need(q["historical_white_to_black_reproduced"])
            if inventory is not None:
                need(q["candidate_route"]==previous["candidate_route"] and q["reference_catalog_pairs"]==q["actual_scene_catalog_pairs"]==31)
                audit=q["selected_route_audit"]
                need(audit["status"]=="OBSERVED_WM02_CASE2_STATIC_SELECTED_BINDING_INVENTORY" and audit["selected_pair_authenticated"])
                need(audit["vertex_exact_static_name_mapping"] and audit["fragment_exact_static_name_mapping"] and audit["saved_slots"]==5 and audit["saved_nonnull_slots"]==2)
                need(all(audit[k] is False for k in ("actual_gpu_descriptor_values_verified","actual_uniform_values_verified","black_root_cause_verified","original_runtime_parity_verified")))
                q["actual_selected_route_audited"]=True
                q["historical_route_count_signature_exact"]=True
                q["independent_cross_run_module_identity_verified"]=False
                if metadata is not None:
                    metadata.gate_inventory({k:v for k,v in audit.items() if k!="uniform_metadata_audit"})
                    need(audit["uniform_metadata_audit"]["status"]==metadata.STATUS)
                    q["actual_selected_metadata_audited"]=True
                    if a.uniform_metadata_structure or a.ubo_layout_boundary:
                        for stage in audit["uniform_metadata_audit"]["stages"]:
                            structure=stage["retained_structure"]
                            need(structure["selected_tables"]==stage["selected_metadata_tables"])
                            need(all(structure[k] is False for k in ("full_serialized_metadata_identity_verified","nested_contents_compared","descriptor_coordinates_calibrated","actual_uniform_values_verified","black_root_cause_verified","game_runtime")))
                        q["actual_selected_retained_structure_audited"]=True
                    if a.ubo_layout_boundary:
                        v=audit["uniform_metadata_audit"]["ubo_layout_boundary"]
                        need(v["same_run_route_join"] is True and [x["stage"] for x in v["stages"]]==["vert","frag"])
                        need(all(v[k] is False for k in ("actual_uniform_values_verified","black_root_cause_verified","white_mesh_repair_verified","game_runtime","XAPK")))
                        q["actual_selected_ubo_boundary_audited"]=v["measurement_complete"] is True
                        need(q["actual_selected_ubo_boundary_audited"])
        except Exception as ex:
            q.update(status="INCONCLUSIVE",failure_type=type(ex).__name__,failure_reason="private_failure")
            if metadata is not None and isinstance(ex,metadata.UniformAuditError):
                q["uniform_failure_phase"]=ex.phase
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM02_CASE2_BLACK_ROUTE_"+a.mode.upper().replace("-","_")+" "+json.dumps(q,sort_keys=True))
    return 0 if q["status"] in ("AUTHORED_WM02_CASE2_BLACK_ROUTE_CONTROLS",route.STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
