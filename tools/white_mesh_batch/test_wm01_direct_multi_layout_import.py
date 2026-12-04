import copy,unittest
from tools.white_mesh_batch.wm01_direct_multi_layout_import import history,compare,stage_gate,STAGED

def snapshot():
    return dict(name="Authored",properties=[{"ordinal":i} for i in range(27)],fallback="",custom_editor="",
        subshaders=[dict(lod=200,tags={"tags":[]},passes=[{"type":0,"state":{"m_LOD":200,"zWrite":1}} for i in range(7)])])

class MultiLayoutImport(unittest.TestCase):
    def test_history(self):history()
    def test_full_serialized_match(self):
        a=snapshot();q=compare(a,copy.deepcopy(a))
        self.assertTrue(q["serialized_layout_exact"]);self.assertEqual(q["exact_pass_lod_rows"],7)
    def test_local_lod_not_assumed(self):
        a=snapshot();b=copy.deepcopy(a);b["subshaders"][0]["passes"][0]["state"]["m_LOD"]=0
        q=compare(a,b);self.assertFalse(q["serialized_layout_exact"]);self.assertEqual(q["exact_pass_lod_rows"],6);self.assertEqual(q["exact_pass_non_lod_state_rows"],7)
    def test_property_or_topology_drift_not_admitted(self):
        a=snapshot();b=copy.deepcopy(a);b["properties"][0]["ordinal"]=99
        self.assertFalse(compare(a,b)["serialized_layout_exact"])
        b=copy.deepcopy(a);b["subshaders"][0]["passes"].pop()
        self.assertFalse(compare(a,b)["pass_topology_exact"])
    def test_stage_gate_requires_immutable_source_rehash(self):
        q=dict(status=STAGED,phase="complete",source_owners_rehashed=False,multi_state_layout_shader_owner_rehashed=True,
            multi_layout_import_run_id="1-1",multi_layout_import_stage_ready=True,multi_layout_import_authored_programs_only=True,
            multi_layout_repair_properties_serialized=27,multi_layout_repair_pass_lod_relations={"equal_parent":7},multi_layout_repair_remaining_states_serializable=7,multi_layout_repair_source_unchanged=True,
            multi_layout_repair_pass_lod_equivalence_verified=False,multi_layout_repair_shaderlab_composed=False,game_runtime=False,XAPK=False,original_payload_exported=False)
        with self.assertRaises(ValueError):stage_gate(q,"1-1")
        q["source_owners_rehashed"]=True;stage_gate(q,"1-1")
