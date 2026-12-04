"""Authored bridge controls only; no actual export installation."""
import unittest
from tools.white_mesh_batch.wm01_direct_export_bridge import keys_gate,slot_join
from tools.white_mesh_batch.wm01_direct_raster import raster_history
class Bridge(unittest.TestCase):
    def test_actual_raster_history(self):raster_history()
    def test_private_source_key_alias_rejected(self):
        p=dict(run_id="123-1",candidate_sha256="a"*64,shader=["s",1],materials=[["m",i] for i in range(1,6)],textures=[["t",i] for i in range(1,13)])
        keys_gate(p,"123-1","a"*64);p["textures"][0]=p["materials"][0]
        with self.assertRaises(ValueError):keys_gate(p,"123-1","a"*64)
    def test_slot_join_rejects_wrong_target_or_uv(self):
        uv=(1.,1.,0.,0.);bits=[1065353216,1065353216,0,0]
        slots=[dict(name="T"+str(i),texture=i if i<6 else -1,uv_bits=bits) for i in range(9)]
        refs=[("%032x"%(i+1),2800000) for i in range(12)]
        actual={x["name"]:((2800000,refs[i][0],3) if i<6 else (0,"0"*32,0),uv) for i,x in enumerate(slots)}
        self.assertEqual(slot_join(slots,actual,refs),(6,3))
        actual["T0"]=((2800000,refs[1][0],3),uv)
        with self.assertRaises(ValueError):slot_join(slots,actual,refs)
        actual["T0"]=((2800000,refs[0][0],3),(1.,1.,0.,.5))
        with self.assertRaises(ValueError):slot_join(slots,actual,refs)
