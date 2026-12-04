import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_stage_guard import history,guard_source,VERTEX_GUARD,FRAGMENT_GUARD
from scripts.gt_original_921_shaderlab import combine_stages

class MultiUnityStageGuard(unittest.TestCase):
    def test_history(self):history()
    def test_composer_sections_restore_default(self):
        v="Texture2D<float4> T;\nfloat4 gt_vs_main():SV_POSITION{return 0;}"
        f="SamplerState S;\nfloat4 gt_fs_main():SV_Target{return T.Sample(S,0);}"
        parts=combine_stages(v,f,stage_sections=True)
        self.assertEqual("\n".join([*parts[0],*parts[1:]]),combine_stages(v,f))
    def test_guard_shared_resources_only_when_requested(self):
        parts=[["cbuffer C {\nfloat4 x;\n};","Texture2D<float4> T;","SamplerState S;"],"float4 gt_vs_main(){return x;}","float4 gt_fs_main(){return T.Sample(S,0);}"]
        text,n=guard_source(parts,True)
        self.assertEqual(n,2)
        self.assertEqual(text.count(VERTEX_GUARD),1);self.assertEqual(text.count(FRAGMENT_GUARD),3)
        self.assertTrue(text.startswith(parts[0][0]))
        self.assertIn(parts[1],text);self.assertIn(parts[2],text)
        text,n=guard_source(parts,False)
        self.assertEqual(n,0);self.assertEqual(text.count(FRAGMENT_GUARD),1)
    def test_existing_stage_conditional_rejected(self):
        with self.assertRaises(ValueError):guard_source([[],VERTEX_GUARD+"\nfloat4 gt_vs_main(){}", "float4 gt_fs_main(){}"])
