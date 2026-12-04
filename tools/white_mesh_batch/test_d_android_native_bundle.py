import unittest
from types import SimpleNamespace
from tools.white_mesh_batch.d_android_native_bundle import history,local_pointer,numeric_values,serialized_container,exact_module_manifest,INTEGRATED_MANIFEST,observe_material
class Contract(unittest.TestCase):
    def test_actual_five_draws(self):history()
    def test_only_proved_module_manifest_and_tamper(self):
        import json,tempfile
        from pathlib import Path
        self.assertEqual(json.loads(INTEGRATED_MANIFEST),{"dependencies":{"com.unity.modules.assetbundle":"1.0.0"}})
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"Packages").mkdir();f=p/"Packages/manifest.json"
            f.write_text(INTEGRATED_MANIFEST);exact_module_manifest(p)
            f.write_text('{"dependencies":{}}\n')
            with self.assertRaises(ValueError):exact_module_manifest(p)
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

    def test_direct_serialized_container_local_pointer_and_address(self):
        file=SimpleNamespace(objects={});owner=SimpleNamespace(assets_file=file)
        for i,t in ((3,"Shader"),(5,"Material")):file.objects[i]=SimpleNamespace(assets_file=file,path_id=i,type=SimpleNamespace(name=t))
        def row(k,f,p):return [k,{"asset":{"m_FileID":f,"m_PathID":p},"preloadIndex":0,"preloadSize":1}]
        tree={"m_Container":[row("WM01_SHADER",0,3),row("wm01_material0",0,5)]};expected={"wm01_shader":"Shader","wm01_material0":"Material"};out={}
        self.assertEqual(serialized_container(owner,tree,expected,out)["wm01_shader"],file.objects[3])
        self.assertEqual(out["container_exact_address_matches"],2)
        tree["m_Container"][0]=row("wm01_shader",1,3)
        with self.assertRaises(ValueError):serialized_container(owner,tree,expected,{})
        tree["m_Container"][0]=row("assets/wm01_shader",0,3)
        with self.assertRaises(ValueError):serialized_container(owner,tree,expected,{})
        tree["m_Container"][0]=row("wm01_shader",0,5)
        with self.assertRaises(ValueError):serialized_container(owner,tree,expected,{})

    def test_material_observes_independent_failures(self):
        from unittest.mock import patch
        file=SimpleNamespace(objects={})
        sh=SimpleNamespace(assets_file=file,path_id=-3)
        texture=SimpleNamespace(assets_file=file,path_id=-5)
        file.objects.update({-3:sh,-5:texture})
        saved={"m_TexEnvs":[["_T",{"m_Texture":{"m_FileID":0,"m_PathID":-5},"m_Scale":{"x":1,"y":1},"m_Offset":{"x":0,"y":0}}]],"m_Colors":[],"m_Floats":[],"m_Ints":[]}
        t={"m_Shader":{"m_FileID":0,"m_PathID":-3},"m_SavedProperties":saved,"m_ShaderKeywords":""}
        obj=SimpleNamespace(assets_file=file,read_typetree=lambda:t)
        spec={"saved_keywords":[],"slots":[{"name":"_T","label":"tex","is_null":False,"uv_bits":[1065353216,1065353216,0,0]}]}
        original={"m_SavedProperties":{"m_Colors":[],"m_Floats":[],"m_Ints":[]}}
        with patch("tools.white_mesh_batch.d_android_native_bundle.binding.adm.uv_bits",return_value=spec["slots"][0]["uv_bits"]):
            good=observe_material(0,obj,spec,sh,{"tex":texture},lambda:original)
            self.assertTrue(good["accepted"],good)
            self.assertEqual(good["negative_local_texture_path_ids"],1)
            t["m_Shader"]["m_PathID"]=99
            spec["saved_keywords"]=["UNEXPECTED"]
            saved["m_Floats"]=[["_F",1.0]]
            bad=observe_material(1,obj,spec,sh,{"tex":texture},lambda:original)
            self.assertFalse(bad["accepted"])
            self.assertEqual(set(bad["errors"]),{"shader_pointer","keywords","numeric_compare"})
            self.assertEqual(bad["nonnull"],1)
            self.assertEqual(bad["uv_exact"],1)
            self.assertNotIn("UNEXPECTED",str(bad))
            saved["m_TexEnvs"][0][1]["m_Texture"]["m_PathID"]=-99
            wrong=observe_material(2,obj,spec,sh,{"tex":texture},lambda:original)
            self.assertFalse(wrong["accepted"])
            self.assertEqual(wrong["pointer_mismatches"],1)
