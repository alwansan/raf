"""Authored multi-document, mixed-class exact PPtr conversion controls."""
import unittest
import copy
import json
from detail_pointer_transaction import plan_cohort,apply_checked
import test_detail_yaml_adapter as fixture
from test_detail_yaml_adapter import A,E,T,U,G,H,P,Q,X,Y
from detail_ordered_comparator import documents

class Controls(fixture.RealHelperFixture):
    # Override parent test discovery? The inherited real adapter controls also
    # run as independent regression controls, with their original setUp.
    def prepared(self,raw=None,selected=None,source=None,keys=None,textures=None):
        return plan_cohort({'fixture':(self.terrain.read_bytes() if raw is None else raw,
                            {A,E} if keys is None else keys)},
                           self.source if source is None else source,{A:P,E:Q},
                           {T:X,U:Y} if textures is None else textures,
                           {U} if selected is None else selected,version=None)
    def test_type_only(self):
        p,mp,q=self.prepared();x=p['fixture']
        self.assertEqual(mp,{T:X,U:(H,2800000,2)})
        self.assertEqual(q['selected_detail_links'],1)
        self.assertEqual(q['unchanged_detail_links'],1)
        self.assertEqual(q['terrain_documents'],2)
        self.assertEqual(q['affected_terrain_documents'],1)
        self.assertEqual(x['after'],x['before'].replace(b'type: 3}',b'type: 2}',1))
        self.assertEqual(apply_checked(x['after'],x,True),x['before'])
        self.assertEqual(apply_checked(x['before'],x),x['after'])
        self.assertFalse(q['unity'])
    def test_preserve_other_reference(self):
        raw=self.terrain.read_bytes().replace(b'  m_DetailDatabase:',('  m_OtherRef: {fileID: 2800000, guid: '+H+', type: 3}\n  m_DetailDatabase:').encode(),1)
        p,_,q=self.prepared(raw)
        self.assertEqual(q['outside_selected_reference_count_in_class156'],1)
        self.assertIn(('m_OtherRef: {fileID: 2800000, guid: '+H+', type: 3}').encode(),p['fixture']['after'])
    def test_unrelated_builtin_and_null_triples_not_strict_target_schema(self):
        extra=('  m_Builtin: {fileID: 10304, guid: 0000000000000000f000000000000000, type: 0}\n'
               '  m_OtherType: {fileID: 7, guid: '+G+', type: 1}\n'
               '  m_NullTriple: {fileID: 0, guid: 00000000000000000000000000000000, type: 0}\n').encode()
        raw=self.terrain.read_bytes().replace(b'  m_DetailDatabase:',extra+b'  m_DetailDatabase:',1)
        p,_,q=self.prepared(raw)
        self.assertEqual(q['outside_selected_reference_count_in_class156'],0)
        self.assertEqual(q['exact_type_token_changes'],1)
        self.assertIn(extra,p['fixture']['after'])
        self.assertEqual(apply_checked(p['fixture']['after'],p['fixture'],True),raw)
    def test_outside_selected_noncanonical_is_candidate_not_semantic(self):
        extra=('  m_OtherRef: {fileID: 7, guid: '+H+', type: 1}\n'
               '  m_NullOther: {fileID: 0, guid: '+H+', type: 0}\n').encode()
        raw=self.terrain.read_bytes().replace(b'  m_DetailDatabase:',extra+b'  m_DetailDatabase:',1)
        p,_,q=self.prepared(raw)
        self.assertEqual(q['outside_selected_reference_count_in_class156'],2)
        self.assertFalse(q['outside_selected_reference_candidates_semantically_verified'])
        self.assertEqual(q['exact_type_token_changes'],1)
        self.assertIn(extra,p['fixture']['after'])
    def test_selected_reference_type_still_strict(self):
        raw=self.terrain.read_bytes().replace(b'type: 3}',b'type: 0}',1)
        with self.assertRaises(ValueError):self.prepared(raw)
    def test_diagnostic_no_private_values(self):
        raw=self.terrain.read_bytes().replace(b'type: 3}',b'type: 0}',1)
        q={}
        with self.assertRaises(ValueError):
            plan_cohort({'fixture':(raw,{A,E})},self.source,{A:P,E:Q},{T:X,U:Y},{U},version=None,diagnostic=q)
        self.assertEqual(q,{'planner_phase':'ordered_detail_row'})
        raw=self.terrain.read_bytes()
        q={}
        plan_cohort({'fixture':(raw,{A,E})},self.source,{A:P,E:Q},{T:X,U:Y},{U},version=None,diagnostic=q)
        self.assertEqual(q,{'planner_phase':'cohort_complete','physical_files_planned':1})
    def test_preserve_utf8_bom_crlf(self):
        raw=b'\xef\xbb\xbf'+self.terrain.read_bytes().replace(b'  m_DetailDatabase:', '  m_UnrelatedName: é\n  m_DetailDatabase:'.encode(),1).replace(b'\n',b'\r\n')
        p,_,_=self.prepared(raw)
        self.assertTrue(p['fixture']['after'].startswith(b'\xef\xbb\xbf'))
        self.assertEqual(apply_checked(p['fixture']['after'],p['fixture'],True),raw)
    def test_selected_must_be_external_png(self):
        with self.assertRaises(ValueError):self.prepared(selected={T})
    def test_scope_membership(self):
        with self.assertRaises(ValueError):self.prepared(keys={A})
    def test_order_rejected(self):
        source=copy.deepcopy(self.source);source[0][1].reverse()
        with self.assertRaises(ValueError):self.prepared(source=source)
    def test_type_alias_quoted_or_wrong_identity_rejected(self):
        raw=self.terrain.read_bytes()
        for old,new in [(b'type: 3}',b'type: "3"}'),(b'type: 3}',b'type: 2}'),
                        (b'type: 3}',b'type: +3}'),(b'type: 3}',b'type: 03}'),
                        (b'type: 3}',b'type: 3, type: 3}'),
                        (H.encode(),b'f'*32),(b'prototypeTexture:',b'otherTexture:')]:
            with self.subTest(old=old,new=new),self.assertRaises((ValueError,KeyError)):
                self.prepared(raw.replace(old,new,1))
    def test_rollback_conflict(self):
        p,_,_=self.prepared();x=p['fixture']
        with self.assertRaises(ValueError):apply_checked(x['after']+b'\n',x,True)
    def test_duplicate_anchor_rejected(self):
        raw=self.terrain.read_bytes().replace(b'&15600001',b'&15600000')
        with self.assertRaises(ValueError):self.prepared(raw)
    def test_ambiguous_texture_rejected(self):
        with self.assertRaises(ValueError):self.prepared(textures={T:(H,2800000,2),U:Y})
    def test_no_private_output(self):
        _,_,q=self.prepared()
        s=json.dumps(q)
        for x in (G,H,'fixture_terrain','fixture_texture','offsets','before','after'):
            self.assertNotIn(x,s)
    def test_version_projection_exact(self):
        self.first+='\\n      serializedVersion: 2'.replace('\\n','\n')
        self.second+='\\n      serializedVersion: 2'.replace('\\n','\n')
        self.write_terrain()
        p,_,q=plan_cohort({'fixture':(self.terrain.read_bytes(),{A,E})},self.source,{A:P,E:Q},{T:X,U:Y},{U},version=2)
        self.assertEqual(q['exact_type_token_changes'],1)
        with self.assertRaises(ValueError):
            plan_cohort({'fixture':(self.terrain.read_bytes().replace(b'serializedVersion: 2',b'serializedVersion: 3',1),{A,E})},self.source,{A:P,E:Q},{T:X,U:Y},{U},version=2)

if __name__=='__main__':
    unittest.main()
