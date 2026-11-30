import unittest
from tools.gt_fire34_reemit_unity.audit import evaluate,NAMES,STIM,PROPERTY_ARMS,require_candidate
from tools.gt_fire34_uniform_read.test_audit import trial,frame,SRC

def fixture():
    m,a,p=trial()
    m["arms"]=[dict(name=n,sha="fixture") for n in NAMES]
    for s in STIM:
        for kind,base in (("neutral","original"),("fixed","corrected")):
            a[kind+"_reemit-"+s]=a.pop(kind+"_inline-"+s)
            a.pop(kind+"_vector-"+s)
            a[kind+"_restored-"+s]=a[kind+"_"+base+"-"+s]
    p={n:[r.copy() for r in p["baseline"]] for n in PROPERTY_ARMS}
    return m,a,p

class ReemitUnity(unittest.TestCase):
    def test_exact_saved_candidate(self):
        original={False:SRC,True:SRC}
        candidate=SRC.replace("v=raft921_cb0_read(1u)","v=(raft921_cb0_read(1u))")
        self.assertEqual(require_candidate(False,original,False,SRC,candidate),candidate)
        with self.assertRaisesRegex(ValueError,"reemit_exact_saved_route"):
            require_candidate(False,original,True,SRC,candidate)
        with self.assertRaisesRegex(ValueError,"reemit_no_program_change"):
            require_candidate(False,original,False,SRC,SRC)
    def test_recovery_with_aba(self):
        m,a,p=fixture();q=evaluate(m,a,p)
        self.assertTrue(q["reemit_aba_pixel_parity"])
        self.assertTrue(q["reemit_positive_alpha_and_rgb_all_stimuli"])
        self.assertEqual(q["candidate_recovery"]["white"]["neutral_rgba_different_from_literal_pixels"],0)
    def test_no_recovery_is_observation_not_success_claim(self):
        m,a,p=fixture()
        for s in STIM:
            a["neutral_reemit-"+s]=a["neutral_original-"+s]
            a["fixed_reemit-"+s]=a["fixed_corrected-"+s]
        self.assertFalse(evaluate(m,a,p)["reemit_positive_alpha_and_rgb_all_stimuli"])
    def test_corrected_aba_rejects_drift(self):
        m,a,p=fixture();a["fixed_restored-uv"]=frame([.125,.25,.375,.375],fixed=True)
        with self.assertRaisesRegex(ValueError,"reemit_aba_drift"):evaluate(m,a,p)
    def test_material_readback_must_not_change(self):
        m,a,p=fixture();p["fixed_reemit"][0]["raw"]=.5
        with self.assertRaisesRegex(ValueError,"uniform_property_readback_drift"):evaluate(m,a,p)
if __name__=="__main__":unittest.main()
