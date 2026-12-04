import unittest
from types import SimpleNamespace as N
from scripts.gt_nonfft_generated_scene_typetree import header_suffix,field_node,HEADER
def n(name,kind="int",children=(),level=1):return N(m_Name=name,m_Type=kind,m_Children=list(children),m_Level=level)
def tree(names):return N(m_Children=[n(x) for x in names])
class Controls(unittest.TestCase):
    def test_header_suffix(self):
        b=tree(HEADER);g=tree(HEADER+("field",))
        prefix,suffix=header_suffix(b,g)
        self.assertEqual(prefix,b.m_Children)
        self.assertEqual(suffix,g.m_Children[4:])
    def test_changed_header_rejected(self):
        for header in (HEADER[::-1],HEADER[1:],HEADER+("m_Name",)):
            with self.assertRaises(ValueError):header_suffix(tree(HEADER),tree(header+("field",)))
    def test_no_custom_fields_rejected(self):
        with self.assertRaises(ValueError):header_suffix(tree(HEADER),tree(HEADER))
    def test_duplicate_custom_fields(self):
        with self.assertRaises(ValueError):header_suffix(tree(HEADER),tree(HEADER+("field","field")))
    def test_direct_type_shape(self):
        p=n("field","PPtr<ComputeShader>",[n("m_FileID"),n("m_PathID")])
        self.assertTrue(field_node(N(m_Children=[p]),"field"))
        self.assertFalse(field_node(N(m_Children=[p,p]),"field"))
        self.assertFalse(field_node(N(m_Children=[n("field","PPtr<Texture>",p.m_Children)]),"field"))
        self.assertFalse(field_node(N(m_Children=[n("field","PPtr<ComputeShader>",p.m_Children[::-1])]),"field"))
