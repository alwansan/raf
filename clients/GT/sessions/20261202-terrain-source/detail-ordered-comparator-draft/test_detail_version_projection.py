"""Exact public-version-only projection, retaining all original field checks."""
import unittest
from test_detail_yaml_adapter import RealHelperFixture
from detail_yaml_adapter import audit
from detail_rejection_diagnosis import diagnose

class Tests(RealHelperFixture):
    def versions(self, a='2', b='2'):
        self.first+='\n      serializedVersion: '+a
        self.second+='\n      serializedVersion: '+b
        self.write_terrain()
    def projected(self, version=2):
        return audit(self.source,self.targets,self.tr,self.w,self.b,self.project,serialized_version=version)
    def test_version_exact(self):
        self.versions()
        q=self.projected()
        self.assertEqual(q['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL',q)
        self.assertEqual(q['ordered_comparison']['counts']['entry_equal'],2)
        self.partial()  # default pre-projection remains strict
        d=diagnose(self.source,self.targets,self.tr,self.w,self.b,self.project,serialized_version=2)
        self.assertEqual(d['shape_counts']['serialized_version_equal'],2)
    def test_version_mismatch(self):
        self.versions(b='3')
        self.assertNotEqual(self.projected()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_version_missing(self):
        self.first+='\n      serializedVersion: 2'
        self.write_terrain()
        self.assertNotEqual(self.projected()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_version_quoted(self):
        self.versions(b='"2"')
        self.assertNotEqual(self.projected()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_version_boolean(self):
        self.versions(b='true')
        self.assertNotEqual(self.projected()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_version_decimal(self):
        self.versions(b='2.0')
        self.assertNotEqual(self.projected()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_version_duplicate(self):
        self.versions()
        self.first+='\n      serializedVersion: 2'
        self.write_terrain()
        self.assertNotEqual(self.projected()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_version_unknown_extra(self):
        self.versions()
        self.first+='\n      unknown: 0'
        self.write_terrain()
        self.assertNotEqual(self.projected()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_version_real_value_drift(self):
        self.versions()
        self.first=self.first.replace('maxWidth: -0','maxWidth: 0')
        self.write_terrain()
        self.assertNotEqual(self.projected()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_version_bad_expected(self):
        self.versions()
        for value in (True,0,-1,65536,2.0,'2'):
            self.assertNotEqual(self.projected(value)['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')
    def test_version_wrong_reference(self):
        self.versions()
        self.second=self.second.replace('type: 3','type: 2')
        self.write_terrain()
        self.assertNotEqual(self.projected()['status'],'SCOPED_NORMALIZED_FIXTURE_EQUAL')

if __name__=='__main__':
    unittest.main()
