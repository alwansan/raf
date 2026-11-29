import unittest
from tools.gt_particle108_native_route import camera_caller_join as j
class CallerJoin(unittest.TestCase):
    def rows(self):
        cats=["constant_depth_on"]*4+["constant_depth_off"]*10+["typed_get_or_depth_bit"]*2+["other_or_unproven"]
        return [dict(ns="N",name=str(i),joinable=True,category=c,receiver="other_or_unproven") for i,c in enumerate(cats)]
    def test_exact_scope_partition(self):
        rows=self.rows();rows[3]["joinable"]=False
        r=j.partitions(rows,{("N","0")},{("N","1")},{("N",str(i)) for i in range(4)})
        self.assertEqual(r["caller_scope_counts"],dict(camera_object=1,camera_ancestor=1,scene_other=1,unjoinable=1,not_observed=13))
    def test_case_sensitive(self):
        r=j.partitions(self.rows(),{("n","0")},set(),{("n","0")})
        self.assertEqual(r["caller_scope_counts"],{"not_observed":17})
    def test_prior_counts_rejected(self):
        rows=self.rows();rows[0]["category"]="constant_depth_off"
        with self.assertRaises(j.ctx.Reject):j.partitions(rows,set(),set(),set())
    def test_scope_conservation(self):
        with self.assertRaises(j.ctx.Reject):j.partitions(self.rows(),{("N","0")},set(),set())
    def test_private_identifier_not_exported(self):
        rows=self.rows();rows[0].update(ns="PrivateNamespaceSentinel",name="PrivateClassSentinel")
        r=j.partitions(rows,set(),set(),set())
        self.assertNotIn("PrivateNamespaceSentinel",str(r));self.assertNotIn("PrivateClassSentinel",str(r))
    def test_exact_camera_pointer(self):
        self.assertEqual(j.pointer_category({"m_FileID":0,"m_PathID":42},42),"field_same_camera")
        self.assertEqual(j.pointer_category({"m_FileID":1,"m_PathID":42},42),"field_other_pointer")
        self.assertEqual(j.pointer_category({"m_FileID":0,"m_PathID":0},42),"field_null")
        self.assertEqual(j.pointer_category({"m_FileID":False,"m_PathID":42},42),"field_unproven")
    def test_selected_receiver_scope(self):
        rows=self.rows()
        for row in rows:row["detail"]=dict(origin="unproven",callback="other",field_name=None,field_serializable_candidate=False,field_write_shapes={})
        direct={("N",str(i)) for i in (0,1,4,5,14,16)}
        rows[0]["detail"]=dict(origin="same_this_camera_field",callback="on_enable",field_name="PrivateFieldSentinel",field_serializable_candidate=True,field_write_shapes={"same_this_getcomponent_store":1})
        r=j.receiver_evidence(rows,direct,lambda k,f:"field_same_camera")
        self.assertEqual(r["selected_camera_field_serialized_pointer_categories"],{"field_same_camera":1,"not_a_field":5})
        self.assertEqual(r["selected_camera_caller_receiver_origins"],{"same_this_camera_field":1,"unproven":5})
        self.assertNotIn("PrivateFieldSentinel",str(r))
        with self.assertRaises(j.ctx.Reject):j.receiver_evidence(rows,set(),lambda k,f:"field_same_camera")
    def test_unknown_detail_rejected(self):
        rows=self.rows()
        for row in rows:row["detail"]=dict(origin="unproven",callback="other",field_name=None,field_serializable_candidate=False,field_write_shapes={})
        rows[0]["detail"]["field_name"]="unbound"
        with self.assertRaises(j.ctx.Reject):j.receiver_evidence(rows,set(),lambda k,f:"field_same_camera")
if __name__=="__main__":unittest.main()
