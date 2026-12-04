import unittest
from tools.white_mesh_batch.d_native_binding import patch
class Patch(unittest.TestCase):
    def test_repeat_and_null(self):
        g="a"*32;h="b"*32
        raw=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n"+"".join("    - "+n+":\n        m_Texture: "+p+"\n        m_Scale: {x: 1, y: 1}\n        m_Offset: {x: 0, y: 0}\n" for n,p in (("_A","{fileID: 2800000, guid: "+g+", type: 3}"),("_B","{fileID: 2800000, guid: "+g+", type: 3}"),("_C","{fileID: 0}")))).encode()
        fixed,n=patch(raw,{g:h});self.assertEqual(n,2);self.assertEqual(fixed.count(h.encode()),2);self.assertIn(b"{fileID: 0}",fixed)
        with self.assertRaises(ValueError):patch(raw,{g:g})
        with self.assertRaises(ValueError):patch(raw.replace(b"type: 3",b"type: 2",1),{g:h})
