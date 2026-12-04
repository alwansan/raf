import unittest
from tools.white_mesh_batch.d_multi_shader_identity import trace_edge,history,GUID_BY_KIND
class Redirect(unittest.TestCase):
    def test_exact_nonexportable_shader_redirect(self):
        g=GUID_BY_KIND["extra"];k=("mat",11);s=("unity_builtin_extra",22);mk=("a"*32,2100000);x=(22,g,"0")
        si=dict(owner=s[0],path_id=s[1]);mi=dict(owner=k[0],path_id=k[1]);p=dict(file_id=22,guid=g,type=0)
        m=dict(class_id=21,exportable=True,source=mi,export=dict(file_id=2100000,guid=mk[0],type=2),shader_source=si,shader_export=p)
        sh=dict(class_id=48,exportable=False,source=si,export=p);w=dict(objects=[m,sh])
        self.assertEqual(trace_edge(w,k,mk,s,x)[0],"exact_engine_redirect_trace")
        self.assertEqual(trace_edge(dict(objects=[m]),k,mk,s,x)[0],"shader_trace_missing")
        self.assertEqual(trace_edge(dict(objects=[m,dict(sh,exportable=True)]),k,mk,s,x)[0],"engine_redirect_schema_drift")
        self.assertEqual(trace_edge(dict(objects=[m,sh,sh]),k,mk,s,x)[0],"shader_trace_ambiguous")
    def test_prior(self):history()
