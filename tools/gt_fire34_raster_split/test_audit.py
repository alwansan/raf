import unittest
from tools.gt_fire34_raster_split.audit import constant_fragment,neutral_state,frames,evaluate,CONSTANT
def sample(color=None,neutral=False):
    b=[0.,0.,0.,.375]*1024;g=[.5,.5,.5,.375]*1024;c=b[:];c[0]=.5
    if color is not None:
        b[:4]=color;g[:4]=color if neutral else [color[0]+.5,color[1]+.5,color[2]+.5,.375]
    return dict(black=b,gray=g,repeat=b[:],control=c)
class Split(unittest.TestCase):
    def test_fragment_only(self):
        route="#if defined(SHADER_STAGE_VERTEX)\nvertex\n#elif defined(SHADER_STAGE_FRAGMENT)\nfrag\n#else\n#error Unsupported_stage\n#endif\n"
        text=route+route
        self.assertEqual(constant_fragment(text).count("vertex"),2)
        with self.assertRaises(ValueError):constant_fragment(route)
    def test_state_only(self):
        state="Tags { }\nBlend SrcAlpha One, One One\nBlendOp Add, Add\nColorMask RGB\nCull Back\nZWrite Off\nZClip On"
        out=neutral_state("header\n"+state+"\nHLSLPROGRAM",state)
        self.assertIn("ZClip On",out);self.assertIn("Cull Off",out);self.assertIn("ColorMask RGBA",out)
        with self.assertRaises(ValueError):neutral_state(state+state,state)
    def test_neutral_exact_constant(self):
        self.assertEqual(frames(sample(list(CONSTANT),True),neutral=True,constant=True)["overwritten_rgba_pixels"],1)
    def test_neutral_zero_output_is_write(self):
        self.assertEqual(frames(sample([0.,0.,0.,0.],True),neutral=True)["overwritten_rgba_pixels"],1)
    def test_wrong_constant_and_dependency_rejected(self):
        with self.assertRaisesRegex(ValueError,"constant_color_drift"):frames(sample([0.,0.,0.,0.],True),neutral=True,constant=True)
        with self.assertRaisesRegex(ValueError,"neutral_background_dependency"):frames(sample([.25,.25,.25,.375]),neutral=True)
    def test_classification_and_rollback(self):
        data={n:sample() for n in ("baseline","corrected","fixed_constant","neutral_constant","neutral_original","rollback")}
        self.assertEqual(evaluate(data)["classification"],"NO_RASTER_COVERAGE_WITH_NEUTRAL_CONSTANT")
        data["neutral_constant"]=sample(list(CONSTANT),True)
        self.assertEqual(evaluate(data)["classification"],"NEUTRAL_STATE_RECOVERS_CONSTANT_COVERAGE")
        data["fixed_constant"]=sample([.25,.25,.25,.375])
        self.assertEqual(evaluate(data)["classification"],"CONSTANT_RASTER_COVERAGE_BUT_ORIGINAL_FRAGMENT_NO_WRITE")
        data["neutral_original"]=sample([0.,0.,0.,0.],True)
        self.assertEqual(evaluate(data)["classification"],"ORIGINAL_FRAGMENT_WRITES_NO_POSITIVE_ALPHA")
        data["rollback"]=sample([.1,.1,.1,.375])
        with self.assertRaisesRegex(ValueError,"rollback_drift"):evaluate(data)
if __name__=="__main__":unittest.main()
