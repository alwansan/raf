import struct,unittest
from types import SimpleNamespace as N
from scripts.gt_nonfft_generated_scene_read_phases import bounded_read,ReadError,exact_pointer_shape,native_error
def node(name,kind,level,children=(),flag=0):
    return N(m_Name=name,m_Type=kind,m_Level=level,m_Children=list(children),m_MetaFlag=flag)
def root(*children):return node("Base","MonoBehaviour",0,children)
def pointer(kind="PPtr<ComputeShader>",a="int",b="SInt64",flag=0):
    return node("field",kind,1,[node("m_FileID",a,2),node("m_PathID",b,2)],flag)
class Controls(unittest.TestCase):
    def test_exact_pointer(self):self.assertTrue(exact_pointer_shape(root(pointer()),"field"))
    def test_alias_rejected(self):self.assertFalse(exact_pointer_shape(root(pointer("PPtr<$ComputeShader>")),"field"))
    def test_wrong_width_rejected(self):self.assertFalse(exact_pointer_shape(root(pointer(b="int")),"field"))
    def test_aligned_pointer_rejected(self):self.assertFalse(exact_pointer_shape(root(pointer(flag=0x4000)),"field"))
    def test_signed_pointer_little(self):
        self.assertEqual(bounded_read(struct.pack("<iq",2,-31),root(pointer()),"<"),({"field":{"m_FileID":2,"m_PathID":-31}},True))
    def test_signed_pointer_big(self):
        self.assertEqual(bounded_read(struct.pack(">iq",0,123),root(pointer()),">"),({"field":{"m_FileID":0,"m_PathID":123}},True))
    def test_truncated(self):
        with self.assertRaisesRegex(ReadError,"bounds"):bounded_read(b"123",root(pointer()),"<")
    def test_extra_bytes(self):
        self.assertFalse(bounded_read(struct.pack("<iq",0,1)+b"x",root(pointer()),"<")[1])
    def test_string_alignment(self):
        r=root(node("s","string",1),pointer());raw=struct.pack("<i",3)+b"abc\x00"+struct.pack("<iq",1,2)
        self.assertEqual(bounded_read(raw,r,"<"),({"s":"abc","field":{"m_FileID":1,"m_PathID":2}},True))
    def test_array_count_bound(self):
        r=root(node("v","vector",1,[node("Array","Array",2,[node("size","int",3),node("data","int",3)])]))
        with self.assertRaisesRegex(ReadError,"limit"):bounded_read(struct.pack("<i",65537),r,"<")
        self.assertEqual(bounded_read(struct.pack("<iii",2,4,5),r,"<"),({"v":[4,5]},True))
    def test_unknown_leaf_and_duplicate(self):
        for r,code in ((root(node("x","unknown",1)),"unsupported"),(root(node("x","int",1),node("x","int",1)),"schema")):
            with self.assertRaisesRegex(ReadError,code):bounded_read(b"1234",r,"<")
    def test_native_error(self):
        self.assertEqual(native_error(ValueError("Expected to read 12 bytes, but only read 8 bytes")),"consumption")
        self.assertEqual(native_error(ValueError("private text")),"value")
