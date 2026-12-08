"""Private adapter for the inert Wm01VertexLayoutReadOnly observer.

Shape/equality controls only. Does not authenticate any run, mesh identity,
scene/arm, bundle, runtime, or Vulkan route, and does not admit geometry.
"""
import unittest
from tools.white_mesh_batch import wm01_vertex_layout_contract as layout

def compare_private_report(projection,report):
    layout.need(type(report) is dict and set(report)=={"schema","unity_version","acquisition","readable","vertex_count","channels","streams"})
    layout.need(report["schema"]=="wm01_vertex_layout_readonly_v1" and report["unity_version"]=="2021.3.45f2")
    mode=report["acquisition"]
    layout.need(mode in ("editor_mesh_utility","player_read_only_mesh_data") and type(report["readable"]) is bool)
    layout.need(mode!="player_read_only_mesh_data" or report["readable"] is True)
    rows=report["channels"];streams=report["streams"]
    layout.need(type(rows) is list and 1<=len(rows)<=layout.MAX_CHANNELS)
    layout.need(type(streams) is list and 1<=len(streams)<=layout.MAX_STREAMS)
    cf=("semantic","stream","offset","format","dimension");sf=("stream","stride","length","sha256")
    layout.need(all(type(x) is dict and set(x)==set(cf) for x in rows))
    layout.need(all(type(x) is dict and set(x)==set(sf) for x in streams))
    observation=dict(vertex_count=report["vertex_count"],channels=[[x[k] for k in cf] for x in rows],streams=[[x[k] for k in sf] for x in streams])
    result=layout.corroborate(projection,observation)
    result.update(reported_acquisition=mode,actual_editor_observation_authenticated=False,actual_android_observation_authenticated=False)
    return result

class Controls(unittest.TestCase):
    def fixture(self):
        a,b,raw=layout.Controls().fixture();p,_=layout.static_pair(2,a,b,raw,raw)
        r=dict(schema="wm01_vertex_layout_readonly_v1",unity_version="2021.3.45f2",acquisition="editor_mesh_utility",readable=False,vertex_count=2,channels=[dict(zip(("semantic","stream","offset","format","dimension"),x)) for x in p["channels"]],streams=[dict(zip(("stream","stride","length","sha256"),x)) for x in p["streams"]])
        return p,r
    def test_editor_private_report_shape(self):
        p,r=self.fixture();q=compare_private_report(p,r)
        self.assertTrue(q["reported_mesh_layout_exact"])
        self.assertFalse(q["runtime_provenance_authenticated"])
        self.assertFalse(q["actual_editor_observation_authenticated"])
        self.assertFalse(q["original_geometry_admitted"])
    def test_player_unreadable_not_admitted(self):
        p,r=self.fixture();r["acquisition"]="player_read_only_mesh_data"
        with self.assertRaises(ValueError):compare_private_report(p,r)
        r["readable"]=True;q=compare_private_report(p,r)
        self.assertFalse(q["actual_android_observation_authenticated"]);self.assertFalse(q["vulkan_draw_verified"])
    def test_wrong_version_mode_or_extra_fields_rejected(self):
        p,r=self.fixture()
        for bad in (dict(r,unity_version="2022.3.0f1"),dict(r,acquisition="other"),dict(r,raw_vertex_bytes=[]),dict(r,readable=1)):
            with self.assertRaises(ValueError):compare_private_report(p,bad)
    def test_mismatched_hash_and_attribute_rejected(self):
        p,r=self.fixture();r["streams"][0]["sha256"]="0"*64
        with self.assertRaises(ValueError):compare_private_report(p,r)
        p,r=self.fixture();r["channels"][0]["offset"]+=1
        with self.assertRaises(ValueError):compare_private_report(p,r)
    def test_no_descriptor_coercion_or_private_extra_keys(self):
        p,r=self.fixture();r["channels"][0]["semantic"]=False
        with self.assertRaises(ValueError):compare_private_report(p,r)
        p,r=self.fixture();r["streams"][0]["raw_bytes"]=[]
        with self.assertRaises(ValueError):compare_private_report(p,r)

if __name__=="__main__":unittest.main()
