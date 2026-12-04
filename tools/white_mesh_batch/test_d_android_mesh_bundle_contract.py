import unittest,copy,hashlib
from tools.white_mesh_batch.d_android_mesh_bundle_contract import observe,exact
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
