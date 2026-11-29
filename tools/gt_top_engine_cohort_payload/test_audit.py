import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from tools.gt_top_engine_cohort_payload import audit

class Payload(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(audit.classify_texture(dict(status="MATCH",dimensions_match=True,pixel_coordinates_compared=16)),"raw_rgba_exact")
    def test_empty_match_rejected(self):
        self.assertEqual(audit.classify_texture(dict(status="MATCH",dimensions_match=True,pixel_coordinates_compared=0)),"unproven")
    def test_declared_normal(self):
        row=dict(status="MISMATCH",dimensions_match=True,pixel_coordinates_compared=16,source_declared_export_semantics=dict(
            source_declared_transform_tested=True,source_declared_transform_match=True))
        self.assertEqual(audit.classify_texture(row),"declared_dxt5nm_exact")
        row["source_declared_export_semantics"]["source_declared_transform_tested"]=False
        self.assertEqual(audit.classify_texture(row),"mismatch")
    def test_missing_dimensions(self):
        self.assertEqual(audit.classify_texture(dict(status="MATCH",pixel_coordinates_compared=16)),"unproven")
    def test_unproven(self):
        self.assertEqual(audit.classify_texture(dict(status="UNPROVEN")),"unproven")
    def array_fixture(self,root):
        p=root/"array.png";p.write_bytes(b"synthetic png");m=root/"array.png.meta";m.write_bytes(b"grid 0 0")
        source=SimpleNamespace(obj=lambda *args:object())
        good=dict(private_grid_repair_applied=True,only_two_grid_digits_changed=True,GUID_preserved=True,
            png_bytes_unchanged=True,after_grid=dict(importer_grid_matches=True),pixel_comparison=dict(layers=2,
            top_mip_layers_exact=2,pillow_independent_top_mip_layers_exact=2,all_mip_byte_extents_verified=22,
            layer_order_distinguished=True,orientation_distinguished=True))
        return p,m,source,good
    def test_array_rollback(self):
        with TemporaryDirectory() as td:
            p,m,s,g=self.array_fixture(Path(td))
            def run(*args,**kw):m.write_bytes(b"grid 2 1");return g
            with patch.object(audit.selected_array,"run",side_effect=run):
                result=audit.array_transaction(s,("a",1),("1"*32,18700000),3,p,"grid 0 0")
            self.assertTrue(result["original_meta_restored"]);self.assertEqual(m.read_bytes(),b"grid 0 0")
            self.assertFalse(result["unity_import_verified"])
    def test_array_reject_wrong_layer(self):
        with TemporaryDirectory() as td:
            p,m,s,g=self.array_fixture(Path(td));g["pixel_comparison"]["top_mip_layers_exact"]=1
            def run(*args,**kw):m.write_bytes(b"grid 2 1");return g
            with patch.object(audit.selected_array,"run",side_effect=run):
                with self.assertRaises(ValueError):audit.array_transaction(s,("a",1),("1"*32,18700000),3,p,"grid 0 0")
            self.assertEqual(m.read_bytes(),b"grid 0 0")
    def test_array_rollback_on_failure(self):
        with TemporaryDirectory() as td:
            p,m,s,g=self.array_fixture(Path(td))
            def run(*args,**kw):m.write_bytes(b"grid 2 1");raise ValueError("synthetic")
            with patch.object(audit.selected_array,"run",side_effect=run):
                with self.assertRaises(ValueError):audit.array_transaction(s,("a",1),("1"*32,18700000),3,p,"grid 0 0")
            self.assertEqual(m.read_bytes(),b"grid 0 0")
    def test_array_wrong_extent(self):
        with TemporaryDirectory() as td:
            p,m,s,g=self.array_fixture(Path(td));g["pixel_comparison"]["all_mip_byte_extents_verified"]=21
            with patch.object(audit.selected_array,"run",return_value=g):
                with self.assertRaises(ValueError):audit.array_transaction(s,("a",1),("1"*32,18700000),3,p,"grid 0 0")
    def test_missing_stream_no_checkout(self):
        with TemporaryDirectory() as td:
            s=object.__new__(audit.FrozenSource);s.a=SimpleNamespace(original=Path(td));s.records={}
            with self.assertRaises(ValueError):s.stream("a.resS")
if __name__=="__main__":unittest.main()
