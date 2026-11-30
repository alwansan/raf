import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_same_export.audit import trace_pointer,compare_values,selected_document,shader_quality,keywords
GUID="1"*32
def row(cls,key,guid=GUID):
    return dict(class_id=cls,source=dict(owner=key[0],path_id=key[1]),
                export=dict(file_id=2100000,guid=guid,type=2))
class SameExportTests(unittest.TestCase):
    def test_trace_exact_and_alias_rejection(self):
        key=("authored.assets",1);r=row(21,key)
        self.assertEqual(trace_pointer(dict(objects=[r]),21,key),(2100000,GUID,2))
        self.assertIsNone(trace_pointer(dict(objects=[r]),21,(key[0],2)))
        with self.assertRaises(ValueError):trace_pointer(dict(objects=[r,r]),21,key)
        with self.assertRaises(ValueError):trace_pointer(dict(objects=[r,row(21,(key[0],2))]),21,key)
    def test_all_saved_values_and_extra_not_dropped(self):
        src=dict(m_Floats=[("X",.25),("OLD",3)],m_Colors=[("C",dict(r=1,g=.5,b=0,a=.25))])
        dst=dict(m_Floats={"X":.25,"NEW":4},m_Colors={"C":dict(r=1,g=.5,b=0,a=.25)},m_Ints={})
        r=compare_values(src,dst)
        self.assertEqual(r["saved_values_matched"],2)
        self.assertEqual(r["saved_values_missing"],1);self.assertEqual(r["saved_values_extra"],1)
    def test_selected_document_duplicate_key_rejected(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"authored.mat";m=p.with_suffix(".mat.meta");m.write_text("guid: "+GUID+"\n")
            p.write_text("%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  m_Name: A\n  m_Name: B\n")
            with self.assertRaises(ValueError):selected_document(m,(2100000,GUID,2))
    def test_shader_dummy_classified_not_equivalent(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"authored.shader";m=p.with_suffix(".shader.meta");m.write_text("guid: "+GUID+"\n")
            p.write_text("//DummyShaderTextExporter\n")
            self.assertEqual(shader_quality([p,m],(4800000,GUID,3)),("DUMMY_EXPORTER",True))
            self.assertEqual(shader_quality([p],(4800000,GUID,3)),("CUSTOM_META_ABSENT",False))
    def test_keyword_list_and_legacy_set(self):
        self.assertEqual(keywords(dict(m_ShaderKeywords="A B")),keywords(dict(m_ValidKeywords=["B"],m_InvalidKeywords=["A"])))
        with self.assertRaises(ValueError):keywords(dict(m_ShaderKeywords="A A"))
