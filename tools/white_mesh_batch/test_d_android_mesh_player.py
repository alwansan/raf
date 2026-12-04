"""Authored dual-bundle receipt controls; no actual Unity/mesh execution."""
import copy,json,unittest
from tools.white_mesh_batch.test_d_android_native_runtime import fixture as native_fixture
from tools.white_mesh_batch.test_d_android_mesh_runtime import fixture as mesh_fixture
from tools.white_mesh_batch.d_android_mesh_player import mesh_request,verify_receipts
from tools.white_mesh_batch.d_android_native_runtime import exact_runtime_input,bundle,validate
def fixture():
    cfg,run,mat_sha,_,r=native_fixture()
    stage,_,_,mesh_sha,_,m=mesh_fixture()
    stage_sha="c"*64
    pack=dict(status="OBSERVED_WM01_ANDROID_MESH_BUNDLE",phase="complete",run_id=run,bundle_sha256=mesh_sha,stage_sha256=stage_sha,material_ordinals=[0,1,3,4],mesh_rows_exact=4,all_four_runtime_single_stream_eligible=True,runtime_single_stream_eligible=4,container_entries=4,container_exact_address_matches=4,container_external_or_null=0,container_local_classes={"Mesh":4},device_runtime_verified=False,vertex_bytes_exact=240,index_bytes_exact=24)
    req=mesh_request(stage,stage_sha,pack,run,mesh_sha,mat_sha)
    data=exact_runtime_input(cfg,run,mat_sha,req);sha=bundle.digest(data)
    r["input_sha256"]=sha;m["input_sha256"]=sha
    r["mesh_receipt_json"]=json.dumps(m)
    g=dict(mode="mesh",run_id=run,apk_sha256="d"*64,android_api=30,requested_gpu="lavapipe",bundle_guest_sha_exact=True,input_guest_sha_exact=True,mesh_guest_sha_exact=True)
    b=dict(status="OBSERVED_AUTHORED_PLAYER_BUILD",run_id=run,build=dict(run_id=run,probe_mode="bundle",graphics_api="Vulkan",apk_sha256=g["apk_sha256"]))
    return (cfg,stage,run,mat_sha,mesh_sha,req,data,r,g,b),stage_sha,pack
class DualBundle(unittest.TestCase):
    def test_complete_joint_receipt(self):
        f,_,_=fixture();r=verify_receipts(*f)
        self.assertEqual(r["native"]["gpu_points"],6524)
        self.assertEqual(r["mesh"]["mesh_rows_exact"],4)
        self.assertFalse(r["renderer_draw_verified"])
        self.assertNotIn(b'"expected"',f[6]);self.assertNotIn(b'"vertex_sha256"',f[6])
    def test_wrong_mesh_pack(self):
        f,ss,p=fixture();_,stage,run,ms,xs,*_=f
        for k,bad in (("stage_sha256","stale"),("run_id","124-1"),("mesh_rows_exact",3),("all_four_runtime_single_stream_eligible",False),("runtime_single_stream_eligible",3),("material_ordinals",[0,1,2,4]),("vertex_bytes_exact",239),("device_runtime_verified",True)):
            with self.assertRaisesRegex(ValueError,"mesh_dual_bundle_commitment"):mesh_request(stage,ss,p|{k:bad},run,xs,ms)
    def test_native_or_mesh_failure_not_admitted(self):
        f,_,_=fixture();f[7]["textures"][0]["levels"][0]["samples"][0]=1
        with self.assertRaises(ValueError):verify_receipts(*f)
        f,_,_=fixture();m=json.loads(f[7]["mesh_receipt_json"]);m["rows"][0]["geometry"]["vertex_sha256"]="f"*64;f[7]["mesh_receipt_json"]=json.dumps(m)
        with self.assertRaisesRegex(ValueError,"mesh_runtime_descriptor_drift"):verify_receipts(*f)
    def test_transport_and_mode(self):
        f,_,_=fixture();f[8]["mesh_guest_sha_exact"]=False
        with self.assertRaisesRegex(ValueError,"runtime_guest_boundary"):verify_receipts(*f)
        f,_,_=fixture();f[8]["mode"]="actual"
        with self.assertRaisesRegex(ValueError,"runtime_guest_boundary"):verify_receipts(*f)
        f,_,_=fixture()
        with self.assertRaisesRegex(ValueError,"runtime_commitment"):validate(f[0],f[2],f[3],f[6],f[7])
        f[7]["mesh_receipt_json"]=""
        with self.assertRaisesRegex(ValueError,"runtime_commitment"):verify_receipts(*f)
