import tempfile,unittest
from pathlib import Path
from tools.gt_distinct_rank_admission_probe import audit as a
from tools.gt_top_engine_mip_import import audit as base
class ProbeTests(unittest.TestCase):
    def test_history(self):a.history();a.compile_failure_history()
    def test_observer_anchors(self):
        b,c=a.observer_sources()
        self.assertIn("public static partial class MipImportValidation",b)
        self.assertIn("public static void UnusedTextureOnlyRun(){",b)
        self.assertIn('RankProbeCheckpoint(priv,run,"entry");',c)
        self.assertEqual(c.count("RankProbeCheckpoint(priv,run,r.phase);"),9)
    def test_compiler_dto_fields(self):
        b,c=a.observer_sources()
        item=next(l for l in b.splitlines() if "public class Item {" in l)
        self.assertIn("guid,png_sha256,meta_sha256;",item)
        self.assertEqual(c.count("i.png_sha256"),1)
        self.assertEqual(c.count("i.meta_sha256"),1)
    def test_authored_bc3(self):
        self.assertEqual(len(a.bc3(0)),1398128)
        self.assertNotEqual(a.bc3(0),a.bc3(1))
    def test_private_log_redaction(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"editor.log").write_text("Assets/Editor/Rank2MaterialAdmission.cs(22,19): error CS0246: private user data\nShader error in confidential_source\n")
            v=a.log_categories(p)
            self.assertEqual(v["csharp_error_codes"],["CS0246"])
            self.assertEqual(v["authored_csharp_locations"][0]["line"],22)
            self.assertNotIn("confidential_source",str(v));self.assertNotIn("private user data",str(v))
    def test_stale_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"checkpoint-entry").write_text("wrong\nentry\n")
            with self.assertRaises(base.Failure):a.checkpoints(p,"fresh")
    def test_checkpoint_gap(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"checkpoint-entry").write_text("fresh\nentry\n");(p/"checkpoint-guard").write_text("fresh\nguard\n")
            with self.assertRaises(base.Failure):a.checkpoints(p,"fresh")
    def test_checkpoint_rollback_after_failure(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for phase in a.PHASES[:7]+("rollback_A",):(p/("checkpoint-"+phase)).write_text("fresh\n"+phase+"\n")
            self.assertEqual(a.checkpoints(p,"fresh")[-1],"rollback_A")
    def test_fixture_type_bytes(self):
        gs=[a.guid(str(i)) for i in range(3)];raw=a.material(a.guid("s"),gs);fixed=raw
        for g in gs:fixed=base.patch_texture_pointer(fixed,g,2800000)
        self.assertEqual(sum(x!=y for x,y in zip(raw,fixed)),3)
if __name__=="__main__":unittest.main()
