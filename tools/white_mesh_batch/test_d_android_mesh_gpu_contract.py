"""Synthetic four-row GPU receipt gates; no original payload or Unity run."""
import copy,unittest
from tools.white_mesh_batch.d_android_mesh_gpu_contract import make_plan,verify
from tools.white_mesh_batch.test_d_android_mesh_bundle_contract import tree,unused
from tools.white_mesh_batch.d_android_mesh_bundle_contract import observe_geometry
from tools.white_mesh_batch.d_android_mesh_contract import serialized_descriptor,descriptor

def fixture():
    run="123-1";ss="a"*64;ms="b"*64;xs="c"*64;ins="d"*64
    stage=dict(run_id=run,rows=[]);observed=[]
    for i in (0,1,2,4):
        t=tree()
        changed=i in (2,4)
        if changed:t["m_VertexData"]["m_Channels"][1]["dimension"]=18
        g=observe_geometry(t,unused);s=serialized_descriptor(g,g,[("o",1)],[("o",1)],0)
        stage["rows"].append(dict(material_ordinal=i,serialized_descriptor=s,descriptor=None if changed else descriptor(g,g,[("o",1)],[("o",1)],0),
            runtime_layout_limit="mesh_channel_layout" if changed else None,source_readable=False,export_readable=False))
        if changed:t["m_VertexData"]["m_Channels"][1]["dimension"]=2
        g=observe_geometry(t,unused);o=serialized_descriptor(g,g,[("o",1)],[("o",1)],0)
        observed.append(dict(material_ordinal=i,serialized_descriptor=o,bundle_readable=False,streamed=changed))
    p=make_plan(stage,observed,run,ss,xs)
    r=dict(run_id=run,material_bundle_sha256=ms,mesh_bundle_sha256=xs,input_sha256=ins,android_player=True,backend="Vulkan",device_family="lavapipe",unity_version="2021.3.45f2",guest_api=30,
        status="OBSERVED_ORIGINAL_GPU_MESH_ATTEMPTS",phase="complete",distinct_mesh_objects=True,distinct_material_objects=True,bundle_unloaded=True,
        rows=[dict(material_ordinal=x["material_ordinal"],geometry=copy.deepcopy(x["geometry"]),readable=False,single_stream=True,mesh_material_binding_exact=True,default_buffer_targets=True,vertex_read=True,index_read=True,vertex_released=True,index_released=True,phase="complete") for x in p["rows"]])
    return stage,observed,(p,run,ms,xs,ins,r)
class GpuContract(unittest.TestCase):
    def test_complete_private_receipt(self):
        _,_,f=fixture();q=verify(*f)
        self.assertEqual(q["mesh_rows_exact"],4);self.assertEqual(q["vertex_buffer_bytes_exact"],240)
        self.assertEqual(q["index_buffer_bytes_exact"],24);self.assertFalse(q["all_four_raw_serialization_exact"])
        self.assertFalse(q["renderer_draw_verified"]);self.assertFalse(q["game_runtime"])
    def test_plan_rejects_drift_readability_and_stream_change(self):
        for k,bad in (("bundle_readable",True),("streamed",False)):
            s,o,f=fixture();o[2][k]=bad
            with self.assertRaisesRegex(ValueError,"mesh_gpu_readability"):make_plan(s,o,f[1],"a"*64,f[3])
        s,o,f=fixture();o[2]["serialized_descriptor"]["vertex_sha256"]="f"*64
        with self.assertRaisesRegex(ValueError,"mesh_observed_transform_scope"):make_plan(s,o,f[1],"a"*64,f[3])
    def test_no_cpu_or_mutated_target_or_partial_receipt(self):
        for k,bad in (("readable",True),("default_buffer_targets",False),("vertex_released",False),("index_read",False),("mesh_material_binding_exact",1)):
            _,_,f=fixture();f[-1]["rows"][0][k]=bad
            with self.assertRaisesRegex(ValueError,"mesh_gpu_readback"):verify(*f)
        _,_,f=fixture();f[-1]["rows"][2]["geometry"]["attributes"][1]["dimension"]=18
        with self.assertRaisesRegex(ValueError,"mesh_gpu_geometry_drift"):verify(*f)
    def test_commitments_and_environment(self):
        for k,bad,reason in (("mesh_bundle_sha256","f"*64,"mesh_gpu_commitment"),("input_sha256","f"*64,"mesh_gpu_commitment"),("guest_api",35,"mesh_gpu_environment"),("backend","OpenGLES3","mesh_gpu_environment"),("bundle_unloaded",False,"mesh_gpu_incomplete")):
            _,_,f=fixture();f[-1][k]=bad
            with self.assertRaisesRegex(ValueError,reason):verify(*f)
