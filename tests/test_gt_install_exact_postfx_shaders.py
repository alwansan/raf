"""Authored fixtures only. Never an actual source or Unity receipt."""
import copy,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts import gt_original_postfx_same_export_transaction as tx
from scripts import gt_install_exact_postfx_shaders as installer
def receipt():
    return dict(run=installer.RUN,job=installer.JOB,head=installer.HEAD,conclusion="success",artifact=1,independent_aggregate_pass=True,private_cleanup_pass=True,actual_observed=True,
      stage=dict(status="STAGED_POSTFX_EXACT_EXPORT_ANDROID_BUNDLE",source_export_targets=14,original_meta_pairs=14,payload_files=43,source_shader_objects=165,source_passes=69,source_subshaders=16,full_export_byte_exact_rollback=True,source_and_trace_rehashed=True,exact_transaction_bytes_copied=True),
      observed=dict(status="OBSERVED_POSTFX_EXACT_EXPORT_ANDROID_BUNDLE",editor_phase="complete",editor_child_exit=0,log_error_lines=0,preErrors=0,postErrors=0,imported=14,exactGuidsBefore=14,exactGuidsAfter=14,original_export_guid_localfileid_import_verified=True,original_export_meta_bytes_unchanged=True,payload_files_unchanged=43,target_counts=[0,0,0,14],topology_counts=[0,0,14],serialized_passes_counted=69,bundle_bytes=1,original_program_equivalence=False,all_variants_verified=False,game_runtime_verified=False,production=False,device=False,XAPK=False))
