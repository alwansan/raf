import unittest
from tools.white_mesh_batch.wm01_guest_exit_diag import classify
class GuestDiag(unittest.TestCase):
    def test_scope_pid_and_exit_info(self):
        s="12-04 01:02:03.123  55  56 I am_proc_start: [0,321,10001,org.raft.qa.wm01native,activity,component]\n12-04 01:02:03.125 321 322 E Unity: Vulkan failed\n12-04 01:02:03.127 999 999 E AndroidRuntime: FATAL EXCEPTION\n"
        r=classify(s,"process=org.raft.qa.wm01native reason=5 (CRASH_NATIVE) subreason=0 (UNKNOWN) status=11","")
        self.assertTrue(r["app_process_observed"])
        self.assertEqual(r["categories"],["vulkan_init"])
        self.assertTrue(r["global_fatal_exception_seen"])
        self.assertEqual(r["app_exit_records"],[dict(reason=5,subreason=0,status=11)])
        self.assertNotIn("321",str(r))
    def test_missing_and_unrelated_do_not_imply_failure_cause(self):
        r=classify("FATAL EXCEPTION unrelated", "process=other reason=4 subreason=0 status=1","")
        self.assertEqual(r["categories"],[])
        self.assertEqual(r["app_exit_records"],[])
        self.assertFalse(r["app_process_observed"])
    def test_allowlisted_managed_phase(self):
        r=classify("12-04 01:02:03.123 123 124 I Unity: WM01_PHASE:component_awake\n12-04 01:02:03.124 123 124 I Unity: WM01_PHASE:unknown_secret","", "123")
        self.assertEqual(r["markers"],["component_awake"])
