"""Compare private SPIRV-Cross UBO reflection at three authenticated stages.
Strict reflected layout only; never identifies effective bindings or values.
Caller must independently prove the exact same original occurrence/route.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import unittest

LIMIT = 2 * 1024 * 1024


def need(ok):
    if not ok:
        raise ValueError('ubo_layout_boundary_schema')


def number(x, maximum=LIMIT):
    need(type(x) is int and 0 <= x <= maximum)
    return x


def name(x):
    need(type(x) is str and len(x) <= 512 and not any(c in x for c in '\0\r\n'))
    return x


def seq(x, limit=4096):
    need(type(x) is list and len(x) <= limit)
    return x


def fields(row, keys):
    need(type(row) is dict and set(row) <= set(keys.split()))


def array(row):
    a = seq(row.get('array', []), 1)
    literal = row.get('array_size_is_literal', [])
    need(type(literal) is list and literal == [True] * len(a) and all(type(v) is bool for v in literal))
    result = tuple(number(x, 65536) for x in a)
    need(all(x > 0 for x in result))
    return result


def primitive(t, row):
    # Narrow 32-bit scalar/vector/matrix contract; unknown widths fail closed.
    if t in ('float', 'int', 'uint', 'bool'):
        n = 4
    elif (m := re.fullmatch(r'(?:[iub]?vec)([234])', t)):
        n = 4 * int(m[1])
    elif (m := re.fullmatch(r'mat([234])(?:x([234]))?', t)):
        c, r = int(m[1]), int(m[2] or m[1])
        major = row.get('row_major', False)
        need(type(major) is bool)
        stride = number(row['matrix_stride'])
        minor, count = (c, r) if major else (r, c)
        need(stride >= minor * 4)
        return (t, stride, major), (count - 1) * stride + minor * 4
    else:
        need(False)
    need('matrix_stride' not in row and row.get('row_major', False) is False)
    return (t,), n


def inventory(ref):
    need(type(ref) is dict and type(ref.get('types', {})) is dict)
    types = ref.get('types', {}); need(len(types) <= 4096)
    budget = [65536]

    def structure(t, stack):
        need(t in types and t not in stack and len(stack) < 8)
        q = types[t]; fields(q, 'name members')
        n = name(q.get('name', '')); members = seq(q['members'])
        need(bool(members))
        shape, named, extents = [], [], []
        for x in members:
            budget[0] -= 1; need(budget[0] >= 0)
            fields(x, 'name type offset array array_size_is_literal array_stride matrix_stride row_major')
            mn, mt, off = name(x.get('name', '')), name(x['type']), number(x['offset'])
            if mt in types:
                need('matrix_stride' not in x and x.get('row_major', False) is False)
                st, nt, size = structure(mt, stack + (t,))
            else:
                st, size = primitive(mt, x); nt = st
            a = array(x); stride = None
            if a:
                stride = number(x['array_stride']); need(stride >= size)
                size += (a[0] - 1) * stride
            else:
                need('array_stride' not in x)
            end = off + size; need(0 < size and end <= LIMIT)
            extents.append((off, end))
            shape.append((off, a, stride, st)); named.append((mn, off, a, stride, nt))
        ordered = sorted(extents)
        need(all(l[1] <= r[0] for l, r in zip(ordered, ordered[1:])))
        return tuple(shape), (n, tuple(named)), max(e for _, e in extents)

    out = []; seen = set()
    for b in seq(ref.get('ubos', []), 256):
        fields(b, 'type name block_size set binding array array_size_is_literal')
        coord = (number(b['set'], 65535), number(b['binding'], 65535)); need(coord not in seen); seen.add(coord)
        block = number(b['block_size']); a = array(b)
        shape, named, extent = structure(name(b['type']), ())
        need(extent <= block)
        out.append((coord, (block, a, shape), (name(b.get('name', '')), block, a, named)))
    return out


def compare(left, right):
    # A unique layout is only a candidate. Never tie-break equal layouts by
    # resource order, numeric coordinate, or arbitrary debug-name similarity.
    l, r = inventory(left), inventory(right)
    groups = [defaultdict(list), defaultdict(list)]
    for g, rows in zip(groups, (l, r)):
        for coord, shape, named in rows: g[shape].append((coord, named))
    c = Counter()
    for shape in set(groups[0]) | set(groups[1]):
        x, y = (g.get(shape, []) for g in groups)
        if not y: c['left_only_layouts'] += len(x)
        elif not x: c['right_only_layouts'] += len(y)
        elif len(x) != 1 or len(y) != 1:
            c['ambiguous_left'] += len(x); c['ambiguous_right'] += len(y)
        else:
            c['unique_shape_candidates'] += 1
            c['same_coordinate_candidates'] += x[0][0] == y[0][0]
            c['same_named_layout_candidates'] += x[0][1] == y[0][1]
    return dict(left_blocks=len(l), right_blocks=len(r),
                layout_multiset_exact=Counter(x[1] for x in l) == Counter(x[1] for x in r),
                named_layout_multiset_exact=Counter(x[2] for x in l) == Counter(x[2] for x in r),
                empty_population=not l or not r, counts=dict(c),
                effective_binding_verified=False, uniform_values_verified=False)


def audit(stage, named_stage, combined_stage, unity_stage):
    need(stage in ('vert', 'frag'))
    for ref in (named_stage, combined_stage, unity_stage):
        entry = seq(ref['entryPoints'], 1)
        need(len(entry) == 1 and entry[0]['mode'] == stage)
    return dict(stage=stage, named_to_combined=compare(named_stage, combined_stage),
                combined_to_unity=compare(combined_stage, unity_stage),
                named_to_unity=compare(named_stage, unity_stage),
                input_route_authentication_external=True, no_numeric_or_runtime_claim=True,
                white_mesh_repair_verified=False, game_runtime=False, XAPK=False)


def unique_json(pairs):
    d = {}
    for k, v in pairs:
        need(k not in d); d[k] = v
    return d


def read(p):
    need(not p.is_symlink() and p.is_file() and 0 < p.stat().st_size <= LIMIT)
    return json.loads(p.read_bytes(), object_pairs_hook=unique_json)


class Controls(unittest.TestCase):
    def fixture(self):
        return dict(entryPoints=[dict(name='main',mode='frag')],types={'_A':dict(name='PrivateType', members=[dict(name='PrivateColor',type='vec4',offset=0),dict(name='PrivateMatrix',type='mat4',offset=16,matrix_stride=16)])},ubos=[dict(type='_A',name='PrivateBlock',block_size=80,set=1,binding=0)])
    def test_name_loss_and_relocation(self):
        a,b,c = (self.fixture() for _ in range(3))
        c['types']['_A']['members'][0]['name']='anonymous'; c['ubos'][0]['binding']=9
        q=audit('frag',a,b,c); self.assertTrue(q['named_to_combined']['named_layout_multiset_exact'])
        v=q['combined_to_unity']; self.assertTrue(v['layout_multiset_exact']);self.assertFalse(v['named_layout_multiset_exact'])
        self.assertEqual(v['counts']['same_coordinate_candidates'],0);self.assertNotIn('Private',str(q))
    def test_stage_and_empty(self):
        a,b,c=(self.fixture() for _ in range(3));b['entryPoints'][0]['mode']='vert'
        with self.assertRaises(ValueError):audit('frag',a,b,c)
        b=self.fixture();b['ubos']=[];c['ubos']=[]
        q=audit('frag',a,b,c);self.assertTrue(q['combined_to_unity']['empty_population']);self.assertTrue(q['combined_to_unity']['layout_multiset_exact']);self.assertFalse(q['combined_to_unity']['effective_binding_verified'])
    def test_duplicate_shape(self):
        a=self.fixture();a['ubos'].append(dict(a['ubos'][0],binding=1));v=compare(a,a)
        self.assertTrue(v['layout_multiset_exact']);self.assertEqual(v['counts']['ambiguous_left'],2);self.assertNotIn('unique_shape_candidates',v['counts'])
    def test_matrix_orientation(self):
        a,b=self.fixture(),self.fixture();b['types']['_A']['members'][1]['row_major']=True
        self.assertFalse(compare(a,b)['layout_multiset_exact'])
    def test_wrong_stride(self):
        a,b=self.fixture(),self.fixture();b['types']['_A']['members'][1]['matrix_stride']=32;b['ubos'][0]['block_size']=128
        self.assertFalse(compare(a,b)['layout_multiset_exact'])
    def test_nested_array(self):
        a,b=self.fixture(),self.fixture()
        for q in (a,b):
            q['types']['_B']=dict(name='Nested',members=[dict(name='N',type='uint',offset=0)])
            q['types']['_A']['members'].append(dict(name='Arr',type='_B',offset=80,array=[2],array_size_is_literal=[True],array_stride=16));q['ubos'][0]['block_size']=112
        b['types']['_B']['members'][0]['name']='other'
        v=compare(a,b);self.assertTrue(v['layout_multiset_exact']);self.assertFalse(v['named_layout_multiset_exact'])
    def test_bad_schema(self):
        for key,value in [('offset',4),('matrix_stride',4),('array',[0]),('unexpected',1)]:
            q=self.fixture();q['types']['_A']['members'][1][key]=value
            with self.assertRaises(ValueError):inventory(q)
    def test_cycle(self):
        q=self.fixture();q['types']['_A']['members'][0]['type']='_A'
        with self.assertRaises(ValueError):inventory(q)
    def test_duplicate_coord(self):
        q=self.fixture();q['ubos']*=2
        with self.assertRaises(ValueError):inventory(q)
    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):json.loads('{"ubos":[],"ubos":[]}',object_pairs_hook=unique_json)
    def test_size_and_member_type(self):
        a,b=self.fixture(),self.fixture();b['types']['_A']['members'][0]['type']='uvec4'
        self.assertFalse(compare(a,b)['layout_multiset_exact']);b=self.fixture();b['ubos'][0]['block_size']=79
        with self.assertRaises(ValueError):inventory(b)


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['controls','audit']);p.add_argument('--stage',choices=['vert','frag']);p.add_argument('--named',type=Path);p.add_argument('--combined',type=Path);p.add_argument('--unity',type=Path)
    a=p.parse_args()
    if a.mode=='controls':unittest.main(argv=[__file__])
    else:
        try:print(json.dumps(audit(a.stage,read(a.named),read(a.combined),read(a.unity)),sort_keys=True))
        except Exception:raise SystemExit('ubo_layout_boundary_unadmitted') from None
