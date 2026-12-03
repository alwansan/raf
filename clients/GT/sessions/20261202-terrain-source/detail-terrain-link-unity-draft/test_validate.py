import unittest
from validate import validate, REQUIRED_TRUE, REQUIRED_FALSE, COUNTS

def good():
    return dict(run_id='fixture',status='OBSERVED_SYNTHETIC_TERRAIN_LINK_ABA',
                phase='complete',failure_category='',unity_version='2021.3.45f2',backend='Vulkan',
                **{k:True for k in REQUIRED_TRUE},**{k:False for k in REQUIRED_FALSE},
                **{k:4 for k in COUNTS})

class Tests(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(validate(good(),'fixture',True)['status'],'PASS_SYNTHETIC_TERRAIN_LINK_ABA')
    def test_all_required_true(self):
        for k in REQUIRED_TRUE:
            with self.subTest(k=k):
                r=good();r[k]=False
                self.assertTrue(validate(r,'fixture',True)['status'].startswith('INCONCLUSIVE'))
    def test_all_required_false(self):
        for k in REQUIRED_FALSE:
            with self.subTest(k=k):
                r=good();r[k]=True
                self.assertTrue(validate(r,'fixture',True)['status'].startswith('INCONCLUSIVE'))
    def test_counts(self):
        for k in COUNTS:
            for v in (0,3,5,True,'4'):
                r=good();r[k]=v
                self.assertTrue(validate(r,'fixture',True)['status'].startswith('INCONCLUSIVE'))
    def test_wrong_run(self):
        with self.assertRaises(ValueError):validate(good(),'other',True)
    def test_nonzero_exit(self):
        self.assertTrue(validate(good(),'fixture',False)['status'].startswith('INCONCLUSIVE'))
    def test_no_raw_strings(self):
        r=good();r.update(phase='/private/path',failure_category='secret_name',extra='secret_name')
        q=validate(r,'fixture',True)
        self.assertNotIn('secret_name',str(q));self.assertNotIn('/private/path',str(q))
    def test_backend_and_version(self):
        for k,v in [('backend','OpenGLCore'),('unity_version','2021.3.45f1')]:
            r=good();r[k]=v
            self.assertTrue(validate(r,'fixture',True)['status'].startswith('INCONCLUSIVE'))

if __name__=='__main__':unittest.main()
