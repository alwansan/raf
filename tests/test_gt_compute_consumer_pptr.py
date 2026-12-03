import struct
import unittest
from collections import Counter
from scripts.gt_compute_consumer_pptr import (
    file_targets, raw_patterns, parsed_pointers, classify_object, PHASES, MAX_OBJECT, FFT
)

class Fake:
    def __init__(self, raw, tree, fail=False, size=None):
        self.raw, self.tree, self.fail = raw, tree, fail
        self.byte_size = len(raw) if size is None else size

    def get_raw_data(self):
        return self.raw

    def read_typetree(self, check_read=True):
        if self.fail or not check_read:
            raise ValueError("fixture")
        return self.tree

class Controls(unittest.TestCase):
    def setUp(self):
        self.owner = FFT[0]
        self.target = FFT[1]
        self.ptr = {"m_FileID": 0, "m_PathID": self.target}
        self.mapping = file_targets(self.owner, [])
        self.raw = struct.pack("<iq", 0, self.target)
        self.patterns = raw_patterns(self.mapping)

    def test_local_nested(self):
        self.assertEqual(parsed_pointers({"a": [self.ptr, {"b": self.ptr}]}, self.mapping), Counter({FFT: 2}))

    def test_external_exact(self):
        mapping = file_targets("resources.assets", [self.owner])
        self.assertEqual(parsed_pointers({"a": {"m_FileID": 1, "m_PathID": self.target}}, mapping), Counter({FFT: 1}))
        self.assertIn(struct.pack(">iq", 1, self.target), raw_patterns(mapping))

    def test_external_alias_and_duplicate_not_admitted(self):
        for labels in ([self.owner, self.owner], ["archive:/x/" + self.owner], [self.owner.upper()]):
            self.assertEqual(file_targets("resources.assets", labels), {0: "resources.assets"})

    def test_wrong_owner_and_boolean_and_extra_key(self):
        for pointer in ({"m_FileID": True, "m_PathID": self.target},
                        {"m_FileID": 1, "m_PathID": self.target},
                        {**self.ptr, "extra": 0}):
            self.assertFalse(parsed_pointers({"a": pointer}, self.mapping))
        self.assertFalse(parsed_pointers({"a": self.ptr}, {0: "resources.assets"}))

    def test_raw_only_is_not_pointer(self):
        self.assertEqual(classify_object(Fake(self.raw, {"text": "fixture"}), self.mapping, self.patterns)[0], PHASES[5])

    def test_full_parse_failure_stays_unknown(self):
        self.assertEqual(classify_object(Fake(self.raw, {}, fail=True), self.mapping, self.patterns)[0], PHASES[3])

    def test_oversize_and_no_raw_candidate(self):
        self.assertEqual(classify_object(Fake(self.raw, {}, size=MAX_OBJECT + 1), self.mapping, self.patterns)[0], PHASES[0])
        self.assertEqual(classify_object(Fake(b"no", {}), self.mapping, self.patterns)[0], PHASES[2])

    def test_bound_and_exact_candidate(self):
        with self.assertRaises(ValueError):
            parsed_pointers({"a": [self.ptr, self.ptr]}, self.mapping, limit=1)
        cat, links = classify_object(Fake(self.raw, {"a": self.ptr}), self.mapping, self.patterns)
        self.assertEqual((cat, links), (PHASES[6], Counter({FFT: 1})))

    def test_raw_length_mismatch(self):
        self.assertEqual(classify_object(Fake(self.raw, {}, size=len(self.raw)+1), self.mapping, self.patterns)[0], PHASES[1])
