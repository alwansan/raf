import unittest
from tools.gt_fire34_fragment_inputs.audit import patch_fragments,MARKERS,evaluate,FM,END
def frame(color=None):
    b=[0.,0.,0.,.375]*1024;g=[.5,.5,.5,.375]*1024;c=b[:];c[0]=.5
    if color is not None:b[:4]=color;g[:4]=color
    return dict(black=b,gray=g,repeat=b[:],control=c)
def trial():
    m=dict(runId="test",baselineSha="fixture",active=False,
           inputs=dict(color=dict(width=4,usedMask=15),texcoord=dict(width=2,usedMask=3)),
           arms=[dict(name=n,sha="fixture") for n in ("neutral_original","route","color","texcoord")])
    a={"baseline":frame(),"rollback":frame(),"route-white":frame(list(MARKERS[False]))}
    for s in ("white","alpha","uv"):
        a["neutral_original-"+s]=frame([.25,.5,.75,0.])
        a["color-"+s]=frame([1.,1.,1.,.25 if s=="alpha" else 1.])
        a["texcoord-"+s]=frame([.1,.2,0.,0.] if s!="uv" else [.25,.75,0.,0.])
    return m,a
class InputProbe(unittest.TestCase):
    def test_exact_fragment_swap(self):
        text="v1"+FM+"old1"+END+"v0"+FM+"old0"+END
        self.assertEqual(patch_fragments(text,{True:"old1",False:"old0"},{True:"new1",False:"new0"}),text.replace("old1","new1").replace("old0","new0"))
        with self.assertRaises(ValueError):patch_fragments(text,{True:"bad",False:"old0"},{True:"new1",False:"new0"})
    def test_stimulus_observation(self):
        m,a=trial();q=evaluate(m,a)
        self.assertEqual(q["input_observations"]["color"]["alpha_stimulus_changed_used_pixels"],1)
        self.assertEqual(q["input_observations"]["texcoord"]["uv_stimulus_changed_used_pixels"],1)
        self.assertEqual(q["input_observations"]["texcoord"]["alpha_stimulus_changed_used_pixels"],0)
        self.assertEqual(q["original_neutral_alpha"]["white"]["near_zero_alpha"],1)
    def test_marker_rejected(self):
        m,a=trial();a["route-white"]=frame(list(MARKERS[True]))
        with self.assertRaisesRegex(ValueError,"saved_route_marker_mismatch"):evaluate(m,a)
    def test_coverage_rejected(self):
        m,a=trial();a["texcoord-uv"]=frame()
        with self.assertRaisesRegex(ValueError,"probe_no_coverage"):evaluate(m,a)
    def test_padding_rejected(self):
        m,a=trial();a["texcoord-uv"]=frame([.1,.2,.3,0.])
        with self.assertRaisesRegex(ValueError,"probe_padding"):evaluate(m,a)
    def test_rollback_rejected(self):
        m,a=trial();a["rollback"]=frame([.1,.2,0.,.375])
        with self.assertRaisesRegex(ValueError,"rollback_drift"):evaluate(m,a)
if __name__=="__main__":unittest.main()
