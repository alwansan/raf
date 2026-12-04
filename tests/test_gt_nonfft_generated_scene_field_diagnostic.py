import unittest
from types import SimpleNamespace as N
from scripts.gt_nonfft_generated_scene_field_diagnostic import field_shape,SHAPES
from scripts.gt_nonfft_generated_scene_typetree import field_node
def n(name,kind="int",children=()):return N(m_Name=name,m_Type=kind,m_Children=list(children))
def root(*children):return N(m_Children=list(children))
def ptr(kind="PPtr<ComputeShader>",children=None):
    return n("field",kind,[n("m_FileID"),n("m_PathID","SInt64")] if children is None else children)
class Controls(unittest.TestCase):
    def test_absent(self):self.assertEqual(field_shape(root(n("other")),"field"),SHAPES[0])
    def test_duplicate(self):self.assertEqual(field_shape(root(ptr(),ptr()),"field"),SHAPES[1])
    def test_generic(self):self.assertEqual(field_shape(root(ptr("PPtr<Object>")),"field"),SHAPES[2])
    def test_qualified(self):
        for k in ("PPtr<$ComputeShader>","PPtr<UnityEngine.ComputeShader>","PPtr<$UnityEngine.ComputeShader>"):
            self.assertEqual(field_shape(root(ptr(k)),"field"),SHAPES[3])
            self.assertFalse(field_node(root(ptr(k)),"field"))
    def test_other_pointer(self):self.assertEqual(field_shape(root(ptr("PPtr<Texture>")),"field"),SHAPES[4])
    def test_nonpointer(self):self.assertEqual(field_shape(root(ptr("int")),"field"),SHAPES[5])
    def test_child_names(self):self.assertEqual(field_shape(root(ptr(children=[n("m_PathID"),n("m_FileID")])),"field"),SHAPES[6])
    def test_nonleaf(self):self.assertEqual(field_shape(root(ptr(children=[n("m_FileID",children=[n("bad")]),n("m_PathID")])),"field"),SHAPES[7])
    def test_exact(self):
        self.assertEqual(field_shape(root(ptr()),"field"),SHAPES[8])
        self.assertTrue(field_node(root(ptr()),"field"))
