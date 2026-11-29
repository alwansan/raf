import unittest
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
if __name__=="__main__":unittest.main()
