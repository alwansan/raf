import json
import unittest
from copy import deepcopy
from types import SimpleNamespace as S
import audit as a


def ptr(f=0, p=0):
    return {"m_FileID": f, "m_PathID": p}


def entry():
    return {**{k: {c: 0.5 for c in a.COMPONENTS} for k in a.COLORS},
            **dict.fromkeys(a.FLOATS, 1.25), **dict.fromkeys(a.INTS, 1),
            "prototype": ptr(0, 7), "prototypeTexture": ptr(1, 8)}


def callback(x, k):
    f, p = x[k]["m_FileID"], x[k]["m_PathID"]
    if p == 0:
        return "exact_null", None
    return ("local_candidate", ("own", p)) if f == 0 else ("external_candidate", ("external", p))


class Controls(unittest.TestCase):
    def test_public_paths(self):
        s, p, extra = a.observe_entry(entry(), callback, {"own", "external"}, "own")
        self.assertEqual(len(s), 22)
        self.assertEqual(list(s.values()).count("finite_float_reader"), 14)
        self.assertEqual(list(s.values()).count("integer_reader"), 4)
        self.assertEqual(p["prototypeTexture"], ("external_candidate", ("external", 8)))
        self.assertEqual(sum(extra.values()), 0)

    def test_reader_differences(self):
        x = entry()
        x["dryColor"]["a"] = float("nan")
        x["healthyColor"]["private_key"] = "private_value"
        x["noiseSeed"] = True
        x["maxWidth"] = 1
        x["unknown_private_field"] = 123456789
        del x["minHeight"]
        s, _, extra = a.observe_entry(x, callback, {"own", "external"}, "own")
        self.assertEqual(s["dryColor.a"], "nonfinite_float")
        self.assertEqual(s["noiseSeed"], "boolean_reader_representation")
        self.assertEqual(s["maxWidth"], "integer_reader_representation")
        self.assertEqual(s["minHeight"], "absent")
        self.assertEqual(s["healthyColor"], "mapping_fields_differ")
        self.assertEqual(extra, {"unknown_top_level_keys": 1, "unknown_color_keys": 1})
        self.assertNotIn("private", json.dumps([s, extra]))

    def test_pointer_boundaries(self):
        for v in (ptr(True, 7), ptr(1, 0), ptr(-1, 1), ptr(0, 2**63), {"m_FileID": 0}, None):
            x = entry(); x["prototype"] = v
            self.assertEqual(a.pointer_observation(x, "prototype", callback, {"own"}, "own"), ("unknown_pointer_schema", None))
        x = entry(); x["prototype"] = ptr()
        self.assertEqual(a.pointer_observation(x, "prototype", callback, {"own"}, "own"), ("exact_null", None))
        def broken(*args):
            raise ValueError("PRIVATE_SENTINEL")
        self.assertEqual(a.pointer_observation(entry(), "prototype", broken, {"own"}, "own"), ("pointer_observation_unresolved", None))
        with self.assertRaises(ValueError):
            a.pointer_observation(entry(), "prototype", lambda *_: ("local_candidate", ("outside", 7)), {"own"}, "own")

    def test_bad_entry(self):
        s, p, _ = a.observe_entry(None, callback, {"own"}, "own")
        self.assertEqual(set(s.values()), {"parent_unproven"})
        self.assertEqual(set(p.values()), {("parent_unproven", None)})

    def test_aggregate_partition_and_no_identity_leak(self):
        names = [f"known{i}" for i in range(32)]
        catalog = set(names) | {"catalog_outside"}
        counts = {k: 2 if i == 0 else 1 for i, k in enumerate(names)}
        prior = {k: {"array_empty": counts[k]} if i < 5 else {"array_nonempty": 1} for i, k in enumerate(names)}
        rows = {}
        for i, k in enumerate(names):
            def resolve(x, f):
                return ("local_candidate", (k, 7)) if f == "prototype" else ("external_candidate", ("catalog_outside", 8))
            rows[k] = {"terrain_count": counts[k], "lists": prior[k], "entries": [] if i < 5 else [a.observe_entry(entry(), resolve, catalog, k)], "headers": {("GameObject", 1): {7}, ("Texture2D", 28): set()}, "header_disagreements": 0}
        q = a.summarize(rows, counts, prior, catalog)
        self.assertEqual(q["detail_entries_observed"], 27)
        self.assertEqual(q["field_shape_observations"], 594)
        self.assertEqual(q["pointer_observations"], 54)
        self.assertEqual(q["pointer_states"]["prototype"], {"local_typed_header": 27})
        self.assertEqual(q["outside_scope_catalog_owner_counts"]["prototypeTexture"], {"catalog_outside": 27})
        self.assertEqual(q["distinct_candidate_targets"], {"prototype": 27, "prototypeTexture": 1})
        self.assertFalse(q["detail_payload_verified"])
        self.assertFalse(q["full_dependency_closure_proven"])
        self.assertNotIn('"entries"', json.dumps(q))
        for mutation in (lambda x: x.pop(names[0]), lambda x: x[names[6]].update(lists={"array_empty": 1}), lambda x: x[names[6]]["entries"][0][0].pop("noiseSeed")):
            z = deepcopy(rows); mutation(z)
            with self.assertRaises(ValueError):
                a.summarize(z, counts, prior, catalog)

    def test_inspect_strict_decode_and_version(self):
        def read(*, check_read):
            self.assertTrue(check_read)
            return {"m_DetailDatabase": {"m_DetailPrototypes": [entry()]}}
        objects = {11: S(kind=("TerrainData", 156), path_id=11, read_typetree=read), 7: S(kind=("GameObject", 1), path_id=7)}
        dep = S(TARGET=("TerrainData", 156), scene=S(MAX_OBJECTS=100, kind=lambda o: o.kind), prior=S(native_id=lambda o, i, t: o.path_id == i and o.kind == t, pointer=lambda e, owner, x, k, cat: callback(x, k)))
        env = S(file=S(objects=objects, unity_version=a.VERSION))
        row = a.inspect(env, "own", {"own", "external"}, dep)
        self.assertEqual(row["terrain_count"], 1)
        self.assertEqual(row["lists"], {"array_nonempty": 1})
        self.assertEqual(row["headers"][("GameObject", 1)], {7})
        env.file.unity_version = "wrong"
        with self.assertRaises(ValueError):
            a.inspect(env, "own", {"own", "external"}, dep)


if __name__ == "__main__":
    unittest.main()
