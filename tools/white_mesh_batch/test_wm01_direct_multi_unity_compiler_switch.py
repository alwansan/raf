import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_compiler_switch import history,compiler_switch,check_program_modes,DXC
from tools.white_mesh_batch.wm01_direct_multi_unity_sample import program
class MultiUnityCompilerSwitch(unittest.TestCase):
    def test_history(self):history()
    def test_only_exact_failed_pass_directives(self):
        p=program("float4 gt_vs_main(){return 0;}\nfloat4 gt_fs_main(){return 0;}")
        blocks=[]
        for i in range(7):
            q=compiler_switch(p,i);blocks.append(q)
            self.assertEqual(q,p.replace(DXC,"") if i in (2,6) else p)
        check_program_modes("\n".join(blocks).encode())
        check_program_modes("\n".join("    "+b.replace("\nENDHLSL","\n    ENDHLSL") for b in blocks).encode())
    def test_wrong_pass_switch_rejected(self):
        p=program("float4 gt_vs_main(){return 0;}\nfloat4 gt_fs_main(){return 0;}")
        blocks=[compiler_switch(p,i) for i in range(7)]
        blocks[0]=blocks[0].replace(DXC,"")
        with self.assertRaises(ValueError):check_program_modes("\n".join(blocks).encode())
    def test_missing_pragma_rejected(self):
        with self.assertRaises(ValueError):compiler_switch("HLSLPROGRAM\nENDHLSL",2)
