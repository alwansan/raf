import unittest
from types import SimpleNamespace
from validate import binary_rows,encoded,resolve,editor_validate,Reject,TRUE,FALSE

G={'selected':'a123456789abcdef0123456789abcdef','retained':'b23456789abcdef0123456789abcdef0'}
def ptr(i):return {'m_FileID':i,'m_PathID':2800000}
def rows(preload=True):
    db={'m_DetailPrototypes':[{'prototypeTexture':ptr(1)},{'prototypeTexture':ptr(2)}]}
    if preload:db['m_PreloadTextureAtlasData']=[ptr(1),ptr(2)]
    return {'m_DetailDatabase':db}
def ext(mode='direct'):return [SimpleNamespace(guid=encoded(g,mode),type=3) for g in G.values()]
def good():
    return dict(run_id='fixture',status='OBSERVED_SYNTHETIC_BINARY_PUBLIC_LINK_ABA',phase='complete',
      failure_category='',backend='Vulkan',unity_version='2021.3.45f2',baseline_properties_absent=True,
      route='same_guid_direct_import',direct_native_links=2,public_setter_used=False,
      baseline_links=2,candidate_links=2,restored_links=2,
      **{k:True for k in TRUE},**{k:False for k in FALSE})
class Tests(unittest.TestCase):
    def test_ordered(self):
        self.assertEqual(binary_rows(rows(),ext(),G,'direct')['preload_state'],'ordered_equal')
    def test_missing_preload_diagnostic(self):
        self.assertEqual(binary_rows(rows(False),ext(),G,'direct')['preload_state'],'field_absent')
    def test_wrong_prototype_order(self):
        r=rows();r['m_DetailDatabase']['m_DetailPrototypes'].reverse()
        with self.assertRaises(Reject):binary_rows(r,ext(),G,'direct')
    def test_wrong_preload_order(self):
        r=rows();r['m_DetailDatabase']['m_PreloadTextureAtlasData'].reverse()
        self.assertEqual(binary_rows(r,ext(),G,'direct')['preload_state'],'different_order_or_population')
    def test_wrong_pointer_identity(self):
        for x in ({'m_FileID':0,'m_PathID':2800000},{'m_FileID':1,'m_PathID':1},{'m_FileID':True,'m_PathID':2800000}):
            with self.assertRaises(Reject):resolve(x,ext(),G,'direct')
    def test_encoding_calibration(self):
        for mode in ('direct','reverse_words','swap_nibbles','reverse_words_swap_nibbles'):
            self.assertTrue(binary_rows(rows(),ext(mode),G,mode)['prototype_order_equal'])
    def test_editor_success_and_fallback(self):
        self.assertTrue(editor_validate(good(),'fixture',True)[1])
        r=good();r.update(route='synthetic_public_setter_required',direct_native_links=1,public_setter_used=True)
        self.assertTrue(editor_validate(r,'fixture',True)[1])
        r['direct_native_links']=2
        self.assertFalse(editor_validate(r,'fixture',True)[1])
    def test_missing_guards(self):
        for k in TRUE+FALSE:
            r=good();r[k]=not r[k];self.assertFalse(editor_validate(r,'fixture',True)[1])
    def test_run_and_sanitize(self):
        with self.assertRaises(Reject):editor_validate(good(),'other',True)
        r=good();r['phase']='secret/path';r['failure_category']='secret'
        q,ok=editor_validate(r,'fixture',True);self.assertFalse(ok);self.assertNotIn('secret',str(q))
if __name__=='__main__':unittest.main()
