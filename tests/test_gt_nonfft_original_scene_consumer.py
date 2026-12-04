import unittest
from pathlib import Path
from scripts.gt_patch_compute_scene_consumer_lineage import compose,DECL,GATE
from scripts.gt_patch_compute_script_lineage import script_helper
from scripts.gt_nonfft_original_scene_consumer import owner,ptr,resolve,field_kind,FIELD
RAW=(Path(__file__).resolve().parents[1]/"android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()
K=["Raft_Data/level1","Raft_Data/sharedassets1.assets","Raft_Data/resources.assets"]
E=["sharedassets1.assets","resources.assets"]
P=lambda f,p:{"m_FileID":f,"m_PathID":p}
class Controls(unittest.TestCase):
    def test_inverse_hook(self):
        s=compose(RAW).decode()
        self.assertEqual(s.replace(DECL,"",1).replace(GATE,"",1).encode(),script_helper(RAW))
    def test_pin(self):
        with self.assertRaises(ValueError):compose(RAW+b"\n")
    def test_owner(self):
        self.assertEqual(owner("archive:/sharedassets1.assets",K),K[1])
        self.assertIsNone(owner("sharedassets1.assets",K+["foreign/sharedassets1.assets"]))
    def test_pointer_shape(self):
        self.assertEqual(ptr(P(1,-2)),(1,-2))
        for p in (P(True,2),P(1,0),P(-1,2),dict(P(1,2),other=0)):
            self.assertIsNone(ptr(p))
    def test_resolution(self):
        self.assertEqual(resolve(P(0,3),K[0],E,K),(K[0],3))
        self.assertEqual(resolve(P(2,3),K[0],E,K),(K[2],3))
        self.assertIsNone(resolve(P(3,3),K[0],E,K))
        self.assertIsNone(resolve(P(1,3),K[0],E+[E[0]],K))
    def test_direct_field(self):
        self.assertEqual(field_kind({"m_Script":P(1,4),"field":P(2,5)},"field",K[0],E,K,(K[1],4),(K[2],5)),FIELD[4])
    def test_wrong_script_and_target(self):
        for raw,kind in (({"m_Script":P(1,0),"field":P(2,5)},FIELD[1]),({"m_Script":P(1,4),"field":P(0,5)},FIELD[3]),({"m_Script":P(1,4),"other":P(2,5)},FIELD[2]),(None,FIELD[0])):
            self.assertEqual(field_kind(raw,"field",K[0],E,K,(K[1],4),(K[2],5)),kind)
