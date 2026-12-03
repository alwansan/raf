import unittest
from tools.gt_terrain_preload_shaders import cache_decline as d
G="1"*32
H="2"*32
def fixture():
    return {"objects":[{"class_id":48,"source":{"owner":d.seq.PROVIDER,"path_id":i},"exportable":True,
                       "export":{"guid":f"{i:032x}","file_id":4800000,"type":3}} for i in range(1,11)]}
def nodes(txt):
    return d.c.mapping(d.c.tree(txt))
class Controls(unittest.TestCase):
    def test_patch_scope(self):
        text="before\n"+d.r.ANCHOR+"original return\n}\nreturnFalse:\n"
        out=d.compose(text);self.assertEqual(out.replace(d.INSERT,""),text)
        self.assertEqual(d.INSERT.count("goto returnFalse;"),1)
        self.assertIn("original return",out)
    def test_bad_patch_anchors(self):
        for text in ("missing",d.r.ANCHOR*2+"returnFalse:",d.r.ANCHOR+"returnFalse:"+d.r.ENV):
            with self.assertRaises(ValueError):d.compose(text)
    def test_event_exact(self):
        self.assertEqual(d.events(f"{d.MARKER}|7|99|{G}",{7}),({7:(99,G)},1))
        with self.assertRaises(ValueError):d.events(f"{d.r.MARKER}|7|99|{G}",{7})
    def test_trace_exact(self):
        t=d.trace_targets(fixture(),set(range(1,11)))
        self.assertEqual(len(t),10);self.assertEqual(t[1],(f"{1:032x}",4800000,3))
    def test_trace_rejects_nonexportable(self):
        q=fixture();q["objects"][0]["exportable"]=False
        with self.assertRaises(ValueError):d.trace_targets(q,set(range(1,11)))
    def test_trace_rejects_cross_class_alias(self):
        q=fixture();q["objects"].append({"class_id":21,"source":{"owner":"other.assets","path_id":99},"export":q["objects"][0]["export"]})
        with self.assertRaises(ValueError):d.trace_targets(q,set(range(1,11)))
    def test_trace_rejects_duplicate_identity(self):
        q=fixture();q["objects"].append(q["objects"][0].copy())
        with self.assertRaises(ValueError):d.trace_targets(q,set(range(1,11)))
    def test_exact_external(self):
        src=("other_external",(d.seq.PROVIDER,7),2,7)
        selected={7:(G,4800000,3)}
        self.assertEqual(d.compare_row(src,nodes(f"fileID: 4800000\nguid: {G}\ntype: 3"),selected,{}),"exact_new_shader_trace_tuple")
        self.assertEqual(d.compare_row(src,nodes(f"fileID: 4800000\nguid: {G}\ntype: 2"),selected,{}),"shader_trace_tuple_drift")
        self.assertEqual(d.compare_row(src,nodes(f"fileID: 4800000\nguid: {G}\ntype: 0"),selected,{}),"strict_external_pointer_unproven")
    def test_engine_separate(self):
        src=("engine_builtin_extra",None,1,99)
        self.assertEqual(d.compare_row(src,nodes(f"fileID: 99\nguid: {G}\ntype: 0"),{},{G:"engine_builtin_extra"}),"engine_same_path_candidate")
        self.assertEqual(d.compare_row(src,nodes(f"fileID: 98\nguid: {G}\ntype: 0"),{},{G:"engine_builtin_extra"}),"engine_tuple_differs")
    def test_null_and_extra_shape(self):
        src=("local_shader_header",(d.seq.PROVIDER,7),0,7)
        for text in ("fileID: 0",f"fileID: 99\nguid: {G}\ntype: 3\nextra: 1"):
            self.assertEqual(d.compare_row(src,nodes(text),{7:(G,99,3)},{}),"strict_external_pointer_unproven")
if __name__=="__main__":unittest.main()
