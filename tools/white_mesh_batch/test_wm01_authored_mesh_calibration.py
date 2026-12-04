import copy,json,unittest,struct,hashlib
from tools.white_mesh_batch.wm01_transport_control import check_mesh,mesh_rows,fixture,gpu_mesh_observation,expected_draw_frame,authored_draw_observation,expected_draw_bytes,authored_draw_file_observation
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

    def test_authored_draw_oracle_exact_and_drift(self):
        q=dict(status="OBSERVED_AUTHORED_LOADED_MESH_DRAW_ATTEMPTS",phase="complete",width=64,height=64,shader_supported=True,bindings_exact=True,restored=True,targets_released=True,
            frames=[expected_draw_frame(k) for k in ("empty0","A","B","A2","empty1")])
        def verify():return authored_draw_observation(dict(authored_loaded_mesh_json=json.dumps(dict(draw_receipt_json=json.dumps(q)))))
        self.assertTrue(verify()["authored_loaded_draw_exact"])
        self.assertFalse(verify()["original_renderer_draw_verified"])
        self.assertEqual(q["frames"][1]["black"],2048)
        self.assertEqual(q["frames"][1]["sha256"],q["frames"][2]["sha256"])
        q["frames"][2]["sha256"]="a"*64
        self.assertFalse(verify()["authored_loaded_draw_exact"])
        self.assertEqual(sum(x["all_exact"] for x in verify()["authored_draw_rows"]),4)
        self.assertNotIn("a"*64,str(verify()))
        q["frames"][2]=expected_draw_frame("B");q["restored"]=False
        self.assertFalse(verify()["authored_loaded_draw_exact"])

    def test_actual_private_raster_payload_oracle(self):
        from pathlib import Path
        import tempfile
        raw=b"".join(expected_draw_bytes(k) for k in ("empty0","A","B","A2","empty1"))
        self.assertEqual(len(raw),81920)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"authored-raster.rgba";p.write_bytes(raw)
            self.assertTrue(authored_draw_file_observation(p)["authored_raster_private_bytes_exact"])
            p.write_bytes(raw[:16384]+b"\xff"+raw[16385:])
            o=authored_draw_file_observation(p)
            self.assertFalse(o["authored_raster_private_bytes_exact"])
            self.assertEqual(o["authored_raster_frames_exact"],4)
            p.write_bytes(raw[:-1])
            self.assertFalse(authored_draw_file_observation(p)["authored_raster_private_bytes_exact"])

    def test_strict_original_helper_on_authored_unreadable_mesh(self):
        from tools.white_mesh_batch.wm01_transport_control import authored_strict_geometry,authored_strict_helper_observation
        q=dict(material_ordinal=1,readable=False,single_stream=True,mesh_material_binding_exact=True,default_buffer_targets=True,
            vertex_read=True,index_read=True,vertex_released=True,index_released=True,phase="complete",
            vertex_read_stage="complete",index_read_stage="complete",geometry=authored_strict_geometry())
        def verify():
            return authored_strict_helper_observation(dict(authored_loaded_mesh_json=json.dumps(dict(strict_helper_json=json.dumps(q)))))
        self.assertTrue(verify()["authored_strict_helper_exact"])
        self.assertFalse(verify()["original_bundle_gpu_mesh_verified"])
        q.update(vertex_read=False,vertex_read_stage="extent_larger",vertex_failure_category="InvalidOperationException",phase="vertex_read")
        result=verify()
        self.assertFalse(result["authored_strict_helper_exact"])
        self.assertFalse(result["authored_strict_helper_vertex_exact"])
        self.assertTrue(result["authored_strict_helper_index_exact"])
        q["vertex_read_stage"]="PRIVATE_STAGE";q["vertex_failure_category"]="PRIVATE_ERROR"
        self.assertNotIn("PRIVATE_",str(verify()))

    def test_authored_large_stream_receipt_is_distinct_from_inline(self):
        from tools.white_mesh_batch.wm01_authored_stream_control import expected_geometry,runtime_observation,serialized_observation,N
        g=expected_geometry()
        q=dict(material_ordinal=2,readable=False,single_stream=True,mesh_material_binding_exact=True,default_buffer_targets=True,
               vertex_read=True,index_read=True,vertex_released=True,index_released=True,phase="complete",
               vertex_read_stage="complete",index_read_stage="complete",geometry=g)
        def verify():return runtime_observation(dict(authored_loaded_mesh_json=json.dumps(dict(stream_helper_json=json.dumps(q)))))
        self.assertTrue(verify()["authored_large_gpu_exact"])
        q["vertex_read_stage"]="extent_larger";q["vertex_read"]=False
        self.assertFalse(verify()["authored_large_gpu_exact"])
        self.assertTrue(verify()["authored_large_index_exact"])
        raw=b"".join(struct.pack("<5f",i%128,(i//128)%128,i%7,i%2,(i//2)%2) for i in range(N))
        ix=struct.pack("<"+"H"*N,*range(N))
        channels=[dict(stream=0,offset=0,format=0,dimension=0) for _ in range(5)]
        channels[0]["dimension"]=3;channels[4].update(offset=12,dimension=2)
        tree=dict(m_IsReadable=False,m_IndexFormat=0,m_IndexBuffer=ix,
            m_VertexData=dict(m_DataSize=b"",m_VertexCount=N,m_Channels=channels),
            m_StreamData=dict(offset=16,size=len(raw),path="authored-resource"),
            m_SubMeshes=[dict(firstByte=0,indexCount=N,topology=0,baseVertex=0,firstVertex=0,vertexCount=N)])
        o=serialized_observation(tree,lambda p,off,size:raw)
        self.assertTrue(o["authored_large_serialized_exact"]);self.assertTrue(o["authored_large_streamed"])
        tree["m_VertexData"]["m_DataSize"]=raw;tree["m_StreamData"]=dict(offset=0,size=0,path="")
        o=serialized_observation(tree,lambda *x:None)
        self.assertTrue(o["authored_large_serialized_exact"]);self.assertFalse(o["authored_large_streamed"])

    def test_range_status_is_not_gpu_admission(self):
        from tools.white_mesh_batch.wm01_authored_stream_control import range_observation
        vertex=b"abcd"*2048;index=b"efgh"*1024
        raw=b"".join(struct.pack("<I",0x12345678^i) for i in range(len(vertex)//4))
        rows=[]
        for label,data in (("vertex",vertex),("index",index),("raw_control",raw)):
            trials=[]
            for name,offset,size in (("head4",0,4),("head4096",0,4096),("tail4",len(data)-4,4),("full",0,len(data))):
                bad=label=="vertex" and name=="full"
                trials.append(dict(label=name,offset=offset,bytes=size,status_observed=True,done=True,has_error=bad,phase="status" if bad else "complete",read_bytes=0 if bad else size,sha256=None if bad else hashlib.sha256(data[offset:offset+size]).hexdigest()))
            rows.append(dict(label=label,extent=len(data),released=True,trials=trials))
        def verify():return range_observation(dict(authored_loaded_mesh_json=json.dumps(dict(stream_range_json=json.dumps(dict(buffers=rows))))),vertex,index)
        o=verify();self.assertTrue(o["authored_large_range_measurement_complete"])
        self.assertFalse(o["authored_large_range_rows"][0]["trials"][3]["bytes_exact"])
        self.assertTrue(o["authored_large_range_rows"][2]["trials"][3]["bytes_exact"])
        rows[0]["trials"][3]["status_observed"]=False
        self.assertFalse(verify()["authored_large_range_measurement_complete"])

    def test_stream_warmup_visible_requires_private_bytes_and_repeat(self):
        from tools.white_mesh_batch.wm01_authored_stream_control import warmup_observation
        from pathlib import Path
        import tempfile
        black=bytes((0,0,0,255))*(256*64);draw=bytes((255,0,0,255))+black[4:]
        frames=[black,draw,draw,black]
        q=dict(phase="complete",bindings_exact=True,restored=True,targets_released=True,
               frames=[dict(label=k,bytes=len(f),sha256=hashlib.sha256(f).hexdigest(),nonblack=0 if f==black else 1) for k,f in zip(("empty0","draw","repeat","empty1"),frames)])
        r=dict(authored_loaded_mesh_json=json.dumps(dict(stream_warmup_json=json.dumps(q))))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"capture";p.write_bytes(b"".join(frames))
            self.assertTrue(warmup_observation(r,p)["authored_large_warmup_visible"])
            p.write_bytes(black*4)
            self.assertFalse(warmup_observation(r,p)["authored_large_warmup_visible"])
            self.assertFalse(warmup_observation(r,p)["original_renderer_draw_verified"])
