import unittest
from tools.white_mesh_batch import active_scene_native_mip as r
class Controls(unittest.TestCase):
    def test_history(self):r.history()
    def test_full_level_population_and_oracle(self):
        x=dict(label="t",raw_sha256="a",mips=1,srgb=False,levels=[dict(level=0,width=1,height=1,points=[dict(x=0,y=0)],expected=[255,0,0,255])])
        y=dict(label="t",raw_sha256="a",levels=[dict(level=0,width=1,height=1,samples=[1,0,0,1])])
        self.assertEqual(r.compare(x,y,False),(1,0))
        y["levels"][0]["samples"][0]=0;self.assertEqual(r.compare(x,y,False),(1,1))
        with self.assertRaisesRegex(ValueError,"native_D_asset_identity"):r.compare(x,dict(y,raw_sha256="b"),False)
    def test_native_identity_guard(self):
        x=dict(label="t",raw_sha256="a");y=dict(x,persistent_exact=True,geometry_exact=True,sampler_exact=False,raw_exact=True,deleted_exact=True)
        with self.assertRaisesRegex(ValueError,"native_D_asset_identity"):r.compare(x,y,True)
    def test_cached_deleted_path_not_unexpected(self):
        x=dict(label="t",raw_sha256="a",mips=1,srgb=False,levels=[dict(level=0,width=1,height=1,points=[dict(x=0,y=0)],expected=[255,0,0,255])])
        y=dict(label="t",raw_sha256="a",levels=[dict(level=0,width=1,height=1,samples=[1,0,0,1])],persistent_exact=True,geometry_exact=True,sampler_exact=True,raw_exact=True,deleted_exact=True,deleted_guid_lookup="cached_deleted_path")
        self.assertEqual(r.compare(x,y,True),(1,0))
        y["deleted_guid_lookup"]="unexpected_path"
        with self.assertRaisesRegex(ValueError,"native_D_asset_identity"):r.compare(x,y,True)
    def test_partial_progress_is_not_full_pass(self):
        cfg={"items":[{"format":10},{"format":12}]}
        v=r.progress_summary(cfg,[dict(index=0,format=10,phase="verify_deleted",completed=False,cleanup_exact=True,deleted_guid_lookup="unexpected_path")])
        self.assertEqual(v["native_completed"],0);self.assertEqual(v["native_failure_phase_counts"],{"verify_deleted":1})
        self.assertEqual(v["native_deleted_guid_lookup_counts"],{"unexpected_path":1})
if __name__=="__main__":unittest.main()
