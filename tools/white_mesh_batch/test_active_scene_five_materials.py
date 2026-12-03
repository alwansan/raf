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
        with self.assertRaisesRegex(ValueError,"D_no_exact_graph_for_material"):r.choose([], {("a",1)}, {},set(),{}, {})
    def test_multi_only_retains_every_material_owner(self):
        a=("a",1);other=("extra",2);x=("x",3)
        rows=[dict(material=a,mesh=x,scene="s",renderer=1,material_slot=1,material_refs=[other,a,None])]
        records={"Raft_Data/"+n:("plain",1,"0"*64) for n in ("a","extra","x","s")}
        chosen,names=r.choose(rows,{a},{x:dict(stream=None)},{"a"},{},records)
        self.assertEqual(chosen[0]["material_refs"],[other,a,None]);self.assertEqual(names,{"a","extra","x","s"})
    def test_ordered_edges_no_substitution(self):
        guid="1"*32
        row={"m_Materials":[{"fileID":"1"},{"fileID":"0"},{"fileID":"2"}]}
        r.ordered_edges(row,guid,[(guid,1),None,(guid,2)])
        with self.assertRaisesRegex(ValueError,"D_ordered_material_edges"):r.ordered_edges(row,guid,[(guid,2),None,(guid,1)])
if __name__=="__main__":unittest.main()
