import unittest,copy
from tools.white_mesh_batch.wm01_direct_multi_fog_probe import history,cg_program,binding_class,census
from tools.white_mesh_batch.wm01_direct_multi_layout_import import PROGRAM
class MultiFogProbe(unittest.TestCase):
    def test_history(self):history()
    def test_only_program_delimiters_change(self):
        p=cg_program(PROGRAM)
        self.assertEqual(p.replace("CGPROGRAM","HLSLPROGRAM",1).replace("ENDCG","ENDHLSL",1),PROGRAM)
    def test_binding_categories_without_private_name(self):
        self.assertEqual(binding_class("_Private",{"_Private":0}),"declared_color")
        self.assertEqual(binding_class("_Private",{}),"active_not_declared")
        self.assertEqual(binding_class(None,{}),"inactive")
    def test_exact_gpu_projection_does_not_hide_fog_loss(self):
        a={"properties":[{"m_Name":"_Private"+str(i),"m_Type":0} for i in range(27)],
           "subshaders":[{"passes":[{"type":0,"state":{"gpuProgramID":1,"fogColor":{"name":"_Private0","x":{"val":0}}}} for _ in range(7)]}]}
        b=copy.deepcopy(a)
        for p in b["subshaders"][0]["passes"]:p["state"]["gpuProgramID"]=2
        self.assertEqual(census(a,b)["multi_fog_probe_pass_states_except_gpu_id_exact"],7)
        b["subshaders"][0]["passes"][1]["state"]["fogColor"]["name"]=""
        q=census(a,b)
        self.assertEqual(q["multi_fog_probe_pass_states_except_gpu_id_exact"],6)
        self.assertEqual(q["multi_fog_probe_binding_names_exact"],6)
        self.assertFalse(q["multi_fog_probe_production_authorized"])
        self.assertNotIn("_Private",str(q))
