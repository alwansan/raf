import copy
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch
from tools.gt_reflection_probe_same_export import audit as a
from tools.gt_reflection_probe_export_contract import contract as c


def ptr(f=0, i=0):
    return {"m_FileID": f, "m_PathID": i}


def obj(name, cid, ident, data):
    return S(type=S(name=name, value=cid), path_id=ident, read_typetree=lambda **kw: data)


def fixture(owner):
    table = {}
    for n in range(a.OWNERS[owner]):
        ident, gid = n * 2 + 1, n * 2 + 2
        d = {k: 1.25 for k in c.FLOATS}
        d.update({k: 3 for k in c.INTS})
        d.update({k: 1 for k in c.FLAGS})
        d.update({k: {v: 0.5 for v in keys} for k, keys in c.VECTORS.items()})
        d.update({k: ptr() for k in c.NULL})
        d.update(m_CullingMask={"m_Bits": 4294967295}, m_GameObject=ptr(0, gid))
        table[ident] = obj("ReflectionProbe", 215, ident, d)
        table[gid] = obj("GameObject", 1, gid, {"m_Component": [{"component": ptr(0, ident)}]})
    return S(file=S(objects=table))


def sources():
    rows = {}
    for owner in a.OWNERS:
        rows.update(a.source_model(fixture(owner), owner))
    return rows


def traces():
    rows = sources()
    tr = []
    for n, owner in enumerate(a.OWNERS, 1):
        guid = format(n, "032x")
        for (k, ident), (gid, _) in rows.items():
            if k != owner:
                continue
            for cid, i in ((215, ident), (1, gid)):
                tr.append({"class_id": cid, "source": {"owner": k, "path_id": i},
                           "export": {"guid": guid, "file_id": i + 100, "type": 2}})
    def wrap(objects, **kw):
        return {"schema_version": 1, "export_instance": "a" * 32, "objects": objects, **kw}
    return rows, wrap(tr, nonexportable_probe_objects_skipped=0), wrap([{"class_id": 21}]), wrap([])


