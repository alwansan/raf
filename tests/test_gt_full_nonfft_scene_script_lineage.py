import tempfile,unittest
from pathlib import Path
from scripts.gt_full_nonfft_scene_documents import scene_rows
from scripts.gt_full_nonfft_scene_script_lineage import script_rows,join_script_trace,exact_pointer,field_shape
G="abcdef0123456789abcdef0123456789"
S="1234567890abcdef1234567890abcdef"
def ptr(t=2):return "{fileID: 7200000, guid: "+G+", type: "+str(t)+"}"
def fixture():
    return ("%YAML 1.1\n--- !u!114 &17\nMonoBehaviour:\n  m_Script: {fileID: 11500000, guid: "+S+", type: 3}\n  field: "+ptr()+"\n").encode()
def row(cls=115,f=11500000,t=3):
    return dict(class_id=cls,export=dict(guid=S,file_id=f,type=t),exportable=True,source=dict(owner="fixture.assets",path_id=27))
def trace(*rows):return dict(schema_version=1,export_instance="a"*32,objects=list(rows))
class Controls(unittest.TestCase):
    def rows(self,data=None):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.unity";p.write_bytes(fixture() if data is None else data)
            a=scene_rows(p,{G},2)
            return script_rows(p,a,{G})
    def test_exact_tuple(self):
        rows=self.rows();self.assertEqual(rows[0]["script_pointer"],(S,11500000,3))
        out,r=join_script_trace(rows,trace(row(),row(f=11500001)))
        self.assertEqual(r["script_trace_categories"],[0,0,0,0,0,1])
        self.assertEqual(out[0]["source_path_id"],27)
        self.assertFalse(r["declared_managed_field_type_verified"])
    def test_guid_only_is_not_identity(self):
        out,r=join_script_trace(self.rows(),trace(row(f=11500001),row(t=2)))
        self.assertEqual(out,[]);self.assertEqual(r["script_trace_categories"],[1,0,0,0,0,0])
    def test_cross_class_tuple_collision(self):
        out,r=join_script_trace(self.rows(),trace(row(),row(cls=72)))
        self.assertEqual(out,[]);self.assertEqual(r["script_trace_categories"],[0,1,0,0,0,0])
    def test_wrong_class(self):
        out,r=join_script_trace(self.rows(),trace(row(cls=72)))
        self.assertEqual(out,[]);self.assertEqual(r["script_trace_categories"],[0,0,1,0,0,0])
    def test_signed_script_id(self):
        rows=self.rows(fixture().replace(b"11500000",b"-42"))
        self.assertEqual(rows[0]["script_pointer"],(S,-42,3))
    def test_script_duplicate_field_rejected(self):
        body=("MonoBehaviour:\n  m_Script: {fileID: 1, guid: "+S+", type: 3}\n  m_Script: {fileID: 2, guid: "+S+", type: 3}\n").encode()
        with self.assertRaisesRegex(ValueError,"script_mapping"):exact_pointer(body)
    def test_field_shape(self):
        self.assertEqual(field_shape(("MonoBehaviour","f")) ,("direct","f"))
        self.assertEqual(field_shape(("MonoBehaviour","f",0)),("sequence","f"))
        self.assertEqual(field_shape(("MonoBehaviour","f",0,"nested")),("nested","f"))
