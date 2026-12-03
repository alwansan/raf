"""Source-free admission controls for the Unity receipt."""
import unittest
from tools.white_mesh_batch import android_texture_import as r

class Controls(unittest.TestCase):
    def fixture(self):
        rows=[dict(index=i,class_id=28 if i<283 else 187,width=4,height=4,depth=1 if i<283 else 2,mips=3) for i in range(288)]
        obs=[dict(index=x["index"],width=x["width"],height=x["height"],depth=x["depth"],mips=x["mips"],
                  format=12,identity_exact=True,class_exact=True,importer_exact=True,png_bytes_exact=True,meta_bytes_exact=True) for x in rows]
        return dict(schema=1,run_id="authored",entries=rows),dict(schema=1,run_id="authored",android_target=True,
                     private_guard=True,vulkan_only=True,phase="complete",rows=obs)
    def test_all_imported(self):
        a,b=self.fixture();out={};r.summarize(a,b,out)
        self.assertEqual(out["imported_identity_exact"],288)
        self.assertEqual(out["imported_class_geometry_exact"],{"28":283,"187":5})
    def test_missing_row_rejected(self):
        a,b=self.fixture();b["rows"].pop()
        with self.assertRaisesRegex(ValueError,"import_receipt_population"):r.summarize(a,b,{})
    def test_wrong_identity_rejected(self):
        a,b=self.fixture();b["rows"][0]["identity_exact"]=False
        with self.assertRaisesRegex(ValueError,"import_identity_or_geometry"):r.summarize(a,b,{})
    def test_wrong_array_depth_rejected(self):
        a,b=self.fixture();b["rows"][-1]["depth"]=1
        with self.assertRaisesRegex(ValueError,"import_identity_or_geometry"):r.summarize(a,b,{})
    def test_mip_count_observed_not_inferred(self):
        a,b=self.fixture();b["rows"][0]["mips"]=1;out={};r.summarize(a,b,out)
        self.assertEqual(out["source_mip_count_equal_by_class"]["28"],282)
    def test_wrong_target_rejected(self):
        a,b=self.fixture();b["android_target"]=False
        with self.assertRaisesRegex(ValueError,"import_editor_environment"):r.summarize(a,b,{})
    def test_safe_relative(self):
        self.assertTrue(r.safe_rel("Assets/Textures/original.png"))
        for p in ("Assets/../x.png","Assets/x\\y.png","/Assets/x.png","Assets/x.mat"):
            self.assertFalse(r.safe_rel(p))
if __name__=="__main__":unittest.main()
