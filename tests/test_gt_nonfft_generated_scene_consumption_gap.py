import struct,unittest
from types import SimpleNamespace as N
from scripts.gt_nonfft_generated_scene_consumption_gap import exported_keys,compare_keys,native_consumed,bounded_consumed,node_signature
def n(name,kind,level,children=(),flag=0):return N(m_Name=name,m_Type=kind,m_Level=level,m_Children=list(children),m_MetaFlag=flag)
def yaml_doc(extra):
    return ("MonoBehaviour:\n  m_ObjectHideFlags: 0\n  m_GameObject: {fileID: 1}\n  m_Enabled: 1\n  m_Script: {fileID: 2}\n  m_Name: x\n"+extra).encode()
class Controls(unittest.TestCase):
    def test_yaml_keys(self):self.assertEqual(exported_keys(yaml_doc("  field: 2\n  next: 3\n")),("field","next"))
    def test_yaml_duplicate(self):
        with self.assertRaises(ValueError):exported_keys(yaml_doc("  field: 2\n  field: 3\n"))
    def test_yaml_anchor(self):
        with self.assertRaises(ValueError):exported_keys(yaml_doc("  field: &x 2\n"))
    def test_order(self):
        for g,e,k in ((("a","b"),("a","b"),"exact"),(("a","b"),("b","a"),"same_set_different_order"),(("a",),("a","b"),"export_extra"),(("a","b"),("a",),"generated_extra"),(("a",),("b",),"both_extra")):
            self.assertEqual(compare_keys(g,e),k)
    def test_duplicate_key(self):
        with self.assertRaises(ValueError):compare_keys(("a","a"),("a",))
    def test_native_count(self):
        self.assertEqual(native_consumed(ValueError("Expected to read 24 bytes, but only read 16 bytes"),24),16)
        self.assertIsNone(native_consumed(ValueError("Expected to read 24 bytes, but only read 16 bytes"),23))
        self.assertIsNone(native_consumed(ValueError("Expected to read 24 bytes, but only read 24 bytes"),24))
    def test_partial_consumption(self):
        tree=n("Base","MonoBehaviour",0,[n("x","int",1)])
        self.assertEqual(bounded_consumed(struct.pack("<ii",7,8),tree,"<"),({"x":7},4))
    def test_normalized_label(self):
        a=n("x","PPtr<$ComputeShader>",1,[n("m_FileID","int",2),n("m_PathID","long long",2)])
        b=n("x","PPtr<ComputeShader>",1,[n("m_FileID","SInt32",2),n("m_PathID","SInt64",2)])
        self.assertNotEqual(node_signature(a),node_signature(b));self.assertEqual(node_signature(a,True),node_signature(b,True))
    def test_alignment_difference(self):
        self.assertNotEqual(node_signature(n("x","int",1),True),node_signature(n("x","int",1,flag=0x4000),True))
