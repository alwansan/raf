import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tools.gt_rank2_b46_native_admission import audit as a
class Controls(unittest.TestCase):
    def test_history(self):a.history()
    def test_full_guard_error_safe(self):
        with patch.object(a.registry,"audit",side_effect=a.registry.GuardError("missing_texture_guid")):
            self.assertEqual(a.guard(Path(".")),{"status":"REJECTED","error_code":"missing_texture_guid"})
        with patch.object(a.registry,"audit",side_effect=a.registry.GuardError("private/path")):
            self.assertEqual(a.guard(Path(".")),{"status":"REJECTED","error_code":"other_guard_failure"})
    def test_full_guard_pass_and_expected_count(self):
        with patch.object(a.registry,"audit",return_value={"material_objects":14}) as m:
            self.assertEqual(a.guard(Path("."),14),{"status":"PASS","material_objects":14})
            m.assert_called_once_with(Path("."),14)
    def test_full_guard_read_error_safe(self):
        with patch.object(a.registry,"audit",side_effect=OSError("private path")):
            self.assertEqual(a.guard(Path(".")),{"status":"REJECTED","error_code":"unreadable_export"})
if __name__=="__main__":unittest.main()
