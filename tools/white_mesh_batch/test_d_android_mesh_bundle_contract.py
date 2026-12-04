import unittest,copy,hashlib
from tools.white_mesh_batch.d_android_mesh_bundle_contract import observe,exact,exact_serialized,compare_serialized,geometry_comparison,observe_geometry,layout_history,layout_receipt_gate,original_runtime_history,original_runtime_receipt_gate,previous_mesh_stage_failure_gate,latest_mesh_history,authored_flag_history,authored_flag_receipt_gate,original_transform_history,observed_single_stream_descriptor
from tools.white_mesh_batch.d_android_mesh_contract import serialized_descriptor,descriptor,layout_diagnosis
from pathlib import Path
import json
def tree():
    return dict(m_IsReadable=True,m_VertexData=dict(m_VertexCount=3,m_DataSize=list(range(60)),m_Channels=[dict(stream=0,offset=0,format=0,dimension=3),dict(stream=0,offset=12,format=0,dimension=2)]),m_IndexBuffer=[0,0,1,0,2,0],m_IndexFormat=0,m_SubMeshes=[dict(firstByte=0,indexCount=3,topology=0,baseVertex=0,firstVertex=0,vertexCount=3)],m_StreamData=dict(path="",offset=0,size=0))
def unused(*args):raise AssertionError("unexpected stream read")
class MeshBundle(unittest.TestCase):
    def test_inline_exact(self):
        t=tree();g=observe(t,unused)
        self.assertEqual(g["vertex_sha256"],hashlib.sha256(bytes(range(60))).hexdigest())
        self.assertEqual(exact(g,t,unused),g)
    def test_stream_exact(self):
        t=tree();g=observe(t,unused);t["m_VertexData"]["m_DataSize"]=[];t["m_StreamData"]=dict(path="archive:/fixture.resS",offset=8,size=60)
        def stream(n,o,s):
            self.assertEqual((n,o,s),("archive:/fixture.resS",8,60));return bytes(range(60))
        self.assertEqual(exact(g,t,stream),g)
        with self.assertRaisesRegex(ValueError,"mesh_bundle_stream_drift"):observe(t,lambda *args:bytes(59))
    def test_bad_stream_extent(self):
        t=tree();t["m_StreamData"]=dict(path="secret",offset=1,size=0)
        with self.assertRaisesRegex(ValueError,"mesh_bundle_stream_extent"):observe(t,unused)
    def test_conflicting_inline_stream(self):
        t=tree();t["m_StreamData"]=dict(path="fixture.resS",offset=8,size=60)
        with self.assertRaisesRegex(ValueError,"mesh_bundle_stream_drift"):observe(t,lambda *args:bytes(60))
    def test_readability_type_and_byte_drift(self):
        t=tree();g=observe(t,unused)
        for bad in (False,1):
            x=copy.deepcopy(t);x["m_IsReadable"]=bad
            with self.assertRaisesRegex(ValueError,"mesh_bundle_not_readable"):observe(x,unused)
        x=copy.deepcopy(t);x["m_IndexBuffer"][0]=True
        with self.assertRaisesRegex(ValueError,"mesh_bundle_byte_type"):observe(x,unused)
        x=copy.deepcopy(t);x["m_VertexData"]["m_DataSize"][0]=1
        with self.assertRaisesRegex(ValueError,"mesh_bundle_geometry_drift"):exact(g,x,unused)

    def test_pinned_layout_history_no_runtime_credit(self):
        layout_history()
        r=json.loads(Path("clients/WHITE_MESH/actual-47298123106.json").read_text())
        for k,v in (("mesh_runtime_readback",True),("mesh_vertex_bytes",61),("mesh_streamed",True),("authored_mesh_geometry_exact",False)):
            x=copy.deepcopy(r);x["observation"][k]=v
            with self.assertRaisesRegex(ValueError,"mesh_bundle_layout_history"):layout_receipt_gate(x)

    def test_pinned_original_runtime_gate(self):
        original_runtime_history()
        r=json.loads(Path("clients/WHITE_MESH/actual-47293898667.json").read_text())
        for k,v in (("gpu_mismatch_channels",1),("gpu_points",6523),("original_renderer_draw_verified",True),("runtime_texture_uv_edges",28)):
            x=copy.deepcopy(r);x["runtime"][k]=v
            with self.assertRaisesRegex(ValueError,"mesh_original_runtime_history"):original_runtime_receipt_gate(x)

    def test_serialized_multistream_not_runtime_admission(self):
        t=tree();t["m_VertexData"]["m_Channels"][1]["stream"]=1;t["m_VertexData"]["m_Channels"][1]["offset"]=0
        g=observe_geometry(t,unused);s=serialized_descriptor(g,g,[("o",1)],[("o",1)],0)
        self.assertEqual(layout_diagnosis(s)["active_stream_count"],2)
        self.assertEqual(exact_serialized(s,t,unused),s)
        with self.assertRaisesRegex(ValueError,"mesh_channel_layout"):descriptor(g,g,[("o",1)],[("o",1)],0)
        t["m_VertexData"]["m_Channels"][1]["offset"]=4
        with self.assertRaisesRegex(ValueError,"mesh_bundle_geometry_drift"):exact_serialized(s,t,unused)
    def test_serialized_flags_and_padding_never_normalized(self):
        t=tree();t["m_VertexData"]["m_Channels"][1]["dimension"]=18;t["m_VertexData"]["m_DataSize"].append(0)
        g=observe_geometry(t,unused);s=serialized_descriptor(g,g,[("o",1)],[("o",1)],0)
        o=layout_diagnosis(s);self.assertEqual(o["dimensions_outside_one_to_four"],1);self.assertFalse(o["vertex_extent_divisible"])
        self.assertEqual(exact_serialized(s,t,unused),s)
        with self.assertRaises(ValueError):descriptor(g,g,[("o",1)],[("o",1)],0)
        t["m_VertexData"]["m_DataSize"][-1]=1
        with self.assertRaisesRegex(ValueError,"mesh_bundle_geometry_drift"):exact_serialized(s,t,unused)
    def test_previous_failure_history(self):
        previous_mesh_stage_failure_gate()

    def test_failed_serialized_fields_are_bounded_safe(self):
        t=tree();g=observe_geometry(t,unused);s=serialized_descriptor(g,g,[("o",1)],[("o",1)],0)
        t["m_VertexData"]["m_DataSize"][0]=9;t["m_VertexData"]["m_Channels"][1]["offset"]=8
        observed,report=compare_serialized(s,t,unused)
        self.assertFalse(report["all_fields_exact"])
        self.assertEqual({k for k,v in report["fields_exact"].items() if not v},{"vertex_sha256","channels"})
        self.assertEqual(report["channel_rows_different"],1)
        self.assertNotIn(observed["vertex_sha256"],str(report))
        self.assertNotIn(s["vertex_sha256"],str(report))
        with self.assertRaisesRegex(ValueError,"mesh_bundle_geometry_drift"):exact_serialized(s,t,unused)
        with self.assertRaisesRegex(ValueError,"mesh_bundle_descriptor_schema"):geometry_comparison(s|{"unexpected":"private"},observed)
    def test_serialized_numeric_types_never_coerce(self):
        t=tree();g=observe_geometry(t,unused);s=serialized_descriptor(g,g,[("o",1)],[("o",1)],0)
        q=copy.deepcopy(s);q["channels"][0][0]=False
        self.assertFalse(geometry_comparison(s,q)["fields_exact"]["channels"])

    def test_low_nibble_only_is_discriminator_not_admission(self):
        t=tree();t["m_VertexData"]["m_Channels"][1]["dimension"]=18
        g=observe_geometry(t,unused);s=serialized_descriptor(g,g,[("o",1)],[("o",1)],0)
        self.assertEqual(layout_diagnosis(s)["dimension_low_nibble_in_one_to_four"],1)
        t["m_VertexData"]["m_Channels"][1]["dimension"]=2
        _,r=compare_serialized(s,t,unused)
        self.assertTrue(r["low_nibble_only_hypothesis"]);self.assertFalse(r["all_fields_exact"])
        self.assertEqual(r["low_nibble_only_changed_channel_rows"],1)
        with self.assertRaisesRegex(ValueError,"mesh_bundle_geometry_drift"):exact_serialized(s,t,unused)
        t["m_VertexData"]["m_DataSize"][0]=9
        _,r=compare_serialized(s,t,unused);self.assertFalse(r["low_nibble_only_hypothesis"])
    def test_latest_actual_mesh_histories(self):
        latest_mesh_history()

    def test_authored_flag_history_not_original_admission(self):
        authored_flag_history()
        r=json.loads(Path("clients/WHITE_MESH/actual-47314854059.json").read_text())
        for k,bad in (("bundle_uv_dimension",2),("bundle_readable",False),("editor_uv_dimension",18)):
            x=copy.deepcopy(r);x["observation"]["flag_observations"][0][k]=bad
            with self.assertRaisesRegex(ValueError,"mesh_authored_flag_history"):authored_flag_receipt_gate(x)

    def test_observed_original_transform_history(self):
        original_transform_history()
    def test_observed_transform_candidate_never_raw_pass(self):
        t=tree();t["m_VertexData"]["m_Channels"][1]["dimension"]=18
        g=observe_geometry(t,unused);s=serialized_descriptor(g,g,[("o",1)],[("o",1)],0)
        t["m_VertexData"]["m_Channels"][1]["dimension"]=2
        o,_=compare_serialized(s,t,unused)
        v=observed_single_stream_descriptor(s,o,2)
        self.assertFalse(v["raw_serialization_exact"]);self.assertTrue(v["observed_dimension_transform"])
        self.assertFalse(v["runtime_readback_verified"]);self.assertEqual(v["geometry"]["attributes"][1]["dimension"],2)
        with self.assertRaisesRegex(ValueError,"mesh_observed_transform_scope"):observed_single_stream_descriptor(s,o,0)
        q=copy.deepcopy(o);q["vertex_sha256"]="a"*64
        with self.assertRaisesRegex(ValueError,"mesh_observed_transform_scope"):observed_single_stream_descriptor(s,q,2)
        with self.assertRaisesRegex(ValueError,"mesh_observed_transform_scope"):observed_single_stream_descriptor(o,o,2)
