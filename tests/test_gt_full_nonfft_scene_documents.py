import tempfile, unittest
from pathlib import Path
from scripts.gt_full_nonfft_scene_documents import scene_rows,header_census
G='abcdef0123456789abcdef0123456789'
S='1234567890abcdef1234567890abcdef'
def ptr(t=2):return '{fileID: 7200000, guid: '+G+', type: '+str(t)+'}'
def doc(fields, ident=1):return ('--- !u!114 &'+str(ident)+'\nMonoBehaviour:\n  m_Script: {fileID: 11500000, guid: '+S+', type: 3}\n'+fields+'\n').encode()
class Controls(unittest.TestCase):
    def scan(self,data,t=2,limit=8*1024*1024):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'a.unity';p.write_bytes(b'%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n'+data)
            return scene_rows(p,{G},t,limit)
    def test_A_B_identity(self):
        a=self.scan(doc('  values:\n  - '+ptr()+'\n  - '+ptr()))
        b=self.scan(doc('  values:\n  - '+ptr(3)+'\n  - '+ptr(3)),3)
        self.assertEqual(a,b);self.assertEqual(len(a),2);self.assertTrue(all(r[-1] for r in a))
    def test_comment_and_string_rejected(self):
        for body in ('  # '+ptr(),'  text: "'+ptr()+'"'):
            with self.subTest(body=body),self.assertRaisesRegex(ValueError,'structural_partition'):self.scan(doc(body))
    def test_duplicate_keys_rejected(self):
        with self.assertRaisesRegex(ValueError,'mapping_key'):self.scan(doc('  field: '+ptr()+'\n  field: '+ptr()))
    def test_wrong_type_rejected(self):
        with self.assertRaisesRegex(ValueError,'lexical_partition'):self.scan(doc('  field: '+ptr(3)))
    def test_long_unrelated_document(self):
        data=doc('  blob: '+('x'*1000),1)+doc('  field: '+ptr(),2)
        self.assertEqual(len(self.scan(data,limit=256)),1)
    def test_large_target_doc_rejected(self):
        with self.assertRaisesRegex(ValueError,'target_document_bound'):self.scan(doc('  blob: '+('x'*1000)+'\n  field: '+ptr()),limit=256)
    def test_long_line_target_rejected(self):
        with self.assertRaisesRegex(ValueError,'long_line_target'):self.scan(doc('  blob: '+('x'*250)+G+'x'*250),limit=256)
    def test_duplicate_doc_rejected(self):
        with self.assertRaisesRegex(ValueError,'duplicate_document_id'):self.scan(doc('  field: '+ptr())+doc('  field: '+ptr()))
    def test_reference_before_header_rejected(self):
        with self.assertRaisesRegex(ValueError,'target_document_bound'):self.scan((ptr()+'\n').encode())
    def headers(self,data,legacy=2,hard=100):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'a.unity';p.write_bytes(b'%YAML 1.1\n'+data)
            return header_census(p,{G},legacy,hard)
    def test_population_separate_from_duplicates(self):
        data=doc('  field: '+ptr(),1)+doc('  value: 1',2)+doc('  value: 2',3)
        r=self.headers(data)
        self.assertEqual((r['headers'],r['unique_ids'],r['duplicate_headers'],r['first_legacy_rejection']),(3,3,0,'population'))
    def test_duplicate_target_and_class_collision(self):
        data=doc('  field: '+ptr(),1)+doc('  value: 2',1).replace(b'!u!114',b'!u!4')
        r=self.headers(data)
        self.assertEqual((r['duplicate_ids'],r['duplicate_class_conflict_headers'],r['target_duplicate_ids'],r['first_legacy_rejection']),(1,1,1,'duplicate'))
    def test_unrelated_duplicate_after_population(self):
        data=doc('  field: '+ptr(),1)+doc('  x: 0',2)+doc('  x: 0',3)+doc('  x: 0',2)
        r=self.headers(data)
        self.assertEqual((r['first_legacy_rejection'],r['duplicate_headers'],r['target_duplicate_ids']),('population',1,0))
    def test_hard_bound_rejected(self):
        with self.assertRaisesRegex(ValueError,'diagnostic_header_bound'):self.headers(doc('  field: '+ptr(),1)+doc('  x: 0',2)+doc('  x: 0',3),2,2)
    def test_exact_observed_bound_allows_unique_only(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'a.unity';p.write_bytes(doc('  field: '+ptr(),1)+doc('  x: 0',2)+doc('  x: 0',3))
            with self.assertRaisesRegex(ValueError,'document_count_bound'):scene_rows(p,{G},2,max_documents=2)
            self.assertEqual(len(scene_rows(p,{G},2,max_documents=3)),1)
            p.write_bytes(doc('  field: '+ptr(),1)+doc('  x: 0',1))
            with self.assertRaisesRegex(ValueError,'duplicate_document_id'):scene_rows(p,{G},2,max_documents=3)
if __name__=='__main__':unittest.main()
