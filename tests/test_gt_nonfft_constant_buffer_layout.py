import unittest
from scripts.gt_nonfft_constant_buffer_layout import signature,layout_category,size_category,member_category

def fixture():
    return {"ubos":[{"type":"_1","name":"CB","block_size":64,"set":0,"binding":0}],
        "types":{"_1":{"name":"CB","members":[{"name":"m","type":"mat4","offset":0,"matrix_stride":16}]}}}
class Controls(unittest.TestCase):
    def test_id_and_name_independent(self):
        a=fixture();b=fixture();b["ubos"][0]["type"]="_9";b["types"]["_9"]=b["types"].pop("_1");b["types"]["_9"]["members"][0]["name"]="new"
        self.assertEqual(layout_category(signature(a,0),signature(b,0)),0)
    def test_size_drift(self):
        a=fixture();b=fixture();b["ubos"][0]["block_size"]=80
        self.assertEqual(layout_category(signature(a,0),signature(b,0)),1)
    def test_matrix_major_drift(self):
        a=fixture();b=fixture();b["types"]["_1"]["members"][0]["row_major"]=True
        self.assertEqual(layout_category(signature(a,0),signature(b,0)),2)
    def test_both_drift(self):
        a=fixture();b=fixture();b["ubos"][0]["block_size"]=80;b["types"]["_1"]["members"][0]["offset"]=16
        self.assertEqual(layout_category(signature(a,0),signature(b,0)),3)
    def test_missing_stride_is_unsupported(self):
        a=fixture();b=fixture();del b["types"]["_1"]["members"][0]["matrix_stride"]
        self.assertEqual(layout_category(signature(a,0),signature(b,0)),4)
    def test_unknown_decoration_is_unsupported(self):
        a=fixture();b=fixture();b["types"]["_1"]["members"][0]["unknown_layout"]=True
        self.assertEqual(layout_category(signature(a,0),signature(b,0)),4)
    def test_array_stride_drift(self):
        a=fixture();b=fixture()
        for j,n in ((a,16),(b,32)):
            j["types"]["_1"]["members"]=[{"type":"vec4","offset":0,"array":[2],"array_size_is_literal":[True],"array_stride":n}]
        self.assertEqual(layout_category(signature(a,0),signature(b,0)),2)
    def test_size_categories(self):
        self.assertEqual([size_category(row,"size",a,b) for row,a,b in [({},16,16),({"size":True},16,16),({"size":16},None,16),({"size":16},16,16),({"size":16},16,32),({"size":16},32,16),({"size":16},32,32)]],list(range(7)))
    def test_member_categories(self):
        self.assertEqual([member_category(x,"params") for x in ({},{"params":[3]},{"params":[]},{"params":[{}]})],list(range(4)))
