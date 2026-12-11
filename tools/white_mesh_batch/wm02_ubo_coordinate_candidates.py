"""Private candidate census, not a decoder for original or compiled blob words.

The GT common-parameter calibration is a hypothesis for variant words only.
Never export names, words, coordinates, sizes or row-level matches.
"""
from collections import Counter
import unittest

PREFIX = {"Vertex": 0x04000000, "Fragment": 0x08000000}
OBSERVED = {"Vertex": (1, 1), "Fragment": (1, 0)}
MAX_ROWS = 4096


def need(ok):
    if not ok:
        raise ValueError("ubo_candidate_shape")


def uint(x, limit=0x7fffffff):
    need(type(x) is int and 0 <= x <= limit)
    return x


def rows(x, limit=MAX_ROWS):
    need(type(x) is list and len(x) <= limit)
    return x


def name(x):
    need(type(x) is str and 0 < len(x) <= 512 and not any(c in x for c in "\0\r\n"))
    return x


def coordinate_candidates(stage, ref, table):
    need(stage in PREFIX)
    # Independent SPIR-V reflection; duplicate coordinates are invalid.
    reflected = {}
    for b in rows(ref["ubos"], 256):
        c = (uint(b["set"]), uint(b["binding"]))
        need(c not in reflected)
        reflected[c] = uint(b["block_size"], 2 * 1024**2)
    groups = {}
    for origin in ("common", "variant"):
        for g in rows(table[origin]):
            n = g["name"]
            if n == "":  # Loose/global parameter group is not a named UBO.
                continue
            need(type(g["partial"]) is bool)
            groups.setdefault(name(n), []).append((origin, uint(g["size"], 2 * 1024**2), g["partial"]))
    bindings = []
    for origin in ("common", "variant"):
        for b in rows(table[origin + "_bindings"]):
            need(type(b) is tuple and len(b) == 2)
            n, word = name(b[0]), uint(b[1])
            top = word & 0xff000000
            c = ((word >> 16) & 0xff, word & 0xffff)
            bindings.append((origin, n, top, c))
    # Shared and variant rows may agree or conflict; don't silently select one.
    own = [(o, n, c) for o, n, p, c in bindings if p == PREFIX[stage]]
    coord_names = {}
    name_coords = {}
    for _, n, c in own:
        coord_names.setdefault(c, set()).add(n)
        name_coords.setdefault(n, set()).add(c)
    duplicates = Counter(own)
    out = {}
    for origin in ("common", "variant"):
        result = Counter()
        for o, n, p, c in bindings:
            if o != origin:
                continue
            result["rows"] += 1
            if p != PREFIX[stage]:
                result["opposite_stage_prefix" if p in PREFIX.values() else "other_prefix"] += 1
                continue
            result["matching_stage_prefix"] += 1
            if c[0] != 1:
                result["outside_observed_ubo_set"] += 1
            elif c == OBSERVED[stage]:
                result["exact_gt_observed_coordinate_hypothesis"] += 1
            else:
                result["other_binding_in_observed_set"] += 1
            if duplicates[("variant" if o == "common" else "common", n, c)]:
                result["same_binding_in_both_origins"] += 1
            if len(coord_names[c]) != 1 or len(name_coords[n]) != 1 or duplicates[(o, n, c)] != 1:
                result["coordinate_or_name_ambiguous"] += 1
                continue
            if c not in reflected:
                result["coordinate_not_reflected"] += 1
                continue
            result["coordinate_reflected"] += 1
            g = groups.get(n, [])
            if not g:
                result["group_missing"] += 1
            elif len(g) != 1:
                result["group_provenance_ambiguous"] += 1
            elif g[0][2]:
                result["partial_group_unadmitted"] += 1
            elif g[0][1] != reflected[c]:
                result["retained_group_size_differs"] += 1
            else:
                result["unique_coordinate_and_retained_size_candidate"] += 1
                result["size_candidate_in_observed_domain" if c == OBSERVED[stage] else "size_candidate_outside_observed_domain"] += 1
        out[origin] = dict(result)
    return dict(origins=out, reflected_ubos=len(reflected),
                variant_used_size_is_full_layout_proof=False,
                common_parameter_calibration_transferred=False,
                descriptor_coordinates_calibrated=False,
                effective_override_resolved=False,
                member_mapping_verified=False,
                actual_uniform_values_verified=False,
                black_root_cause_verified=False, game_runtime=False)


