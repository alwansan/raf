import unittest
from scripts.gt_nonfft_original_register_ab import rewrite,summarize,check_metrics

D=[(0,0,0,1),(2,0,0,1),(3,0,1,1),(4,0,0,1)]
S=b"cbuffer cb : register(b0) {float4 f;};\nTexture2D<float4> tex : register(t1);\nRWTexture2D<float4> outTex : register(u2);\nSamplerState samplertex : register(s3);\nfloat x=12;\n"
def diag(exact=False,mask=0,state=3):
    return dict(apiState=state,errors=int(bool(mask)),warnings=0,other=0,errorMask=mask,workgroupExact=exact)
def detail():
    return dict(runId="r",positive=diag(True),negative=diag(False,1),registerGlobal=diag(True),registerLocal=diag(True),
        rows=[diag(True),diag(True),diag(False,2),diag(True),diag(False,2),diag(False,2)])
class Controls(unittest.TestCase):
    def test_restore_and_keep_other_numbers(self):
        b,t,c=rewrite(S,D)
        self.assertEqual(b,S.replace(b"register(t1)",b"register(t0)").replace(b"register(u2)",b"register(u1)").replace(b"register(s3)",b"register(s0)"))
        self.assertEqual(t,[1,0,1,1,1]);self.assertEqual(c,[0,0,1,1,1])
    def test_wrong_namespace(self):
        with self.assertRaises(ValueError):rewrite(S.replace(b"register(t1)",b"register(u1)"),D)
    def test_duplicate_annotation(self):
        with self.assertRaises(ValueError):rewrite(S+b"register(t1)",D)
    def test_missing_annotation(self):
        with self.assertRaises(ValueError):rewrite(S.replace(b"register(s3)",b"sampler"),D)
    def test_shared_t_namespace_collision(self):
        with self.assertRaises(ValueError):rewrite(b"register(t0) register(t1)",[(1,0,0,1),(2,0,0,1)])
    def test_partition(self):
        v=summarize(detail(),[1,0,1,1],"r")
        self.assertTrue(v["synthetic_register_pair_exact"]);self.assertEqual(v["original_indices_exact"],2)
    def test_control_failure_not_hidden(self):
        d=detail();d["registerLocal"]=diag(False,2)
        self.assertFalse(summarize(d,[1,0,1,1],"r")["synthetic_register_pair_exact"])
    def test_mismatch(self):
        with self.assertRaises(ValueError):summarize(detail(),[1,1,0,1],"r")
