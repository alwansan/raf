import unittest
from tools.gt_particle108_native_route import activation_join as a

class ActivationJoin(unittest.TestCase):
    def test_pointer_identity(self):
        kind=lambda p: "GameObject" if p==7 else None
        self.assertEqual(a.exact_pointer({"m_FileID":0,"m_PathID":7},"GameObject",kind),("exact_local",7))
        self.assertEqual(a.exact_pointer({"m_FileID":1,"m_PathID":7},"GameObject",kind),("external",None))
        self.assertEqual(a.exact_pointer({"m_FileID":False,"m_PathID":7},"GameObject",kind),("unproven",None))
        self.assertEqual(a.exact_pointer({"m_FileID":0,"m_PathID":7},"ParticleSystem",kind),("wrong_class",None))
        self.assertEqual(a.exact_pointer({"m_FileID":0,"m_PathID":0},"GameObject",kind),("null",None))
    def test_sole_blocker_not_inferred_for_other_blockers_or_unknown(self):
        chains={0:{7,8},1:{7,9},2:{7,10}}
        inactive={0:{7},1:{7,9},2:{7}}
        unknown={0:set(),1:set(),2:{10}}
        self.assertEqual(a.classify_setactive(7,chains,inactive,unknown),("inactive_chain_member",{0,1,2},{0}))
        self.assertEqual(a.classify_setactive(8,chains,inactive,unknown),("chain_member_not_inactive",set(),set()))
        self.assertEqual(a.classify_setactive(100,chains,inactive,unknown),("other_gameobject",set(),set()))
    def private(self):
        return dict(status="PRIVATE_EXACT_ACTIVATION_CALLS",source_methods_with_body=19118,source_instructions=491490,
            typed_calls={"setactive_true":1,"setactive_false":1},
            receiver_shapes={"same_this_serialized_field":1,"unproven_or_nonactivating":1},
            rows=[dict(ns="PrivateNs",name="PrivateClass",action="setactive_true",origin="same_this_serialized_field",field="PrivateField",target_type=a.GO)])
    def test_exact_private_shape(self):
        self.assertEqual(len(a.validate_private(self.private())),1)
    def test_reject_wrong_receiver_type(self):
        data=self.private();data["rows"][0]["target_type"]=a.PS
        with self.assertRaises(a.ctx.Reject):a.validate_private(data)
    def test_reject_false_activation(self):
        data=self.private();data["rows"][0]["action"]="setactive_false"
        with self.assertRaises(a.ctx.Reject):a.validate_private(data)
    def test_reject_count_mismatch(self):
        data=self.private();data["receiver_shapes"]["unproven_or_nonactivating"]=2
        with self.assertRaises(a.ctx.Reject):a.validate_private(data)
    def test_reject_unknown_source_population(self):
        data=self.private();data["source_methods_with_body"]-=1
        with self.assertRaises(a.ctx.Reject):a.validate_private(data)
    def test_component_gameobject_typed_shape(self):
        data=self.private()
        data["receiver_shapes"]={"same_this_serialized_component_gameobject":1,"unproven_or_nonactivating":1}
        data["rows"][0].update(origin="same_this_serialized_component_gameobject",target_type=a.TF)
        self.assertEqual(len(a.validate_private(data)),1)
        data["rows"][0]["target_type"]=a.GO
        with self.assertRaises(a.ctx.Reject):a.validate_private(data)
if __name__=="__main__":unittest.main()
