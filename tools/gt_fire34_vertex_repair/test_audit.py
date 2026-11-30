import copy,unittest
from tools.gt_fire34_vertex_repair.audit import patch_vertex,patch_candidate,compare_arms
from tools.gt_fire34_vertex_abi.audit import fields
def inputs():
    src="struct SPIRV_Cross_Input { float4 v0 : TEXCOORD0; float4 v1 : TEXCOORD1; float2 v2 : TEXCOORD2; };\n// other TEXCOORD0 unchanged\n"
    rows=[dict(semantic=s,index=0,system=0,type=3,register=i,mask=mask,used=mask) for i,(s,mask) in enumerate((("POSITION",15),("COLOR",15),("TEXCOORD",3)))]
    refl={"inputs":[dict(name="v"+str(i),location=i,type=t) for i,t in enumerate(("vec4","vec4","vec2"))]}
    return src,rows,refl
def frames(n=0):
    black=[0.,0.,0.,.375]*1024;gray=[.5,.5,.5,.375]*1024;control=black[:];control[0]=.8
    for i in range(n):black[4*i]=.25;gray[4*i]=.75
    return dict(black=black,gray=gray,repeat=black[:],control=control)
class Repair(unittest.TestCase):
    def test_exact_semantic_only(self):
        src,rows,refl=inputs()
        x=patch_vertex(rows,refl,src,fields(src))
        self.assertIn("v0 : POSITION;",x);self.assertIn("v1 : COLOR;",x);self.assertIn("v2 : TEXCOORD0;",x)
        self.assertTrue(x.endswith("// other TEXCOORD0 unchanged\n"))
    def test_unjoined_rejected(self):
        src,rows,refl=inputs();refl["inputs"][0]["name"]="bad"
        with self.assertRaises(ValueError):patch_vertex(rows,refl,src,fields(src))
    def test_type_drift_rejected(self):
        src,rows,refl=inputs();refl["inputs"][2]["type"]="vec4"
        with self.assertRaises(ValueError):patch_vertex(rows,refl,src,fields(src))
    def test_envelope_exact(self):
        v="#if defined(SHADER_STAGE_VERTEX)\n";f="\n#elif defined(SHADER_STAGE_FRAGMENT)\n"
        s="HLSLPROGRAM\n#if defined(K)\n"+v+"old1"+f+"frag1\n#endif\n#else\n"+v+"old0"+f+"frag0\n#endif\n#endif\nENDHLSL"
        q,_,_=patch_candidate(s,"K",{True:("old1","new1"),False:("old0","new0")})
        self.assertEqual(q,s.replace("old1","new1").replace("old0","new0"))
        with self.assertRaises(ValueError):patch_candidate(s,"K",{True:("wrong","new1"),False:("old0","new0")})
    def test_positive_and_zero_observations(self):
        r=compare_arms(dict(baseline=frames(),corrected=frames(3),rollback=frames()))
        self.assertTrue(r["limited_zero_rgb_recovery_observed"]);self.assertEqual(r["corrected_vs_baseline_rgb_changed"],3)
        self.assertFalse(compare_arms(dict(baseline=frames(),corrected=frames(),rollback=frames()))["limited_zero_rgb_recovery_observed"])
    def test_rollback_and_mask_rejected(self):
        with self.assertRaisesRegex(ValueError,"rollback_pixel_drift"):compare_arms(dict(baseline=frames(),corrected=frames(3),rollback=frames(1)))
        x=frames(3);x["black"][3]=0.
        with self.assertRaisesRegex(ValueError,"original_rgb_mask"):compare_arms(dict(baseline=frames(),corrected=x,rollback=frames()))
    def test_repeat_and_canary_rejected(self):
        x=frames(3);x["repeat"][0]=0.
        with self.assertRaisesRegex(ValueError,"repeat_drift"):compare_arms(dict(baseline=frames(),corrected=x,rollback=frames()))
        x=frames(3);x["control"][0]=.6
        with self.assertRaisesRegex(ValueError,"canary_drift"):compare_arms(dict(baseline=frames(),corrected=x,rollback=frames()))
if __name__=="__main__":unittest.main()
