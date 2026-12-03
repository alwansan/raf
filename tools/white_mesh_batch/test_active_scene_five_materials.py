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
    def test_unique_provider_admission_keeps_range_and_total_bound(self):
        n="a.resS";records={"Raft_Data/"+n:("split",731390320,"0"*64)}
        self.assertEqual(r.large_provider_extent(n,0,24384,records),731390320)
        for offset,size in ((731390320,1),(0,r.scene.MAX_MESH+1)):
            with self.assertRaisesRegex(ValueError,"D_large_mesh_provider_extent"):r.large_provider_extent(n,offset,size,records)
        records["Raft_Data/"+n]=("split",r.MAX_EXTRA+1,"0"*64)
        with self.assertRaisesRegex(ValueError,"D_large_mesh_provider_extent"):r.large_provider_extent(n,0,1,records)
    def test_combined_budget_not_raised(self):
        a=("a",1);x=("x",3)
        rows=[dict(material=a,mesh=x,scene="s",renderer=1)]
        records={"Raft_Data/"+n:("plain",size,"0"*64) for n,size in (("a",1),("x",1),("s",r.MAX_EXTRA))}
        out={}
        with self.assertRaisesRegex(ValueError,"D_source_budget"):r.choose(rows,{a},{x:dict(stream=None)},{"a"},{},records,out)
        self.assertEqual(out["D_planned_added_source_bytes"],r.MAX_EXTRA+2)
    def test_selected_trace_ignores_unrelated_nonexportable_rows(self):
        g="1"*32;key=(21,"a",1)
        def row(pid,fid,exportable=True):
            return dict(class_id=21,source=dict(owner="a",path_id=pid),export=dict(file_id=fid,guid=g,type=2),exportable=exportable)
        trace={"objects":[row(1,2100000),row(2,0,False),row(1,0,False)]}
        out={}
        self.assertEqual(r.selected_trace(trace,{key},w1=True,out=out,label="counts"),{key:(g,2100000)})
        self.assertEqual(out["counts"]["selected_nonexportable_rows"],1)
        trace["objects"].append(row(1,2100001))
        with self.assertRaisesRegex(ValueError,"D_selected_trace_unique"):r.selected_trace(trace,{key},w1=True,out={},label="counts")
    def test_selected_trace_target_alias_rejected(self):
        g="1"*32
        trace={"objects":[dict(class_id=21,source=dict(owner="a",path_id=i),export=dict(file_id=2100000,guid=g,type=2),exportable=True) for i in (1,2)]}
        with self.assertRaisesRegex(ValueError,"D_selected_trace_target_alias"):r.selected_trace(trace,{(21,"a",1),(21,"a",2)},w1=True,out={},label="counts")
    def test_canonical_export_enabled(self):
        self.assertTrue(r.scene_enabled("1"));self.assertTrue(r.scene_enabled("true"));self.assertFalse(r.scene_enabled("0"));self.assertFalse(r.scene_enabled("false"))
if __name__=="__main__":unittest.main()
