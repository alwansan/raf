"""Synthetic four-row GPU receipt gates; no original payload or Unity run."""
import copy,unittest
from tools.white_mesh_batch.d_android_mesh_gpu_contract import make_plan,verify,loaded_gpu_history,gpu_request,partial_observation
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

    def test_loaded_gpu_gate_and_request(self):
        loaded_gpu_history()
        s,_,f=fixture();p,run,ms,xs,_,_=f
        pack=dict(status="OBSERVED_WM01_ANDROID_MESH_GPU_CANDIDATE",phase="complete",run_id=run,stage_sha256="a"*64,bundle_sha256=xs,gpu_plan_sha256="e"*64,
            container_entries=4,container_exact_address_matches=4,container_external_or_null=0,container_local_classes={"Mesh":4},mesh_rows_compared=4,mesh_rows_exact=2,mesh_rows_readable=0,low_nibble_only_hypothesis_rows=2,device_runtime_verified=False)
        req=gpu_request(s,"a"*64,pack,p,"e"*64,run,xs,ms)
        self.assertIs(req["mesh_gpu_probe"],True)
        self.assertEqual(req["mesh_ordinals"],[0,1,2,4])
        self.assertNotIn("geometry",req)
        for k,bad in (("gpu_plan_sha256","f"*64),("mesh_rows_exact",4),("device_runtime_verified",True),("mesh_rows_readable",1)):
            with self.assertRaisesRegex(ValueError,"mesh_gpu_commitment"):gpu_request(s,"a"*64,pack|{k:bad},p,"e"*64,run,xs,ms)

    def test_partial_gpu_rows_keep_only_authenticated_counts(self):
        _,_,f=fixture();p,run,ms,xs,ins,r=f
        q=partial_observation(*f)
        self.assertEqual(q["rows_complete_exact"],4)
        self.assertFalse(q["observations_are_admission"])
        private="PRIVATE_TEST_ERROR_VALUE"
        r["rows"][2]["geometry"]["vertex_sha256"]="f"*64
        r["rows"][2]["failure_category"]=private
        q=partial_observation(*f)
        self.assertEqual(q["rows_vertex_exact"],3)
        self.assertEqual(q["rows_index_exact"],4)
        self.assertEqual(q["rows_metadata_exact"],4)
        self.assertEqual(q["rows_complete_exact"],3)
        self.assertEqual(q["rows"][2]["failure_category"],"other")
        self.assertNotIn(private,str(q))
        self.assertNotIn("f"*64,str(q))
        self.assertNotIn("geometry",str(q))
        with self.assertRaises(ValueError):verify(*f)
        r["input_sha256"]="e"*64
        q=partial_observation(*f)
        self.assertFalse(q["receipt_commitment_exact"])
        self.assertEqual(q["rows_observed"],0)
    def test_partial_gpu_environment_and_prefix(self):
        _,_,f=fixture();r=f[-1]
        r["rows"]=r["rows"][:2]
        q=partial_observation(*f)
        self.assertEqual(q["rows_complete_exact"],2)
        self.assertFalse(q["observations_are_admission"])
        r["rows"][1]["material_ordinal"]=True
        q=partial_observation(*f)
        self.assertEqual(q["rows_identity_exact"],1)
        r["guest_api"]=35
        q=partial_observation(*f)
        self.assertFalse(q["environment_exact"])
        self.assertEqual(q["rows_observed"],0)

    def test_independent_buffer_stages_are_bounded_not_admission(self):
        _,_,f=fixture();r=f[-1]["rows"][2]
        r.update(vertex_read=False,phase="vertex_read",failure_category="InvalidOperationException",
                 vertex_read_stage="extent_larger",vertex_failure_category="InvalidOperationException",
                 index_read_stage="complete",index_failure_category="")
        q=partial_observation(*f);row=q["rows"][2]
        self.assertEqual(row["vertex_read_stage"],"extent_larger")
        self.assertEqual(row["index_read_stage"],"complete")
        self.assertFalse(row["vertex_exact"]);self.assertTrue(row["index_exact"])
        self.assertEqual(q["rows_index_exact"],4);self.assertEqual(q["rows_complete_exact"],3)
        with self.assertRaisesRegex(ValueError,"mesh_gpu_readback"):verify(*f)
        r["vertex_read_stage"]="PRIVATE_STAGE";r["vertex_failure_category"]="PRIVATE_ERROR"
        q=partial_observation(*f)
        self.assertEqual(q["rows"][2]["vertex_read_stage"],"unknown")
        self.assertEqual(q["rows"][2]["vertex_failure_category"],"other")
        self.assertNotIn("PRIVATE_",str(q))
