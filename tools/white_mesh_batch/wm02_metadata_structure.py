"""Compare retained private WM02 selected-table structures, not GPU bindings.

Input is the output of wm02_case2_uniform_metadata.selected_tables. Names,
raw indices and sizes never leave this function. Nested contents and types
not retained by selected_tables are explicitly outside the comparison.
"""
from collections import Counter
import unittest


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def bounded_list(x, limit=4096):
    need(type(x) is list and len(x) <= limit, "list_bound")
    return x


def uint(x, limit=0x7fffffff):
    need(type(x) is int and 0 <= x <= limit, "integer_bound")
    return x


def name(x, empty=False):
    need(type(x) is str and len(x) <= 512 and (empty or bool(x))
         and not any(c in x for c in ("\0", "\r", "\n")), "name_shape")
    return x


def group(g):
    need(type(g) is dict and set(g) == {"name", "size", "members", "nested", "partial"}, "group_shape")
    need(type(g["partial"]) is bool, "partial_type")
    rows = []
    for m in bounded_list(g["members"]):
        need(type(m) is tuple and len(m) == 3 and m[2] in ("vector", "matrix", "struct"), "member_shape")
        rows.append((name(m[0]), uint(m[1], 2*1024**2), m[2]))
    # Keep row order and multiplicity: identical counts are not identical rows.
    return (name(g["name"], empty=True), uint(g["size"], 2*1024**2),
            tuple(rows), uint(g["nested"], 2*4096**2), g["partial"])


def binding(b):
    need(type(b) is tuple and len(b) == 2, "binding_shape")
    return (name(b[0]), uint(b[1]))


FIELDS = ("common", "variant", "common_bindings", "variant_bindings")


def normalize(t):
    need(type(t) is dict and set(t) == set(FIELDS) | {"blob_parsed"}, "table_shape")
    need(type(t["blob_parsed"]) is bool, "blob_type")
    out = tuple(tuple((group if k in FIELDS[:2] else binding)(r)
                      for r in bounded_list(t[k])) for k in FIELDS)
    return out + (t["blob_parsed"],)


def compare_selected(tables):
    """Use per-stage selected tables only; do not join stage identities by order."""
    need(1 <= len(bounded_list(tables, 240)), "empty_tables")
    rows = [normalize(t) for t in tables]
    # Compare against the first admitted table, preserving ordering and duplicates.
    first = rows[0]
    return dict(selected_tables=len(rows),
                distinct_retained_structures=len(set(rows)),
                all_retained_structures_exact=all(t == first for t in rows),
                field_ordered_match_counts={k: sum(t[i] == first[i] for t in rows)
                                           for i, k in enumerate(FIELDS)},
                field_multiset_match_counts={k: sum(Counter(t[i]) == Counter(first[i]) for t in rows)
                                            for i, k in enumerate(FIELDS)},
                blob_presence_match_count=sum(t[4] == first[4] for t in rows),
                full_serialized_metadata_identity_verified=False,
                nested_contents_compared=False,
                descriptor_coordinates_calibrated=False,
                actual_uniform_values_verified=False,
                black_root_cause_verified=False,
                game_runtime=False)


def blob_digest_census(digests):
    """Private per-selected-table parser digests; never return digests or names."""
    need(1 <= len(bounded_list(digests, 240)), "empty_blob_digest_rows")
    present = []
    for digest in digests:
        if digest is None:
            continue
        need(type(digest) is str and len(digest) == 64
             and all(c in "0123456789abcdef" for c in digest), "blob_digest_shape")
        present.append(digest)
    distinct = len(set(present))
    return dict(selected_tables=len(digests), parsed_blob_tables=len(present),
                no_blob_tables=len(digests)-len(present), distinct_blob_digests=distinct,
                all_selected_tables_have_same_blob_digest=len(present)==len(digests) and distinct==1,
                full_serialized_metadata_identity_verified=False,
                nested_member_mapping_verified=False,
                descriptor_coordinates_calibrated=False,
                actual_uniform_values_verified=False,
                game_runtime=False)


