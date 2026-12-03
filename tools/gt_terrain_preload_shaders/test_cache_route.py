import unittest
from tools.gt_terrain_preload_shaders import cache_route as c
G="1"*32
H="2"*32
class Controls(unittest.TestCase):
    def test_observer_insertion_is_reversible(self):
        source="before\n"+c.ANCHOR+"original return\n}\n"
        out=c.compose(source)
        self.assertEqual(out.replace(c.INSERT,""),source)
        self.assertIn("original return",out)
        self.assertNotIn("goto returnFalse",c.INSERT)
    def test_missing_and_multiple_anchors(self):
        for source in ("missing",c.ANCHOR*2,c.ANCHOR+c.ENV):
            with self.assertRaises(ValueError):c.compose(source)
    def test_targets_exact(self):
        self.assertEqual(c.read_targets("\n".join(str(x) for x in range(1,11))),set(range(1,11)))
        for source in ("1\n"*10,"0\n","01\n","1\n2\n"):
            with self.assertRaises(ValueError):c.read_targets(source)
    def test_events_exact(self):
        row=f"{c.MARKER}|7|99|{G}"
        self.assertEqual(c.parse_events("unrelated\n"+row+"\n"+row,{7}),({7:(99,G)},2))
    def test_conflicting_event(self):
        with self.assertRaises(ValueError):c.parse_events(f"{c.MARKER}|7|99|{G}\n{c.MARKER}|7|100|{G}",{7})
    def test_unselected_and_malformed_events(self):
        for row in (f"{c.MARKER}|8|99|{G}",f"{c.MARKER}|7|0|{G}",f"{c.MARKER}|7|99|bad",f"{c.MARKER}|7|99|{G}|extra"):
            with self.assertRaises(ValueError):c.parse_events(row,{7})
    def test_empty_event_not_a_match(self):
        self.assertEqual(c.parse_events("other",{7}),({},0))
        self.assertEqual(c.compare_row(("local_shader_header",(c.seq.PROVIDER,7),0,7),99,G,{},{}),"cache_event_missing")
    def test_exact_tuple_vs_path_only(self):
        source=("other_external",(c.seq.PROVIDER,7),2,7)
        guids={G:"engine_builtin_extra"}
        self.assertEqual(c.compare_row(source,99,G,{7:(99,G)},guids),"cache_tuple_exact_changed_path_id")
        self.assertEqual(c.compare_row(source,99,H,{7:(99,G)},guids),"cache_event_tuple_differs")
        self.assertEqual(c.compare_row(source,100,G,{7:(99,G)},guids),"cache_event_tuple_differs")
        self.assertEqual(c.compare_row(source,7,G,{7:(7,G)},guids),"cache_tuple_same_source_path_id")
    def test_builtin_family_required(self):
        source=("other_external",(c.seq.PROVIDER,7),2,7)
        self.assertEqual(c.compare_row(source,99,H,{7:(99,H)},{G:"engine_builtin_extra"}),"cache_tuple_nonbuiltin_family")
    def test_engine_not_cache(self):
        source=("engine_builtin_extra",None,1,7)
        self.assertEqual(c.compare_row(source,7,G,{7:(7,G)},{G:"engine_builtin_extra"}),"engine_same_path_candidate")
        self.assertEqual(c.compare_row(source,99,G,{7:(99,G)},{G:"engine_builtin_extra"}),"engine_tuple_differs")
    def test_local_anchor_agreement(self):
        rows=[("engine_builtin_extra",None,1,99)]+[("local_shader_header",(c.seq.PROVIDER,i),0,i) for i in range(1,11)]
        docs={(c.seq.PROVIDER,1):list(rows),(c.seq.PROVIDER,2):list(rows)}
        self.assertEqual(c.local_anchor(docs),tuple(range(1,11)))
        docs[(c.seq.PROVIDER,2)][1],docs[(c.seq.PROVIDER,2)][2]=docs[(c.seq.PROVIDER,2)][2],docs[(c.seq.PROVIDER,2)][1]
        with self.assertRaises(ValueError):c.local_anchor(docs)
if __name__=="__main__":unittest.main()
