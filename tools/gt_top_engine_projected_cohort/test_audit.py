import unittest
from copy import deepcopy
from types import SimpleNamespace
from tools.gt_top_engine_projected_cohort import audit

class Source:
    def resolve(self,owner,p):
        return ("source.assets",p["m_PathID"]) if p["m_PathID"] else None
    def file(self,owner):
        return SimpleNamespace(objects={3:SimpleNamespace(type=SimpleNamespace(name="Texture2D")),
            4:SimpleNamespace(type=SimpleNamespace(name="Texture2DArray"))})

class Cohort(unittest.TestCase):
    def fixture(self):
        uv=(1.,1.,0.,0.)
        g="1"*32
        trace={(28,"source.assets",3):(2800000,g,"3"),(187,"source.assets",4):(18700000,"2"*32,"3")}
        return uv,g,trace
    def check(self,b,a,trace,source=None):
        return audit.slot(b,a,"source.assets","3"*32,source or Source(),trace)
    def test_null(self):
        uv,g,t=self.fixture()
        self.assertEqual(self.check(((0,0),uv),((0,"0"*32,0),uv),t),("null_exact",None))
    def test_null_not_substitute(self):
        uv,g,t=self.fixture()
        self.assertEqual(self.check(((0,0),uv),((2800000,g,3),uv),t)[0],"null_pointer_drift")
    def test_texture2d(self):
        uv,g,t=self.fixture()
        self.assertEqual(self.check(((0,3),uv),((2800000,g,3),uv),t),("typed_exact",(("source.assets",3),(g,2800000),3,28)))
    def test_array(self):
        uv,g,t=self.fixture()
        self.assertEqual(self.check(((0,4),uv),((18700000,"2"*32,3),uv),t)[1][3],187)
    def test_wrong_class_trace(self):
        uv,g,t=self.fixture();t[(28,"source.assets",4)]=t.pop((187,"source.assets",4))
        self.assertEqual(self.check(((0,4),uv),((18700000,"2"*32,3),uv),t)[0],"typed_trace_missing")
    def test_guid_drift(self):
        uv,g,t=self.fixture()
        self.assertEqual(self.check(((0,3),uv),((2800000,"4"*32,3),uv),t)[0],"pointer_drift")
    def test_kind_drift(self):
        uv,g,t=self.fixture()
        self.assertEqual(self.check(((0,3),uv),((2800000,g,2),uv),t)[0],"pointer_drift")
    def test_uv_drift(self):
        uv,g,t=self.fixture()
        self.assertEqual(self.check(((0,3),uv),((2800000,g,3),(2.,1.,0.,0.)),t)[0],"uv_drift")
    def test_missing_provider(self):
        uv,g,t=self.fixture()
        class Missing(Source):
            def file(self,owner):raise FileNotFoundError
        self.assertEqual(self.check(((0,3),uv),((2800000,g,3),uv),t,Missing())[0],"source_provider_unavailable")
    def test_unknown_class(self):
        uv,g,t=self.fixture()
        self.assertEqual(self.check(((0,5),uv),((2800000,g,3),uv),t)[0],"source_texture_class_unproved")
    def test_missing_physical(self):
        self.assertEqual(audit.target_status(Source(),("source.assets",3),("1"*32,2800000),3,28,{}),"physical_target_missing")
    def test_value_and_slot_schema_separate(self):
        row,edges=audit.material_row({},{},"source.assets","3"*32,Source(),{})
        self.assertEqual(row["values"],"unproven");self.assertEqual(row["slots"],"schema_unproven");self.assertEqual(edges,[])
    def numeric_fixture(self):
        uv=dict(m_Scale=dict(x=1.,y=1.),m_Offset=dict(x=0.,y=0.))
        source=dict(m_SavedProperties=dict(m_Floats=[("_Gloss",.5)],m_Ints=[("_Mode",1)],
            m_Colors=[("_Tint",dict(r=.25,g=.5,b=.75,a=1.))],
            m_TexEnvs=[("_Main",dict(m_Texture=dict(m_FileID=0,m_PathID=3),**uv)),
                ("_Null",dict(m_Texture=dict(m_FileID=0,m_PathID=0),**uv))]))
        body="""
Material:
  m_SavedProperties:
    m_Floats: {_Gloss: 0.5}
    m_Ints: {_Mode: 1}
    m_Colors: {_Tint: {r: 0.25, g: 0.5, b: 0.75, a: 1}}
    m_TexEnvs:
      _Main:
        m_Texture: {fileID: 2800000, guid: 11111111111111111111111111111111, type: 3}
        m_Scale: {x: 1, y: 1}
        m_Offset: {x: 0, y: 0}
      _Null:
        m_Texture: {fileID: 0}
        m_Scale: {x: 1, y: 1}
        m_Offset: {x: 0, y: 0}
"""
        return source,body,audit.fanout.document(body,21)
    def test_lexical_loader_negative_and_numeric_positive(self):
        src,body,lex=self.numeric_fixture();_,_,trace=self.fixture()
        bad,_=audit.material_row(src,lex,"source.assets","3"*32,Source(),trace)
        self.assertEqual((bad["values"],bad["slots"]),("unproven","schema_unproven"))
        typed=audit.typed_material(body,lex)
        row,edges=audit.material_row(src,typed,"source.assets","3"*32,Source(),trace)
        self.assertEqual((row["values"],row["slots"]),("exact","exact"))
        self.assertEqual(row["counts"]["slot_typed_exact"],1)
        self.assertEqual(row["counts"]["slot_null_exact"],1)
        self.assertEqual(len(edges),1)
        self.assertEqual(row["counts"]["numeric_value_schema_pairs"],1)
        self.assertEqual(row["counts"]["numeric_texenv_schema_pairs"],1)
    def test_same_body_required(self):
        _,body,lex=self.numeric_fixture()
        with self.assertRaises(ValueError):audit.typed_material(body.replace("0.5","0.6"),lex)
    def test_duplicate_key_rejected(self):
        _,body,_=self.numeric_fixture()
        with self.assertRaises(ValueError):
            audit.typed_material(body.replace("_Gloss: 0.5","_Gloss: 0.5, _Gloss: 0.6"),{})
    def test_true_value_drift_is_not_schema_failure(self):
        src,body,_=self.numeric_fixture();_,_,trace=self.fixture()
        body=body.replace("_Gloss: 0.5","_Gloss: 0.6")
        row,_=audit.material_row(src,audit.typed_material(body,audit.fanout.document(body,21)),
            "source.assets","3"*32,Source(),trace)
        self.assertEqual(row["values"],"drift")
        self.assertEqual(row["counts"]["numeric_value_schema_pairs"],1)
        self.assertEqual(row["slots"],"exact")
    def test_numeric_texenv_drift_distinguished(self):
        src,body,_=self.numeric_fixture();_,_,trace=self.fixture()
        body=body.replace("m_Scale: {x: 1, y: 1}","m_Scale: {x: 2, y: 1}",1)
        row,_=audit.material_row(src,audit.typed_material(body,audit.fanout.document(body,21)),
            "source.assets","3"*32,Source(),trace)
        self.assertEqual(row["values"],"exact")
        self.assertEqual(row["slots"],"not_all_exact")
        self.assertEqual(row["counts"]["slot_uv_drift"],1)
    def test_no_numeric_string_coercion(self):
        src,body,_=self.numeric_fixture();_,_,trace=self.fixture()
        body=body.replace("_Gloss: 0.5",'_Gloss: "0.5"')
        row,_=audit.material_row(src,audit.typed_material(body,audit.fanout.document(body,21)),
            "source.assets","3"*32,Source(),trace)
        self.assertEqual(row["values"],"unproven")
        self.assertEqual(row["counts"]["export_values_schema_unproven"],1)

if __name__=="__main__":unittest.main()

