import copy,json,unittest
from tools.white_mesh_batch.wm01_transport_control import check_mesh,mesh_rows,fixture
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
