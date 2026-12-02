"""Synthetic controls for exact lexical/structural joins; no original inputs."""
import unittest
from unittest.mock import patch
import detail_outside_census_join as j
from detail_consumer_inventory import STATES
from test_detail_outside_census import raw, ptr, offset, G, H

S={G:(2800000,3),H:(2800000,3)}

class Controls(unittest.TestCase):
    def test_exact_join(self):
        b=raw('  m_Other: '+ptr()+'\n')
        q=j.classify_file(b,S,offset(b),1)
        self.assertEqual(q['outside_lexical_offsets_rejoined'],1)
        self.assertEqual(q['selected_lexical_offsets_rejoined'],1)
        self.assertEqual(q['same_document_target_pairs'],1)
        self.assertFalse(q['semantic_consumer_identity_proven'])
        self.assertNotIn(G,str(q));self.assertNotIn('m_Other',str(q))
    def test_equal_counts_wrong_offset(self):
        b=raw('  m_Other: '+ptr()+'\n')
        with patch.object(j,'_lexical',return_value=({(offset(b)[0],G)},{(0,G)})):
            with self.assertRaisesRegex(ValueError,'^outside_exact_offset_join_rejected$'):
                j.classify_file(b,S,offset(b),1)
    def test_equal_counts_wrong_identity(self):
        b=raw('  m_Other: '+ptr()+'\n')
        a,c=j._lexical(b,S,offset(b))
        with patch.object(j,'_lexical',return_value=(a,{(p,H) for p,g in c})):
            with self.assertRaises(ValueError):j.classify_file(b,S,offset(b),1)
    def test_cross_document_not_paired(self):
        b=raw()+('--- !u!156 &2\nTerrainData:\n  m_Other: '+ptr()+'\n').encode()
        q=j.classify_file(b,S,offset(b),1)
        self.assertEqual((q['same_document_target_pairs'],q['unmatched_outside'],q['unmatched_selected']),(0,1,1))
    def test_other_native_class_rejected(self):
        b=raw()+('--- !u!21 &2\nMaterial:\n  t: '+ptr()+'\n').encode()
        with self.assertRaises(ValueError):j.classify_file(b,S,offset(b),0)
    def test_unclassified_occurrence_rejected(self):
        b=raw('  m_Label: '+G+'\n')
        with self.assertRaises(ValueError):j.classify_file(b,S,offset(b),0)
    def test_all_digit_guid_lexical(self):
        g='1234567890'*3+'12'
        b=raw('  m_Other: '+ptr(g)+'\n',g)
        q=j.classify_file(b,{g:(2800000,3)},offset(b),1)
        self.assertEqual(q['same_document_target_pairs'],1)
    def test_alias_rejected(self):
        b=raw('  m_Label: &ref x\n  m_Alias: *ref\n')
        with self.assertRaises(ValueError):j.classify_file(b,S,offset(b),0)
    def test_safe_yaml_error(self):
        b=raw('  m_Private: [\n')
        with self.assertRaisesRegex(ValueError,'^outside_exact_offset_join_rejected$') as err:
            j.classify_file(b,S,offset(b),0)
        self.assertTrue(err.exception.__suppress_context__)
    def test_utf8_before_both_offsets(self):
        b=raw('  label: caf\u00e9\n  m_Other: '+ptr()+'\n').replace(b'  m_DetailDatabase:',b'  label2: \xc3\xa9\n  m_DetailDatabase:')
        b=b'\xef\xbb\xbf'+b.replace(b'\n',b'\r\n')
        self.assertEqual(j.classify_file(b,S,offset(b),1)['outside_lexical_offsets_rejoined'],1)
    def cohort_fixture(self):
        b=raw('  m_Other: '+ptr()+'\n')
        plans={'private_path':{'before':b,'offsets':offset(b),'outside_selected_reference_count':1}}
        states=dict.fromkeys(STATES,0)
        states.update(selected_detail_proven=1,selected_meta_owner=2,other_class156_pointer_candidate=1)
        inv=dict(bounded_export_assets_scan_complete=True,selected_meta_owners_exact=True,
                 unresolved_guid_occurrences=0,unmatched_detail_offsets=0,occurrence_states=states,
                 selected_guid_occurrences=4,detail_offsets_rejoined=1,structurally_planned_detail_links=1,
                 other_pointer_candidates=1)
        p=dict(terrain_documents=1,selected_detail_links=1,outside_selected_reference_count_in_class156=1)
        return plans,inv,p
    def test_cohort_exact(self):
        p,i,q=self.cohort_fixture()
        r=j.classify_cohort(p,S,i,q)
        self.assertEqual(r['outside_lexical_offsets_rejoined'],1)
        self.assertFalse(r['patch_applied']);self.assertNotIn('private_path',str(r))
    def test_cohort_unjoined_outside(self):
        p,i,q=self.cohort_fixture()
        i['occurrence_states']['other_class156_pointer_candidate']=2
        i['selected_guid_occurrences']=5;i['other_pointer_candidates']=2
        with self.assertRaises(ValueError):j.classify_cohort(p,S,i,q)
    def test_cohort_other_consumer(self):
        p,i,q=self.cohort_fixture()
        i['occurrence_states']['other_native_class_pointer_candidate']=1
        i['selected_guid_occurrences']=5;i['other_pointer_candidates']=2
        with self.assertRaises(ValueError):j.classify_cohort(p,S,i,q)

if __name__=='__main__':unittest.main()
