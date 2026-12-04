import struct,unittest
from tools.white_mesh_batch.wm01_direct_source_cohort import vertex_observation,history
from tools.white_mesh_batch.wm01_direct_source_cohort import index_observation
class DirectSourceCohort(unittest.TestCase):
    def test_uint16_and_repeat(self):
        q=index_observation(4,0,struct.pack("<6H",0,1,2,1,1,3),[(0,6,0,0,0,4)])
        self.assertEqual(q,dict(submeshes=1,triangles=2,repeated_index_triangles=1,out_of_vertex_range_indices=0))
    def test_uint32_base_and_out_of_range(self):
        q=index_observation(4,1,struct.pack("<3I",0,1,2),[(0,3,0,2,0,4)])
        self.assertEqual(q["out_of_vertex_range_indices"],1)
    def test_invalid_extent_and_overlap(self):
        raw=struct.pack("<6H",0,1,2,0,2,3)
        for ranges in ([(1,3,0,0,0,4)],[(0,9,0,0,0,4)],[(0,3,0,0,0,4),(0,3,0,0,0,4)]):
            with self.assertRaises(ValueError):index_observation(4,0,raw,ranges)
    def test_invalid_types(self):
        with self.assertRaises(ValueError):index_observation(True,0,b"123456",[(0,3,0,0,0,4)])
        with self.assertRaises(ValueError):index_observation(4,False,b"123456",[(0,3,0,0,0,4)])

    def test_prior_actual_history(self):
        history()
    def test_position_and_uv_geometry(self):
        channels=[dict(stream=0,offset=0,format=0,dimension=3)]+[dict(stream=0,offset=0,format=0,dimension=0) for _ in range(3)]+[dict(stream=0,offset=12,format=1,dimension=18)]
        raw=b"".join(struct.pack("<fffee",*p) for p in ((0,0,0,0,0),(1,0,0,1,0),(0,1,0,0,1),(2,0,0,1,1)))
        q=vertex_observation(4,channels,raw,0,struct.pack("<6H",0,1,2,0,1,3),[(0,6,0,0,0,4)])
        self.assertTrue(q["position_layout_supported"]);self.assertEqual(q["geometric_triangles_examined"],2)
        self.assertEqual(q["zero_cross_product_triangles"],1);self.assertEqual(q["position_zero_vertices"],1)
        self.assertTrue(q["uv0_layout_supported"]);self.assertFalse(q["uv0_constant"]);self.assertTrue(q["low_nibble_layout_hypothesis"])
        channels[4]["stream"]=1
        self.assertFalse(vertex_observation(4,channels,raw,0,struct.pack("<6H",0,1,2,0,1,3),[(0,6,0,0,0,4)])["position_layout_supported"])
    def test_nonfinite_position_and_constant_uv(self):
        channels=[dict(stream=0,offset=0,format=0,dimension=3)]+[dict(stream=0,offset=0,format=0,dimension=0) for _ in range(3)]+[dict(stream=0,offset=12,format=0,dimension=2)]
        raw=b"".join(struct.pack("<5f",*p) for p in ((0,0,0,0,0),(1,0,0,0,0),(float("nan"),1,0,0,0)))
        q=vertex_observation(3,channels,raw,0,struct.pack("<3H",0,1,2),[(0,3,0,0,0,3)])
        self.assertEqual(q["position_nonfinite"],1);self.assertEqual(q["geometric_triangles_examined"],0);self.assertTrue(q["uv0_constant"])

    def test_actual_vertex_history(self):
        from tools.white_mesh_batch.wm01_direct_source_cohort import vertex_history
        vertex_history()
    def test_source_uv_transform_controls(self):
        from tools.white_mesh_batch.wm01_direct_source_cohort import uv_observation
        self.assertTrue(uv_observation((1,1,0,0))["identity"])
        self.assertTrue(uv_observation((0,1,0,0))["zero_scale"])
        self.assertTrue(uv_observation((-1,1,0,0))["negative_scale"])
        for uv in (None,(1,1,0),("1",1,0,0),(1,1,float("nan"),0)):
            with self.assertRaises(ValueError):uv_observation(uv)
    def test_bc1_source_chain_decoder(self):
        from tools.white_mesh_batch.wm01_direct_source_cohort import texture_chain_observation
        from tools.gt_top_engine_cohort_payload.mip_census import layout
        levels=layout(8,4,2,10)
        red=struct.pack("<HHI",0xf800,0,0);green=struct.pack("<HHI",0x07e0,0,0)
        q=texture_chain_observation(red+green+red,levels,10)
        self.assertEqual(q,dict(mips=2,decoded_mips=2,nonconstant_mips=1,top_nonconstant=True))
        with self.assertRaises(ValueError):texture_chain_observation(red+green,levels,10)

    def test_actual_texture_budget_history(self):
        from tools.white_mesh_batch.wm01_direct_source_cohort import texture_budget_history
        texture_budget_history()
    def test_sequential_provider_budget(self):
        from tools.white_mesh_batch.wm01_direct_source_cohort import texture_provider_plan,TEXTURE_PROVIDER_TOTAL,MAX_STREAM_TOTAL
        sizes=[600000000,600000000,600000000,TEXTURE_PROVIDER_TOTAL-1800000000]
        q=texture_provider_plan(sizes)
        self.assertEqual(q["stream_provider_bytes_planned"],TEXTURE_PROVIDER_TOTAL)
        self.assertTrue(q["sequential_provider_staging"])
        for bad in (sizes[:-1],sizes[:-1]+[sizes[-1]+1],[MAX_STREAM_TOTAL+1,1,1,TEXTURE_PROVIDER_TOTAL-MAX_STREAM_TOTAL-3],[True,*sizes[1:]]):
            with self.assertRaises(ValueError):texture_provider_plan(bad)

    def test_actual_texture_history(self):
        from tools.white_mesh_batch.wm01_direct_source_cohort import texture_history
        texture_history()
    def test_shader_recovery_counts(self):
        from tools.white_mesh_batch.wm01_direct_source_cohort import shader_recovery_gate
        q=dict(original_source_programs=58,original_source_pairs=33,original_source_orphan_vertex=8,source_property_count=16,source_pass_modes_exact=True,
               source_translation_counts=dict(attempted=58,vulkan11_valid=58,hlsl_recovered=58,roundtrip_vulkan11_valid=58),
               source_parameter_records=dict(original_variant_stages_with_parameter_records=74),offline_source_entrypoints_compiled=66)
        shader_recovery_gate(q)
        q["source_translation_counts"]["roundtrip_vulkan11_valid"]=57
        with self.assertRaises(ValueError):shader_recovery_gate(q)

    def test_actual_shader_history(self):
        from tools.white_mesh_batch.wm01_direct_source_cohort import shader_history
        shader_history()
    def test_direct_shader_bundle_stage_gate(self):
        import json,copy
        from pathlib import Path
        from tools.white_mesh_batch.wm01_direct_shader_bundle import stage_gate
        from tools.white_mesh_batch.wm01_direct_source_cohort import SHADER_STAGE
        q=json.loads(Path("clients/WHITE_MESH/actual-47385861375.json").read_text())["observation"]
        q.update(status=SHADER_STAGE,run_id="123-1",source_shader_bundle_stage_ready=True)
        stage_gate(q,"123-1")
        for k,v in (("run_id","123-2"),("same_export_identity_verified",True),("source_owners_rehashed",False),("source_shader_bundle_stage_ready",False)):
            bad=copy.deepcopy(q);bad[k]=v
            with self.assertRaises(ValueError):stage_gate(bad,"123-1")

    def test_actual_android_shader_history(self):
        from tools.white_mesh_batch.wm01_direct_source_cohort import android_shader_history
        android_shader_history()
    def test_native_bundle_packet_gate(self):
        from tools.white_mesh_batch.wm01_direct_native_bundle import packet_gate
        q=dict(run_id="123-1",candidate_sha256="a"*64,items=[dict(raw_file=f"native{i}.raw",mips=11+(i<2),raw_bytes=1000000 if i<11 else 6476520,srgb=False,format=10) for i in range(12)])
        packet_gate(q,"123-1","a"*64)
        q["items"][0]["raw_file"]="other.raw"
        with self.assertRaises(ValueError):packet_gate(q,"123-1","a"*64)

    def test_actual_native_bundle_history(self):
        from tools.white_mesh_batch.wm01_direct_material_bundle import native_history
        native_history()
    def test_direct_material_packet_rejects_bad_edges(self):
        from tools.white_mesh_batch.wm01_direct_material_bundle import packet_gate
        flat=[-1]*16+list(range(12))+[0]*17
        q=dict(run_id="123-1",candidate_sha256="a"*64,materials=[dict(slots=[dict(name="s"+str(j),texture=flat[i*9+j],uv_bits=[1065353216,1065353216,0,0]) for j in range(9)],colors=[],floats=[],ints=[],keywords=[]) for i in range(5)])
        packet_gate(q,"123-1","a"*64)
        q["materials"][4]["slots"][0]["texture"]=12
        with self.assertRaises(ValueError):packet_gate(q,"123-1","a"*64)

    def test_actual_material_bundle_history(self):
        from tools.white_mesh_batch.wm01_direct_mesh_bundle import material_history
        material_history()
    def test_direct_mesh_layout_candidate(self):
        from tools.white_mesh_batch.wm01_direct_mesh_bundle import layout
        a,stride=layout([[0,0,0,3],[0,12,0,18]],4,80)
        self.assertEqual(stride,20);self.assertEqual(a[1]["dimension"],2)
        for ch in ([[0,0,0,3],[1,12,0,2]],[[0,0,0,3],[0,16,0,2]],[[0,0,0,3],[0,12,0,16]]):
            with self.assertRaises(ValueError):layout(ch,4,80)

    def test_actual_mesh_bundle_history(self):
        from tools.white_mesh_batch.wm01_direct_binding_bundle import mesh_history
        mesh_history()
    def test_direct_binding_packet_gate(self):
        from tools.white_mesh_batch.wm01_direct_binding_bundle import packet_gate
        q=dict(run_id="123-1",candidate_sha256="a"*64,bindings=[dict(mesh=i,material=i,source_instances=c) for i,c in enumerate([11,121,545,1094])])
        packet_gate(q,"123-1","a"*64)
        q["bindings"][3]["material"]=0
        with self.assertRaises(ValueError):packet_gate(q,"123-1","a"*64)

    def test_actual_binding_bundle_history(self):
        from tools.white_mesh_batch.wm01_direct_binding_bundle import binding_history
        binding_history()
    def test_direct_raster_request(self):
        from tools.white_mesh_batch.wm01_direct_raster import request_gate,CAPTURE_BYTES
        self.assertEqual(CAPTURE_BYTES,8912896)
        rows=[dict(mesh=i,material=0,source_instances=1) for i in range(14)]+[dict(mesh=i,material=i+1,source_instances=1) for i in range(3)]
        rows.sort(key=lambda x:(x["mesh"],x["material"]));rows[-1]["source_instances"]+=1754
        q=dict(direct_source_raster=True,direct_bindings=rows);request_gate(q)
        rows[-1]["source_instances"]-=1
        with self.assertRaises(ValueError):request_gate(q)
