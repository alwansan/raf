import copy
import hashlib
import json
import unittest
from array import array
from collections import Counter
import snapshot as a


def data(payload=b'abc'):
    return {'image data': payload, 'm_Width': 4, 'm_Height': 4, 'm_TextureFormat': 1234,
            'm_MipCount': 2, 'm_CompleteImageSize': 3, 'm_ImageCount': 1}


class Controls(unittest.TestCase):
    def test_representations(self):
        for value in (b'abc', bytearray(b'abc'), memoryview(b'abc'), [97, 98, 99], (97, 98, 99)):
            n, h, fields = a.snapshot(data(value))
            self.assertEqual((n, h), (3, hashlib.sha256(b'abc').digest()))
            self.assertEqual(set(fields), set(a.FIELDS))

    def test_invalid_payloads(self):
        for value in (b'', [], [True], [-1], [256], [1.0], 'abc', None, memoryview(array('I', [1]))):
            with self.assertRaises(ValueError):
                a.snapshot(data(value))
        old = a.MAX_BYTES
        try:
            a.MAX_BYTES = 2
            with self.assertRaises(ValueError):
                a.snapshot(data())
        finally:
            a.MAX_BYTES = old

    def test_exact_integer_fields(self):
        for k in a.FIELDS:
            for value in (True, '1', 1.0, None):
                d = data(); d[k] = value
                with self.assertRaises(ValueError):
                    a.snapshot(d)
            d = data(); del d[k]
            with self.assertRaises(ValueError):
                a.snapshot(d)

    def test_aggregate_private_partition(self):
        targets = Counter({('private-owner', 912345678901234+i): 15 for i in range(13)})
        targets[next(iter(targets))] += 1
        records = {k: a.snapshot(data()) for k in targets}
        k = next(iter(targets)); d = data(b'xyz'); d.update(m_MipCount=1, m_ImageCount=2, m_CompleteImageSize=4)
        records[k] = a.snapshot(d)
        q = a.summarize(targets, records)
        self.assertEqual(q['weighted_snapshot_states'], {'snapshot_observed': 196})
        self.assertEqual(q['integer_fields_observed'], 78)
        self.assertEqual(q['distinct_payload_digest_count'], 2)
        self.assertEqual(q['mip_count_states'], {'multiple': 12, 'single': 1})
        self.assertEqual(q['complete_image_size_relation'], {'larger_than_length': 1, 'equal_length': 12})
        self.assertFalse(q['texture_payload_verified'])
        s = json.dumps(q)
        for private in ('private-owner', '912345678901234', '1234', hashlib.sha256(b'abc').hexdigest()):
            self.assertNotIn(private, s)
        for change in (lambda t,r: r.pop(k), lambda t,r: t.update({k: 2}), lambda t,r: r.update({k: (3,b'x',{})})):
            t,r = copy.deepcopy(targets),copy.deepcopy(records); change(t,r)
            with self.assertRaises(ValueError):
                a.summarize(t,r)

    def test_nonpositive_metadata_not_silently_validated(self):
        t = Counter({i: 15 for i in range(13)}); t[0] += 1
        d = data(); d.update(m_Width=0,m_MipCount=0,m_ImageCount=-1,m_CompleteImageSize=0)
        q = a.summarize(t,{k: a.snapshot(d) for k in t})
        self.assertEqual(q['dimension_states'], {'nonpositive': 13})
        self.assertEqual(q['mip_count_states'], {'nonpositive': 13})
        self.assertFalse(q['format_layout_verified'])


if __name__ == '__main__':
    unittest.main()