class RetainedControls(unittest.TestCase):
    def test_authored_receipt_shape(self):installer.admit_receipt(receipt())
    def test_bad_identity(self):
        for k,v in (("run",0),("job",0),("head","other"),("conclusion","failure")):
            r=receipt();r[k]=v
            with self.assertRaisesRegex(ValueError,"exact_editor_receipt_identity"):installer.admit_receipt(r)
    def test_prepared_not_actual(self):
        for k,v in (("actual_observed",False),("artifact",0),("independent_aggregate_pass",False),("private_cleanup_pass",False)):
            r=receipt();r[k]=v
            with self.assertRaisesRegex(ValueError,"exact_editor_receipt_provenance"):installer.admit_receipt(r)
    def test_bad_stage(self):
        for k,v in (("original_meta_pairs",13),("source_export_targets",13),("full_export_byte_exact_rollback",False),("source_and_trace_rehashed",False)):
            r=receipt();r["stage"][k]=v
            with self.assertRaisesRegex(ValueError,"exact_editor_stage"):installer.admit_receipt(r)
    def test_bad_editor(self):
        for k,v in (("preErrors",1),("log_error_lines",1),("editor_child_exit",2)):
            r=receipt();r["observed"][k]=v
            with self.assertRaisesRegex(ValueError,"exact_editor_compile"):installer.admit_receipt(r)
    def test_bad_guid(self):
        for k,v in (("exactGuidsBefore",13),("exactGuidsAfter",13),("original_export_meta_bytes_unchanged",False),("payload_files_unchanged",42)):
            r=receipt();r["observed"][k]=v
            with self.assertRaisesRegex(ValueError,"exact_editor_guid"):installer.admit_receipt(r)
    def test_bad_serialization(self):
        for k,v in (("target_counts",[0,0,1,13]),("topology_counts",[0,1,13]),("serialized_passes_counted",68),("bundle_bytes",0)):
            r=receipt();r["observed"][k]=v
            with self.assertRaisesRegex(ValueError,"exact_editor_serialized"):installer.admit_receipt(r)
    def test_bad_scope(self):
        for k in ("original_program_equivalence","all_variants_verified","game_runtime_verified","production","device","XAPK"):
            r=receipt();r["observed"][k]=True
            with self.assertRaisesRegex(ValueError,"exact_editor_scope"):installer.admit_receipt(r)
    def fixture(self,t):
        root=Path(t);project=root/"project";p=project/"Assets/fixture.shader";p.parent.mkdir(parents=True)
        name="Hidden/Post FX/Fixture";old=('Shader "'+name+'" { SubShader { Pass {} } }').encode()
        new='Shader "'+name+'" { SubShader { Pass { CGPROGRAM\n#pragma vertex vert\nENDCG } } }'
        meta=b"fileFormatVersion: 2\nguid: "+b"a"*32+b"\nShaderImporter:\n"
        p.write_bytes(old);Path(str(p)+".meta").write_bytes(meta);(project/"Assets/other.mat").write_bytes(b"other")
        return root,project,p,name,old,new,meta
    def test_retain_exact(self):
        with tempfile.TemporaryDirectory() as t:
            root,project,p,name,old,new,meta=self.fixture(t);seen=[]
            def guard(*args):seen.append(p.read_bytes())
            q=tx.transaction(project,root/"backup",{name:p},{name:new},{"Fixture.cginc":"// include"},b"notice",observer=guard,retain_installed=True)
            self.assertTrue(q["full_project_snapshot_exact_except_planned"]);self.assertFalse(q["full_project_byte_exact_rollback"])
            self.assertEqual(p.read_bytes(),new.encode());self.assertEqual(seen,[new.encode()])
            self.assertEqual(Path(str(p)+".meta").read_bytes(),meta);self.assertEqual((root/"backup/fixture.shader").read_bytes(),old)
            self.assertEqual((project/"Assets/other.mat").read_bytes(),b"other")
    def test_retain_missing_guard(self):
        with tempfile.TemporaryDirectory() as t:
            root,project,p,name,old,new,meta=self.fixture(t);before=tx.snapshot(project)
            with self.assertRaisesRegex(ValueError,"retained_commit_guard"):tx.transaction(project,root/"backup",{name:p},{name:new},{},b"notice",retain_installed=True)
            self.assertEqual(tx.snapshot(project),before);self.assertFalse((root/"backup").exists())
    def test_retain_guard_failure_rolls_back(self):
        with tempfile.TemporaryDirectory() as t:
            root,project,p,name,old,new,meta=self.fixture(t);before=tx.snapshot(project)
            def guard(*args):raise ValueError("source_rehash")
            with self.assertRaisesRegex(ValueError,"source_rehash"):tx.transaction(project,root/"backup",{name:p},{name:new},{"Fixture.cginc":"// include"},b"notice",observer=guard,retain_installed=True)
            self.assertEqual(tx.snapshot(project),before);self.assertEqual((root/"backup/fixture.shader").read_bytes(),old)
    def test_retain_missing_target_no_fallback(self):
        with tempfile.TemporaryDirectory() as t:
            root,project,p,name,old,new,meta=self.fixture(t);before=tx.snapshot(project)
            with self.assertRaisesRegex(ValueError,"transaction_population"):tx.transaction(project,root/"backup",{name:p},{name:new,"Hidden/Post FX/Absent":new},{},b"notice",observer=lambda *a:None,retain_installed=True)
            self.assertEqual(tx.snapshot(project),before);self.assertFalse((root/"backup").exists())
    def test_retain_unapproved_extra_no_mutation(self):
        with tempfile.TemporaryDirectory() as t:
            root,project,p,name,old,new,meta=self.fixture(t)
            (project/"Assets/unknown.shader").write_text('Shader "Hidden/Post FX/Unknown" {}')
            before=tx.snapshot(project)
            with self.assertRaisesRegex(ValueError,"restore_selection"):tx.transaction(project,root/"backup",{name:p},{name:new},{},b"notice",observer=lambda *a:None,retain_installed=True)
            self.assertEqual(tx.snapshot(project),before)
    def test_installer_rejects_before_transaction(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);a=SimpleNamespace(**{k:root/k for k in ("source","zip2","project","trace","prior","vendor_manifest","backup","exact_editor_receipt","output")})
            a.exact_editor_receipt.write_text('{"actual_observed":false}')
            with patch.object(tx,"run") as run:
                with self.assertRaisesRegex(ValueError,"exact_editor_receipt_identity"):installer.install(a)
                run.assert_not_called()
            self.assertFalse(a.output.exists())