class TestProbeExport(unittest.TestCase):
    def test_plan(self):
        pins = a.plan()
        self.assertEqual(len(pins), 15)
        self.assertEqual(sum(p["bytes"] for p in pins.values()), 167041702)

    def test_source_population(self):
        self.assertEqual(len(sources()), 4)

    def test_source_reciprocity(self):
        e = fixture("level1")
        e.file.objects[2].read_typetree = lambda **kw: {"m_Component": []}
        with self.assertRaisesRegex(a.a.Rejected, "source_reciprocity"):
            a.source_model(e, "level1")

    def test_source_absence(self):
        e = fixture("level1")
        e.file.objects[1].read_typetree()["m_Intensity"] = 1
        with self.assertRaisesRegex(a.a.Rejected, "source_presence_or_pointer_drift"):
            a.source_model(e, "level1")

    def test_mapping(self):
        rows, t, w, b = traces()
        self.assertEqual(len(a.mappings(rows, t, w, b)), 8)

    def test_wrong_instance(self):
        rows, t, w, b = traces()
        b["export_instance"] = "b" * 32
        with self.assertRaisesRegex(a.a.Rejected, "different_export_instance"):
            a.mappings(rows, t, w, b)

    def test_collapsed_mapping(self):
        rows, t, w, b = traces()
        t["objects"][1]["export"] = t["objects"][0]["export"].copy()
        with self.assertRaisesRegex(a.a.Rejected, "collapsed_selected_trace"):
            a.mappings(rows, t, w, b)

    def test_unexportable_probe(self):
        rows, t, w, b = traces()
        t["nonexportable_probe_objects_skipped"] = 1
        with self.assertRaisesRegex(a.a.Rejected, "nonexportable_probe"):
            a.mappings(rows, t, w, b)

    def test_pair(self):
        rows, t, w, b = traces()
        mapping = a.mappings(rows, t, w, b)
        key = ("level0", 1)
        gid, d = rows[key]
        p, g = mapping[key], mapping[("level0", gid)]
        actual = copy.deepcopy(d)
        actual.update({k: {"fileID": 0} for k in c.NULL})
        actual["m_GameObject"] = {"fileID": g[1]}
        go = {"m_Component": [{"component": {"fileID": p[1]}}]}
        self.assertTrue(a.compare_pair(d, actual, go, p, g)["field_contract_matched"])
        actual["m_IntensityMultiplier"] = 2.5
        self.assertEqual(a.compare_pair(d, actual, go, p, g)["counts"]["drift"], 1)
        go["m_Component"] = []
        with self.assertRaisesRegex(a.a.Rejected, "export_reciprocity"):
            a.compare_pair(d, actual, go, p, g)

    def test_observation_matches_strict_fixture(self):
        e = fixture("level0")
        x = a.observe_schema(e)
        self.assertEqual(x["probe_headers"], x["decoded_probes"])
        self.assertEqual(x["field_schema_states"]["m_CullingMask"], {"schema_known": 2})
        self.assertEqual(x["field_schema_states"]["m_Intensity"], {"known_absence": 2})
        self.assertEqual(x["field_schema_states"]["m_BakedTexture"], {"exact_null": 2})
        self.assertEqual(len(x["field_schema_states"]), 25)

    def test_observe_extra_shape_without_accepting_it(self):
        e = fixture("level1")
        d = e.file.objects[1].read_typetree()
        d["m_BoxSize"]["extra"] = 7
        d["m_BakedTexture"]["extra"] = 0
        r = a.observe_schema(e)["field_schema_states"]
        self.assertEqual(r["m_BoxSize"], {"vector_additional_members": 1})
        self.assertEqual(r["m_BakedTexture"], {"null_with_additional_members": 1})
        with self.assertRaises(ValueError):
            a.source_model(e, "level1")

    def test_observe_missing_unknown_and_nonnull(self):
        e = fixture("level1")
        d = e.file.objects[1].read_typetree()
        del d["m_Resolution"]
        d["m_Intensity"] = 7
        d["m_HDR"] = 3
        d["m_CustomBakedTexture"] = ptr(0, 5)
        d["m_BakedTexture"] = {"bad": "private-sentinel"}
        r = a.observe_schema(e)["field_schema_states"]
        for k, state in (("m_Resolution", "missing"), ("m_Intensity", "unexpected_presence"),
                         ("m_HDR", "schema_unknown"), ("m_CustomBakedTexture", "nonnull"),
                         ("m_BakedTexture", "pointer_schema_unknown")):
            self.assertEqual(r[k], {state: 1})
        self.assertNotIn("private-sentinel", str(r))

    def test_fixed_reason_does_not_leak(self):
        self.assertEqual(a.fixed_reason(ValueError("unadmitted_schema")), "unadmitted_schema")
        for exc in (ValueError("private/path/42"), ValueError({"secret": 4}), RuntimeError("source_stage")):
            self.assertEqual(a.fixed_reason(exc), "unclassified_error")

    def test_stage_rechecks_after_rejection(self):
        copied = {"lfs_used": False, "owners": [None] * 15, "verified_bytes": 167041702}
        with patch.object(a, "plan", return_value={}), patch.object(a, "check_original") as original, \
             patch.object(a.b, "stage", return_value=copied), patch.object(a.b, "verify_staged") as staged, \
             patch.object(a, "models", side_effect=ValueError("private-sentinel")):
            r = a.stage(Path("unused-source"), Path("unused-staged"))
        self.assertEqual(original.call_count, 2)
        self.assertEqual(staged.call_count, 2)
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertEqual(r["phase"], "source_model")
        self.assertTrue(r["source_unchanged"])
        self.assertFalse(r["strict_source_model_accepted"])
        self.assertNotIn("private-sentinel", str(r))

    def test_original_checkout_layout(self):
        pins = {"level0": {"kind": "plain"}, "sharedassets0.assets": {"kind": "split"}}
        with TemporaryDirectory() as tmp:
            source = Path(tmp)
            root = source / "Raft" / "Raft_Data"
            root.mkdir(parents=True)
            (root / "level0").write_bytes(b"fixture")
            (root / "sharedassets0.assets").mkdir()
            with patch.object(a.b.r, "authenticate_manifest") as manifest, \
                 patch.object(a.b.r, "verify_payload") as payload:
                a.check_original(source, pins)
                manifest.assert_called_once_with(source)
                self.assertEqual(payload.call_count, 2)
                for name, pin in pins.items():
                    payload.assert_any_call(source, {"provider": name, "pin": pin})
                (root / "unexpected").touch()
                with self.assertRaisesRegex(a.a.Rejected, "source_provider_population"):
                    a.check_original(source, pins)
                self.assertEqual(payload.call_count, 2)

    def test_staged_layout_is_not_original_checkout(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp)
            root = source / "Raft_Data"
            root.mkdir()
            (root / "level0").touch()
            with patch.object(a.b.r, "authenticate_manifest"), patch.object(a.b.r, "verify_payload") as payload:
                with self.assertRaisesRegex(a.a.Rejected, "source_provider_population"):
                    a.check_original(source, {"level0": {}})
                payload.assert_not_called()

    def test_stage_phase_isolated(self):
        with patch.object(a, "plan", return_value={}), patch.object(a, "check_original", side_effect=ValueError("private-sentinel")):
            r = a.stage(Path("unused-source"), Path("unused-staged"))
        self.assertEqual(r["phase"], "original_authentication")
        self.assertFalse(r["source_unchanged"])

    def test_export_pointer_shape_diagnostics(self):
        cases = [
            ({"fileID": 3}, "local_pointer_nonzero"),
            ({"fileID": False}, "local_pointer_type"),
            ({"fileID": 0, "guid": "private-sentinel", "type": 2}, "full_pointer_zero_file_id"),
            ({"fileID": 3, "guid": "private-sentinel", "type": 2}, "full_pointer_nonzero_file_id"),
            ({"fileID": 0, "guid": 3, "type": 2}, "full_pointer_type"),
            ({"private-sentinel": 3}, "pointer_other_members"),
            (None, "pointer_not_mapping"),
        ]
        for raw, expected in cases:
            self.assertEqual(a.export_rejection_shape("m_BakedTexture", raw), expected)

    def test_export_value_shape_diagnostics(self):
        cases = [
            ("m_CullingMask", 4294967295, "mask_scalar_uint32"),
            ("m_CullingMask", -1, "mask_scalar_out_of_range"),
            ("m_CullingMask", {"m_Bits": "private-sentinel"}, "mask_bits_rejected"),
            ("m_BoxSize", {"private-sentinel": 5}, "vector_other_members"),
            ("m_HDR", 3, "flag_value_rejected"),
            ("m_Mode", "private-sentinel", "integer_type_rejected"),
            ("m_NearClip", float("nan"), "numeric_value_rejected"),
        ]
        for key, raw, expected in cases:
            self.assertEqual(a.export_rejection_shape(key, raw), expected)

    def test_export_diagnostics_partition_does_not_admit_rejected_shapes(self):
        d = sources()[("level0", 1)][1]
        actual = copy.deepcopy(d)
        actual.update({k: {"fileID": 0} for k in c.NULL})
        actual["m_CustomBakedTexture"] = {"fileID": 0, "guid": "private-sentinel", "type": 2}
        actual["m_CullingMask"] = 4294967295
        result = c.compare(d, actual)
        states, shapes = a.export_diagnostics(result, actual)
        self.assertEqual(len(states), 25)
        self.assertEqual(result["counts"], {"equal": 20, "absence_equal": 2, "null_equal": 1,
                                             "export_schema_unknown": 1, "export_null_unproven": 1})
        self.assertEqual(shapes, {"m_CullingMask": "mask_scalar_uint32",
                                  "m_CustomBakedTexture": "full_pointer_zero_file_id"})
        self.assertFalse(result["field_contract_matched"])
        self.assertNotIn("private-sentinel", str((states, shapes)))
        wrong = copy.deepcopy(result)
        wrong["counts"]["equal"] += 1
        with self.assertRaisesRegex(a.a.Rejected, "diagnostic_field_partition"):
            a.export_diagnostics(wrong, actual)

    def test_versioned_mask_candidate_equal_and_drift(self):
        source = sources()[("level0", 1)][1]
        actual = copy.deepcopy(source)
        actual.update({k: {"fileID": 0} for k in c.NULL})
        for bits, expected in ((4294967295, "version_two_bits_equal"), (3, "version_two_bits_drift")):
            actual["m_CullingMask"] = {"serializedVersion": 2, "m_Bits": bits}
            result = c.compare(source, actual)
            self.assertEqual(result["states"]["m_CullingMask"], "export_schema_unknown")
            self.assertFalse(result["field_contract_matched"])
            self.assertEqual(a.targeted_candidate_states(source, actual, result["states"])["m_CullingMask"], expected)

    def test_versioned_mask_candidate_rejects_other_shapes(self):
        source = sources()[("level0", 1)][1]
        actual = copy.deepcopy(source)
        actual.update({k: {"fileID": 0} for k in c.NULL})
        cases = [
            ({"serializedVersion": 1, "m_Bits": 3}, "version_not_two"),
            ({"serializedVersion": True, "m_Bits": 3}, "version_type_rejected"),
            ({"serializedVersion": 2, "m_Bits": True}, "version_two_bits_unproven"),
            ({"serializedVersion": 2, "m_Bits": -1}, "version_two_bits_unproven"),
            ({"serializedVersion": 2, "m_Bits": 1 << 32}, "version_two_bits_unproven"),
            ({"serializedVersion": 2, "m_Bits": 3, "private-sentinel": 9}, "different_shape"),
        ]
        for raw, expected in cases:
            actual["m_CullingMask"] = raw
            result = c.compare(source, actual)
            diag = a.targeted_candidate_states(source, actual, result["states"])
            self.assertEqual(diag["m_CullingMask"], expected)
            self.assertFalse(result["field_contract_matched"])
            self.assertNotIn("private-sentinel", str(diag))

    def test_baked_absence_not_null_pointer(self):
        source = sources()[("level0", 1)][1]
        actual = copy.deepcopy(source)
        actual.update({k: {"fileID": 0} for k in c.NULL})
        del actual["m_BakedTexture"]
        result = c.compare(source, actual)
        self.assertEqual(a.targeted_candidate_states(source, actual, result["states"])["m_BakedTexture"], "field_absent")
        self.assertFalse(result["field_contract_matched"])
        for raw, expected in ((None, "yaml_null_scalar"), (0, "integer_scalar"),
                              ("private-sentinel", "string_scalar"), ({"fileID": 1}, "mapping_rejected"),
                              (False, "other_shape")):
            actual["m_BakedTexture"] = raw
            result = c.compare(source, actual)
            diag = a.targeted_candidate_states(source, actual, result["states"])
            self.assertEqual(diag["m_BakedTexture"], expected)
            self.assertFalse(result["field_contract_matched"])
            self.assertNotIn("private-sentinel", str(diag))

    def test_targeted_strict_controls(self):
        source = sources()[("level0", 1)][1]
        actual = copy.deepcopy(source)
        actual.update({k: {"fileID": 0} for k in c.NULL})
        result = c.compare(source, actual)
        self.assertTrue(result["field_contract_matched"])
        self.assertEqual(a.targeted_candidate_states(source, actual, result["states"]),
                         {"m_CullingMask": "strict_equal", "m_BakedTexture": "strict_null_equal"})

    def test_trace(self):
        text = a.render(Path("android-port/Experiments/ExportLineage/RaftExportLineage.cs").read_bytes()).decode()
        self.assertIn("asset.ClassID is not (1 or 215)", text)
        for owner in a.OWNERS:
            self.assertIn('asset.Collection.Name != "' + owner + '"', text)
        self.assertIn("RAFT_PRIVATE_EXPORT_REFLECTION_LINEAGE", text)
        self.assertEqual(text.count('json.WriteString("export_instance", exportInstance);'), 3)


if __name__ == "__main__":
    unittest.main()
