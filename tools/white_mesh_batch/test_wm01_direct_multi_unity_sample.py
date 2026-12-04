import unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_sample import history,select,compare_modules,assemble,program
from tools.white_mesh_batch.wm01_direct_multi_layout_import import PROGRAM
from tools.white_mesh_batch.wm01_direct_multi_pinned_varyings import PASS_COUNTS
class MultiUnitySample(unittest.TestCase):
    def test_history(self):history()
    def test_exact_one_pair_per_pass(self):
        tasks=[(i,j) for i,n in enumerate(PASS_COUNTS) for j in range(n)]
        self.assertEqual([t for _,t in select(tasks)],[(i,0) for i in range(7)])
        with self.assertRaises(ValueError):select(tasks[:-1])
    def test_assemble_replaces_only_diagnostic_blocks(self):
        raw=b"\n".join([PROGRAM.encode()]*7)
        self.assertEqual(assemble(raw,[str(i) for i in range(7)]),b"0\n1\n2\n3\n4\n5\n6")
    def test_program_requires_two_entries(self):
        with self.assertRaises(ValueError):program("void gt_vs_main(){}")
        self.assertIn("#pragma use_dxc vulkan",program("void gt_vs_main(){} void gt_fs_main(){}"))
    def test_compatible_does_not_mean_original_exact(self):
        v={"inputs":{},"outputs":{"3":"vec2"},"resources":[]};f={"inputs":{"3":"vec2"},"outputs":{},"resources":[]}
        av={"inputs":{},"outputs":{"0":"vec2"},"resources":[]};af={"inputs":{"0":"vec2"},"outputs":{},"resources":[]}
        r=compare_modules({"0":v,"4":f},{"0":[av],"4":[af]})
        self.assertTrue(r["interstage_compatible"]);self.assertFalse(r["vertex_outputs_exact"]);self.assertFalse(r["fragment_inputs_exact"])
