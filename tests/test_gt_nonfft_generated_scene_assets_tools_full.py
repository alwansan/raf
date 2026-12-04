import unittest
from types import SimpleNamespace as N
from scripts.gt_nonfft_generated_scene_assets_tools_full import scoped_pointer,extra_field
from scripts.gt_nonfft_generated_scene_typetree import HEADER
def n(name,kind,level,children=(),flag=0):return N(m_Name=name,m_Type=kind,m_Level=level,m_Children=list(children),m_MetaFlag=flag)
def root(*fields):return n("Base","MonoBehaviour",0,[n(k,"int",1) for k in HEADER]+list(fields))
def ptr(kind="PPtr<$ComputeShader>",a="int",b="SInt64",flag=0):
    return n("f",kind,1,[n("m_FileID",a,2),n("m_PathID",b,2)],flag)
class Controls(unittest.TestCase):
    def test_exact(self):self.assertTrue(scoped_pointer(root(ptr()),"f",True))
    def test_requires_independent_declaration(self):self.assertFalse(scoped_pointer(root(ptr()),"f",False))
    def test_no_generic(self):
        for k in ("PPtr<Object>","PPtr<$Object>","PPtr<UnityEngine.ComputeShader>","PPtr<ComputeShader>","PPtr<$Other>"):
            self.assertFalse(scoped_pointer(root(ptr(k)),"f",True))
    def test_duplicate(self):self.assertFalse(scoped_pointer(root(ptr(),ptr()),"f",True))
    def test_wrong_width(self):self.assertFalse(scoped_pointer(root(ptr(b="int")),"f",True))
    def test_wrong_alignment(self):self.assertFalse(scoped_pointer(root(ptr(flag=0x4000)),"f",True))
    def test_extra(self):
        self.assertEqual(extra_field(root(ptr("PPtr<ComputeShader>")),root(ptr(),n("extra","int",1))),("int32",True,True))
    def test_extra_not_last(self):
        self.assertEqual(extra_field(root(ptr("PPtr<ComputeShader>")),root(n("extra","float",1),ptr())),("float32",False,True))
    def test_not_single_extra(self):
        self.assertEqual(extra_field(root(ptr()),root(ptr(),n("a","int",1),n("b","int",1))),("missing_or_ambiguous",False,False))
    def test_other_layout_differs(self):
        self.assertEqual(extra_field(root(ptr(b="int")),root(ptr(),n("extra","UInt32",1))),("uint32",True,False))
