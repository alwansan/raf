import struct,unittest
from tools.gt_fire34_vertex_abi.audit import input_signature,fields,compare
def fixture(name=b"POSITION",mask=15):
    body=struct.pack("<2I",1,8)+struct.pack("<5I",32,0,0,3,0)+bytes([mask,mask,0,0])+name+b"\0"
    size=36+8+len(body)
    return b"DXBC"+bytes(16)+struct.pack("<4I",1,size,1,36)+b"ISGN"+struct.pack("<I",len(body))+body
class VertexAbi(unittest.TestCase):
    def test_source_signature(self):
        self.assertEqual(input_signature(fixture())[0]["semantic"],"POSITION")
    def test_bad_mask(self):
        with self.assertRaises(ValueError):input_signature(fixture(mask=0))
    def test_name_bounds(self):
        with self.assertRaises(ValueError):input_signature(fixture(name=b""))
    def test_exact_name_and_location_required(self):
        rows=input_signature(fixture());f=fields("struct SPIRV_Cross_Input { float4 v0 : TEXCOORD0; };")
        a=compare(rows,{"inputs":[{"name":"v0","location":0}]},f,f)
        self.assertEqual(a["position_semantic_drift_rows"],1)
        b=compare(rows,{"inputs":[{"name":"unknown","location":0}]},f,f)
        self.assertEqual(b["packed_or_unjoined_used_rows"],1)
        self.assertNotIn("semantic_drift_rows",b)
    def test_exact_position_and_bridge_drift(self):
        rows=input_signature(fixture())
        a=fields("struct SPIRV_Cross_Input { float4 v0 : POSITION0; };")
        b=fields("struct SPIRV_Cross_Input { float4 v0 : TEXCOORD0; };")
        q=compare(rows,{"inputs":[{"name":"v0","location":0}]},a,a)
        self.assertEqual(q["exact_semantic_rows"],1)
        self.assertEqual(compare(rows,{"inputs":[{"name":"v0","location":0}]},a,b)["input_interface_unchanged_by_named_parameter_bridge"],0)
if __name__=="__main__":unittest.main()
