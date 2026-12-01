import unittest
from tools.gt_distinct_rank_android_bundle import audit as a
from scripts.gt_runtime_keyword_contract import strict_bundle_route_key

def rows():
    return [dict(passType=m,variants=[dict(keywords=[f"K{i}_{j}"]) for j in range(n)])
            for i,(m,n) in enumerate(zip(a.MODES,a.COUNTS))]
class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(a.history()["native_saved_clones_exact"],42)
    def test_route_population(self):self.assertEqual([len(k) for k in a.route_sets(rows())],list(a.COUNTS))
    def test_duplicate_route(self):
        r=rows();r[0]["variants"][1]=r[0]["variants"][0]
        with self.assertRaisesRegex(ValueError,"route_population"):a.route_sets(r)
    def test_synthetic_route(self):
        r=rows();r[0]["variants"][0]["keywords"]=["GT_ORIGINAL_921_X"]
        with self.assertRaisesRegex(ValueError,"route_population"):a.route_sets(r)
    def test_wrong_mode(self):
        r=rows();r[0]["passType"]="Normal"
        with self.assertRaisesRegex(ValueError,"route_population"):a.route_sets(r)
    def test_strict_route_no_projection(self):
        with self.assertRaisesRegex(ValueError,"unmapped_exact_keyword_set"):
            strict_bundle_route_key(["K","EXTRA"],{"m_KeywordIndices":[0,1]},{frozenset(["K"])})
    def test_receipt_commitment(self):
        inputs=(b"shader",b"engine",b"source",b"bundle")
        r=dict(receiptSchemaVersion=2,unityVersion="2021.3.45f2",checkpoint="verified",failureType="",
               runId="1-1",passCount=4,registeredRoutes=33,errors=0,androidVulkanOnly=True,privateBundleCompiled=True,
               bundleBytes=len(inputs[-1]))
        for k,v in zip(("candidateSha256","engineRouteManifestSha256","sourceManifestSha256","bundleSha256"),inputs):
            r[k]=a.digest(v)
        a.check_receipt(r,*inputs,"1-1")
        for i in range(4):
            changed=list(inputs);changed[i]+=b"x"
            with self.assertRaisesRegex(ValueError,"editor_byte_commitment"):a.check_receipt(r,*changed,"1-1")
        with self.assertRaisesRegex(ValueError,"editor_final_receipt"):a.check_receipt(r,*inputs,"2-1")
    def test_no_original_in_assets_before_guard(self):
        c=(a.HERE/"Rank2BundleShaderValidation.cs").read_text()
        self.assertLess(c.index("editor-output-private"),c.index("File.Copy("))
        self.assertIn("BuildTarget.Android",c)
        self.assertIn("collection.Contains(variantEntry)",c)
        self.assertIn("Rank2BundleInputChangedDuringBuild",c)
if __name__=="__main__":unittest.main()
