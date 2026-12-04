import unittest
from types import SimpleNamespace
from tools.white_mesh_batch.bundle_material_refs import signed_pptr,bundle_texenvs,exact_local,uv_bits
class SignedBundleRefs(unittest.TestCase):
    def test_negative_is_exact_local_only(self):
        file=SimpleNamespace(objects={});owner=SimpleNamespace(assets_file=file)
        target=SimpleNamespace(path_id=-9223372036854775808,assets_file=file)
        file.objects[target.path_id]=target
        p=signed_pptr({"m_FileID":0,"m_PathID":target.path_id})
        self.assertTrue(exact_local(owner,p,target))
        self.assertFalse(exact_local(owner,(1,target.path_id),target))
        self.assertFalse(exact_local(owner,(0,-1),target))
        self.assertFalse(exact_local(owner,p,SimpleNamespace(path_id=target.path_id,assets_file=file)))
    def test_bad_pointer_components(self):
        for f,p in [(-1,1),(1,0),(0,2**63),(0,-2**63-1),(False,1),(0,"-1")]:
            with self.assertRaises(ValueError):signed_pptr({"m_FileID":f,"m_PathID":p})
        self.assertEqual(signed_pptr({"m_FileID":0,"m_PathID":0}),(0,0))
    def test_texenv_signed_uv_and_duplicates(self):
        row=["_T",{"m_Texture":{"m_FileID":0,"m_PathID":-9},"m_Scale":{"x":2,"y":0.5},"m_Offset":{"x":-0.25,"y":0}}]
        self.assertEqual(bundle_texenvs([row]),{"_T":((0,-9),(2,0.5,-0.25,0))})
        self.assertEqual(uv_bits((2,0.5,-0.25,0)),[1073741824,1056964608,-1098907648,0])
        with self.assertRaises(ValueError):bundle_texenvs([row,row])
        row[1]["m_Offset"]["x"]=float("nan")
        with self.assertRaises(ValueError):bundle_texenvs([row])