class Controls(unittest.TestCase):
    def fixture(self):
        return dict(ubos=[dict(set=1, binding=0, block_size=16)]), dict(
            common=[], variant=[dict(name="Private", size=16, partial=False)],
            common_bindings=[], variant_bindings=[("Private", 0x08010000)])

    def test_exact_is_hypothesis_only(self):
        r, t = self.fixture(); q = coordinate_candidates("Fragment", r, t)
        v = q["origins"]["variant"]
        self.assertEqual(v["exact_gt_observed_coordinate_hypothesis"], 1)
        self.assertEqual(v["unique_coordinate_and_retained_size_candidate"], 1)
        self.assertFalse(q["descriptor_coordinates_calibrated"])
        self.assertFalse(q["common_parameter_calibration_transferred"])
        self.assertNotIn("Private", str(q))

    def test_wrong_stage_and_set(self):
        r, t = self.fixture(); t["variant_bindings"] = [("A", 0x04010001), ("B", 0x08000000), ("C", 7)]
        v = coordinate_candidates("Fragment", r, t)["origins"]["variant"]
        self.assertEqual((v["opposite_stage_prefix"], v["outside_observed_ubo_set"], v["other_prefix"]), (1, 1, 1))
        self.assertNotIn("coordinate_reflected", v)

    def test_other_binding_not_observed(self):
        r, t = self.fixture(); t["variant_bindings"] = [("Private", 0x08010003)]
        v = coordinate_candidates("Fragment", r, t)["origins"]["variant"]
        self.assertEqual(v["other_binding_in_observed_set"], 1)
        self.assertEqual(v["coordinate_not_reflected"], 1)

    def test_ambiguity(self):
        r, t = self.fixture(); t["common_bindings"] = [("Other", 0x08010000)]
        q = coordinate_candidates("Fragment", r, t)["origins"]
        self.assertEqual(q["common"]["coordinate_or_name_ambiguous"], 1)
        self.assertEqual(q["variant"]["coordinate_or_name_ambiguous"], 1)
        r, t = self.fixture(); t["variant_bindings"] *= 2
        self.assertEqual(coordinate_candidates("Fragment", r, t)["origins"]["variant"]["coordinate_or_name_ambiguous"], 2)

    def test_shared_provenance_and_extrapolated_size(self):
        r, t = self.fixture(); t["common_bindings"] = list(t["variant_bindings"])
        q = coordinate_candidates("Fragment", r, t)["origins"]
        self.assertEqual(q["common"]["same_binding_in_both_origins"], 1)
        self.assertEqual(q["variant"]["same_binding_in_both_origins"], 1)
        r, t = self.fixture(); r["ubos"][0]["binding"] = 3
        t["variant_bindings"] = [("Private", 0x08010003)]
        v = coordinate_candidates("Fragment", r, t)["origins"]["variant"]
        self.assertEqual(v["size_candidate_outside_observed_domain"], 1)
        self.assertNotIn("size_candidate_in_observed_domain", v)

    def test_size_and_group(self):
        for change, expected in ((dict(size=32), "retained_group_size_differs"), (dict(partial=True), "partial_group_unadmitted")):
            r, t = self.fixture(); t["variant"][0].update(change)
            self.assertEqual(coordinate_candidates("Fragment", r, t)["origins"]["variant"][expected], 1)
        r, t = self.fixture(); t["common"] = list(t["variant"])
        self.assertEqual(coordinate_candidates("Fragment", r, t)["origins"]["variant"]["group_provenance_ambiguous"], 1)
        r, t = self.fixture(); t["variant"] = []
        self.assertEqual(coordinate_candidates("Fragment", r, t)["origins"]["variant"]["group_missing"], 1)

    def test_reject_bad_shapes(self):
        for bad in (True, -1, 0x80000000):
            r, t = self.fixture(); t["variant_bindings"] = [("Private", bad)]
            with self.assertRaises(ValueError): coordinate_candidates("Fragment", r, t)
        r, t = self.fixture(); r["ubos"] *= 2
        with self.assertRaises(ValueError): coordinate_candidates("Fragment", r, t)


if __name__ == "__main__":
    unittest.main()
