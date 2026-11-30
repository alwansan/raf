import unittest
import numpy as np
from tools.gt_top_engine_native_consumer.audit import measure,select
class ConsumerTest(unittest.TestCase):
    def setUp(self):
        self.clear=np.zeros((3,3,4),dtype=np.float32)
        self.source=self.clear.copy();self.source[1,1]=[.5,.5,.5,1]
        self.low=self.source.copy();self.low[1,1]=[.1,.5,.5,1]
        self.high=self.source.copy();self.high[1,1]=[.9,.5,.5,1]
    def test_shared_color(self):
        q=measure(self.clear,self.source,self.source,self.source.copy(),self.low,self.high)
        self.assertEqual(q["source_color_influence"],1);self.assertEqual(q["coverage_difference"],0)
    def test_coverage_only(self):
        q=measure(self.clear,self.source,self.source,self.source.copy(),self.clear,self.source)
        self.assertEqual(q["source_color_influence"],0);self.assertEqual(q["coverage_difference"],1)
    def test_identical_alternatives(self):
        q=measure(self.clear,self.source,self.source,self.source.copy(),self.low,self.low)
        self.assertEqual(q["source_color_influence"],0)
    def test_repeat_mismatch(self):
        with self.assertRaises(Exception):measure(self.clear,self.source,self.source,self.low,self.low,self.high)
    def test_nonfinite(self):
        x=self.source.copy();x[1,1,0]=np.nan
        with self.assertRaises(Exception):measure(self.clear,self.source,self.source,self.source,x,self.high)
    def test_exact_selection(self):
        items=[dict(guid=str(i),file_id=28,asset_path=str(i),source_readable=False) for i in range(4)]
        slots=[dict(cls=28,guid=str(i),file_id=28,target_path=str(i)) for i in range(3)]
        slots+=[dict(cls=187,guid="a",file_id=187,target_path="a"),dict(cls=0),dict(cls=0)]
        m=dict(guid="m",file_id=21,graph_count=118,slots=slots)
        cfg=dict(materials=[m],items=items,array=dict(guid="a",file_id=187,asset_path="a",source_readable=True))
        self.assertEqual(select(cfg,("m",21)),(m,items[:3]))
        items[0]["source_readable"]=True
        with self.assertRaises(Exception):select(cfg,("m",21))
