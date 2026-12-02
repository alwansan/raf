import unittest,tempfile
from unittest.mock import patch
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
class TestStream(unittest.TestCase):
    good="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!1 &1\nGameObject: {}\n--- !u!104 &52\nRenderSettings:\n  m_Fog: 1\n--- !u!21 &-9\nMaterial: {}\n"
    def evaluate(self,raw,reason=None):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"scene.unity"
            p.write_bytes(raw.encode("utf8") if isinstance(raw,str) else raw)
            if reason:
                with self.assertRaisesRegex(a.a.Rejected,reason):a.stream_document(p,52)
            else:
                self.assertEqual(a.stream_document(p,52),a.a.doc_body(p,104,52,"RenderSettings"))
    def test_exact_small_reader_parity(self):
        self.evaluate(self.good)
        self.evaluate("\ufeff"+self.good.replace("\n","\r\n"))
        self.evaluate(self.good.split("--- !u!21")[0].rstrip())
    def test_later_duplicate_anchor(self):
        self.evaluate(self.good+"--- !u!1 &1\nGameObject: {}\n","bad_yaml_anchors")
    def test_later_duplicate_target(self):
        self.evaluate(self.good+"--- !u!104 &52\nRenderSettings: {}\n","bad_yaml_anchors")
    def test_invalid_later_anchor(self):
        self.evaluate(self.good+"--- !u!1 &0\nGameObject: {}\n","bad_yaml_anchors")
        self.evaluate(self.good+"--- !u!1 &9223372036854775808\nGameObject: {}\n","bad_yaml_anchors")
    def test_wrong_class_and_stripped(self):
        self.evaluate(self.good.replace("!u!104 &52","!u!21 &52"),"actual_native_document_missing_or_wrong_class")
        self.evaluate(self.good.replace("!u!104 &52","!u!104 &52 stripped"),"actual_native_document_missing_or_wrong_class")
    def test_missing_target(self):
        self.evaluate(self.good.replace("&52","&53"),"actual_native_document_missing_or_wrong_class")
    def test_duplicate_yaml_key(self):
        self.evaluate(self.good.replace("  m_Fog: 1","  m_Fog: 1\n  m_Fog: 0"),"duplicate_yaml_field")
    def test_wrong_document_schema(self):
        self.evaluate(self.good.replace("RenderSettings:","NotRenderSettings:"),"actual_native_document_schema")
    def test_invalid_later_utf8(self):
        with self.assertRaises(UnicodeError):self.evaluate(self.good.encode()+b"\xff")
    def test_stream_budgets(self):
        for k,v,r in (("MAX_STREAM_BYTES",32,"stream_document_budget"),("MAX_LINE_CHARS",24,"stream_line_budget"),("MAX_TARGET_CHARS",8,"stream_target_budget"),("MAX_ANCHORS",2,"bad_yaml_anchors")):
            with self.subTest(k=k),patch.object(a,k,v):self.evaluate(self.good,r)
    def test_malformed_later_anchor(self):
        self.evaluate(self.good+"--- !u!1 &bad\nGameObject: {}\n","malformed_unity_anchor")
    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"target";p.write_text(self.good)
            q=Path(d)/"scene.unity";q.symlink_to(p)
            with self.assertRaisesRegex(a.a.Rejected,"unsafe_stream_document"):a.stream_document(q,52)
if __name__=="__main__":unittest.main()

