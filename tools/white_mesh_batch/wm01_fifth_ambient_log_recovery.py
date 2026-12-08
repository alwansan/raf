"""Reconstruct bounded fifth ambient aggregates from immutable official log receipts.
The original workflow remains FAILURE; the aggregate job was skipped.
No original source, guest, or Unity replay. Case association comes from preceding
guest-stage log markers; never fabricate an embedded case ID in historic rows.
"""
import argparse,hashlib,json,unittest,copy
from pathlib import Path

ROOT=Path("clients/WHITE_MESH")
AMBIENT="4bc41361f46518a759682cdb41fff538ee37589d"
SPATIAL="431d1e9f8bd3fb5a84b1c050f215b2fd78205fca"
CONTEXTS=("no_sun_flat","source_trilight","flat_to_trilight")
PARTS=("white_persisted","white_to_chromatic","white_to_neutral_nonwhite","white_to_black","white_to_unobserved","white_to_background_dependent")
COUNTS=("residual_white_positions",*PARTS,"new_white","lost","gained","baseline_union","probe_union","background_dependent")

def require(ok):
    if not ok:raise ValueError("bounded receipt mismatch")

def read(run,digest):
    b=(ROOT/f"actual-{run}.json").read_bytes()
    require(hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==digest)
    return json.loads(b)