class Controls(unittest.TestCase):
    def fixture(self):
        return dict(common=[dict(name="A", size=32, members=[("X", 0, "vector"), ("Y", 16, "vector")], nested=0, partial=True)],
                    variant=[], common_bindings=[], variant_bindings=[("A", 0x08000003)], blob_parsed=True)

    def test_exact(self):
        t = self.fixture(); q = compare_selected([t, t, t])
        self.assertEqual(q["distinct_retained_structures"], 1)
        self.assertTrue(q["all_retained_structures_exact"])
        self.assertFalse(q["full_serialized_metadata_identity_verified"])
        self.assertFalse(q["actual_uniform_values_verified"])

    def test_same_counts_different_names(self):
        a, b = self.fixture(), self.fixture(); b["common"][0]["members"][0] = ("Z", 0, "vector")
        q = compare_selected([a, b]); self.assertEqual(q["distinct_retained_structures"], 2)
        self.assertEqual(q["field_ordered_match_counts"]["common"], 1)
        self.assertEqual(q["field_multiset_match_counts"]["common"], 1)

    def test_same_counts_different_offsets(self):
        a, b = self.fixture(), self.fixture(); b["common"][0]["members"][0] = ("X", 4, "vector")
        self.assertFalse(compare_selected([a, b])["all_retained_structures_exact"])

    def test_raw_binding_change(self):
        a, b = self.fixture(), self.fixture(); b["variant_bindings"][0] = ("A", 0x08000004)
        q = compare_selected([a, b]); self.assertEqual(q["field_ordered_match_counts"]["variant_bindings"], 1)
        self.assertFalse(q["descriptor_coordinates_calibrated"])

    def test_order_and_multiplicity(self):
        a, b = self.fixture(), self.fixture()
        a["variant_bindings"] += [("B", 7), ("B", 7)]
        b["variant_bindings"] = [("B", 7), ("B", 7), ("A", 0x08000003)]
        q = compare_selected([a, b]); self.assertEqual(q["field_ordered_match_counts"]["variant_bindings"], 1)
        self.assertEqual(q["field_multiset_match_counts"]["variant_bindings"], 2)
        b["variant_bindings"].pop(0)
        self.assertEqual(compare_selected([a,b])["field_multiset_match_counts"]["variant_bindings"], 1)

    def test_partial_and_nested_count(self):
        for key, value in (("partial", False), ("nested", 1)):
            a, b = self.fixture(), self.fixture(); b["common"][0][key] = value
            self.assertFalse(compare_selected([a, b])["all_retained_structures_exact"])

    def test_blob_presence(self):
        a, b = self.fixture(), self.fixture(); b["blob_parsed"] = False
        self.assertEqual(compare_selected([a,b])["blob_presence_match_count"], 1)

    def test_reject_wrong_shapes(self):
        for bad in (True, -1, 0x80000000):
            a = self.fixture(); a["variant_bindings"][0] = ("A", bad)
            with self.assertRaises(ValueError): compare_selected([a])
        with self.assertRaises(ValueError): compare_selected([])
        with self.assertRaises(ValueError): compare_selected([self.fixture()]*241)

    def test_blob_digest_census(self):
        a, b = "a"*64, "b"*64
        q = blob_digest_census([a,a,a])
        self.assertTrue(q["all_selected_tables_have_same_blob_digest"])
        self.assertEqual(q["distinct_blob_digests"],1)
        self.assertFalse(q["full_serialized_metadata_identity_verified"])
        self.assertFalse(q["nested_member_mapping_verified"])
        q = blob_digest_census([a,b,a])
        self.assertEqual(q["distinct_blob_digests"],2)
        self.assertFalse(q["all_selected_tables_have_same_blob_digest"])
        q = blob_digest_census([a,None,a])
        self.assertEqual((q["parsed_blob_tables"],q["no_blob_tables"]),(2,1))
        self.assertFalse(q["all_selected_tables_have_same_blob_digest"])
        q = blob_digest_census([None,None,None])
        self.assertEqual(q["distinct_blob_digests"],0)
        self.assertFalse(q["all_selected_tables_have_same_blob_digest"])

    def test_blob_digest_validation_and_privacy(self):
        import json
        for bad in (True, 1, "a"*63, "A"*64, "g"*64, "a"*65, {}):
            with self.assertRaises(ValueError): blob_digest_census([bad])
        for bad in ([], [None]*241, (None,)):
            with self.assertRaises(ValueError): blob_digest_census(bad)
        a = "0123456789abcdef"*4
        q = blob_digest_census([a,None])
        self.assertNotIn(a,json.dumps(q))
        self.assertFalse(q["descriptor_coordinates_calibrated"])
        self.assertFalse(q["actual_uniform_values_verified"])
        self.assertFalse(q["game_runtime"])

    def test_no_private_fields_in_output(self):
        import json
        t = self.fixture(); t["common"][0]["name"] = "PRIVATE_SENTINEL"
        self.assertNotIn("PRIVATE_SENTINEL", json.dumps(compare_selected([t])))


if __name__ == "__main__":
    unittest.main()
