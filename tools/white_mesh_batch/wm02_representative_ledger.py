"""Receipt-only WM02 ledger. No source acquisition or new raster evidence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT=Path("clients/WHITE_MESH")
# Exact historical blobs, including the explicitly reconciled failed tranche.
PINS={
    48352227530:"c18b833c522ed26a86b1f9cc88ba26ec4bf33cb7",
    48359109523:"7e60deed153d3d20f81c01e85bbe5bf009396047",
    48390610826:"97911dffda1bad776c0275185729ce2bb364a597",
    48372797085:"3a56c40e491bd7daebd31aa885ced3caecab5460",
    48376497648:"594a4207e811c516f7f76b50f03a63b4b6b9cea6",
    48382608996:"93dc032d86bd27d99f774beb19cdc96f1c6bf530",
    48386735667:"79bcabe38db8da434dfb90c6d44e78a7b77e3d4b",
    48396360120:"a030d11a0a88b8f3e1b7a34d17f872cadfbd9491",
    48394710315:"0736a7fe84d63ca47394b246b056896549d991f2",
    48398609229:"e9f4fcca1a2de822cd9b099e7b9e3eb0aa091747",
    48403499860:"8628d7a2ffce200c8c5cc50ba442512f97c17334",
    48407892448:"533b4f3d89dec4668ec58a53b2924cde4b829abe",
}
def require(ok,reason):
    if not ok:raise ValueError(reason)
def read_receipts():
    result={}
    for run,expected in PINS.items():
        raw=(ROOT/f"actual-{run}.json").read_bytes()
        require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==expected,"receipt_blob")
        p=json.loads(raw)
        require(p["run_id"]==run and p["attempt"]==1 and p["cleanup_success"] and p["artifact"]["log_api_match"],"receipt_identity")
        failure={48386735667:35,48390610826:25}
        require(p["conclusion"]==("failure" if run in failure else "success"),"receipt_conclusion")
        if run in failure:require(p["failed_step"]==failure[run],"failed_step")
        result[run]=p
    return result

def guest_row(g,case,mode,run):
    require(g["case_index"]==case and g.get("diagnostic_camera_mode",0)==mode,"case_mode")
    require(g["private_frames"]==48 and g["transport_clean_exit"] and g["exact_repeat_rollback"] and g["all_bindings_stable"],"transport")
    require(not any(g.get(k,False) for k in ("game_runtime","white_mesh_repair_verified","physical_phone","production_modified","XAPK")),"nonclaim")
    require([v["view"] for v in g["views"]]==[0,1],"views")
    views=[]
    for v in g["views"]:
        c=v["coverage"]
        keys=("baseline_union","candidate_union","baseline_white_to_candidate_chromatic_same_pixel","baseline_white_to_candidate_black_same_pixel","baseline_white_to_candidate_unobserved","baseline_white_to_candidate_other")
        vals=[c[k] for k in keys]
        w=v["baseline"]["exact_white"];r=v["candidate"]["exact_white"]
        require(all(type(n) is int and 0<=n<=16384 for n in vals+[w,r]),"counts")
        b,a,ch,bl,u,other=vals
        require(c["dual_background_union_mask_equal"] and v["repeat_and_rollback_exact"] and b==a and w==b and ch+bl+u+other==w and r<=other and u==0,"stable_white_partition")
        if b==0:label="empty"
        elif ch==w and not r:label="all_white_to_chromatic"
        elif bl==w:label="all_white_to_black"
        elif bl:label="mixed_with_black"
        elif r:label="residual_white"
        elif ch:label="partial_chromatic_no_residual_white"
        else:label="nonchromatic_change"
        views.append(dict(view=v["view"],baseline_white=w,candidate_white=r,white_to_chromatic=ch,white_to_black=bl,white_to_other=other,white_to_unobserved=u,classification=label))
    return dict(receipt_run=run,camera_mode=mode,views=views)

def build(p):
    recon=p[48396360120]["observation"]
    require(recon["source_run_id"]=="48386735667-1" and recon["source_conclusion"]=="failure" and recon["source_failed_step"]==35 and recon["frames_verified"]==144 and recon["admitted_pairs"]==3 and recon["selected_ordinals"]==[4,8,9],"third_reconciliation")
    identity=recon["same_acquisition_identity_audit"]
    require(identity["case5_case6_distinct_mesh_keys"] and identity["case5_case6_distinct_renderer_keys"] and identity["case5_case6_same_material_key"] and not identity["independent_cross_run_renderer_id_verified"],"identity_scope")
    rows={}
    def add(run,g,case,mode=0):
        rows.setdefault(case,[]).append(guest_row(g,case,mode,run))
    first=p[48352227530]["case_observations"]
    add(48352227530,first[0]["guest"],1)
    add(48352227530,first[1]["guest"],2)
    for run,case in ((48372797085,5),(48376497648,6)):
        add(run,p[run]["guest_observation"],case)
    for i,case in enumerate((3,7)):
        a=p[48382608996]["case_observations"][i]
        add(48382608996,a["original_guest"],case,0)
        add(48382608996,a["opposite_guest"],case,1)
    third=p[48386735667]["case_observations"]
    add(48386735667,third[0]["guest"],4)
    add(48386735667,third[2]["guest"],9)
    for i,case in enumerate((10,11)):
        add(48398609229,p[48398609229]["case_observations"][i]["guest"],case)
    for mode,g in enumerate(p[48403499860]["guest_observations"]):
        add(48403499860,g,8,mode)
    require(sorted(rows)==list(range(1,12)) and all([x["camera_mode"] for x in modes] in ([0],[0,1]) for modes in rows.values()),"coverage")
    for run in (48359109523,48390610826,48407892448):
        q=p[run]["observation"]
        require(q["case_index"]==2 and q["marked_view"]==1 and q["baseline_white_positions"]==440 and q["candidate_black_positions"]==440 and q["exact_frames"]==48 and q["layer_off_on_frames_exact"] and q["candidate_pair_distinct"],"case2_route")
        if run==48390610826:
            # Failed at private metadata audit, after the measured raster.
            require(q["status"]=="INCONCLUSIVE" and q["phase"]=="selected_route_private_audit" and q["failure_type"]=="ValueError" and q["failure_reason"]=="private_failure","case2_failed_metadata_phase")
            require(q["historical_count_level_raster_exact"] is True and q["historical_raw_frames_exact_claimed"] is False and q["actual_route_capture"] is False and "historical_white_to_black_reproduced" not in q,"case2_failed_metadata_scope")
            require(q["actual_guest_draw"] is True and q["actual_candidate_pair_observed"] is True and q["candidate_catalog_pair_matched"] is True and all(q[k] is False for k in ("game_runtime","white_mesh_repair_verified","XAPK")),"case2_failed_metadata_nonclaim")
        else:
            require(q["historical_white_to_black_reproduced"] is True,"case2_route_reproduction")
    q=p[48407892448]["observation"]
    audit=q["selected_route_audit"]["uniform_metadata_audit"]
    require(q["actual_selected_metadata_audited"] and q["actual_selected_route_audited"] and audit["selected_pair_authenticated"] and [x["stage"] for x in audit["stages"]]==["Vertex","Fragment"],"case2_metadata")
    require(all(x["all_table_censuses_exact"] and x["selected_metadata_tables"]==3 for x in audit["stages"]),"case2_metadata_tables")
    require(not any(audit[k] for k in ("actual_gpu_descriptor_values_verified","actual_uniform_values_verified","black_root_cause_verified","game_runtime")),"case2_metadata_nonclaim")
    q=p[48394710315]["observation"]
    require(q["case_index"]==7 and q["diagnostic_camera_mode"]==1 and q["marked_view_neutral_dark_positions"]==83 and q["actual_selected_route_audited"] and q["layer_off_on_frames_exact"],"case7_route")
    classifications={}
    for case,modes in sorted(rows.items()):
        labels=[v["classification"] for m in modes for v in m["views"] if v["classification"]!="empty"]
        if not labels:label="no_visible_contribution"
        elif all(x=="all_white_to_chromatic" for x in labels):label="all_observed_white_to_chromatic"
        elif all(x=="all_white_to_black" for x in labels):label="all_observed_white_to_black"
        elif any(x in ("all_white_to_black","mixed_with_black") for x in labels):label="mixed_with_black"
        elif "residual_white" in labels:label="residual_white"
        elif any(x in ("all_white_to_chromatic","partial_chromatic_no_residual_white") for x in labels):label="partial_chromatic"
        else:label="nonchromatic_change"
        classifications[case]=label
    require(classifications=={1:"partial_chromatic",2:"all_observed_white_to_black",3:"partial_chromatic",4:"mixed_with_black",5:"all_observed_white_to_chromatic",6:"all_observed_white_to_chromatic",7:"nonchromatic_change",8:"nonchromatic_change",9:"residual_white",10:"no_visible_contribution",11:"partial_chromatic"},"expected_partition")
    return dict(status="RECONCILED_WM02_REPRESENTATIVE_LEDGER",historical_ordinal0_not_replayed=True,attempted_ordinals=list(range(1,12)),untouched_ready_ordinals=[],source_free=True,new_raster_frames=0,unique_repaired_objects_claimed=False,unique_pixel_total_claimed=False,original_game_runtime_verified=False,white_mesh_repair_verified=False,case2_latest_complete_raster_receipt=48407892448,case2_latest_selected_metadata_receipt=48407892448,case2_initial_route_receipt=48359109523,case2_failed_metadata_reproduced_raster_receipt=48390610826,case7_selected_route_receipt=48394710315,case5_case6_same_acquisition_distinct_mesh_and_renderer=True,independent_cross_run_identity_verified=False,rows=[dict(case_index=k,classification=classifications[k],camera_observations=rows[k]) for k in sorted(rows)],next_visibility_case=10,XAPK=False)
def controls(p):
    q=build(p)
    require(len(q["rows"])==11 and q["new_raster_frames"]==0,"positive")
    tests=0
    for change in (
        lambda a:a[48398609229]["case_observations"][0]["guest"]["views"][0]["coverage"].update(candidate_union=1),
        lambda a:a[48403499860]["guest_observations"][1].update(diagnostic_camera_mode=0),
        lambda a:a[48372797085]["guest_observation"].update(game_runtime=True),
        lambda a:a[48396360120]["observation"].update(source_failed_step=34),
        lambda a:a[48390610826]["observation"].update(candidate_black_positions=0),
        lambda a:a[48390610826]["observation"].update(historical_count_level_raster_exact=False),
        lambda a:a[48390610826]["observation"].update(actual_route_capture=True),
        lambda a:a[48390610826]["observation"].update(historical_raw_frames_exact_claimed=True),
        lambda a:a[48390610826]["observation"].update(phase="complete"),
        lambda a:a[48390610826]["observation"].update(historical_white_to_black_reproduced=True),
        lambda a:a[48394710315]["observation"].update(marked_view_neutral_dark_positions=0),
        lambda a:a[48407892448]["observation"]["selected_route_audit"]["uniform_metadata_audit"].update(actual_uniform_values_verified=True),
    ):
        altered=copy.deepcopy(p);change(altered)
        try:build(altered)
        except ValueError:tests+=1
        else:raise ValueError("negative_control_admitted")
    q["receipt_controls_passed"]=tests+1
    return q
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--out",required=True,type=Path);args=parser.parse_args()
    out=controls(read_receipts())
    args.out.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM02_REPRESENTATIVE_LEDGER "+json.dumps(out,sort_keys=True))
