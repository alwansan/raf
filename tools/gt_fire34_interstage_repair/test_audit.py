import unittest
from tools.gt_fire34_interstage_repair.semantic import patch_struct
from tools.gt_fire34_vertex_abi.audit import fields
from tools.gt_fire34_interstage.audit import output_fields
from tools.gt_fire34_live_input_replay.test_audit import Live as TapControls
SRC="struct SPIRV_Cross_Input { float4 v0 : TEXCOORD1; float2 v1 : TEXCOORD2; };\nfloat4 main(SPIRV_Cross_Input s):SV_Target {return s.v0;}"
class Interstage(unittest.TestCase):
    def test_input_token_only(self):
        p,n=patch_struct(SRC,"SPIRV_Cross_Input",{"v0":("COLOR",0),"v1":("TEXCOORD",0)},fields)
        self.assertEqual(n,2);self.assertEqual(p,SRC.replace("TEXCOORD1","COLOR0").replace("TEXCOORD2","TEXCOORD0"))
    def test_output_system_unchanged(self):
        t="struct SPIRV_Cross_Output {float4 p:SV_POSITION;float4 o1:TEXCOORD1;};"
        p,n=patch_struct(t,"SPIRV_Cross_Output",{"o1":("COLOR",0)},output_fields)
        self.assertEqual(n,1);self.assertIn("p:SV_POSITION",p);self.assertEqual(p,t.replace("TEXCOORD1","COLOR0"))
    def test_collision_rejected(self):
        with self.assertRaisesRegex(ValueError,"interstage_semantic_collision"):patch_struct(SRC,"SPIRV_Cross_Input",{"v0":("TEXCOORD",2)},fields)
    def test_unknown_field_rejected(self):
        with self.assertRaisesRegex(ValueError,"interstage_field_identity"):patch_struct(SRC,"SPIRV_Cross_Input",{"v2":("COLOR",0)},fields)
    def test_non_source_semantic_rejected(self):
        with self.assertRaisesRegex(ValueError,"interstage_source_semantic"):patch_struct(SRC,"SPIRV_Cross_Input",{"v0":("POSITION",0)},fields)
if __name__=="__main__":unittest.main()
