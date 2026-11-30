import unittest
from tools.gt_top_engine_mip_import import audit as a
class Controls(unittest.TestCase):
    def test_three_routes(self):
        self.assertEqual(a.route(10,0,1),"bc1_color");self.assertEqual(a.route(12,0,0),"bc3_color")
        self.assertEqual(a.route(12,3,0),"bc3_normal");self.assertIsNone(a.route(12,3,1))
    def test_grid(self):
        self.assertEqual(a.coords(2,2),[(0,0),(1,0),(0,1),(1,1)])
        self.assertEqual(len(a.coords(4096,1024)),64)
    def test_calibration_asymmetric_and_mip_specific(self):
        for f,s in ((10,False),(12,True)):
            raw,c=a.calibration(f,s)
            self.assertEqual(len(c["levels"]),4)
            self.assertNotEqual(c["levels"][0]["expected"][:4],c["levels"][0]["expected"][-4:])
            self.assertNotEqual(c["levels"][0]["expected"][:4],c["levels"][-1]["expected"])
    def test_srgb_oracle(self):
        v=((128/255+.055)/1.055)**2.4
        self.assertEqual(a.raw_match([v,v,v,1],[128,128,128,255],True),[0,0,0,0])
        self.assertEqual(a.raw_match([v,v,v,1],[128,128,128,255],False),[1,1,1,0])
    def test_wrong_mip_and_channel(self):
        self.assertEqual(a.diff([0,0,0,1],[1,0,0,1]),(1,[1,0,0,0]))
    def test_native_raw_identity(self):
        _,x=a.calibration(10,False);x["raw_sha256"]="expected"
        with self.assertRaises(a.Failure):a.check_native(x,dict(raw_sha256="other"))
    def test_nonfinite(self):
        with self.assertRaises(a.Failure):a.raw_match([float("nan"),0,0,0],[0,0,0,0],False)
    def test_missing_readback(self):
        with self.assertRaises(a.Failure):a.diff([],[])
    def test_known_dds_bc1_bc3_block(self):
        import struct
        color=struct.pack("<HHI",0xf800,0,0)
        self.assertEqual(a.decode(color,4,4,10).getpixel((3,3)),(255,0,0,255))
        self.assertEqual(a.decode(bytes([47,0])+bytes(6)+color,4,4,12).getpixel((3,3)),(255,0,0,47))
    def test_rectangular_and_truncated_dds(self):
        import struct
        r=struct.pack("<HHI",0xf800,0,0);g=struct.pack("<HHI",0x07e0,0,0)
        img=a.decode(r+g,7,3,10)
        self.assertEqual(img.size,(7,3))
        self.assertEqual(img.getpixel((0,2)),(255,0,0,255))
        self.assertEqual(img.getpixel((6,2)),(0,255,0,255))
        with self.assertRaisesRegex(a.Failure,"decode_extent"):a.decode(r+g[:-1],7,3,10)
    def test_private_receipt_missing_input(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            s=a.private_receipt_state(Path(d),"123-1")
            self.assertEqual(s["receipt_readiness"],"private_input_missing")
            self.assertFalse(s["editor_receipt_present"])
    def test_private_receipt_missing_guard(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            p=Path(d);(p/"input.json").write_text("{}");(p/"receipt.json").write_text("{}")
            s=a.private_receipt_state(p,"123-1")
            self.assertEqual(s["receipt_readiness"],"editor_guard_missing")
            self.assertTrue(s["editor_receipt_present"])
    def test_private_receipt_wrong_run_guard(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            p=Path(d);(p/"input.json").write_text("{}");(p/"editor-output-private").write_text("other")
            s=a.private_receipt_state(p,"123-1")
            self.assertEqual(s["receipt_readiness"],"editor_guard_run_mismatch")
            self.assertFalse(s["editor_guard_run_matches"])
    def test_private_receipt_after_guard(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            p=Path(d);(p/"input.json").write_text("{}");(p/"editor-output-private").write_text("123-1\n")
            self.assertEqual(a.private_receipt_state(p,"123-1")["receipt_readiness"],"editor_receipt_missing")
            (p/"receipt.json").write_text("{}")
            self.assertEqual(a.private_receipt_state(p,"123-1")["receipt_readiness"],"ready_for_receipt_validation")
    def test_signed_binary32_bias_transport(self):
        self.assertEqual(a.signed_binary32_transport(0),0)
        self.assertEqual(a.signed_binary32_transport(0x3f800000),1065353216)
        self.assertEqual(a.signed_binary32_transport(0xbf800000),-1082130432)
        self.assertEqual(a.signed_binary32_transport(0x80000000),-2147483648)
        with self.assertRaises(a.Failure):a.signed_binary32_transport(2**32)
    def test_exact_transaction_sample_controls(self):
        self.assertTrue(a.exact_samples([0,0,0,1],[0,0,0,1]))
        self.assertFalse(a.exact_samples([0,0,0,1],[0,0,0,.999]))
        with self.assertRaises(a.Failure):a.exact_samples([float("nan"),0,0,1],[0,0,0,1])
        with self.assertRaises(a.Failure):a.exact_samples([],[])
    def fixture_transactions(self):
        x=[];rows=[];trs=[]
        for label in a.CLASSES:
            base=[0,0,0,1];changed=[1,0,0,1]
            levels=[dict(level=0,width=2,height=2,expected=[0,0,0,255]),dict(level=1,width=1,height=1,expected=[0,0,0,255])]
            x.append(dict(label=label,guid="1"*32,file_id=2800000,raw_sha256="raw",width=2,height=2,mips=2,format=10,srgb=False,levels=levels,source_sampler=dict(a.AUTHORED_SAMPLER)))
            rows.append(dict(label=label,levels=[dict(level=k,width=2-k,height=2-k,native=base,imported=changed if k else base) for k in range(2)]))
            t=dict(label=label,phase="complete",guid="1"*32,file_id=2800000,raw_sha256="raw",width=2,height=2,mips=2,format=10,srgb=False,
              deleted_guid_lookup="empty",levels=[dict(level=k,width=2-k,height=2-k,saved=base,restored=changed if k else base) for k in range(2)])
            t.update({k:True for k in ("native_importer","readable","source_sampler_exact","png_restored","meta_restored","native_removed","restored_identity","source_guid_only_one_path","delete_returned_true","png_files_absent","existing_png_guid_absent","png_object_absent","existing_native_guid_absent_after_rollback")})
            t.update({k:True for k in a.STORAGE_FIELDS})
            t.update(importer_kind="native_format",saved_sampler=dict(a.AUTHORED_SAMPLER),snapshot_proof={k:True for k in ("saved_asset_snapshot_sha_match","saved_meta_snapshot_sha_match","saved_native_meta_guid_match","saved_native_meta_schema_match","saved_native_meta_main_id_match")})
            trs.append(t)
        return dict(items=x),dict(items=rows,transactions=trs)
    def test_complete_native_transaction(self):
        x,r=self.fixture_transactions()
        q=a.verify_transactions(x,r,[True]*3)
        self.assertEqual(len(q),3)
        self.assertTrue(all(z["lower_preexisting_different_samples"]==1 and z["lower_after_native_different_samples"]==0 for z in q))
    def test_transaction_rejects_wrong_fileid(self):
        x,r=self.fixture_transactions();r["transactions"][0]["file_id"]=2800001
        with self.assertRaisesRegex(a.Failure,"native_transaction_identity"):a.verify_transactions(x,r,[True]*3)
    def test_transaction_rejects_raw_and_sampler_drift(self):
        for key,val,reason in (("raw_sha256","other","native_transaction_identity"),("source_sampler_exact",False,"native_transaction_gate")):
            x,r=self.fixture_transactions();r["transactions"][1][key]=val
            with self.assertRaisesRegex(a.Failure,reason):a.verify_transactions(x,r,[True]*3)
    def test_transaction_rejects_rollback_sample_and_file_drift(self):
        x,r=self.fixture_transactions()
        r["transactions"][0]["levels"][1]["restored"]=[0,0,0,1]
        with self.assertRaisesRegex(a.Failure,"rollback_imported_gpu_drift"):a.verify_transactions(x,r,[True]*3)
        with self.assertRaisesRegex(a.Failure,"original_png_meta_not_restored"):a.verify_transactions(x,r,[True,False,True])
    def test_transaction_rejects_native_gpu_drift(self):
        x,r=self.fixture_transactions();r["transactions"][2]["levels"][1]["saved"]=[.001,0,0,1]
        with self.assertRaisesRegex(a.Failure,"saved_native_gpu_drift"):a.verify_transactions(x,r,[True]*3)
    def test_deleted_guid_cache_requires_no_live_asset(self):
        x,r=self.fixture_transactions()
        r["transactions"][0]["deleted_guid_lookup"]="cached_deleted_path"
        self.assertEqual(a.verify_transactions(x,r,[True]*3)[0]["deleted_guid_lookup"],"cached_deleted_path")
        r["transactions"][0]["existing_png_guid_absent"]=False
        with self.assertRaisesRegex(a.Failure,"native_transaction_gate"):a.verify_transactions(x,r,[True]*3)
    def test_unexpected_deleted_guid_path_rejected(self):
        x,r=self.fixture_transactions();r["transactions"][1]["deleted_guid_lookup"]="unexpected_path"
        with self.assertRaisesRegex(a.Failure,"deleted_guid_lookup"):a.verify_transactions(x,r,[True]*3)
    def test_safe_checkpoint_allowlist(self):
        x,r=self.fixture_transactions();t=r["transactions"][0]
        t["phase"]="verify_deleted_guid_lookup";t["deleted_guid_lookup"]="cached_deleted_path"
        q=a.safe_checkpoint(t,a.CLASSES)
        self.assertEqual(q["deleted_guid_lookup"],"cached_deleted_path")
        self.assertNotIn("guid",q);self.assertNotIn("raw_sha256",q)
        t["phase"]="unapproved_private_text"
        self.assertIsNone(a.safe_checkpoint(t,a.CLASSES))
    def test_generic_native_importer_requires_independent_storage(self):
        x,r=self.fixture_transactions();t=r["transactions"][0]
        t.update(importer_kind="generic_asset",native_importer=False)
        self.assertTrue(a.verify_transactions(x,r,[True]*3)[0]["native_storage_identity_verified"])
        t["snapshot_proof"]["saved_native_meta_schema_match"]=False
        with self.assertRaisesRegex(a.Failure,"native_storage_identity"):a.verify_transactions(x,r,[True]*3)
    def test_native_type_alone_insufficient(self):
        x,r=self.fixture_transactions();r["transactions"][0]["saved_main_asset"]=False
        with self.assertRaisesRegex(a.Failure,"native_storage_identity"):a.verify_transactions(x,r,[True]*3)
    def test_other_importer_not_accepted(self):
        x,r=self.fixture_transactions();r["transactions"][0].update(importer_kind="other",native_importer=False)
        with self.assertRaisesRegex(a.Failure,"native_storage_identity"):a.verify_transactions(x,r,[True]*3)
    def test_sampler_fields_independently_compared(self):
        x,r=self.fixture_transactions();r["transactions"][1]["saved_sampler"]["wrap_u"]=3
        with self.assertRaisesRegex(a.Failure,"native_sampler_bits"):a.verify_transactions(x,r,[True]*3)
    def test_private_snapshot_meta_and_digest(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            p=Path(d);asset=b"authored asset";meta=b"fileFormatVersion: 2\nguid: "+b"1"*32+b"\nNativeFormatImporter:\n  mainObjectFileID: 2800000\n"
            (p/"saved-calibration.asset.bytes").write_bytes(asset)
            (p/"saved-calibration.meta.bytes").write_bytes(meta)
            t=dict(label="calibration",guid="1"*32,file_id=2800000,saved_asset_sha256=a.digest(asset),saved_meta_sha256=a.digest(meta))
            self.assertTrue(all(a.snapshot_proof(p,t).values()))
            (p/"saved-calibration.meta.bytes").write_bytes(meta.replace(b"2800000",b"2800001"))
            q=a.snapshot_proof(p,t);self.assertFalse(q["saved_meta_snapshot_sha_match"]);self.assertFalse(q["saved_native_meta_main_id_match"])
    def test_diagnosis_preserves_independent_successes(self):
        x,r=self.fixture_transactions();t=r["transactions"][0];t["saved_main_asset"]=False
        q=a.transaction_diagnosis(x["items"][0],r["items"][0],t)
        self.assertFalse(q["accepted"]);self.assertEqual(q["first_failed_gate"],"native_storage_identity")
        self.assertEqual(q["native_exact_sample_levels"],2)
        self.assertEqual(q["rollback_exact_sample_levels"],2)
        self.assertNotIn("guid",q);self.assertNotIn("raw_sha256",q)
    def test_failure_reason_is_allowlisted(self):
        self.assertEqual(a.reason(a.Failure("native_sampler_bits")),"native_sampler_bits")
        self.assertEqual(a.reason(a.Failure("private unapproved text")),"other_or_schema_failure")
    def test_material_pointer_patch_exact_byte(self):
        g="1"*32;raw=("\n        m_Texture: {fileID: 2800000, guid: "+g+", type: 3}\n        m_Scale: {x: 1, y: 1}\n").encode()
        fixed=a.patch_texture_pointer(raw,g,2800000)
        self.assertEqual(fixed,raw.replace(b"type: 3",b"type: 2"))
    def test_material_pointer_patch_rejects_wrong_and_duplicate(self):
        g="1"*32;raw=("  m_Texture: {fileID: 2800000, guid: "+g+", type: 3}\n").encode()
        for b,guid in ((raw,"2"*32),(raw+raw,g),(raw.replace(b"type: 3",b"type: 2"),g)):
            with self.assertRaisesRegex(a.Failure,"material_pointer_byte"):a.patch_texture_pointer(b,guid,2800000)
    def material_link_fixture(self):
        obs=dict(pointer="expected",runtime_pointer="expected",entries=1,material_identity=True,shader_identity=True,
                 material_file_exact=True,meta_exact=True,saved_uv_exact=True,property_declared=True)
        t=dict(material_link_requested=True,material_link=dict(phase="complete",one_byte_verified=True,material_file_rollback=True,
             before=dict(obs),uncorrected=dict(obs,pointer="missing",runtime_pointer="missing"),corrected=dict(obs),restored=dict(obs)))
        return dict(label="bc1_color",weighted_graphs=11,material_link_enabled=True),t
    def test_material_link_expected_and_missing_negative(self):
        x,t=self.material_link_fixture()
        self.assertTrue(a.verify_material_link(x,t)["accepted"])
        t["material_link"]["uncorrected"]["pointer"]="expected"
        self.assertTrue(a.verify_material_link(x,t)["accepted"])
    def test_material_link_rejects_wrong_native_pointer(self):
        x,t=self.material_link_fixture();t["material_link"]["corrected"]["pointer"]="other"
        with self.assertRaisesRegex(a.Failure,"material_link_saved_pointer"):a.verify_material_link(x,t)
    def test_material_link_rejects_uv_and_rollback(self):
        x,t=self.material_link_fixture();t["material_link"]["restored"]["saved_uv_exact"]=False
        with self.assertRaisesRegex(a.Failure,"material_link_identity"):a.verify_material_link(x,t)
        x,t=self.material_link_fixture();t["material_link"]["material_file_rollback"]=False
        with self.assertRaisesRegex(a.Failure,"material_link_transaction"):a.verify_material_link(x,t)
    def test_material_link_no_private_identities_in_diagnosis(self):
        x,t=self.material_link_fixture();t["material_link"]["corrected"]["guid"]="private"
        q=a.link_diagnosis(x,t)
        self.assertNotIn("guid",q["observations"]["corrected"])
    def test_explicit_link_modes(self):
        cfg=dict(items=[dict(label=k,material_link_enabled=True,material_link=dict(property_name="_Authored",uv_bits=[0]*4)) for k in a.CLASSES],
                 calibration=[dict(label="calibration",material_link_enabled=False) for _ in range(2)])
        a.validate_link_modes(cfg)
        cfg["calibration"][0]["material_link"]={}
        with self.assertRaisesRegex(a.Failure,"material_link_calibration_mode"):a.validate_link_modes(cfg)
        del cfg["calibration"][0]["material_link"];cfg["items"][0]["material_link_enabled"]=False
        with self.assertRaisesRegex(a.Failure,"material_link_original_mode"):a.validate_link_modes(cfg)
    def test_material_link_requires_explicit_request(self):
        x,t=self.material_link_fixture();t["material_link_requested"]=False
        with self.assertRaisesRegex(a.Failure,"material_link_transaction"):a.verify_material_link(x,t)
    def test_missing_material_files_diagnostic_not_early_exception(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            p=Path(d);m=dict(asset_path="synthetic.mat",sha256=a.digest(b"m"),meta_sha256=a.digest(b"meta"))
            q=a.link_file_diagnosis(p,[m,m])
            self.assertEqual(q["original_material_and_dummy_files_expected"],1)
            self.assertEqual(q["original_material_and_dummy_files_present"],0)
            self.assertFalse(q["material_link_final_file_parity"])
            (p/"synthetic.mat").write_bytes(b"m");(p/"synthetic.mat.meta").write_bytes(b"meta")
            self.assertTrue(a.link_file_diagnosis(p,[m,m])["material_link_final_file_parity"])
    def test_missing_link_observation_safe(self):
        q=a.link_diagnosis(dict(label="bc1_color"),dict(material_link=None))
        self.assertFalse(q["link_requested"]);self.assertEqual(q["observations"],{})
if __name__=="__main__":unittest.main()
