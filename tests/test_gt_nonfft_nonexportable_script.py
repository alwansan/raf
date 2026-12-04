import unittest
from scripts.gt_nonfft_nonexportable_script import examine

G="a"*32
def ref():return dict(script_pointer=(G,-42,3),field_shape="direct")
def row(flag=False,cls=115,source=None):
    return dict(class_id=cls,export=dict(guid=G,file_id=-42,type=3),exportable=flag,
                source=source if source is not None else dict(owner="fixture.assets",path_id=27))
def trace(*rows):return dict(schema_version=1,export_instance="b"*32,objects=list(rows))

class Controls(unittest.TestCase):
    def test_exact_false_diagnostic_not_admission(self):
        out,r=examine([ref()]*9,trace(row()))
        self.assertEqual(r["nonexportable_detail_counts"],[0,0,9])
        self.assertEqual(r["script_trace_categories"],[0,0,0,9,0,0])
        self.assertEqual(r["distinct_exact_script_sources"],0)
        self.assertEqual(r["distinct_diagnostic_sources"],1)
        self.assertFalse(r["original_monoscript_bytes_authenticated"])
        self.assertEqual(out[0]["source_path_id"],27)
    def test_invalid_source(self):
        out,r=examine([ref()],trace(row(source=dict(owner="x",path_id=0))))
        self.assertEqual(out,[]);self.assertEqual(r["nonexportable_detail_counts"],[0,1,0])
    def test_missing_flag_not_false(self):
        out,r=examine([ref()],trace(row(flag=None)))
        self.assertEqual(out,[]);self.assertEqual(r["nonexportable_detail_counts"],[1,0,0])
    def test_reject_changed_partition(self):
        for t in (trace(row(True)),trace(row(),row()),trace(row(cls=72))):
            with self.assertRaisesRegex(ValueError,"prior_partition_changed"):examine([ref()],t)
    def test_invalid_signed_range(self):
        out,r=examine([ref()],trace(row(source=dict(owner="x",path_id=2**63))))
        self.assertEqual(out,[]);self.assertEqual(r["nonexportable_detail_counts"],[0,1,0])
    def test_invalid_owner_control(self):
        out,r=examine([ref()],trace(row(source=dict(owner="x\ny",path_id=1))))
        self.assertEqual(out,[]);self.assertEqual(r["nonexportable_detail_counts"],[0,1,0])
