"""Admit only actual guarded Unity editor subset import, not GPU/game proof."""
import argparse,json,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_scene_import_stage as stage
from tools.white_mesh_batch import wm01_scene_shader_transaction as tx
need=tx.need;load=tx.load;sha=tx.sha
BOOLS=("scene_loaded","renderer_anchor_exact","filter_anchor_exact","scene_guid_exact","mesh_identity_exact","geometry_counts_exact","active_layer_exact","world_matrix_within_tolerance","tracked_asset_bytes_exact")
COUNTS={"hierarchy_depth":5,"ordered_materials_exact":3,"shader_references_exact":3,"saved_keyword_rows_exact":3,"texture_slot_rows_exact":27,"texture_slot_rows_expected":27,"physical_texture_targets_exact":10}
def admit(a):
    return all(a.get(k) is True for k in BOOLS) and all(type(a.get(k)) is int and a[k]==v for k,v in COUNTS.items()) and a.get("shader_slot_exact")==[True]*3 and a.get("candidate_shader_error") is False
def safe_arm(a):
    return {"name":a.get("name") if a.get("name") in ("A","B","A_rollback") else "unknown",**{k:a.get(k) is True for k in BOOLS},**{k:a.get(k) if type(a.get(k)) is int and 0<=a[k]<=256 else None for k in (*COUNTS,"local_trs_vectors_exact")}, "shader_slot_exact":[v is True for v in a.get("shader_slot_exact",[])[:3]],"candidate_shader_error":a.get("candidate_shader_error") is True,"candidate_shader_supported":a.get("candidate_shader_supported") is True}
def main():
    p=argparse.ArgumentParser()
    for n in ("stage","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="start",full_original_scene_import_verified=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,original_payload_exported=False,XAPK=False)
    try:
        stage.history();s=load(a.stage);need(s["status"]=="PREPARED_TRACED_EXPORTED_RENDERER_SUBSET" and s["source_owners_rehashed"] is True and s["final_export_input_rehashed"] is True and s["subset_counts"]["renderer_filter_yaml_exact"] is True)
        root=stage.ROOT;q=load(root/"input.json");r=load(root/"import.json")
        o["phase"]="editor_receipt";o["arms"]=[safe_arm(x) for x in r.get("arms",[])[:3]]
        code=int((root/"editor-exit-code").read_text().strip())
        o.update(actual_editor_child_exit=code,editor_phase=r.get("phase") if r.get("phase") in ("entry","stage_exact_export","A","B","A_rollback","complete") else "unknown",editor_failure_category=r.get("failure_category") if r.get("failure_category") in ("InvalidOperationException","IOException","ArgumentException","UnityException","NullReferenceException","FileNotFoundException") else None,rollback_bytes_exact=r.get("rollback_bytes_exact") is True)
        need(q["run_id"]==r["run_id"]==a.run_id==(root/"editor-output-private").read_text().strip() and r["input_sha256"]==sha((root/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True)
        for f in q["files"]:need(sha((root/"payload"/f["path"]).read_bytes())==f["sha256"])
        o["private_payload_unchanged"]=True
        need(r["private_stage_verified"] is True and r["complete"] is True and code==r["actual_child_code"]==0 and r["rollback_bytes_exact"] is True)
        need([x["name"] for x in r["arms"]]==["A","B","A_rollback"] and all(admit(x) for x in r["arms"]))
        need(r["arms"][0]==dict(r["arms"][2],name="A"))
        o.update(status="OBSERVED_TRACED_RENDERER_SUBSET_EDITOR_IMPORT_ABA",phase="complete",unity_scene_subset_import_verified=True,actual_material_shader_aba_verified=True,source_world_runtime_verified=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SCENE_IMPORT_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_TRACED_RENDERER_SUBSET_EDITOR_IMPORT_ABA" else 2
class Controls(unittest.TestCase):
    def test_admission(self):
        a={**dict.fromkeys(BOOLS,True),**COUNTS,"shader_slot_exact":[True]*3,"candidate_shader_error":False}
        self.assertTrue(admit(a));a["texture_slot_rows_exact"]=26;self.assertFalse(admit(a))
    def test_engine_identity(self):
        a={**dict.fromkeys(BOOLS,True),**COUNTS,"shader_slot_exact":[True,False,True],"candidate_shader_error":False}
        self.assertFalse(admit(a))
    def test_history(self):stage.history()
if __name__=="__main__":raise SystemExit(main())
