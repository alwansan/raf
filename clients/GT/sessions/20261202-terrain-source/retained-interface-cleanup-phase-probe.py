"""Source-free first-failure localization for the retained-interface cleanup.

This fixture never reads shaders, runs a compiler, or admits a candidate.
Use only the existing strict check callbacks in a separately authorized run.
"""
import unittest

STAGES = (("vs", "gt_vs_main"), ("fs", "gt_fs_main"))


def first_failure(data, layouts, refs, offsets, register_map, interfaces):
    """Return one fixed category, preserving strict_pair check order."""
    try:
        if len(data) != 2 or len(layouts) != 2 or len(refs) != 3:
            return "pair_shape"
    except Exception:
        return "pair_shape"
    for i, (stage, entry) in enumerate(STAGES):
        try:
            if [x["name"] for x in data[i]["entryPoints"]] != [entry]:
                return stage + "_entrypoint"
        except Exception:
            return stage + "_entrypoint"
        try:
            offsets(data[i], layouts[i], stage)
        except Exception:
            return stage + "_offsets"
        try:
            register_map(data[i], layouts[i], stage)
        except Exception:
            return stage + "_register_map"
    try:
        interfaces(*data, *refs)
    except Exception:
        return "pair_interface"
    # Diagnostic only; callers must still run the unmodified strict_pair.
    return "checks_returned"


class Controls(unittest.TestCase):
    def setUp(self):
        self.data = [{"entryPoints": [{"name": entry}]} for _, entry in STAGES]
        self.layouts = [[], []]
        self.refs = [{}, {}, {}]
        self.calls = []

    def probe(self, failures=()):
        def check(name):
            self.calls.append(name)
            if name in failures:
                raise ValueError("private synthetic path or ID")
        return first_failure(self.data, self.layouts, self.refs,
                             lambda d, l, s: check(s + "_offsets"),
                             lambda d, l, s: check(s + "_register_map"),
                             lambda *args: check("pair_interface"))

    def test_shape(self):
        self.data = []
        self.assertEqual(self.probe(), "pair_shape")
        self.assertEqual(self.calls, [])

    def test_vertex_entrypoint(self):
        self.data[0] = {}
        self.assertEqual(self.probe(), "vs_entrypoint")
        self.assertEqual(self.calls, [])

    def test_fragment_entrypoint(self):
        self.data[1]["entryPoints"].append({"name": "extra"})
        self.assertEqual(self.probe(), "fs_entrypoint")
        self.assertEqual(self.calls, ["vs_offsets", "vs_register_map"])

    def test_each_callback_failure(self):
        order = ["vs_offsets", "vs_register_map", "fs_offsets", "fs_register_map", "pair_interface"]
        for i, name in enumerate(order):
            with self.subTest(name=name):
                self.calls.clear()
                self.assertEqual(self.probe([name]), name)
                self.assertEqual(self.calls, order[:i + 1])

    def test_multiple_failure_first_only(self):
        self.assertEqual(self.probe(["vs_register_map", "fs_offsets", "pair_interface"]), "vs_register_map")
        self.assertEqual(self.calls, ["vs_offsets", "vs_register_map"])

    def test_all_callbacks_return(self):
        self.assertEqual(self.probe(), "checks_returned")
        self.assertEqual(self.calls, ["vs_offsets", "vs_register_map", "fs_offsets", "fs_register_map", "pair_interface"])

    def test_no_exception_leak(self):
        result = self.probe(["fs_offsets"])
        self.assertEqual(result, "fs_offsets")
        self.assertNotIn("private", result)


if __name__ == "__main__":
    unittest.main()