def aggregate(p,s):
    require((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(48043682345,147399217642,"6b27babd7ef5f8d5975cf9169ef8cc18199d2337","failure",32))
    require((s["run_id"],s["job_id"],s["head_sha"],s["conclusion"],s["successful_steps"])==(48048606990,147416177481,"a202ea63a1aa6bcc14870d2829d1e52cbd1296c3","success",17))
    for row,i,digest in ((p,16161712750,"d9dc94a380b5b91a352457c1d7a07f9ecace69c0e9a63508f9053d3bb3742690"),(s,16162936643,"66ed4aade163bcabca785de3d7cb9eab1583dc306fadbc26318cf4a72fd23909")):
        a=row["artifact"];require(a["id"]==i and a["digest"]=="sha256:"+digest and a["log_and_api_metadata_agree"] is True and a["zip_independently_opened"] is False)
    require(p["aggregate_step_skipped"] is True and p["observation_scope"]=="WITHIN_B_ONLY")
    stage=p["source_stage"];require(stage["status"]=="PREPARED_FIFTH_SHADER_TRANSACTION_SOURCE" and stage["candidate_keys"]==564 and stage["run_id"]=="48043682345-1")
    for k in ("full_stage_handoff_verified","source_ambient_packet_private","source_light_context_historical_exact","source_linear_color_space_observed","source_rehash_gate_passed"):require(stage[k] is True)
    require([x["case_index_from_preceding_guest_stage"] for x in p["cases"]]==[0,2])
    rows=[x["observation"] for x in p["cases"]];vs=[]
    for row,expected in zip(rows,(599,1),strict=True):
        require(row["status"]=="OBSERVED_FIFTH_SOURCE_AMBIENT_CONTRAST" and row["phase"]=="complete" and row["run_id"]=="48043682345-1" and "case_index" not in row)
        for k,n in (("catalog_keys",564),("layer_off_on_frames_exact",96),("private_frames",96),("marker_windows",48),("observed_draw_records",24)):require(row[k]==n)
        for k in ("both_clean_exit","exact_repeat_and_rollback","four_inputs_exact","historical_raster_exact","receipt_pair_exact","source_ambient_settings_readback_exact","source_linear_color_space_matched","local_lights_reflection_probes_fog_shadows_not_restored","flat_to_trilight_same_modules","no_sun_flat_same_diagnostic_modules","source_trilight_same_diagnostic_modules"):require(row[k] is True)
        for k in ("actual_selected_module_identity_verified","full_aba_module_identity_verified","original_lighting_verified","white_mesh_repair_verified","game_runtime","physical_phone","original_payload_exported","production_modified","XAPK"):require(row[k] is False)
        require([v["view"] for v in row["views"]]==[0,1] and [v["view"] for v in row["route_views"]]==[0,1])
        for v,r in zip(row["views"],row["route_views"],strict=True):
            for k in ("diagnostic_rollback_pair_exact","no_sun_flat_same_diagnostic_pair","source_trilight_same_diagnostic_pair","flat_to_trilight_same_pair"):require(r[k] is True)
            require(r["baseline_rollback_module_pair_exact"] is False)
            require([x["context"] for x in r["contexts"]]==["diagnostic","no_sun_flat","source_trilight","diagnostic_rollback"])
            for c in r["contexts"]:
                require(c["observation"]["status"]=="ISOLATED_INDEXED_DRAW_PAIR" and c["catalog"]["unique_diagnostic_key"] is True and c["catalog"]["all_matching_keys_saved_projection_compatible"] is True)
            for name in CONTEXTS:
                z=v[name];require(all(type(z[k]) is int and z[k]>=0 for k in COUNTS))
                require(z["residual_white_positions"]==sum(z[k] for k in PARTS) and z["contribution_mask_exact"] is True and z["baseline_union"]==z["probe_union"])
                require(not any(z[k] for k in ("white_persisted","white_to_unobserved","white_to_background_dependent","new_white","lost","gained","background_dependent")))
            require(v["no_sun_flat"]["residual_white_positions"]==v["source_trilight"]["residual_white_positions"])
            require(v["flat_to_trilight_rgb_changed_both_backgrounds"]<=v["flat_to_trilight"]["baseline_union"])
            for name in CONTEXTS[:2]:require(r[name+"_conservative_white_to_chromatic"]==v[name]["white_to_chromatic"])
            vs.append(v)
        for name in CONTEXTS[:2]:
            require(sum(v[name]["residual_white_positions"] for v in row["views"])==expected)
            require(row[name+"_conservative_white_to_chromatic"]==sum(v[name]["white_to_chromatic"] for v in row["views"]))
    q=dict(status="RECOVERED_FIFTH_SOURCE_AMBIENT_LOG_AGGREGATE",original_run_id=48043682345,original_conclusion="failure",original_aggregate_step_skipped=True,case_binding="preceding_official_guest_stage_log_marker",case_count=2,view_count=4,layer_off_on_frames_exact=192,physical_frames=384,marker_windows=96,observed_draw_records=48,intervention_scope="WITHIN_B_ONLY",full_aba_module_identity_verified=False,original_lighting_verified=False,white_mesh_repair_verified=False,game_runtime=False,physical_phone=False,production_modified=False,XAPK=False,actual_replay=False)
    for name in CONTEXTS:
        q[name]={k:sum(v[name][k] for v in vs) for k in COUNTS}
        q[name]["all_contribution_masks_exact"]=True
    q["flat_to_trilight_rgb_changed_both_backgrounds"]=sum(v["flat_to_trilight_rgb_changed_both_backgrounds"] for v in vs)
    require(q["no_sun_flat"]["residual_white_positions"]==q["source_trilight"]["residual_white_positions"]==600)
    obs=s["observation"];require(obs["status"]=="OBSERVED_FIFTH_SOURCE_SPATIAL_AND_DEPENDENCIES" and obs["source_rehash_gate_passed"] is True and obs["source_light_context_historical_exact"] is True and obs["runtime_contribution_verified"] is False and obs["exact_renderer_graphs"]==3)
    require([v["case_index"] for v in obs["cases"]]==[0,1,2] and [v["geometrically_excluded_count"] for v in obs["cases"]]==[106,106,105] and [v["not_geometrically_excluded_count"] for v in obs["cases"]]==[0,0,1])
    q["spatial"]={"run_id":48048606990,"geometrically_excluded_counts":[106,106,105],"possible_local_light_case_indices":[2],"runtime_contribution_verified":False}
    return q

class Controls(unittest.TestCase):
    def setUp(self):
        self.p=read(48043682345,AMBIENT);self.s=read(48048606990,SPATIAL)
    def test_actual_log_recovery(self):
        q=aggregate(self.p,self.s)
        self.assertEqual(q["no_sun_flat"]["white_to_chromatic"],507)
        self.assertEqual(q["no_sun_flat"]["white_to_black"],1)
        self.assertEqual(q["no_sun_flat"]["white_to_neutral_nonwhite"],92)
        self.assertEqual(q["source_trilight"]["white_to_chromatic"],600)
        self.assertEqual(q["flat_to_trilight_rgb_changed_both_backgrounds"],6794)
    def test_fail_closed(self):
        for key,value in (("case_index_from_preceding_guest_stage",2),):
            p=copy.deepcopy(self.p);p["cases"][0][key]=value
            with self.assertRaises(ValueError):aggregate(p,self.s)
        for key,value in (("conclusion","success"),("aggregate_step_skipped",False)):
            p=copy.deepcopy(self.p);p[key]=value
            with self.assertRaises(ValueError):aggregate(p,self.s)
        p=copy.deepcopy(self.p);p["cases"][0]["observation"]["views"][1]["source_trilight"]["white_to_chromatic"]=598
        with self.assertRaises(ValueError):aggregate(p,self.s)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    q=aggregate(read(48043682345,AMBIENT),read(48048606990,SPATIAL))
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("WM01_FIFTH_AMBIENT_LOG_RECOVERY "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
