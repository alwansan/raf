import unittest
from types import SimpleNamespace
from tools.gt_terrain_alpha_local_file_census import audit as c
from tools.gt_terrain_alpha_local_file_census import internal as m
from tools.gt_terrain_alpha_local_file_census.test_audit import raw,G
E="e"*32;F="f"*32;X="a"*32
def ptr(v=7,g=E,t=0):return "{fileID: "+str(v)+", guid: "+g+", type: "+str(t)+"}"
def node(v):return c.mapping(c.tree(v))
def contract():return dict(status="OBSERVED_PUBLIC_INTERNAL_POINTER_CONSTANTS",public_only=True,internal=0,serialized=2,meta=3,default_guid=E,builtin_guid=F,missing_guid=X)
def env(*paths,objects=None):return SimpleNamespace(file=SimpleNamespace(externals=[SimpleNamespace(path=x) for x in paths],objects=objects or {}))
def source(f,p):return {"m_Test":[{"m_FileID":f,"m_PathID":p}]}
class Controls(unittest.TestCase):
    def test_public_constants(self):
        self.assertEqual(m.constants(contract()),{E:"engine_default",F:"engine_builtin_extra",X:"missing_reference"})
        for v in (dict(contract(),internal=False),dict(contract(),missing_guid=E),dict(contract(),public_only=False)):
            with self.assertRaises(ValueError):m.constants(v)
    def test_unchanged_gate(self):
        self.assertEqual(c.ptr(node(ptr()))[0],"unproven")
        self.assertEqual(m.internal(node(ptr())),(7,E))
        self.assertIsNone(m.internal(node(ptr(t=2))))
        self.assertIsNone(m.internal(node(ptr(v=0))))
    def test_paths_exact_ordinals(self):
        r=raw("  m_Test:\n  - "+ptr(7)+"\n  - "+ptr(8,F)+"\n")
        self.assertEqual(m.paths(r,156),[(("m_Test",0),7,E),(("m_Test",1),8,F)])
    def test_reject_other_unproven(self):
        with self.assertRaises(ValueError):m.paths(raw("  m_Test: {guid: "+G+"}\n"),156)
    def test_source_states(self):
        self.assertEqual(m.source_at(source(1,7),("m_Test",0)),("source_nonnull",(1,7)))
        self.assertEqual(m.source_at({},("m_Test",0)),("field_absent",None))
        self.assertEqual(m.source_at(source(1,7),("m_Test",1)),("ordinal_absent",None))
        self.assertEqual(m.source_at(source(0,0),("m_Test",0)),("source_null",None))
        self.assertEqual(m.source_at(source(True,7),("m_Test",0)),("source_pointer_shape_unproven",None))
        self.assertEqual(m.source_at({"m_Test":[0]},("m_Test",0)),("source_not_exact_pointer",None))
    def test_provider_no_basename_guess(self):
        self.assertEqual(m.provider("library/unity default resources"),"engine_default")
        self.assertEqual(m.provider("archive:/x/unity_builtin_extra"),"engine_builtin_extra")
        self.assertEqual(m.provider("untrusted/unity_builtin_extra"),"other_external")
    def test_exact_engine_candidate(self):
        self.assertEqual(m.relation(source(1,7),("m_Test",0),7,E,env("library/unity default resources"),m.constants(contract())),
                         ("engine_default","engine_default","engine_name_and_path_id_equal_candidate"))
    def test_engine_mismatch(self):
        self.assertEqual(m.relation(source(1,8),("m_Test",0),7,E,env("unity default resources"),m.constants(contract()))[2],
                         "engine_name_equal_path_id_different")
        self.assertEqual(m.relation(source(1,7),("m_Test",0),7,F,env("unity default resources"),m.constants(contract()))[2],
                         "engine_name_guid_different")
    def test_absent_and_missing(self):
        self.assertEqual(m.relation({},("m_Test",0),7,X,env(),m.constants(contract())),
                         ("missing_reference","field_absent","not_comparable"))
        self.assertEqual(m.relation(source(2,7),("m_Test",0),7,E,env("unity default resources"),m.constants(contract()))[1],"external_slot_unproven")
    def test_local_header(self):
        o=SimpleNamespace(type=SimpleNamespace(value=48,name="Shader"))
        self.assertEqual(m.relation(source(0,7),("m_Test",0),7,E,env(objects={7:o}),m.constants(contract())),
                         ("engine_default","local_shader_header","path_id_equal_only"))
    def test_shapes(self):
        self.assertEqual(m.shape(("m_Test",3,"p")),("m_Test",None,"p"))
        self.assertEqual(m.shape(("m_Test",3,"p")),m.shape(("m_Test",1,"p")))
if __name__=="__main__":unittest.main()
