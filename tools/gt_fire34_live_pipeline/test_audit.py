import copy,unittest
from tools.gt_fire34_live_pipeline.audit import check_layout,layout_signature,compare_programs,NAMES,STIM

def fixture():
    return dict(schema=1,marker="base",kind="draw_indexed",count=6,instances=1,complete=True,
                dynamic_vertex=False,vertex_entry="main",fragment_entry="main",bindings=[[0,24,0]],
                attributes=[[0,0,109,0],[1,0,103,16]],bound=[[0,0]])

class LivePipeline(unittest.TestCase):
    def test_known_layout(self):
        row=check_layout(fixture())
        self.assertEqual(row["attributes"][1],(0,103,16))
        self.assertEqual(row["bindings"][0],(24,0))
        self.assertEqual(len(NAMES)*len(STIM)+2,50)
    def test_reject_dynamic_or_incomplete(self):
        for key,value in (("dynamic_vertex",True),("complete",False)):
            row=fixture();row[key]=value
            with self.assertRaisesRegex(ValueError,"capture_record"):check_layout(row)
    def test_reject_non_direct_or_instanced(self):
        for key,value in (("kind","draw_indirect"),("instances",2)):
            row=fixture();row[key]=value
            with self.assertRaisesRegex(ValueError,"capture_direct_draw"):check_layout(row)
    def test_reject_unbound_and_duplicate(self):
        row=fixture();row["attributes"][1][1]=1
        with self.assertRaisesRegex(ValueError,"capture_unbound_attribute"):check_layout(row)
        row=fixture();row["attributes"].append(row["attributes"][0])
        with self.assertRaisesRegex(ValueError,"capture_duplicate_layout"):check_layout(row)
    def test_compare_module_and_layout_independently(self):
        a=dict(layout=check_layout(fixture()),vertex=dict(raw="v",canonical="v"),
               fragment=dict(raw="f",canonical="f"))
        b=copy.deepcopy(a);b["fragment"]["raw"]="different"
        self.assertFalse(compare_programs(a,b)["fragment_raw_equal"])
        self.assertTrue(compare_programs(a,b)["fragment_canonical_equal"])
        b["layout"]["attributes"][1]=(0,103,12)
        self.assertFalse(compare_programs(a,b)["vertex_layout_equal"])
        self.assertTrue(compare_programs(a,b)["vertex_raw_equal"])
    def test_bound_offset_not_used_as_cross_allocation_identity(self):
        a=dict(layout=check_layout(fixture()));b=copy.deepcopy(a);b["layout"]["bound"][0]=(64,)
        self.assertEqual(layout_signature(a),layout_signature(b))
if __name__=="__main__":unittest.main()
