import unittest,copy
from unittest.mock import patch
from tools.white_mesh_batch.wm01_direct_multi_state_diff import history,field_diffs,directive_diff,census
class MultiStateDiff(unittest.TestCase):
    def test_actual_history(self):history()
    def test_sentinel_and_numeric_change_are_distinct(self):
        r,l=field_diffs({"zWrite":{"name":"","val":1}},{"zWrite":{"name":"<noninit>","val":0}})
        self.assertEqual(r,{"zWrite":1})
        self.assertEqual(l,{"zWrite.name:inactive_name_representation":1,"zWrite.val:numeric_value_changed":1})
    def test_private_keys_and_values_never_reported(self):
        r,l=field_diffs({"private_key":{"private_nested":"secret"}},{"private_key":{"private_nested":"different"}})
        self.assertEqual(r,{"other_field":1})
        self.assertEqual(l,{"other_field.other_field:value_changed":1})
    def test_directive_comparison_does_not_mutate_or_admit(self):
        a={"m_LOD":200,"zWrite":1};b={"m_LOD":200,"zWrite":0};old=copy.deepcopy(a)
        with patch("scripts.w1_depth_shaderlab.render_state",side_effect=lambda x,**kw:"ZWrite "+str(x["zWrite"])):
            r=directive_diff(a,b)
        self.assertEqual(r,{"comparable":True,"exact":False,"changed_directive_groups":["ZWrite"]})
        self.assertEqual(a,old)
    def test_seven_pass_aggregation_preserves_strict_gate(self):
        a={"subshaders":[{"passes":[{"type":0,"state":{"m_LOD":200,"zWrite":1}} for _ in range(7)]}]}
        b=copy.deepcopy(a);b["subshaders"][0]["passes"][0]["state"]["zWrite"]=0
        with patch("scripts.w1_depth_shaderlab.render_state",side_effect=lambda x,**kw:"ZWrite "+str(x["zWrite"])):
            r=census(a,b)
        self.assertEqual(r["multi_state_diff_directive_exact"],6)
        self.assertEqual(r["multi_state_diff_root_totals"],{"zWrite":1})
        self.assertFalse(r["multi_state_diff_normalized_admission"])
