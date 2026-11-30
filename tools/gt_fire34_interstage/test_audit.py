import struct,unittest
from tools.gt_fire34_interstage.audit import output_signature,output_fields,compare_link,make_probe
from tools.gt_fire34_vertex_abi.audit import fields
def dxbc(mask=15):
    data=struct.pack("<II",1,8)+struct.pack("<5I",32,0,0,3,1)+bytes((mask,0,0,0))+b"COLOR\0"
    chunk=b"OSGN"+struct.pack("<I",len(data))+data
    return b"DXBC"+bytes(20)+struct.pack("<III",36+len(chunk),1,36)+chunk
def fixture():
    v=output_signature(dxbc())
    f=[dict(semantic="COLOR",index=0,system=0,type=3,register=2,mask=15,used=8)]
    vref={"outputs":[dict(name="o1",location=1,type="vec4")]}
    fref={"inputs":[dict(name="v2",location=2,type="vec4")]}
    vs="struct SPIRV_Cross_Output { float4 o1 : TEXCOORD1; };"
    fs="struct SPIRV_Cross_Input { float4 v2 : TEXCOORD2; };"
    return v,f,vref,fref,output_fields(vs),fields(fs),fs
class Interstage(unittest.TestCase):
    def test_output_sig(self):
        v=output_signature(dxbc());self.assertEqual(v[0]["semantic"],"COLOR")
        self.assertEqual(v[0]["register"],1);self.assertEqual(v[0]["mask"],15)
        with self.assertRaises(ValueError):output_signature(dxbc(0))
    def test_join_and_probe(self):
        v,f,vr,fr,vf,ff,fs=fixture()
        q,probes=compare_link(v,f,vr,fr,vf,ff)
        self.assertEqual(q["source_semantic_link_rows"],1)
        self.assertEqual(q["generated_semantic_drift_rows"],1)
        self.assertEqual(q["direct_register_drift_rows"],1)
        self.assertEqual(probes[0]["used"],8)
        self.assertIn("return stage_input.v2;",make_probe(fs,probes[0]))
    def test_no_register_guess(self):
        v,f,vr,fr,vf,ff,_=fixture();fr["inputs"][0]["name"]="other"
        q,probes=compare_link(v,f,vr,fr,vf,ff)
        self.assertEqual(q["interstage_reflection_unjoined_rows"],1);self.assertEqual(probes,[])
    def test_source_mask_mismatch(self):
        v,f,vr,fr,vf,ff,_=fixture();v[0]["mask"]=7
        q,probes=compare_link(v,f,vr,fr,vf,ff)
        self.assertEqual(q["source_type_or_mask_mismatch_rows"],1);self.assertEqual(probes,[])
    def test_source_semantic_mismatch(self):
        v,f,vr,fr,vf,ff,_=fixture();v[0]["semantic"]="TEXCOORD"
        q,probes=compare_link(v,f,vr,fr,vf,ff)
        self.assertEqual(q["source_semantic_unmatched_rows"],1);self.assertEqual(probes,[])
    def test_reflection_type_rejected(self):
        v,f,vr,fr,vf,ff,_=fixture();fr["inputs"][0]["type"]="vec2"
        with self.assertRaisesRegex(ValueError,"reflection_type_mismatch"):compare_link(v,f,vr,fr,vf,ff)
if __name__=="__main__":unittest.main()
