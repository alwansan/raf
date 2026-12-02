import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import detail_consumer_inventory as a
G='a1'*16
H='b2'*16
S={G:(2800000,3),H:(2800000,3)}
def ptr(g=G,fid=2800000,kind=3):
    return ('{fileID: %d, guid: %s, type: %d}'%(fid,g,kind)).encode()
def doc(cls,content):
    return ('%%YAML 1.1\n--- !u!%d &1\n'%cls).encode()+content+b'\n'
def off(b):
    return b.index(b'type: 3')+6
class Controls(unittest.TestCase):
    def test_exact_detail_offset_and_other_class156(self):
        raw=doc(156,b'TerrainData:\n  first: '+ptr()+b'\n  second: '+ptr(H))
        q,seen,_=a.scan_file(raw,S,planned_offsets=(off(raw),))
        self.assertEqual(q['selected_detail_proven'],1)
        self.assertEqual(q['other_class156_pointer_candidate'],1)
        self.assertEqual(seen,{off(raw)})
    def test_non_yaml_literal_is_unknown(self):
        q,_,_=a.scan_file(b'text '+ptr(),S)
        self.assertEqual(q['unclassified_guid_occurrence'],1)
    def test_noncanonical_and_uppercase_are_unknown(self):
        raw=doc(21,b'Material:\n  a: '+ptr(G.upper())+b'\n  b: '+G.encode())
        q,_,_=a.scan_file(raw,S)
        self.assertEqual(q['unclassified_guid_occurrence'],2)
    def test_other_class_and_mixed_documents(self):
        raw=doc(156,b'TerrainData:\n  x: '+ptr())+b'--- !u!21 &2\nMaterial:\n  t: '+ptr(H)+b'\n'
        q,_,_=a.scan_file(raw,S,planned_offsets=(off(raw),))
        self.assertEqual(q['other_native_class_pointer_candidate'],1)
    def test_wrong_pointer_type_or_file_id(self):
        raw=doc(21,b'Material:\n  x: '+ptr(kind=2)+b'\n  y: '+ptr(H,fid=4))
        q,_,_=a.scan_file(raw,S)
        self.assertEqual(q['other_type_or_fileid_candidate'],2)
    def test_meta_owner_and_reference(self):
        raw=('guid: '+G+'\nTextureImporter:\n  x: ').encode()+ptr(H)
        q,_,owners=a.scan_file(raw,S,meta_owner=G,is_meta=True)
        self.assertEqual(q['selected_meta_owner'],1)
        self.assertEqual(q['meta_pointer_candidate'],1)
        self.assertEqual(owners,{G:1})
    def test_other_meta_not_owner(self):
        q,_,owners=a.scan_file(b'Importer:\n  x: '+ptr(),S,is_meta=True)
        self.assertEqual(q['meta_pointer_candidate'],1)
        self.assertEqual(owners,{})
    def test_chunk_boundary(self):
        with tempfile.TemporaryDirectory() as d,patch.object(a,'CHUNK',40):
            p=Path(d)/'fixture'
            raw=b'x'*30+G.encode()+b' '*12+H.upper().encode()
            p.write_bytes(raw)
            n,h,_=a.file_stream(p,a.selected_pattern(S))
            self.assertEqual((n,h),(len(raw),2))
    def fixture_tree(self,d):
        root=Path(d);assets=root/'Assets';assets.mkdir()
        raw=doc(156,b'TerrainData:\n  x: '+ptr())
        (assets/'terrain.asset').write_bytes(raw)
        (assets/'other.mat').write_bytes(doc(21,b'Material:\n  x: '+ptr(H)))
        meta={}
        for i,g in enumerate(S):
            rel='Assets/%d.png.meta'%i
            (root/rel).write_text('guid: '+g+'\nTextureImporter: {}\n')
            meta[rel]=g
        plans={'Assets/terrain.asset':{'before':raw,'offsets':(off(raw),)}}
        return root,meta,plans
    def test_complete_tree_inventory_not_closure(self):
        with tempfile.TemporaryDirectory() as d:
            root,meta,plans=self.fixture_tree(d)
            q=a.inventory(root,S,meta,plans)
            self.assertEqual(q['assets_files_scanned'],4)
            self.assertEqual(q['detail_offsets_rejoined'],1)
            self.assertEqual(q['other_pointer_candidates'],1)
            self.assertTrue(q['selected_meta_owners_exact'])
            self.assertFalse(q['full_dependency_closure_proven'])
            self.assertTrue(q['other_reference_consumers_possible'])
    def test_duplicate_meta_owner_not_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            root,meta,plans=self.fixture_tree(d)
            p=root/next(iter(meta));p.write_bytes(p.read_bytes()+('guid: '+G+'\n').encode())
            self.assertFalse(a.inventory(root,S,meta,plans)['selected_meta_owners_exact'])
    def test_plan_input_drift_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root,meta,plans=self.fixture_tree(d)
            (root/'Assets/terrain.asset').write_bytes(b'changed')
            with self.assertRaises(ValueError):a.inventory(root,S,meta,plans)
    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root,meta,plans=self.fixture_tree(d)
            (root/'Assets/alias').symlink_to(root/'Assets/terrain.asset')
            with self.assertRaises(ValueError):a.inventory(root,S,meta,plans)
if __name__=='__main__':
    unittest.main()
