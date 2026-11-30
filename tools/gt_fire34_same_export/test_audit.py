import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_same_export.audit import trace_pointer,trace_observation,trace_material_edge,nonexportable_pointer,compare_values,selected_document,shader_quality,keywords
from scripts.w1_audit_export_material_shaders import ENGINE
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

class AliasClassificationTests(unittest.TestCase):
    def test_shared_custom_is_observed_not_admitted(self):
        key=("authored.assets",1);r=row(48,key);other=row(48,(key[0],2))
        ptr,_,info=trace_observation(dict(objects=[r,other]),48,key)
        self.assertEqual(info["destination_category"],"SHARED_CUSTOM")
        self.assertEqual(info["pointer_source_count"],2)
        self.assertFalse(info["unique_destination"])
        with self.assertRaisesRegex(ValueError,"selected_trace_alias"):
            trace_pointer(dict(objects=[r,other]),48,key)
    def test_builtin_alias_is_separate(self):
        key=("authored.assets",1);g=sorted(ENGINE)[0]
        a=row(48,key,g);b=row(48,(key[0],2),g)
        for r in (a,b):r["export"]["type"]=0
        ptr,_,info=trace_observation(dict(objects=[a,b]),48,key)
        self.assertEqual(info["destination_category"],"SHARED_BUILTIN")
        self.assertFalse(info["unique_destination"])
        self.assertEqual(shader_quality([],ptr),("BUILTIN_REFERENCE",False))
    def test_same_document_different_pointer_kind_still_alias(self):
        k=("authored.assets",1);a=row(28,k);b=row(28,(k[0],2));b["export"]["type"]=3
        _,_,info=trace_observation(dict(objects=[a,b]),28,k)
        self.assertEqual(info["pointer_source_count"],2)
        self.assertEqual(info["exact_pointer_row_count"],1)
        self.assertFalse(info["unique_destination"])
    def test_material_source_edge_not_inferred_from_shared_pointer(self):
        k=("authored.assets",1);a=row(21,("authored.assets",7))
        a["shader_source"]=dict(owner=k[0],path_id=2)
        a["shader_export"]=dict(file_id=4800000,guid=GUID,type=3)
        self.assertEqual(trace_material_edge(a,k,(4800000,GUID,3)),(False,True))
        a["shader_source"]["path_id"]=1
        self.assertEqual(trace_material_edge(a,k,(4800000,GUID,3)),(True,True))
    def test_nonexportable_pointer_is_read_only_observation(self):
        self.assertIsNone(nonexportable_pointer(dict(container_export_pointer_captured=False,container_export=None)))
        p=dict(file_id=2800000,guid=GUID,type=3)
        self.assertEqual(nonexportable_pointer(dict(container_export_pointer_captured=True,container_export=p)),(2800000,GUID,3))
        with self.assertRaisesRegex(ValueError,"nonexportable_pointer_schema"):
            nonexportable_pointer(dict(container_export_pointer_captured=True,container_export=None))

    def test_zero_guid_nonnull_does_not_form_global_alias(self):
        key=("authored.assets",1);a=row(48,key,"0"*32);b=row(48,(key[0],2),"0"*32)
        for r in (a,b):r["export"]["type"]=0
        ptr,_,info=trace_observation(dict(objects=[a,b]),48,key)
        self.assertEqual(info["destination_category"],"UNRESOLVED_ZERO_GUID")
        self.assertEqual(info["pointer_source_count"],0)
        self.assertFalse(info["unique_destination"])
        self.assertEqual(shader_quality([],ptr),("UNRESOLVED_ZERO_GUID",False))
        with self.assertRaisesRegex(ValueError,"selected_trace_alias"):
            trace_pointer(dict(objects=[a]),48,key)
        m=row(21,("authored.assets",7));m["shader_source"]=a["source"];m["shader_export"]=a["export"]
        self.assertEqual(trace_material_edge(m,key,ptr),(True,False))
    def test_null_pointer_is_observation_not_admission(self):
        key=("authored.assets",1);a=row(28,key,"0"*32)
        a["export"].update(file_id=0,type=0)
        ptr,_,info=trace_observation(dict(objects=[a]),28,key)
        self.assertEqual(info["destination_category"],"NULL_REFERENCE")
        self.assertEqual(info["trace_count"],1)
        self.assertFalse(info["unique_destination"])
        with self.assertRaisesRegex(ValueError,"selected_trace_alias"):
            trace_pointer(dict(objects=[a]),28,key)
    def test_unique_builtin_not_custom_admission(self):
        key=("authored.assets",1);a=row(48,key,sorted(ENGINE)[0]);a["export"]["type"]=0
        _,_,info=trace_observation(dict(objects=[a]),48,key)
        self.assertEqual(info["destination_category"],"UNIQUE_BUILTIN")
        with self.assertRaisesRegex(ValueError,"selected_trace_not_unique_custom"):
            trace_pointer(dict(objects=[a]),48,key)
    def test_unresolved_zero_guid_bad_kind_rejected(self):
        key=("authored.assets",1);a=row(48,key,"0"*32)
        with self.assertRaisesRegex(ValueError,"zero_guid_pointer_kind"):
            trace_observation(dict(objects=[a]),48,key)
