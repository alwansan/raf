import unittest
from types import SimpleNamespace
from tools.white_mesh_batch.d_android_native_bundle import history,local_pointer
class Contract(unittest.TestCase):
    def test_actual_five_draws(self):history()
    def test_exact_local_not_name_or_external(self):
        file=SimpleNamespace(objects={});owner=SimpleNamespace(assets_file=file);x=SimpleNamespace(assets_file=file,path_id=12);file.objects[12]=x
        self.assertTrue(local_pointer(owner,(0,12),x))
        self.assertFalse(local_pointer(owner,(1,12),x))
        self.assertFalse(local_pointer(owner,(0,13),x))
        other=SimpleNamespace(assets_file=SimpleNamespace(objects={}),path_id=12)
        self.assertFalse(local_pointer(owner,(0,12),other))
