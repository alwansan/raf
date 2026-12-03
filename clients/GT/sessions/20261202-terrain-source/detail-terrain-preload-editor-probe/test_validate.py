import unittest
from validate import validate,TRUE,FALSE,FLAGS

def fixture():
    r=dict(run_id='fixture',status='OBSERVED_SYNTHETIC_PRELOAD_DIAGNOSTIC',phase='complete',
      failure_category='',unity_version='2021.3.45f2',backend='Vulkan',
      database_property='absent',prototype_property='absent',preload_property='absent',
      preload_relative_property='absent',injected_property='absent',authored_yaml_field='missing',
      reserialized_yaml_field='canonical',route='persisted_order_and_direct_dependency',
      authored_preload_rows=-1,reserialized_preload_rows=2,public_before=2,public_after=2,public_restored=2)
    r.update({k:False for k in FLAGS+FALSE});r.update({k:True for k in TRUE})
    for k in ('sentinel_present_after_import','sentinel_present_after_reserialize','probe_inserted_field',
              'probe_exact_outside_bytes','reserialized_order_equal','rollback_attempted'):r[k]=True
    return r

def checked(r,exit_ok=True):
    return validate(r,'fixture',exit_ok)

class Tests(unittest.TestCase):
    def test_persistence_without_editor_property(self):
        q=checked(fixture());self.assertTrue(q['editor_preload_persistence_supported'])
        self.assertFalse(q['runtime_preload_semantics_proven']);self.assertFalse(q['actual_terrain_native_link_ABA_proven'])
    def test_dropped_field_diagnostic_not_acceptance(self):
        r=fixture();r.update(route='preload_order_not_retained',reserialized_yaml_field='missing',
          reserialized_preload_rows=-1,reserialized_order_equal=False,sentinel_present_after_reserialize=False)
        q=checked(r);self.assertEqual(q['status'],'OBSERVED_SYNTHETIC_PRELOAD_DIAGNOSTIC')
        self.assertFalse(q['editor_preload_persistence_supported'])
    def test_dependency_missing(self):
        r=fixture();r.update(route='preload_dependency_not_observed',sentinel_present_after_import=False)
        self.assertEqual(checked(r)['status'],'OBSERVED_SYNTHETIC_PRELOAD_DIAGNOSTIC')
        self.assertFalse(checked(r)['editor_preload_persistence_supported'])
    def test_unavailable_database_no_change(self):
        r=fixture();r.update({k:False for k in FLAGS if k not in TRUE})
        r.update(route='baseline_database_unavailable',authored_yaml_field='database_unavailable',
          reserialized_yaml_field='unobserved',reserialized_preload_rows=-1,public_after=0)
        self.assertEqual(checked(r)['status'],'OBSERVED_SYNTHETIC_PRELOAD_DIAGNOSTIC')
        self.assertFalse(checked(r)['editor_preload_persistence_supported'])
    def test_missing_rollback_rejected(self):
        for k in TRUE:
            r=fixture();r[k]=False;self.assertTrue(checked(r)['status'].startswith('INCONCLUSIVE'))
    def test_false_evidence_rejected(self):
        for k in FALSE:
            r=fixture();r[k]=True;self.assertTrue(checked(r)['status'].startswith('INCONCLUSIVE'))
    def test_contradictory_route_rejected(self):
        r=fixture();r['sentinel_present_after_import']=False
        self.assertTrue(checked(r)['status'].startswith('INCONCLUSIVE'))
        r=fixture();r['probe_replaced_field']=True
        self.assertTrue(checked(r)['status'].startswith('INCONCLUSIVE'))
        r=fixture();r['reserialized_preload_rows']=1
        self.assertTrue(checked(r)['status'].startswith('INCONCLUSIVE'))
    def test_failure_and_run_identity(self):
        self.assertTrue(checked(fixture(),False)['status'].startswith('INCONCLUSIVE'))
        with self.assertRaises(ValueError):validate(fixture(),'other',True)
    def test_sanitize_unknown_values(self):
        r=fixture();r.update(route='private/path',failure_category='secret',injected_property='secret',extra='secret')
        q=checked(r);self.assertNotIn('private/path',str(q));self.assertNotIn('secret',str(q))
        self.assertTrue(q['status'].startswith('INCONCLUSIVE'))

if __name__=='__main__':unittest.main()
