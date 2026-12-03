import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_terrain_preload_shaders import wrapper_diagnose as d

GOOD=(d.OK,"none",2,2)
BAD=("shared_buffer_layout","shared_buffer_span_or_struct",2,0)
def groups():
    return [([BAD]+[GOOD]*7,"pass_blocked",44)]+[([GOOD],"all_passes_candidate_compiled",0) for _ in range(9)]

class Controls(unittest.TestCase):
    def test_provider_path_matches_pinned_checkout(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            target=root/"Raft"/"Raft_Data"/d.seq.PROVIDER
            target.parent.mkdir(parents=True);target.write_bytes(b"synthetic")
            self.assertEqual(d.provider_path(root),target)
    def test_provider_path_rejects_old_layout(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            decoy=root/"Raft_Data"/d.seq.PROVIDER
            decoy.parent.mkdir(parents=True);decoy.write_bytes(b"synthetic")
            with self.assertRaises(ValueError):d.provider_path(root)
    def test_known_reason(self):
        self.assertEqual(d.classify(ValueError("original_921_incompatible_shared_uniform_block")),"shared_buffer_span_or_struct")
    def test_unknown_private_exception(self):
        self.assertEqual(d.classify(ValueError("/private/shader/123")),"unknown_value_error")
        self.assertEqual(d.classify(KeyError("secret")),"missing_field")
    def test_no_substring_match(self):
        self.assertEqual(d.classify(ValueError("original_921_incompatible_shared_uniform_block PRIVATE")),"unknown_value_error")
    def test_fixed_error(self):
        self.assertEqual(d.classify(d.FixedFailure("tool_timeout")),"tool_timeout")
        with self.assertRaises(ValueError):d.FixedFailure("private")
    def test_compiler_duplicate(self):
        self.assertEqual(d.compile_category(b"ERROR: private_shader: redefinition"),"duplicate_definition")
    def test_compiler_unknown(self):
        self.assertEqual(d.compile_category(b"private/path: unexplained message"),"tool_error_other")
    def test_compiler_bounded(self):
        self.assertEqual(d.compile_category(b"x"*(1024*1024+1)),"tool_error_other")
    def test_pass_counts_not_shader_counts(self):
        q=d.summarize(groups());self.assertEqual(q["independently_compiled_interface_checked_passes"],16)
        self.assertEqual(q["source_bound_candidates"],9);self.assertEqual(q["passes_in_complete_candidates"],9)
        self.assertFalse(q["shader_program_parity_proven"])
    def test_fail_closed_candidate(self):
        g=groups();g[0]=(g[0][0],"all_passes_candidate_compiled",44)
        with self.assertRaises(ValueError):d.summarize(g)
    def test_reject_unknown_category(self):
        g=groups();g[0][0][0]=("shared_buffer_layout","private/path",2,0)
        with self.assertRaises(ValueError):d.summarize(g)
    def test_reject_entrypoint_without_binding(self):
        g=groups();g[0][0][0]=("vertex_compile","tool_timeout",0,1)
        with self.assertRaises(ValueError):d.summarize(g)
    def test_attach_failure_not_admitted(self):
        g=groups();g[0]=([GOOD]*8,"wrapper_attachment_blocked",44)
        q=d.summarize(g);self.assertEqual(q["independently_compiled_interface_checked_passes"],17)
        self.assertEqual(q["source_bound_candidates"],9)
if __name__=="__main__":unittest.main()
