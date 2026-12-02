import unittest,tempfile
from pathlib import Path
from tools.gt_render_settings_level30_document import audit as a
from tools.gt_render_settings_remaining_later_export.test_audit import model_fixture
from tools.gt_render_settings_thirteen_scene_export.test_audit import row,tr

class TestLevel30(unittest.TestCase):
    def test_plan(self):
        p=a.plan();self.assertEqual(set(p),a.NAMES);self.assertEqual(sum(v["bytes"] for v in p.values()),219386868)
    def test_predicate_extension(self):
        self.assertEqual(a.document_predicate(Path("absent.asset")),"extension_outside_contract")
    def test_predicate_missing(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(a.document_predicate(Path(d)/"absent.unity"),"not_regular_file")
    def test_predicate_link(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"target";p.touch();q=Path(d)/"link.unity";q.symlink_to(p)
            self.assertEqual(a.document_predicate(q),"symlink")
    def test_predicate_size(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"scene.unity"
            with p.open("wb") as f:f.truncate(128*1024*1024)
            self.assertEqual(a.document_predicate(p),"all_predicates_pass")
            with p.open("r+b") as f:f.truncate(128*1024*1024+1)
            self.assertEqual(a.document_predicate(p),"document_over_128mib")
    def test_mapping(self):
        e,d,p=model_fixture("level30");m=a.b.model(e,p,"level30");s=tr([row("level30",1,104,52)],nonexportable_render_settings_skipped=0)
        w=tr([row("sharedassets0.assets",-9,21,2100000)])
        self.assertEqual(a.mapping(m,s,w,tr([]))[1],52)
        with self.assertRaisesRegex(a.a.Rejected,"missing_w1_material_shader_graph"):a.mapping(m,s,tr([]),tr([]))
        s["objects"][0]["source"]["owner"]="level29"
        with self.assertRaisesRegex(a.a.Rejected,"settings_trace_identity"):a.mapping(m,s,w,tr([]))
    def test_trace(self):
        s=a.render(Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()).decode()
        self.assertIn('asset.Collection.Name != "level30"',s);self.assertNotIn('asset.Collection.Name != "level38"',s)
        self.assertEqual(s.count('json.WriteString("export_instance", exportInstance);'),3)
if __name__=="__main__":unittest.main()
