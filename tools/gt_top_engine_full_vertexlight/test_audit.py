import unittest
import numpy as np
from tools.gt_top_engine_full_vertexlight import audit

class FullVertex(unittest.TestCase):
    def fixture(self):
        clear=np.zeros((8,8,4),np.float32);clear[:]=(.17,.21,.38,.67)
        def image(c):
            a=clear.copy();a[1:7,1:7]=c;return a
        paired=[m for m in range(16) if not m&4];projection={m|4:m for m in paired}
        ids={m:(i+1,i+1,m) for i,m in enumerate(paired)}
        ids.update({m:(i+9,ids[b][1],m) for i,(m,b) in enumerate(projection.items())})
        rows={}
        for s in audit.SCENARIOS:
            active=s not in ("off","restored");m=4 if active else 0
            energy=(2.5 if s.endswith("_b") else 1.) if active else 0.
            normal=image((.3+.2*energy,.2,.4,1));full=image((.3+.2*energy+(.1*energy if s.startswith("pixel") else 0),.2,.4,1))
            marker=image((m,m,0,1));tag=image((*ids[m],1))
            rows[s]=[dict(clear=clear.copy(),marker=marker.copy(),envelope=marker.copy(),base=normal.copy(),
                **{"meter-normal":normal.copy(),"meter-tag":tag.copy()},swapped=image((.3,.2,.4,1)),
                full=full.copy(),noadd=normal.copy(),repeat=full.copy()) for _ in range(3)]
        admissions=[dict(mode=m,requested=n,admitted=n,rejected=0,duplicate=0,contained=n) for m,n in zip(audit.PASS_MODES,audit.COUNTS)]
        return rows,ids,projection,4,admissions
    def test_good(self):
        r=audit.summarize(*self.fixture());self.assertEqual(r["status"],audit.STATUS)
        self.assertTrue(r["full_forwardadd_contribution_observed"]);self.assertFalse(r["forwardadd_stage_identity_verified"])
        self.assertFalse(r["original_stage_sharing_verified"])
    def test_noadd_drift(self):
        f=self.fixture();f[0]["vertex_a"][0]["noadd"][2,2,0]+=.1
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_wrong_stage(self):
        f=self.fixture();f[0]["vertex_a"][0]["meter-tag"]=f[0]["off"][0]["meter-tag"]
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_marker_disagree(self):
        f=self.fixture();f[0]["pixel_a"][0]["envelope"]=f[0]["off"][0]["envelope"]
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_wrong_variant_admission(self):
        f=self.fixture();f[4][0].update(admitted=15,contained=15,rejected=1)
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_wrong_variant_conservation(self):
        f=self.fixture();f[4][0]["admitted"]=15
        with self.assertRaises(ValueError):audit.summarize(*f)
    def test_disabled_add_drift(self):
        f=self.fixture();r=f[0]["off"][0];r["full"][2,2,0]+=.1;r["repeat"]=r["full"].copy()
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_full_repeat_drift(self):
        f=self.fixture();f[0]["pixel_b"][0]["repeat"][2,2,0]+=.1
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_no_full_intensity(self):
        f=self.fixture();r=f[0]["pixel_b"][0];r["full"]=f[0]["pixel_a"][0]["full"].copy();r["repeat"]=r["full"].copy()
        self.assertNotEqual(audit.summarize(*f)["status"],audit.STATUS)
    def test_no_add_observation_is_not_failure(self):
        f=self.fixture()
        for rows in f[0].values():
            for r in rows:r["full"]=r["noadd"].copy();r["repeat"]=r["full"].copy()
        out=audit.summarize(*f);self.assertEqual(out["status"],audit.STATUS);self.assertFalse(out["full_forwardadd_contribution_observed"])
    def test_discard_only_unmapped(self):
        raw="original body\n#else\nreturn float4(-101,-102,-103,1);\n#endif"
        self.assertEqual(audit.discard_unmapped(raw),"original body\n#else\nclip(-1.0);return float4(0,0,0,0);\n#endif")
    def test_discard_missing_sentinel(self):
        with self.assertRaises(ValueError):audit.discard_unmapped("original body")

    def test_private_four_pass_import_contract(self):
        from pathlib import Path
        code=(Path(__file__).parent/"SelectedEngineRouteDraw.cs").read_text()
        self.assertIn('item.name=="noadd"?ImportFullNoAdd',code)
        self.assertIn("shader.passCount==4&&ShaderErrors(shader)==0",code)
        self.assertIn('Need(item.name=="noadd")',code)
        self.assertIn("fr.single_pass_imports==4&&fr.four_pass_imports==1",code)

if __name__=="__main__":unittest.main()
