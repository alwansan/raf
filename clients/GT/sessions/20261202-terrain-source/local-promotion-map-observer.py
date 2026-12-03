"""Source-free post-promotion observation fixture; never admits a candidate."""
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch

SIDES = ("mesh_inputs", "vertex_outputs", "fragment_inputs", "fragment_outputs")


def map_delta(before, after, expected):
    if not all(len(x) == 4 for x in (before, after, expected)):
        raise ValueError("promotion_map_shape")
    rows = {}
    for side, pre, post, ref in zip(SIDES, before, after, expected, strict=True):
        old, new = pre.keys() - ref.keys(), post.keys() - ref.keys()
        rows[side] = dict(unchanged=pre == post, extra_before=len(old),
                          extra_after=len(new), retained_extra=len(old & new),
                          removed_extra=len(old - new), new_extra=len(new - old),
                          missing_expected=len(ref.keys() - post.keys()),
                          expected_type_array_drift=sum(post[k] != ref[k] for k in post.keys() & ref.keys()))
    vo, fi = after[1:3]
    return dict(sides=rows, pair_missing=len(fi.keys() - vo.keys()),
                pair_type_array_drift=sum(fi[k] != vo[k] for k in fi.keys() & vo.keys()))


def observe(ri, trial, folder, layouts, refs, stage, diagnose):
    """Run original trial once; capture its exact strict-pair reflection in memory."""
    strict = ri.strict_pair
    interface = ri.w.interface
    seen = []
    def maps(vs, fs):
        return (interface(vs, "inputs"), interface(vs, "outputs"),
                interface(fs, "inputs"), interface(fs, "outputs"))
    try:
        before = maps(*(ri.w.read_reflection(folder / (s + "-cleanup.spv")) for s in ("vs", "fs")))
        bvs, bfs, mesh = refs
        expected = (interface(mesh, "inputs"), interface(bvs, "outputs"),
                    interface(bfs, "inputs"), interface(bfs, "outputs"))
    except Exception:
        before = expected = None
    def traced(reflected, bound_layouts, *bound_refs):
        try:
            return strict(reflected, bound_layouts, *bound_refs)
        finally:
            try:
                seen.append(maps(*reflected) if bound_layouts is layouts and
                            all(a is b for a, b in zip(bound_refs, refs, strict=True)) else None)
            except Exception:
                seen.append(None)
    with patch.object(ri, "strict_pair", side_effect=traced):
        result = trial(ri, folder, layouts, refs, stage, diagnose)
    if result not in (("strict_pair_failed", "pair_interface"), ("strict_pair_pass", None)):
        return result, None
    if before is None or expected is None or len(seen) != 1 or seen[0] is None:
        return result, None
    try:
        return result, map_delta(before, seen[0], expected)
    except Exception:
        return result, None


class Controls(TestCase):
    v = ("vec4", ())
    t = ("vec3", ())
    def maps(self, pre, post, ref):
        return map_delta((pre, {}, {}, {}), (post, {}, {}, {}), (ref, {}, {}, {}))["sides"]["mesh_inputs"]
    def test_retained(self):
        a = {0: self.v, 1: self.v}
        self.assertEqual(self.maps(a, a, {0: self.v})["retained_extra"], 1)
    def test_removed(self):
        r = self.maps({0: self.v, 1: self.v}, {0: self.v}, {0: self.v})
        self.assertEqual((r["removed_extra"], r["extra_after"], r["missing_expected"]), (1, 0, 0))
    def test_relocated(self):
        r = self.maps({0: self.v, 1: self.v}, {0: self.v, 2: self.v}, {0: self.v})
        self.assertEqual((r["removed_extra"], r["new_extra"], r["retained_extra"]), (1, 1, 0))
    def test_expected_drift(self):
        r = self.maps({0: self.v, 1: self.v}, {0: self.t}, {0: self.v, 2: self.v})
        self.assertEqual((r["expected_type_array_drift"], r["missing_expected"]), (1, 1))
    def test_pair(self):
        a = ({}, {0: self.v}, {0: self.t, 1: self.v}, {})
        r = map_delta(a, a, a)
        self.assertEqual((r["pair_missing"], r["pair_type_array_drift"]), (1, 1))
    def test_shape(self):
        with self.assertRaisesRegex(ValueError, "promotion_map_shape"):
            map_delta((), (), ())
    def fixture(self, calls=1, result=("strict_pair_failed", "pair_interface"), wrong=False):
        vs = {"inputs": {0: self.v, 1: self.v}, "outputs": {0: self.v}}
        fs = {"inputs": {0: self.v}, "outputs": {}}
        mesh = {"inputs": {0: self.v}}
        refs, layouts = (vs, fs, mesh), []
        def strict(*args):
            if result[0] == "strict_pair_failed":
                raise ValueError("private exception")
            return {"entrypoints": 2}
        ri = SimpleNamespace(strict_pair=strict, w=SimpleNamespace(interface=lambda x, s: x[s],
            read_reflection=lambda p: vs if p.name.startswith("vs") else fs))
        def trial(ri, folder, layouts, refs, stage, diagnose):
            for _ in range(calls):
                try:
                    ri.strict_pair([vs, fs], [] if wrong else layouts, *refs)
                except ValueError:
                    pass
            return result
        observed = observe(ri, trial, Path("synthetic"), layouts, refs, "vs", None)
        self.assertEqual(observed[0], result)
        self.assertIs(ri.strict_pair, strict)
        return observed[1]
    def test_strict_failure_preserved(self):
        q = self.fixture()
        self.assertEqual(q["sides"]["mesh_inputs"]["retained_extra"], 1)
        self.assertNotIn("private", str(q))
    def test_pass_preserved(self):
        self.assertIsNotNone(self.fixture(result=("strict_pair_pass", None)))
    def test_duplicate_rejected(self):
        self.assertIsNone(self.fixture(calls=2))
    def test_wrong_arguments_rejected(self):
        self.assertIsNone(self.fixture(wrong=True))
    def test_no_strict_observation(self):
        self.assertIsNone(self.fixture(calls=0, result=("validation_failed", None)))


if __name__ == "__main__":
    main()
