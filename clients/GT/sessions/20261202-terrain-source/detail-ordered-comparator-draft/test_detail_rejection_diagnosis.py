"""Diagnostic controls use the existing authored actual-YAML fixture."""
import json
import unittest
from test_detail_yaml_adapter import RealHelperFixture,G,H
from detail_rejection_diagnosis import diagnose

class Tests(RealHelperFixture):
    def diag(self):
        return diagnose(self.source,self.targets,self.tr,self.w,self.b,self.project)
    def test_diagnostic_equal(self):
        q=self.diag()
        self.assertEqual(q['aligned_entries'],2)
        self.assertEqual(q['document_states'],{'nonempty_list_length_equal':1,'empty_list_equal':1})
        self.assertTrue(all(v=={'equal':2} for v in q['known_field_states'].values()))
        self.assertFalse(q['acceptance_changed'])
    def test_diagnostic_version_extra(self):
        self.first+='\n      serializedVersion: 2'
        self.write_terrain()
        q=self.diag()
        self.assertEqual(q['shape_counts']['serializedVersion_present'],1)
        self.assertEqual(q['row_key_states'],{'key_set_drift':1,'exact_keys':1})
        self.assertTrue(all(v=={'equal':2} for v in q['known_field_states'].values()))
        self.partial()
    def test_diagnostic_unknown_private_key(self):
        self.first+='\n      private_marker: "/private/path"'
        self.write_terrain()
        q=self.diag()
        self.assertEqual(q['shape_counts']['other_extra_top_fields'],1)
        self.assertNotIn('private_marker',json.dumps(q))
        self.assertNotIn('/private/path',json.dumps(q))
    def test_diagnostic_float_representation(self):
        self.first=self.first.replace('maxWidth: -0','maxWidth: "-0"')
        self.write_terrain()
        self.assertEqual(self.diag()['known_field_states']['maxWidth'],{'representation_unproven':1,'equal':1})
    def test_diagnostic_reference(self):
        self.second=self.second.replace('type: 3','type: 2')
        self.write_terrain()
        self.assertEqual(self.diag()['known_field_states']['prototypeTexture'],{'equal':1,'external_type_or_representation_drift':1})
    def test_diagnostic_null(self):
        self.first=self.first.replace('prototype: {fileID: 0}','prototype: {fileID: 99}')
        self.write_terrain()
        self.assertEqual(self.diag()['known_field_states']['prototype'],{'nonnull_drift':1,'equal':1})
    def test_diagnostic_signed_zero(self):
        self.first=self.first.replace('maxWidth: -0','maxWidth: 0')
        self.write_terrain()
        self.assertEqual(self.diag()['known_field_states']['maxWidth'],{'drift':1,'equal':1})
    def test_diagnostic_no_private_trace(self):
        self.b['export_instance']='e'*32
        self.assertEqual(self.diag()['status'],'INCONCLUSIVE_DETAIL_FIELD_DIAGNOSTICS')

if __name__=='__main__':
    unittest.main()
