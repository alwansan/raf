import unittest
from collections import Counter
from tools.gt_terrain_preload_shaders import translation as t

OK="roundtrip_vulkan11_valid"
BAD="hlsl_roundtrip_unproven"
def model():
    codes={}
    vs=[t.key_for(1,bytes([i+1])) for i in range(14)]
    fs=[t.key_for(0,bytes([i+1])) for i in range(13)]
    for k,b in zip(vs+fs,[bytes([i+1]) for i in range(14)]+[bytes([i+1]) for i in range(13)]):
        codes[k]=b
    pairs=[((vs[i%14],),(fs[i%13],)) for i in range(17)]
    weights=Counter(k for pair in pairs for group in pair for k in group)
    return codes,weights,pairs,{k:OK for k in codes}

class Controls(unittest.TestCase):
    def test_stage_identity(self):
        self.assertNotEqual(t.key_for(0,b"a"),t.key_for(1,b"a"))
        with self.assertRaises(ValueError):t.key_for(2,b"a")
    def test_empty_program(self):
        with self.assertRaises(ValueError):t.key_for(1,b"")
    def test_full_state(self):
        self.assertEqual(t.result_state(dict(zip(t.FIELDS,[True,True,True]))),OK)
    def test_partial_states(self):
        self.assertEqual(t.result_state(dict(zip(t.FIELDS,[True,True,False]))),BAD)
        self.assertEqual(t.result_state(dict(zip(t.FIELDS,[True,False,False]))),"spirv_valid_hlsl_unproven")
        self.assertEqual(t.result_state(dict(zip(t.FIELDS,[False,False,False]))),"spirv_translation_or_validation_unproven")
    def test_invalid_dependencies(self):
        for vals in ([False,True,False],[True,False,True],[1,True,True]):
            with self.assertRaises(ValueError):t.result_state(dict(zip(t.FIELDS,vals)))
    def test_weighted_full(self):
        q=t.summarize(*model());self.assertEqual(q["unique_program_recovery_states"],{OK:27})
        self.assertEqual(q["weighted_original_slot_recovery_states"],{OK:34})
        self.assertEqual(q["source_pass_pair_recovery_states"],{"both_stages_roundtrip_valid":17})
        self.assertFalse(q["shader_program_parity_proven"])
    def test_shared_failure_fanout(self):
        codes,w,pairs,res=model();k=next(k for k in w if w[k]==2);res[k]=BAD
        q=t.summarize(codes,w,pairs,res)
        self.assertEqual(q["unique_program_recovery_states"][BAD],1)
        self.assertEqual(q["weighted_original_slot_recovery_states"][BAD],2)
        self.assertEqual(q["source_pass_pair_recovery_states"]["one_or_both_stages_unproven"],2)
    def test_reject_missing_result(self):
        codes,w,pairs,res=model();res.pop(next(iter(res)))
        with self.assertRaises(ValueError):t.summarize(codes,w,pairs,res)
    def test_reject_mismatched_stage(self):
        codes,w,pairs,res=model();vs,fs=pairs[0];pairs[0]=(fs,vs)
        with self.assertRaises(ValueError):t.summarize(codes,w,pairs,res)
    def test_reject_wrong_weight(self):
        codes,w,pairs,res=model();keys=list(w);w[keys[0]]+=1;w[keys[1]]-=1
        with self.assertRaises(ValueError):t.summarize(codes,w,pairs,res)
if __name__=="__main__":unittest.main()
