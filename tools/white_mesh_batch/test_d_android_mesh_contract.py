import unittest,copy
from tools.white_mesh_batch.d_android_mesh_contract import select_cases,descriptor
def geo():
    return dict(vertex_count=3,vertex_buffer=(60,"a"*64),index_buffer=(6,"b"*64),index_format=0,
        vertex_channels=((0,0,0,3),(0,12,0,2),(0,0,0,0)),submesh_ranges=((0,3,0,0,0,3),))
def cases():
    mats=[("owner",i) for i in range(1,6)]
    rows=[dict(material=m,mesh=("mesh",i+1),material_refs=[m],material_slot=0) for i,m in enumerate(mats)]
    rows[2]["material_refs"]=[("other",8),mats[2],("other",9)];rows[2]["material_slot"]=1
    return mats,rows
class MeshContract(unittest.TestCase):
    def test_exact_descriptor(self):
        g=geo();q=descriptor(g,copy.deepcopy(g),[("owner",1)],[["owner",1]],0)
        self.assertEqual(q["vertex_stride"],20)
        self.assertEqual(q["attributes"],[dict(attribute=0,stream=0,offset=0,format=0,dimension=3),dict(attribute=1,stream=0,offset=12,format=0,dimension=2)])
        self.assertEqual(q["submeshes"],[dict(index_start=0,index_count=3,topology=0,base_vertex=0,first_vertex=0,vertex_count=3)])
    def test_geometry_drift_rejected(self):
        for k,v in (("vertex_buffer",(60,"c"*64)),("submesh_ranges",((0,3,0,1,0,3),)),("vertex_channels",((0,0,0,3),))):
            g=geo();e=dict(g);e[k]=v
            with self.assertRaisesRegex(ValueError,"mesh_descriptor_drift"):descriptor(g,e,[("o",1)],[("o",1)],0)
    def test_channel_overlap_bounds_and_stream_rejected(self):
        for channels in (((0,0,0,3),(0,8,0,2)),((0,0,0,3),(0,16,0,2)),((1,0,0,3),),((0,0,0,5),)):
            g=geo();g["vertex_channels"]=channels
            with self.assertRaises(ValueError):descriptor(g,g,[("o",1)],[("o",1)],0)
    def test_submesh_or_material_scope_rejected(self):
        g=geo()
        with self.assertRaises(ValueError):descriptor(g,g,[("o",1)],[("o",2)],0)
        g["submesh_ranges"]=((2,3,0,0,0,3),)
        with self.assertRaises(ValueError):descriptor(g,g,[("o",1)],[("o",1)],0)
    def test_select_preserves_bundle_ordinals(self):
        m,q=cases()
        self.assertEqual([x["material_ordinal"] for x in select_cases(m[::-1],q[::-1])],[0,1,3,4])
        q[1]["material"]=q[0]["material"];q[1]["material_refs"]=[q[0]["material"]]
        with self.assertRaises(ValueError):select_cases(m,q)
    def test_deferred_order_and_duplicate_identity_rejected(self):
        m,q=cases();q[2]["material_refs"][0]=list(m[2])
        with self.assertRaises(ValueError):select_cases(m,q)
        m,q=cases();q[0]["mesh"]=("mesh",True)
        with self.assertRaises(ValueError):select_cases(m,q)
