import unittest
from tools.white_mesh_batch.wm01_direct_multi_vertex_contract import history,channel_rows,signature_rows,aggregate
def channel(d=0,f=0,o=0):return dict(dimension=d,format=f,stream=0,offset=o)
def sig(s,i,mask,typ=3,system=0):return dict(semantic=s,index=i,used_mask=mask,type=typ,system_value=system)
class MultiVertexContract(unittest.TestCase):
    def test_history(self):history()
    def test_exact_component_masks(self):
        c=[channel(3),channel(0),channel(0),channel(0),channel(2,1,12)]
        r=signature_rows([sig("POSITION",0,15),sig("TEXCOORD",0,3),sig("TEXCOORD",1,3)],c)
        self.assertEqual([(x["attribute"],x["status"],x["missing_mask"]) for x in r],[(0,"component_fill",8),(4,"extent_exact",0),(5,"missing_channel",3)])
    def test_high_nibble_not_vertex_data_mutation(self):
        self.assertEqual(channel_rows([channel(0x14,1)])[0],dict(attribute=0,stream=0,offset=0,format=1,dimension_low_nibble=4,high_nibble_present=True))
    def test_unknown_and_system_not_mapped(self):
        r=signature_rows([sig("UNKNOWN",0,1),sig("SV_INSTANCEID",0,1,1,system=8)],[])
        self.assertEqual(len(r),1);self.assertEqual(r[0]["attribute"],-1)
    def test_aggregate_profiles(self):
        r=signature_rows([sig("POSITION",0,15),sig("COLOR",0,15)],[channel(3)])
        q=aggregate([(0,0,r),(0,1,r)])
        self.assertEqual(q["totals"]["missing_channel_records"],2)
        self.assertEqual(q["totals"]["component_fill_required_records"],2)
        self.assertEqual(q["totals"]["distinct_pair_input_profiles"],1)
