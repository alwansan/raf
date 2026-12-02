import copy
import json
import unittest
from collections import Counter
import audit as a


def fixture():
    rows = {f'owner{i}': {'entries': []} for i in range(32)}
    for i in range(196):
        target = (a.OWNER, 10000000000000001 + i % 3) if i < 15 else ('owner0', 9)
        pointers = {'prototype': ('exact_null', None), 'prototypeTexture': ('external_candidate', target)}
        rows['owner0']['entries'].append(({}, pointers, {}))
    return rows


def native(obj, ident, kind):
    return obj == (ident, kind)


class Controls(unittest.TestCase):
    def test_pending_partition(self):
        links = a.pending_targets(fixture())
        self.assertEqual(len(links), 3)
        self.assertEqual(sum(links.values()), 15)
        self.assertEqual(set(links.values()), {5})

    def test_partition_rejections(self):
        rows = fixture()
        entries = rows['owner0']['entries']
        mutations = [lambda r: r.pop('owner31'), lambda r: r['owner0']['entries'].pop(),
                     lambda r: r['owner0']['entries'][0][1].update(prototype=('local_candidate', ('owner0', 1))),
                     lambda r: r['owner0']['entries'][0][1].update(prototypeTexture=('external_candidate', ('unadmitted', 42))),
                     lambda r: r['owner0']['entries'][0][1].update(prototypeTexture=('external_candidate', (a.OWNER, 42))),
                     lambda r: r['owner0']['entries'][0][1].update(prototypeTexture=('local_candidate', (a.OWNER, 10000000000000001)))]
        for mutate in mutations:
            r = copy.deepcopy(rows)
            mutate(r)
            with self.assertRaises(ValueError):
                a.pending_targets(r)
        self.assertEqual(len(entries), 196)

    def test_header_match(self):
        links = a.pending_targets(fixture())
        table = {i: (i, ('Texture2D', 28)) for i in links}
        q = a.header_report(links, table, native)
        self.assertEqual(q['status'], a.PASS)
        self.assertEqual(q['additional_typed_targets'], 3)
        self.assertEqual(q['additional_typed_links'], 15)
        self.assertFalse(q['external_provider_identity_independently_proven'])
        self.assertFalse(q['texture_payload_verified'])
        self.assertNotIn(str(next(iter(links))), json.dumps(q))

    def test_missing_and_wrong_identity(self):
        links = Counter({11: 4, 22: 5, 33: 6})
        table = {11: (11, ('Texture2D', 28)), 22: (22, ('GameObject', 1)), 33: (34, ('Texture2D', 28))}
        q = a.header_report(links, table, native)
        self.assertEqual(q['status'], a.PARTIAL)
        self.assertEqual(q['additional_typed_links'], 4)
        self.assertEqual(q['target_states'], {'typed_header_candidate_match': 1, 'target_class_or_identity_unproven': 2})
        del table[22]
        self.assertEqual(a.header_report(links, table, native)['link_states']['target_missing'], 5)

    def test_invalid_cardinality(self):
        for links in (Counter({1: 15}), Counter({1: 4, 2: 5, 3: 5}), Counter({1: 0, 2: 7, 3: 8}), Counter({0: 4, 2: 5, 3: 6})):
            with self.assertRaises(ValueError):
                a.header_report(links, {}, native)


if __name__ == '__main__':
    unittest.main()
