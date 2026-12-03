import unittest
from tools.white_mesh_batch import active_scene_five_materials as r
class Controls(unittest.TestCase):
    def test_history(self):r.history()
    def test_select_material_identity_and_incremental_budget(self):
        a=("a",1);b=("b",2);x=("x",3);y=("y",4)
        rows=[dict(material=a,mesh=x,scene="big",renderer=1),dict(material=a,mesh=x,scene="small",renderer=2),
            dict(material=b,mesh=y,scene="small",renderer=3)]
        plans={x:dict(stream=None),y:dict(stream=None)}
        records={"Raft_Data/"+n:("plain",size,"0"*64) for n,size in (("a",1),("b",1),("x",2),("y",2),("big",8),("small",3))}
        chosen,names=r.choose(rows,{a,b},plans,{"a","b"},{},records)
        self.assertEqual([x["renderer"] for x in chosen],[2,3]);self.assertEqual(names,{"a","b","x","y","small"})
    def test_missing_material(self):
        with self.assertRaisesRegex(ValueError,"D_scene_selection"):r.choose([], {("a",1)}, {},set(),{}, {})
if __name__=="__main__":unittest.main()
