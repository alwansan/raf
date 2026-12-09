import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import gt_install_exact_postfx_histogram as tx
from scripts.gt_install_original_compute_resources import snapshot
from scripts.gt_postfx_histogram_same_export import Controls as Base
from scripts.restore_postfx_shaders import INCLUDES

SOURCE='#include "Common.cginc"\n#include "EyeAdaptation.cginc"\n#pragma kernel KEyeHistogram\n#pragma kernel KEyeHistogramClear\nvoid Gather(){}\nvoid Clear(){}\n'
INCS={"Common.cginc":"// common","EyeAdaptation.cginc":"#define HISTOGRAM_BINS 64\n#define HISTOGRAM_THREAD_X 16\n#define HISTOGRAM_THREAD_Y 16\n"}

class Controls(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name)
        self.p,self.o,self.g,self.k,self.trace=Base().fixture(self.root)
        self.om=Path(str(self.o)+".meta")
        self.backup=self.root/"backup"
        self.output=self.p/tx.DEST;self.dm=Path(str(self.output)+".meta")
        for n,s in INCS.items():
            p=self.p/INCLUDES/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
        self.marker=self.p/"unchanged";self.marker.write_bytes(b"other")
        self.orig=self.o.read_bytes();self.origmeta=self.om.read_bytes()
        self.before=snapshot(self.p)
    def install(self,names=None,source=SOURCE):
        with patch.object(tx,"verified_source",return_value=source):
            return tx.install_candidate(self.p,self.backup,self.trace,self.k,b"fixture",INCS,["KEyeHistogram"] if names is None else names)
    def unchanged(self):
        self.assertEqual(snapshot(self.p),self.before)
        self.assertFalse(self.backup.exists())
    def test_exact(self):
        q=self.install()
        self.assertTrue(q["exact_migration_delta"] and q["exact_backup_pair"] and q["original_export_guid_preserved"])
        self.assertEqual(q["kernels"],1);self.assertFalse(q["original_guid_imported"])
        self.assertFalse(self.o.exists());self.assertFalse(self.om.exists())
        saved=self.backup/self.o.relative_to(self.p)
        self.assertEqual(saved.read_bytes(),self.orig)
        self.assertEqual(Path(str(saved)+".meta").read_bytes(),self.origmeta)
        self.assertEqual(self.dm.read_bytes(),tx.importer(self.g))
        self.assertIn(b"// #pragma kernel KEyeHistogramClear",self.output.read_bytes())
        self.assertIn(b"void Clear(){}",self.output.read_bytes())
        self.assertEqual(self.marker.read_bytes(),b"other")
    def test_two_original_names(self):
        with self.assertRaisesRegex(ValueError,"original_kernel_contract"):self.install(["KEyeHistogram","KEyeHistogramClear"])
        self.unchanged()
    def test_missing_pragma(self):
        with self.assertRaisesRegex(ValueError,"kernel_shape"):self.install(source=SOURCE.replace("#pragma kernel KEyeHistogramClear\n",""))
        self.unchanged()
    def test_duplicate_pragma(self):
        with self.assertRaisesRegex(ValueError,"kernel_shape"):self.install(source=SOURCE+"#pragma kernel KEyeHistogramClear\n")
        self.unchanged()
    def test_trace_wrong_type(self):
        self.trace["objects"][0]["export"]["type"]=3
        with self.assertRaisesRegex(ValueError,"trace_tuple"):self.install()
        self.unchanged()
    def test_duplicate_meta(self):
        (self.p/"Assets/dup.meta").write_bytes(self.origmeta)
        self.before=snapshot(self.p)
        with self.assertRaisesRegex(ValueError,"meta_identity"):self.install()
        self.unchanged()
    def test_include_mismatch(self):
        (self.p/INCLUDES/"Common.cginc").write_text("// drift")
        self.before=snapshot(self.p)
        with self.assertRaisesRegex(ValueError,"include_identity"):self.install()
        self.unchanged()
    def test_destination_conflict(self):
        self.dm.parent.mkdir(parents=True);self.dm.write_bytes(b"foreign")
        self.before=snapshot(self.p)
        with self.assertRaisesRegex(ValueError,"destination_conflict"):self.install()
        self.unchanged()
    def test_casefold_resource_conflict(self):
        other=self.p/"Assets/Other/Resources/Shaders/eyehistogram.asset"
        other.parent.mkdir(parents=True);other.write_bytes(b"foreign")
        self.before=snapshot(self.p)
        with self.assertRaisesRegex(ValueError,"resource_conflict"):self.install()
        self.unchanged()
    def test_second_backup_failure(self):
        saved=self.backup/self.o.relative_to(self.p)
        orig=tx.exclusive
        def fail(p,b,created):
            if p==Path(str(saved)+".meta"):raise OSError("authored backup failure")
            return orig(p,b,created)
        with patch.object(tx,"exclusive",side_effect=fail):
            with self.assertRaisesRegex(OSError,"authored backup"):self.install()
        self.assertEqual(snapshot(self.p),self.before)
        self.assertFalse(saved.exists())
    def test_late_meta_conflict(self):
        orig=tx.exclusive
        def fail(p,b,created):
            if p==self.dm:p.write_bytes(b"late foreign")
            return orig(p,b,created)
        with patch.object(tx,"exclusive",side_effect=fail):
            with self.assertRaises(FileExistsError):self.install()
        self.assertEqual(self.o.read_bytes(),self.orig);self.assertEqual(self.om.read_bytes(),self.origmeta)
        self.assertFalse(self.output.exists());self.assertEqual(self.dm.read_bytes(),b"late foreign")
    def test_second_delete_failure(self):
        orig=Path.unlink
        def fail(p,*args,**kw):
            if p==self.om:raise OSError("authored original delete failure")
            return orig(p,*args,**kw)
        with patch.object(Path,"unlink",autospec=True,side_effect=fail):
            with self.assertRaisesRegex(OSError,"authored original delete"):self.install()
        self.assertEqual(snapshot(self.p),self.before)
    def test_postcheck_rollback(self):
        with patch.object(tx,"metas",return_value={}):
            with self.assertRaisesRegex(ValueError,"unique_guid"):self.install()
        self.assertEqual(snapshot(self.p),self.before)
    def test_backup_scope(self):
        self.backup=self.p/"backup"
        with self.assertRaisesRegex(ValueError,"scope"):self.install()
        self.unchanged()

if __name__=="__main__":unittest.main()
