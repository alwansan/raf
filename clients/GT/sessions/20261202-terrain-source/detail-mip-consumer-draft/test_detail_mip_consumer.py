import copy
import json
from pathlib import Path
import unittest
from detail_mip_consumer import *
from tools.gt_top_engine_mip_import import audit as base

class Controls(unittest.TestCase):
    def test_rectangular_all_lower_texels(self):
        raw,x=rectangular_calibration()
        self.assertEqual(len(raw),208)
        self.assertEqual(validate_reference(x),43)
        self.assertEqual([len(l['points']) for l in x['levels']],[64,32,8,2,1])
    def test_odd_geometry(self):
        rows=mip.layout(7,5,3,12)
        raw=bytes(sum(r[3] for r in rows))
        x=dict(width=7,height=5,mips=3,format=12,levels=reference(raw,7,5,3,12))
        self.assertEqual(validate_reference(x),7)
    def test_equal_extent_mip_swap_changes_oracle(self):
        raw,x=rectangular_calibration()
        swapped=raw[:-32]+raw[-16:]+raw[-32:-16]
        y=reference(swapped,16,8,5,12)
        self.assertEqual(len(swapped),len(raw))
        self.assertNotEqual(y[-1]['expected'],x['levels'][-1]['expected'])
        self.assertNotEqual(y[-2]['expected'],x['levels'][-2]['expected'])
    def test_duplicate_points_rejected(self):
        _,x=rectangular_calibration()
        x['levels'][1]['points'][1]=x['levels'][1]['points'][0]
        with self.assertRaises(base.Failure):validate_reference(x)
    def test_wrong_level_rejected(self):
        _,x=rectangular_calibration()
        x['levels'][-1]['level']=3
        with self.assertRaises(base.Failure):validate_reference(x)
    def test_missing_channels_rejected(self):
        _,x=rectangular_calibration();x['levels'][1]['expected'].pop()
        with self.assertRaises(base.Failure):validate_reference(x)
    def test_actual_editor_exact_patch(self):
        path=Path(base.__file__).with_name('MipImportValidation.cs')
        s=editor_source(path.read_text())
        self.assertIn('cfg.items.Length==6&&cfg.calibration.Length==3',s)
        self.assertIn('l.points.Length<=65536',s)
        self.assertIn('tr.phase="imported_geometry_unproven"',s)
        self.assertNotIn('StageBlob(cfg.link_shader,root,priv);',s)
        self.assertIn('NativeTransaction(item,priv,root,compute,tr);',s)
        with self.assertRaises(base.Failure):editor_source(s)
    def sample_rows(self):
        return [dict(source_lower_levels=n,expected_lower_texels=10,lower_levels_compared=n,
                     lower_texels_compared=10,lower_texels_different=0,lower_levels_different=0,
                     native_oracle_mismatch_channels=0,native_saved_chain_verified=True,png_gpu_rollback_exact=True,
                     imported_geometry_equal=True,imported_srgb_equal=True,imported_mipmap_enabled=True)
                for n in [8,8,8,7,7,7]]
    def test_aggregate_exact_not_production(self):
        q=aggregate(self.sample_rows(),60)
        self.assertEqual(q['status'],STATUS)
        self.assertTrue(q['all_png_lower_mips_equal_within_tolerance'])
        self.assertFalse(q['all_mip_export_parity_verified'])
        self.assertFalse(q['production_integration'])
    def test_observed_regeneration_drift(self):
        rows=self.sample_rows();rows[0].update(lower_texels_different=1,lower_levels_different=1)
        q=aggregate(rows,60)
        self.assertEqual(q['status'],STATUS)
        self.assertFalse(q['all_png_lower_mips_equal_within_tolerance'])
    def test_incomplete_not_equal(self):
        rows=self.sample_rows();rows[0].update(lower_texels_compared=0,lower_levels_compared=0,native_saved_chain_verified=False,png_gpu_rollback_exact=False)
        q=aggregate(rows,60)
        self.assertFalse(q['all_lower_texels_compared'])
        self.assertEqual(q['status'],'PARTIAL_SCOPED_DETAIL_NATIVE_MIP_ABA')
    def test_budget_partition_reject(self):
        rows=self.sample_rows();rows[0]['lower_texels_different']=11
        with self.assertRaises(base.Failure):aggregate(rows,60)
    def test_receipt_no_private_details(self):
        q=json.dumps(aggregate(self.sample_rows(),60))
        for value in LABELS:self.assertNotIn(value,q)
        self.assertNotIn('guid',q)
if __name__=='__main__':
    unittest.main()
