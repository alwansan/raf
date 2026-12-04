import unittest
from tools.white_mesh_batch.d_multi_dependency import partition,slot_status
class Multi(unittest.TestCase):
    def test_unique_unrelated_edges(self):
        rows=[dict(material=["a",i],material_refs=[["a",i]],material_slot=0) for i in range(5)]
        rows[0]["material_refs"]=[["x",1],["a",0],["y",2]];rows[0]["material_slot"]=1
        q,refs,slot=partition(rows,{("a",i) for i in range(5)})
        self.assertEqual((refs[slot],len(refs)),(("a",0),3))
        rows[0]["material_refs"][2]=["a",1]
        with self.assertRaisesRegex(ValueError,"multi_population"):partition(rows,{("a",i) for i in range(5)})
    def test_null_missing_and_uv_not_conflated(self):
        uv=(1.,1.,0.,0.);zero=(0,"0"*32,0)
        self.assertEqual(slot_status(((0,0),uv),(zero,uv)),"null_exact")
        self.assertEqual(slot_status(((1,3),uv),(zero,uv)),"nonnull_export_missing")
        self.assertEqual(slot_status(((0,0),uv),(zero,(1.,1.,1.,0.))),"uv_drift")
        self.assertEqual(slot_status(((1,3),uv),((2800000,"a"*32,3),uv)),"nonnull_candidate")
