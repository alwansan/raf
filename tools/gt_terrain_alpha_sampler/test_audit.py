import unittest
import yaml
from tools.gt_terrain_alpha_sampler import audit as a
S=dict(m_FilterMode=1,m_Aniso=2,m_MipBias=0.1,m_WrapU=0,m_WrapV=1,m_WrapW=2)
def before(**changes):return a.source_values({"m_TextureSettings":{**S,**changes}})
def after(changes=None,version="2",remove=None,extra=""):
    s={**S,**(changes or {})}
    if remove:s.pop(remove)
    body="m_TextureSettings:\n  serializedVersion: "+version+"\n"+"".join(f"  {k}: {v}\n" for k,v in s.items())+extra
    return a.export_values(a.prev.node_mapping(yaml.compose(body,Loader=yaml.BaseLoader)))
class Controls(unittest.TestCase):
    def test_exact(self):
        q=a.compare_values(before(),after());self.assertEqual(set(q.values()),{"equal"})
    def test_binary32_roundtrip(self):
        q=a.compare_values(before(),after({"m_MipBias":"0.10000000149011612"}));self.assertEqual(q["m_MipBias"],"equal")
    def test_signed_zero(self):
        q=a.compare_values(before(m_MipBias=-0.0),after({"m_MipBias":"0"}));self.assertEqual(q["m_MipBias"],"drift")
    def test_float_reject(self):
        for v in ("nan","inf","-100","1e999","0x0","true"):
            self.assertEqual(after({"m_MipBias":v})["m_MipBias"][0],"export_value_unproven")
    def test_enum_bound_and_bool(self):
        for k,v in (("m_FilterMode",3),("m_Aniso",17),("m_WrapU",4),("m_WrapV",True)):
            self.assertEqual(before(**{k:v})[k][0],"source_value_unproven")
    def test_missing_field(self):
        self.assertEqual(after(remove="m_WrapW")["m_WrapW"][0],"export_field_absent")
    def test_version_and_alias(self):
        self.assertEqual(set(x[0] for x in after(version="1").values()),{"export_schema_unproven"})
        self.assertEqual(set(x[0] for x in after(extra="  m_WrapMode: 1\n").values()),{"export_schema_unproven"})
    def test_duplicate_key(self):
        self.assertEqual(set(x[0] for x in after(extra="  m_WrapU: 1\n").values()),{"export_schema_unproven"})
    def test_axis_drift(self):
        q=a.compare_values(before(),after({"m_WrapV":2}));self.assertEqual(q["m_WrapV"],"drift")
        self.assertEqual(sum(v=="equal" for v in q.values()),5)
    def test_nonvacuous_aggregate(self):
        q=a.compare_values(before(),after());r=a.aggregate([q]*66);self.assertEqual(r["sampler_observations_equal"],396)
        self.assertTrue(r["scoped_sampler_parity"])
        bad=dict(q,m_WrapW="drift");r=a.aggregate([q]*65+[bad])
        self.assertEqual(r["sampler_documents_all_six_equal"],65);self.assertFalse(r["scoped_sampler_parity"])
        with self.assertRaises(ValueError):a.aggregate([q]*65)
if __name__=="__main__":unittest.main()
