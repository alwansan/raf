import ast,inspect,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from tools.gt_distinct_rank_native_clones import audit as a
OLD=["a"*32,"b"*32,"c"*32];NEW=["d"*32,"e"*32,"f"*32]
def fixture():
    s="%YAML 1.1\n--- !u!21 &2100000\nMaterial:\n  m_SavedProperties:\n    m_TexEnvs:\n"
    for i,g in enumerate(OLD+["0"*32]):
        s+=f"      slot{i}:\n        m_Texture: {{fileID: {2800000 if i<3 else 0}, guid: {g}, type: {3 if i<3 else 0}}}\n        m_Scale: {{x: 1, y: 1}}\n        m_Offset: {{x: 0, y: 0}}\n"
    return s.encode()
class Controls(unittest.TestCase):
    def test_prior(self):self.assertEqual(a.history()["typed_importer_pptrs"],57)
    def test_guid_uniqueness(self):
        it=iter(NEW);self.assertEqual(a.fresh_guids(OLD,3,lambda:next(it)),NEW)
    def test_guid_collision(self):
        with self.assertRaisesRegex(a.base.Failure,"clone_guid_collision"):a.fresh_guids(OLD,1,lambda:OLD[0])
    def test_exact_three_patch(self):
        raw=fixture();fixed=a.patch_clones(raw,dict(zip(OLD,NEW)))
        self.assertEqual(len(raw),len(fixed));self.assertEqual(fixed.count(b"type: 2"),3)
        for g in NEW:self.assertIn(g.encode(),fixed)
        for g in OLD:self.assertNotIn(g.encode(),fixed)
    def test_other_occurrence_blocks(self):
        raw=fixture()+b"  m_Name: "+OLD[0].encode()+b"\n"
        with self.assertRaisesRegex(a.base.Failure,"clone_patch_ambiguous"):a.patch_clones(raw,dict(zip(OLD,NEW)))
    def test_embedded_document_blocks(self):
        with self.assertRaisesRegex(a.base.Failure,"selected_material_storage"):a.material_body(fixture()+b"--- !u!21 &2\nMaterial: {}\n")
    def test_wrong_type_blocks(self):
        with self.assertRaises(a.base.Failure):a.patch_clones(fixture().replace(b"type: 3",b"type: 2",1),dict(zip(OLD,NEW)))
    def test_malformed_guid_mapping(self):
        with self.assertRaisesRegex(a.base.Failure,"clone_patch_population"):a.patch_clones(fixture(),dict(zip(OLD,[NEW[0]]*3)))
    def test_stage_entry_reaches_source_boundary(self):
        # Real historical receipt checks; no original assets or Unity.
        # Only the source population boundary is replaced with a sentinel.
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            args=SimpleNamespace(private=root/"private",unity_project=root/"unity",
                                 pre_receipt=root/"pre.json",plan=root/"plan.json")
            args.pre_receipt.write_text(json.dumps(dict(status=a.shared.PRE,source_targets=42)))
            args.plan.write_text("{}")
            out={}
            with patch.object(a.shared,"population",side_effect=a.base.Failure("authored_source_boundary")) as population:
                with self.assertRaisesRegex(a.base.Failure,"^authored_source_boundary$"):
                    a.stage(args,out)
                population.assert_called_once_with(args,acquire=False)
            self.assertEqual(out["phase"],"source_stage_identity")
            self.assertFalse(args.private.exists())
            self.assertFalse(args.unity_project.exists())
    def test_real_observer_history_and_source_construction(self):
        observer=a.adm.observer_history()
        bc,rc=observer.observer_sources()
        self.assertIn("public static partial class MipImportValidation",bc)
        self.assertIn("png_sha256,meta_sha256;",bc)
        self.assertIn("public static void UnusedTextureOnlyRun(){",bc)
        self.assertIn("RankProbeCheckpoint",rc)
        self.assertEqual(rc.count("public static void Run(){"),1)
        self.assertEqual((a.HERE/"Rank2NativeClones.cs").read_text().count("public static void Run(){"),1)
    def test_qualified_stage_verify_interfaces(self):
        # Check the actual imported Python call targets and signatures, not
        # mocks that would silently accept a missing/renamed interface.
        modules={"base","adm","shared","extra","scope","exp","protected","mip",
                 "graph","resources","prestage","fanout","candidate"}
        count=0
        for fn in (a.stage,a.verify,a.levels,a.readback,a.good_row):
            for call in ast.walk(ast.parse(inspect.getsource(fn))):
                if not isinstance(call,ast.Call):continue
                target=call.func;names=[]
                while isinstance(target,ast.Attribute):
                    names.append(target.attr);target=target.value
                if not isinstance(target,ast.Name) or target.id not in modules:continue
                with self.subTest(target=target.id,attributes=names):
                    obj=getattr(a,target.id)
                    for name in reversed(names):obj=getattr(obj,name)
                    self.assertTrue(callable(obj))
                    self.assertFalse(any(isinstance(arg,ast.Starred) for arg in call.args))
                    self.assertTrue(all(k.arg is not None for k in call.keywords))
                    inspect.signature(obj).bind(*([None]*len(call.args)),
                                                **{k.arg:None for k in call.keywords})
                count+=1
        self.assertGreaterEqual(count,20)
    def verify_fixture(self,root):
        project=root/"export";assets=project/"Assets";assets.mkdir(parents=True)
        f=assets/"authored.txt";f.write_bytes(b"authored original")
        private=root/"private";private.mkdir()
        args=SimpleNamespace(project=project,private=private,run_id="authored-1",exit_code=2)
        cfg=dict(run_id=args.run_id,protected=a.protected.protect(project,[f]))
        (private/"input.json").write_text(json.dumps(cfg))
        (private/"editor-output-private").write_text(args.run_id+"\n")
        return args,f
    def test_verify_missing_editor_receipt_is_not_success(self):
        with tempfile.TemporaryDirectory() as d:
            args,_=self.verify_fixture(Path(d));out={}
            with self.assertRaisesRegex(a.base.Failure,"^editor_receipt$"):a.verify(args,out)
            self.assertTrue(out["original_export_bytes_unchanged"])
            self.assertEqual(out["receipt_readiness"],"editor_receipt_missing")
            self.assertEqual(out["phase"],"verify_editor_receipt")
    def test_verify_changed_original_stops_before_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            args,f=self.verify_fixture(Path(d));out={}
            f.write_bytes(b"changed")
            with self.assertRaisesRegex(a.base.Failure,"^original_export_changed$"):a.verify(args,out)
            self.assertFalse(out["original_export_bytes_unchanged"])
            self.assertEqual(out["phase"],"verify_original_export")
if __name__=="__main__":unittest.main()
