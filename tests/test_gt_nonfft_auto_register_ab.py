import unittest
from scripts.gt_nonfft_auto_register_ab import strip_registers,summarize
D=[(0,0,0,1),(2,0,0,1),(3,0,1,1),(4,0,0,1)]
S=b"cbuffer cb : register(b0)\n{\nfloat4 f;\n};\nTexture2D<float4> tex : register(t1);\nRWTexture2D<float4> outTex : register(u2);\nSamplerState samplertex : register(s3);\nfloat x=12;\n"
def diag(exact=False,mask=0):
    return dict(apiState=3,errors=int(bool(mask)),warnings=0,other=0,errorMask=mask,workgroupExact=exact)
class Controls(unittest.TestCase):
    def test_only_annotations_removed(self):
        revised,n=strip_registers(S,D)
        expected=S
        for x in (b" : register(b0)",b" : register(t1)",b" : register(u2)",b" : register(s3)"):expected=expected.replace(x,b"")
        self.assertEqual(revised,expected);self.assertEqual(n,[1,0,1,1,1])
    def test_wrong_namespace(self):
        with self.assertRaises(ValueError):strip_registers(S.replace(b"register(t1)",b"register(u1)"),D)
    def test_missing(self):
        with self.assertRaises(ValueError):strip_registers(S.replace(b" : register(s3)",b""),D)
    def test_comment(self):
        with self.assertRaises(ValueError):strip_registers(S.replace(b"SamplerState",b"// SamplerState"),D)
    def test_non_annotation(self):
        with self.assertRaises(ValueError):strip_registers(S.replace(b" : register(s3)",b" = register(s3)"),D)
    def test_unexpected_suffix(self):
        with self.assertRaises(ValueError):strip_registers(S.replace(b"register(s3);",b"register(s3) + 1;"),D)
    def test_partition(self):
        d=dict(runId="r",positive=diag(True),negative=diag(False,1),registerGlobal=diag(True),registerLocal=diag(True),
            rows=[diag(True),diag(True),diag(False,2),diag(True),diag(False,2),diag(False,2)])
        r=summarize(d,[1,0,1,1],"r")
        self.assertEqual(r["automatic_exact"],2)
        self.assertEqual(r["variant_order"],["global_register_map","automatic_no_annotations"])
        self.assertTrue(r["synthetic_register_pair_exact"])
