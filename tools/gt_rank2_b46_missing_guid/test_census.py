"""Source-free tests of missing-GUID census; all fixtures authored."""
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from tools.gt_rank2_b46_missing_guid import census as c

G="a"*32
H="b"*32
I="c"*32
M="d"*32
N="e"*32
P="f"*32
def meta(path,guid):
    path.with_name(path.name+".meta").write_text("fileFormatVersion: 2\nguid: "+guid+"\n")
def material(path,guid,refs):
    text="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n"
    for k,v in enumerate(refs):
        text+=f"    - _Tex{k}:\n        m_Texture: {v}\n        m_Scale: {{x: 1, y: 1}}\n        m_Offset: {{x: 0, y: 0}}\n"
    path.write_text(text)
    meta(path,guid)
def pp(g,kind=2,fid=2800000):
    return "{fileID: %d, guid: %s, type: %d}"%(fid,g,kind)

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.assets=self.root/"Assets"
        self.assets.mkdir()
        self.a=self.assets/"a.mat"
        self.b=self.assets/"b.mat"
        self.selected={"Assets/a.mat"}
    def test_external_missing_only_and_repeated_slots(self):
        material(self.a,M,[pp(G),pp(G),"{fileID: 0}"])
        material(self.b,N,[pp(H),pp(I)])
        target=self.assets/"t.png";target.write_bytes(b"authored");meta(target,H)
        x=c.summary(c.census(self.root,self.selected),self.selected)
        self.assertEqual(x,dict(missing_slots=3,missing_distinct_guids=2,missing_distinct_typed_targets=2,
            missing_material_files=2,missing_selected_slots=2,missing_outside_selected_slots=1))
    def test_same_count_different_guid_not_equal(self):
        material(self.a,M,[pp(G)])
        a=c.census(self.root,self.selected)
        material(self.a,M,[pp(H)])
        b=c.census(self.root,self.selected)
        r=c.compare(a,b,a,self.selected)
        self.assertFalse(r["installed_missing_identity_multiset_exact"])
        self.assertEqual((r["new_missing_slots"],r["removed_missing_slots"]),(1,1))
    def test_same_guid_different_consumer_not_equal(self):
        material(self.a,M,[pp(G),"{fileID: 0}"])
        a=c.census(self.root,self.selected)
        material(self.a,M,["{fileID: 0}",pp(G)])
        b=c.census(self.root,self.selected)
        self.assertNotEqual(a,b)
    def test_outside_only_exact_rollback(self):
        material(self.a,M,["{fileID: 0}"])
        material(self.b,N,[pp(G)])
        a=c.census(self.root,self.selected)
        r=c.compare(a,a,a,self.selected)
        self.assertTrue(r["outside_selected_baseline_only"])
        self.assertEqual(r["before"]["missing_outside_selected_slots"],1)
        self.assertFalse(c.compare(a,a,Counter(),self.selected)["outside_selected_baseline_only"])
    def test_selected_missing_prevents_baseline_only(self):
        material(self.a,M,[pp(G)])
        a=c.census(self.root,self.selected)
        self.assertFalse(c.compare(a,a,a,self.selected)["outside_selected_baseline_only"])
    def test_wrong_external_type_fail_closed(self):
        material(self.a,M,[pp(G,1)])
        with self.assertRaisesRegex(c.registry.GuardError,"invalid_external_texture_type"):
            c.census(self.root,self.selected)
    def test_duplicate_meta_fail_closed(self):
        material(self.a,M,[pp(G)])
        t=self.assets/"t.png";t.write_bytes(b"x");meta(t,M)
        with self.assertRaisesRegex(c.registry.GuardError,"duplicate_or_reserved_meta_guid"):
            c.census(self.root,self.selected)
    def test_bound_and_selected_scope(self):
        material(self.a,M,[pp(G),pp(H)])
        with patch.object(c,"MAX_SLOTS",1):
            with self.assertRaisesRegex(c.registry.GuardError,"missing_guid_census_slot_bound"):
                c.census(self.root,self.selected)
        with self.assertRaisesRegex(c.registry.GuardError,"missing_selected_material"):
            c.census(self.root,{"Assets/not-present.mat"})
if __name__=="__main__":
    unittest.main()
