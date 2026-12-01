import unittest,tempfile,struct
from pathlib import Path
from tools.gt_distinct_rank_expanded_cohort import audit as a
from tools.gt_top_engine_mip_import import audit as base
class ExpandedTests(unittest.TestCase):
    def test_history(self):a.history()
    def test_canonical(self):
        self.assertEqual(a.canonical({"b":2,"a":1}),a.canonical({"a":1,"b":2}))
        self.assertNotEqual(a.canonical([1,2]),a.canonical([2,1]))
    def test_geometry_exact_binary32_commitment(self):
        x={"packed":{"bits":struct.pack("<f",-0.0)}}
        y={"packed":{"bits":struct.pack("<f",0.0)}}
        self.assertNotEqual(a.canonical(x),a.canonical(y))
        self.assertEqual(a.canonical(x),a.canonical({"packed":{"bits":bytes.fromhex("00000080")}}))
    def test_input_marker_commitment(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"binding.json").write_text("{}");(p/"cohort.json").write_text("{}")
            a.write_input_marker(p,"r");a.check_input_marker(p,"r")
            self.assertTrue(base.private_receipt_state(p,"r")["input_present"])
            (p/"cohort.json").write_text('{"changed":true}')
            with self.assertRaises(base.Failure):a.check_input_marker(p,"r")
    def test_representatives_exclude_old(self):
        rows=[(0,0,0,("mesh",i)) for i in range(12)]*2
        self.assertEqual(a.choose_reps(rows,("mesh",0)),list(range(1,12)))
    def test_bad_rep_population(self):
        with self.assertRaises(base.Failure):a.choose_reps([(0,0,0,1)],1)
    def test_mesh_descriptor(self):
        row=dict(vertex_count=3,vertex_buffer=(36,"v"),index_buffer=(6,"i"),vertex_channels=((0,0,0,3),),submesh_ranges=((0,3,0,0,0,3),),index_format=0)
        self.assertEqual(a.mesh_row(row)["mesh_stride"],12)
        row["vertex_channels"]=((1,0,0,3),)
        with self.assertRaises(base.Failure):a.mesh_row(row)
    def test_checkpoints(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for s in a.PHASES[:5]+("rollback_A",):(p/("checkpoint-cohort-"+s)).write_text("r\ncohort-"+s+"\n")
            self.assertEqual(a.checkpoints(p,"r")[-1],"rollback_A")
            with self.assertRaises(base.Failure):a.checkpoints(p,"x")
    def test_native_frame_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for k in a.draw.FRAMES:
                col=(0.,0.,0.,1.) if k=="clear" else (.3,.7,.1,1.)
                (p/f"scene-0-B-0-{k}.f32").write_bytes(struct.pack("<4f",*col)*(128*128))
            self.assertEqual(a.view(p,0,0)["chromatic"],128*128)
            (p/"scene-0-B-0-repeat.f32").write_bytes(bytes(128*128*16))
            with self.assertRaises(base.Failure):a.view(p,0,0)
    def test_no_target_assignment(self):
        s=(a.HERE/"Rank2ExpandedCohort.cs").read_text()
        self.assertNotIn(".SetActive(",s);self.assertNotIn("SaveScene(",s)
        self.assertNotIn("rend.sharedMaterial =",s);self.assertNotIn("mf.sharedMesh =",s)
if __name__=="__main__":unittest.main()
