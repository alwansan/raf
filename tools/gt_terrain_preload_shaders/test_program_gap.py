import unittest
from unittest.mock import patch
from tools.gt_terrain_preload_shaders import program_gap as g
def tree():
    return {"m_ParsedForm":{"m_SubShaders":[{"m_Passes":[{"progVertex":{"m_SubPrograms":[{"m_BlobIndex":1}]},
             "progFragment":{"m_PlayerSubPrograms":[[],[{"m_BlobIndex":2}]]}}]}]},
             "compressedBlob":b"abc","platforms":[4],"offsets":[[0]],"compressedLengths":[[3]],"decompressedLengths":[[3]]}
GOOD='Shader "Synthetic" { SubShader { Pass { CGPROGRAM\n#pragma vertex vert\nENDCG } } }'
class Controls(unittest.TestCase):
    def test_source_slots(self):
        p,s,c=g.source_slots(tree());self.assertEqual(p,[1]);self.assertEqual(len(s),2)
        self.assertEqual(c,{"progVertex":1,"progFragment":1})
    def test_mixed_tables_rejected(self):
        t=tree();t["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]["progVertex"]["m_PlayerSubPrograms"]=[[{}]]
        with self.assertRaises(ValueError):g.source_slots(t)
    def test_budget(self):
        self.assertEqual(g.platform_budget(tree()),[4])
        t=tree();t["decompressedLengths"]=[[g.MAX_DECOMPRESSED+1]]
        with self.assertRaises(ValueError):g.platform_budget(t)
    def test_bad_range(self):
        t=tree();t["offsets"]=[[1]]
        with self.assertRaises(ValueError):g.platform_budget(t)
    def test_stage_link_and_dedup(self):
        with patch.object(g,"linked_program",return_value=(b"synthetic",{})):
            s,u=g.linked_slots([(1,{}),(1,{}),(0,{})],[[]])
        self.assertEqual(s,{"linked_exact_stage_dxbc":3});self.assertEqual(len(u),2)
    def test_unavailable_tables(self):
        s,u=g.linked_slots([(1,{})],[]);self.assertEqual(s,{"d3d11_table_unavailable_or_ambiguous":1});self.assertFalse(u)
    def test_stage_error(self):
        with patch.object(g,"linked_program",side_effect=ValueError("private")):
            s,u=g.linked_slots([(1,{})],[[]])
        self.assertEqual(s,{"stage_record_unproven":1});self.assertFalse(u)
    def test_dummy_beats_complete_structure(self):
        q=g.observe_export("//DummyShaderTextExporter\n"+GOOD,{"link_states":{"linked_exact_stage_dxbc":1}})
        self.assertEqual(q["state"],"dummy_with_linked_source_program")
    def test_non_dummy_not_parity(self):
        q=g.observe_export(GOOD,{"link_states":{}});self.assertEqual(q["state"],"non_dummy_program_structure_only")
    def test_aggregate_no_raw_identity(self):
        src={i:{"table_state":"d3d11_table_observed","subshaders":1,"passes":1,"stage_slots":1,
                  "stage_slot_counts":{"progVertex":1},"link_states":{"linked_exact_stage_dxbc":1}} for i in range(10)}
        exp={i:g.observe_export("//DummyShaderTextExporter\n"+GOOD,src[i]) for i in src}
        q=g.summarize(src,exp,{(1,b"private")})
        self.assertEqual(q["source_stage_slots"],10);self.assertEqual(q["export_shader_states"],{"dummy_with_linked_source_program":10})
        self.assertFalse(q["shader_program_parity_proven"]);self.assertNotIn("private",str(q))
if __name__=="__main__":unittest.main()
