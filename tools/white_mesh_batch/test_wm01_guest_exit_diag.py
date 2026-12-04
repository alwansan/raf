import unittest
from tools.white_mesh_batch.wm01_guest_exit_diag import classify,classify_lifecycle,guest_vulkan_report,transport_scope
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

    def test_lifecycle_exact_target_and_absence(self):
        target="org.raft.qa.wm01native"
        r=classify_lifecycle("topResumedActivity=ActivityRecord{42 u0 "+target+"/.UnityPlayerActivity}","mCurrentFocus=Window{42 u0 "+target+"/.UnityPlayerActivity}","SurfaceView["+target+"/.UnityPlayerActivity]","mWakefulness=Awake")
        self.assertTrue(all(r.values()))
        other=classify_lifecycle("topResumedActivity=ActivityRecord{42 u0 "+target+".other/.Activity}","mCurrentFocus=Window{42 u0 other/.Activity}","SurfaceView[other/.Activity]","mWakefulness=Asleep")
        self.assertFalse(other["target_activity_resumed_observed"])
        self.assertFalse(other["target_window_focus_observed"])
        self.assertFalse(other["target_surface_observed"])
        self.assertFalse(other["display_awake_observed"])
        self.assertFalse(any(classify_lifecycle("","","","").values()))
    def test_autonomous_markers_allowlisted(self):
        r=classify("12-04 01:02:03.123 123 124 I Unity: WM01_PHASE:autonomous_awake_written\n12-04 01:02:03.124 123 124 I Unity: WM01_PHASE:autonomous_first_frame_written","","123")
        self.assertEqual(r["markers"],["autonomous_awake_written","autonomous_first_frame_written"])

    def test_capabilities_do_not_claim_execution(self):
        r=guest_vulkan_report("feature:android.hardware.vulkan.version=4198400\nfeature:android.hardware.vulkan.level=1","{\"devices\":[{\"properties\":{\"deviceName\":\"llvmpipe internal detail\"}},{\"deviceName\":\"SwiftShader secret\"}]}")
        self.assertTrue(r["vkjson_parsed"])
        self.assertEqual(r["vkjson_device_families"],["lavapipe","swiftshader"])
        self.assertEqual(r["vkjson_device_name_fields"],2)
        self.assertTrue(r["vulkan_version_feature"])
        self.assertNotIn("secret",str(r))
        self.assertFalse(guest_vulkan_report("","not supported")["vkjson_parsed"])

    def test_actual_transport_receipt_is_not_boot_receipt(self):
        r=transport_scope("control",["runtime_transport_control_exact"],True,False,True)
        self.assertTrue(r["receipt_pulled"])
        self.assertTrue(r["actual_runtime_receipt_pulled"])
        self.assertFalse(r["original_assets_loaded"])
        self.assertIsNone(transport_scope("actual",["runtime_bundle_load"],True,False,False)["original_assets_loaded"])
        self.assertTrue(transport_scope("actual",["runtime_bundle_loaded"],True,False,True)["original_assets_loaded"])
        self.assertFalse(transport_scope("actual",[],False,False,False)["original_assets_loaded"])
        self.assertTrue(transport_scope("boot",[],False,True,False)["receipt_pulled"])

    def test_dual_bundle_diagnostic_separates_mesh_load(self):
        r=transport_scope("mesh",["runtime_bundle_loaded"],True,False,True)
        self.assertTrue(r["original_assets_loaded"])
        self.assertIsNone(r["original_mesh_bundle_loaded"])
        self.assertTrue(r["actual_runtime_receipt_pulled"])
        self.assertTrue(transport_scope("mesh",["runtime_mesh_bundle_loaded"],True,False,True)["original_mesh_bundle_loaded"])
        self.assertFalse(transport_scope("actual",["runtime_mesh_bundle_loaded"],True,False,True)["original_mesh_bundle_loaded"])
