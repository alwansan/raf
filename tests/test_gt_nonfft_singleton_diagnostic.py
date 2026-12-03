import unittest
from scripts.gt_nonfft_singleton_diagnostic import partition
class Controls(unittest.TestCase):
    def row(self,exact=True,state=3,errors=0,mask=0):
        return dict(apiState=state,errors=errors,warnings=0,other=0,errorMask=mask,workgroupReturned=exact,workgroupExact=exact)
    def detail(self):
        return dict(runId="run",negative=self.row(False,3,1,4),rows=[self.row() for _ in range(3)]+[self.row(False,3,1,2)])
    def test_separation(self):
        d=partition(self.detail(),dict(workgroupReturned=3,workgroupExact=3),"run")
        self.assertEqual(d["message_api_state_by_workgroup"],[[0,0,0,3,0],[0,0,0,0,1]])
        self.assertEqual(d["compiler_error_kind_presence_by_workgroup"][1],[0,1,0,0,0,0,0])
        self.assertTrue(d["compiler_diagnostic_isolation_verified"])
    def test_api_unavailable(self):
        q=self.detail();q["negative"]=self.row(False,1);q["rows"][3]=self.row(False,1)
        d=partition(q,dict(workgroupReturned=3,workgroupExact=3),"run")
        self.assertFalse(d["compiler_diagnostic_isolation_verified"])
        self.assertEqual(d["message_api_state_by_workgroup"][1],[0,1,0,0,0])
    def test_wrong_population(self):
        q=self.detail();q["rows"].pop()
        with self.assertRaises(ValueError):partition(q,dict(workgroupReturned=3,workgroupExact=3),"run")
    def test_extra_private_field_rejected(self):
        q=self.detail();q["rows"][3]["message"]="fixture"
        with self.assertRaises(ValueError):partition(q,dict(workgroupReturned=3,workgroupExact=3),"run")
    def test_error_mask_and_count_gate(self):
        q=self.detail();q["rows"][3]["errorMask"]=0
        with self.assertRaises(ValueError):partition(q,dict(workgroupReturned=3,workgroupExact=3),"run")
    def test_query_partition(self):
        with self.assertRaises(ValueError):partition(self.detail(),dict(workgroupReturned=4,workgroupExact=4),"run")
