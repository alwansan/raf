import copy,unittest
from tools.white_mesh_batch.d_android_mesh_contract import descriptor
from tools.white_mesh_batch.d_android_mesh_runtime import verify,strict_equal
def fixture():
    run="123-1";a,b,c=("a"*64,"b"*64,"c"*64)
    g=dict(vertex_count=3,vertex_channels=((0,0,0,3),(0,12,0,2)),vertex_buffer=(60,"d"*64),index_format=0,index_buffer=(6,"e"*64),submesh_ranges=((0,3,0,0,0,3),))
    rows=[dict(material_ordinal=i,descriptor=descriptor(g,g,[("o",i+1)],[("o",i+1)],0)) for i in (0,1,3,4)]
    stage=dict(run_id=run,rows=rows)
    receipt=dict(run_id=run,material_bundle_sha256=a,mesh_bundle_sha256=b,input_sha256=c,android_player=True,backend="Vulkan",device_family="lavapipe",unity_version="2021.3.45f2",guest_api=30,status="OBSERVED_MESH_READBACK_ONLY",phase="complete",distinct_mesh_objects=True,distinct_material_objects=True,rows=[dict(material_ordinal=r["material_ordinal"],readable=True,single_stream=True,mesh_material_binding_exact=True,geometry=copy.deepcopy(r["descriptor"])) for r in rows])
    return stage,run,a,b,c,receipt
class MeshRuntime(unittest.TestCase):
    def test_positive_no_draw_credit(self):
        r=verify(*fixture())
        self.assertEqual(r["mesh_rows_exact"],4)
        self.assertEqual(r["vertex_buffer_bytes_exact"],240)
        self.assertEqual(r["index_buffer_bytes_exact"],24)
        self.assertFalse(r["original_renderer_draw_verified"])
        self.assertFalse(r["original_game_runtime_verified"])
    def test_commitments(self):
        for k in ("run_id","mesh_bundle_sha256","material_bundle_sha256","input_sha256"):
            f=fixture();f[-1][k]="stale"
            with self.assertRaisesRegex(ValueError,"mesh_runtime_commitment"):verify(*f)
    def test_exact_runtime_layout(self):
        for k,value in (("vertex_sha256","f"*64),("index_sha256","f"*64),("vertex_stride",24),("vertex_count",3.0),("index_format",False)):
            f=fixture();f[-1]["rows"][0]["geometry"][k]=value
            with self.assertRaisesRegex(ValueError,"mesh_runtime_descriptor_drift"):verify(*f)
        f=fixture();f[-1]["rows"][0]["geometry"]["attributes"][1]["offset"]=16
        with self.assertRaisesRegex(ValueError,"mesh_runtime_descriptor_drift"):verify(*f)
        f=fixture();f[-1]["rows"][0]["geometry"]["submeshes"][0]["base_vertex"]=1
        with self.assertRaisesRegex(ValueError,"mesh_runtime_descriptor_drift"):verify(*f)
    def test_reject_partial_or_reordered(self):
        f=fixture();f[-1]["rows"].pop()
        with self.assertRaisesRegex(ValueError,"mesh_runtime_population"):verify(*f)
        f=fixture();f[-1]["rows"].reverse()
        with self.assertRaisesRegex(ValueError,"mesh_runtime_identity"):verify(*f)
        f=fixture();f[-1]["rows"][0]["mesh_material_binding_exact"]=False
        with self.assertRaisesRegex(ValueError,"mesh_runtime_identity"):verify(*f)
    def test_environment_and_no_distinct_objects(self):
        for k,bad in (("backend","OpenGLES3"),("guest_api",35),("device_family","swiftshader")):
            f=fixture();f[-1][k]=bad
            with self.assertRaisesRegex(ValueError,"mesh_runtime_environment"):verify(*f)
        f=fixture();f[-1]["distinct_mesh_objects"]=False
        with self.assertRaisesRegex(ValueError,"mesh_runtime_incomplete"):verify(*f)
    def test_type_strict_equality(self):
        self.assertFalse(strict_equal({"x":[1]},{"x":[True]}))
        self.assertFalse(strict_equal({"x":1},{"x":1.0}))
        self.assertTrue(strict_equal({"x":[1]},{"x":[1]}))

    def test_deferred_serialized_mesh_never_admitted(self):
        f=fixture();f[0]["rows"][2]["descriptor"]=None;f[-1]["rows"][2]["geometry"]=None
        with self.assertRaisesRegex(ValueError,"mesh_runtime_layout_ineligible"):verify(*f)
