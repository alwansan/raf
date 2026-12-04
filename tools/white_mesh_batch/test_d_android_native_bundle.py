import unittest
from types import SimpleNamespace
from tools.white_mesh_batch.d_android_native_bundle import history,local_pointer,numeric_values
class Contract(unittest.TestCase):
    def test_actual_five_draws(self):history()
    def test_exact_local_not_name_or_external(self):
        file=SimpleNamespace(objects={});owner=SimpleNamespace(assets_file=file);x=SimpleNamespace(assets_file=file,path_id=12);file.objects[12]=x
        self.assertTrue(local_pointer(owner,(0,12),x))
        self.assertFalse(local_pointer(owner,(1,12),x))
        self.assertFalse(local_pointer(owner,(0,13),x))
        other=SimpleNamespace(assets_file=SimpleNamespace(objects={}),path_id=12)
        self.assertFalse(local_pointer(owner,(0,12),other))

    def test_numeric_typed_binary32_and_exact_containers(self):
        yaml={"m_SavedProperties":{"m_Colors":[{"_C":{"r":1,"g":0.5,"b":0,"a":1}}],"m_Floats":{"_F":0.25},"m_Ints":[{"_I":4}]}}
        binary={"m_SavedProperties":{"m_Colors":[["_C",{"r":1.0,"g":0.5,"b":0.0,"a":1.0}]],"m_Floats":[["_F",0.25]],"m_Ints":[["_I",4]]}}
        before=numeric_values(yaml,exported=True)
        self.assertEqual(before,numeric_values(binary,exported=False))
        binary["m_SavedProperties"]["m_Ints"][0][1]=5
        self.assertNotEqual(before,numeric_values(binary,exported=False))
        binary["m_SavedProperties"]["m_Ints"].append(["_I",4])
        with self.assertRaises(ValueError):numeric_values(binary,exported=False)
        binary["m_SavedProperties"]["m_Ints"]=[]
        del binary["m_SavedProperties"]["m_Colors"]
        with self.assertRaises(ValueError):numeric_values(binary,exported=False)

    def test_pinned_reader_interface(self):
        import importlib.metadata
        from UnityPy.files.ObjectReader import ObjectReader
        from UnityPy.classes.PPtr import PPtr
        from UnityPy.classes import Texture2D
        from tools.white_mesh_batch.d_android_native_bundle import container_reader
        self.assertEqual(importlib.metadata.version("UnityPy"),"1.23.0")
        self.assertTrue(callable(ObjectReader.read_typetree))
        self.assertTrue(callable(PPtr.deref))
        self.assertTrue(callable(Texture2D.get_image_data))
        with self.assertRaises(ValueError):container_reader(object())
