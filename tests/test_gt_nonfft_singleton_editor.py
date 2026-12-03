import unittest
from scripts.gt_nonfft_singleton_editor import rename_entry,validate,COUNTERS,FLAGS
class Controls(unittest.TestCase):
    def test_exact_rename(self):
        self.assertEqual(rename_entry("[numthreads(2,1,1)] void main(){}","Kernel"),"[numthreads(2,1,1)] void Kernel(){}")
    def test_main_retained(self):
        self.assertEqual(rename_entry("void main(){}","main"),"void main(){}")
    def test_bad_name(self):
        for n in ("bad name","A-B","1A","x\n","A"*129):
            with self.assertRaises(ValueError):rename_entry("void main(){}",n)
    def test_existing_name_or_extra_main_rejected(self):
        for s in ("void main(){Kernel();}","void main(){main();}","int main;"):
            with self.assertRaises(ValueError):rename_entry(s,"Kernel")
    def row(self):
        r=dict(runId="test",unityVersion="2021.3.45f2",phase="complete")
        r.update({k:4 for k in COUNTERS});r.update({k:k in FLAGS[:4] for k in FLAGS})
        return r
    def test_full_observation(self):
        self.assertEqual(validate(self.row(),"test")["workgroupExact"],4)
    def test_partial_observation(self):
        r=self.row();r["workgroupReturned"]=r["workgroupExact"]=0
        self.assertEqual(validate(r,"test")["workgroupExact"],0)
    def test_invalid_control_or_partition(self):
        r=self.row();r["controlPass"]=False
        with self.assertRaises(ValueError):validate(r,"test")
        r=self.row();r["workgroupReturned"]=3
        with self.assertRaises(ValueError):validate(r,"test")
