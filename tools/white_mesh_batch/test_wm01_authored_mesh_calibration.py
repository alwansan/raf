import copy,json,unittest,struct,hashlib
from tools.white_mesh_batch.wm01_transport_control import check_mesh,mesh_rows,fixture,gpu_mesh_observation
class MeshCalibration(unittest.TestCase):
    def test_exact(self):
        r=dict(authored_mesh_receipt_json=json.dumps(dict(status="OBSERVED_AUTHORED_MESH_DATA",phase="complete",rows=mesh_rows())))
        self.assertEqual(check_mesh(r)["mesh_vertex_bytes_exact"],140)
        self.assertEqual(check_mesh(r)["mesh_index_bytes_exact"],18)
        self.assertFalse(check_mesh(r)["serialized_to_runtime_verified"])
    def test_drift(self):
        base=dict(status="OBSERVED_AUTHORED_MESH_DATA",phase="complete",rows=mesh_rows())
        for field,bad in (("sha256","f"*64),("stride",16),("ordinal",True)):
            r=copy.deepcopy(base);r["rows"][0]["streams"][1][field]=bad
            with self.assertRaises(AssertionError):check_mesh(dict(authored_mesh_receipt_json=json.dumps(r)))
    def test_opt_in(self):
        _,a=fixture("123-1");_,b=fixture("123-1",True)
        self.assertNotIn("authored_mesh_calibration",json.loads(a))
        self.assertIs(json.loads(b)["authored_mesh_calibration"],True)

    def test_gpu_readback_independent_hash_and_failure(self):
        a=struct.pack("<20f",-1,0,0,0,0,1,0,0,1,0,1,1,0,1,1,-1,1,0,0,1)
        b=struct.pack("<6H",0,1,2,0,2,3)
        rows=[dict(ordinal=i,readable=i==0,async_supported=True,vertex_count=4,vertex_stride=20,index_format=0,
            vertex_buffer_read=True,index_buffer_read=True,index_attempted=True,vertex_release_ok=True,index_release_ok=True,vertex_bytes=80,index_bytes=12,vertex_sha256=hashlib.sha256(a).hexdigest(),index_sha256=hashlib.sha256(b).hexdigest(),phase="complete") for i in (0,1)]
        q=dict(status="OBSERVED_AUTHORED_GPU_MESH_ATTEMPTS",phase="complete",rows=rows)
        def verify():return gpu_mesh_observation(dict(authored_gpu_mesh_json=json.dumps(q)))
        self.assertTrue(verify()["unreadable_gpu_mesh_readback_exact"])
        self.assertFalse(verify()["original_bundle_gpu_mesh_verified"])
        self.assertTrue(verify()["gpu_mesh_control_complete"])
        q["rows"][1]["vertex_release_ok"]=False;q["rows"][1]["vertex_release_failure"]="ObjectDisposedException"
        self.assertTrue(verify()["unreadable_gpu_mesh_readback_exact"])
        self.assertFalse(verify()["gpu_mesh_control_complete"])
        self.assertEqual(verify()["gpu_mesh_rows"][1]["vertex_release_failure"],"ObjectDisposedException")
        q["rows"][1]["vertex_sha256"]="0"*64
        self.assertFalse(verify()["unreadable_gpu_mesh_readback_exact"])
        self.assertFalse(verify()["authored_gpu_mesh_readback_exact"])
        q["rows"][1]["readable"]=True
        with self.assertRaises(AssertionError):verify()
