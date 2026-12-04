import struct,unittest
from tools.white_mesh_batch.wm01_direct_multi_unity_binding_calibration import history,authored_shader,encode,matches,sampled_pairs,calibrate,check_table
def desc(kind,typ,s,b,name=None):return dict(kind=kind,type=typ,set=s,binding=b,array=[],name=name)
class MultiUnityBindingCalibration(unittest.TestCase):
    def test_history(self):history()
    def test_authored_modes(self):
        for mode in ("dxc","default"):
            s=authored_shader(mode)
            self.assertEqual(s.count(b' ("Padding", Float)'),24)
            self.assertEqual(b"#pragma use_dxc vulkan" in s,mode=="dxc")
    def test_packing_hypotheses(self):
        self.assertEqual(encode("set16_binding",(3,7)),196615)
        self.assertEqual(matches([(196615,(3,7)),(65545,(1,9))]),["set16_binding"])
        self.assertEqual(matches([(7,(0,7))]),["binding","set8_binding","set16_binding","set24_binding"])
    def test_direct_sampled_edges(self):
        # Authored non-executable word stream testing only parser provenance.
        w=[0x07230203,0x10000,0,20,0,(4<<16)|71,1,34,2,(4<<16)|71,1,33,4,(4<<16)|71,2,34,2,(4<<16)|71,2,33,5,(4<<16)|61,3,4,1,(4<<16)|61,3,5,2,(5<<16)|86,6,7,4,5]
        self.assertEqual(sampled_pairs(struct.pack("<"+"I"*len(w),*w)),dict(pairs=[[[2,4],[2,5]]],unknown=0,total=1))
    def test_dimension_oracle_and_source_map(self):
        imgs=[desc("separate_images",t,2,b,n) for n,t,b in (("_Cal2D","texture2D",2),("_Cal3D","texture3D",4),("_CalCube","textureCube",6))]
        sams=[desc("separate_samplers","sampler",2,b) for b in (3,5,7)]
        mod=dict(descriptors=imgs+sams,sampled_pairs=dict(pairs=[[[2,b],[2,b+1]] for b in (2,4,6)],unknown=0,total=3))
        table={encode("set16_binding",(2,b)):(r["name"],encode("set16_binding",(2,b+1))) for r,b in zip(imgs,(2,4,6))}
        cal=calibrate([table],[mod])
        self.assertEqual(cal["image_candidates"],["set16_binding"])
        self.assertTrue(check_table(table,mod,mod,cal)["metadata_resource_map_verified"])
        bad=dict(mod,sampled_pairs=dict(pairs=[[[2,2],[2,5]],[[2,4],[2,3]],[[2,6],[2,7]]],unknown=0,total=3))
        self.assertFalse(check_table(table,bad,mod,cal)["metadata_resource_map_verified"])
