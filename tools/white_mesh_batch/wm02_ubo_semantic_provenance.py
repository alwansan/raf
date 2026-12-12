"""Private original semantic vs generated padding census. No binding/value proof.
Use exact per-occurrence source layouts and the retained generator's naming rules.
Never publish source names, offsets, private layouts or coordinates.
"""
from collections import Counter, defaultdict
import re
import unittest
try:
    from tools.white_mesh_batch import wm02_ubo_layout_boundary as boundary
except ModuleNotFoundError:
    import wm02_ubo_layout_boundary as boundary


def need(ok):
    if not ok:
        raise ValueError('wm02_semantic_provenance_schema')


def catalog(buffers, stage, combined=False):
    need(stage in ('vert', 'frag') and type(combined) is bool)
    need(type(buffers) is list and len(buffers) <= 256)
    rows = []; slots = set(); blocks = set()
    for b in buffers:
        name = boundary.name(b['name']); need(bool(name))
        slot = boundary.number(b['source_slot'], 65535)
        size = boundary.number(b['variant_size_bytes'])
        span = boundary.number(b['translated_register_span_bytes'])
        lanes = b['original_named_lanes']; need(size % 4 == 0 and span % 16 == 0 and 0 < span <= size)
        need(type(lanes) is list and len(lanes) == size//4 and slot not in slots)
        slots.add(slot)
        stem = f'raft921_cb{slot}'
        prefix = 'gt_vs_' if stage == 'vert' else 'gt_fs_'
        block = name if name != '$Globals' else (prefix if combined else '') + stem + '_Globals'
        need(block not in blocks); blocks.add(block)
        members = []; struct_spans = []; names = set()
        for key in ('members', 'structs'):
            for m in boundary.seq(b[key]):
                n = boundary.name(m['name']); off = boundary.number(m['index'])
                need(n and n not in names and off % 4 == 0 and off < size); names.add(n)
                members.append([n, off, 'semantic'])
                if key == 'structs':
                    count = max(1, boundary.number(m['array_size'], 65536)); width = boundary.number(m['size'])
                    need(width > 0 and width % 4 == 0 and off + width*count <= size)
                    struct_spans.append((off, off + width*count))
        # The pinned generator emits one scalar float per anonymous lane in
        # translated span, except inside a struct (nested padding is not counted).
        for index, lane in enumerate(lanes[:span//4]):
            off = index * 4
            if lane is not None or any(a <= off < z for a,z in struct_spans):
                continue
            n = (f'gt_{name}_pad{index}' if combined and name != '$Globals' and not name.startswith(('gt_', 'raft921_cb')) else
                 (prefix if combined else '') + stem + f'_pad{index}')
            need(n not in names); names.add(n); members.append([n,off,'padding'])
        rows.append(dict(block=block, members=members))
    return rows


# Narrow grammar of the pinned composer output, not a general HLSL parser.
BLOCK = re.compile(r"(?m)^cbuffer (?P<name>[A-Za-z_]\w*)[^\n{]*\{(?P<body>[^{}]*)\};")
DECL = re.compile(r"(?P<type>(?:column_major |row_major )?[A-Za-z_]\w*) "
                  r"(?P<var>[A-Za-z_]\w*)(?P<array>\[[0-9]+\])? : packoffset\(c(?P<reg>[0-9]+)(?:\.(?P<lane>[xyzw]))?\);")


def composed_catalog(merged, text):
    """Intersect the union of both stage catalogs with emitted CB declarations.

    The composer shares declarations: one stage's longer translated span can
    add padding to a shared block in the other stage. Promoted loose globals,
    renamed/colliding members and unrecognized declarations are not inferred.
    """
    need(type(merged) is list and len(merged) == 2 and type(text) is str and 0 < len(text) <= 16*1024**2)
    predicted = defaultdict(dict); semantic = set()
    for stage, buffers in zip(('vert','frag'),merged,strict=True):
        for b in catalog(buffers,stage,True):
            rows = predicted[b['block']]
            for n, off, kind in b['members']:
                prev = rows.setdefault(n,(off,kind)); need(prev == (off,kind))
                if kind == 'semantic': semantic.add(n)
    out=[]; seen=set()
    for match in BLOCK.finditer(text):
        block=match['name']
        if block not in predicted: continue
        need(block not in seen);seen.add(block)
        rows=[];members=set();offsets=set()
        for line in match['body'].splitlines():
            if not line.strip():continue
            decl=DECL.fullmatch(line.strip());need(decl is not None)
            n=decl['var'];off=16*boundary.number(int(decl['reg']))+4*'xyzw'.index(decl['lane'] or 'x')
            need(n not in members and off not in offsets and off <= boundary.LIMIT);members.add(n);offsets.add(off)
            candidate=predicted[block].get(n)
            if candidate is None or candidate[0]!=off:continue
            kind=candidate[1]
            if kind=='padding' and (n in semantic or decl['type']!='float' or decl['array'] is not None):continue
            rows.append([n,off,kind])
        out.append(dict(block=block,members=rows))
    # Missing/promotion/renaming stays unresolved; no claim of complete names.
    return out


def classify(ref, cat):
    # Join source semantic or predicted padding names only within exact
    # reflected resource/type names and offsets. No positional/name guessing.
    need(type(cat) is list and len(cat) <= 256)
    by_name = defaultdict(list); semantic = set(); blocks = set()
    for b in cat:
        n = boundary.name(b['block']); need(n and n not in blocks); blocks.add(n)
        seen = set()
        for name, off, kind in boundary.seq(b['members'], 65536):
            need(boundary.name(name) and name not in seen and kind in ('semantic','padding'))
            seen.add(name); boundary.number(off)
            by_name[name].append((n,off,kind))
            if kind == 'semantic': semantic.add(name)
    shapes = boundary.inventory(ref)
    labels = {}; c = Counter(); types = ref.get('types',{})
    for b, item in zip(ref.get('ubos',[]), shapes, strict=True):
        coord, shape, _ = item; t = types[b['type']]
        aliases = {x for x in (b.get('name'),t.get('name')) if x}
        members = []
        for m in t['members']:
            n = m.get('name',''); off = m['offset']
            exact = [(block,kind) for block,pos,kind in by_name[n] if block in aliases and off == pos]
            if len(exact) > 1:
                tag = 'ambiguous_exact_name_offset'
            elif len(exact) == 1 and exact[0][1] == 'semantic':
                tag = 'semantic_exact_name_offset'
            elif n in semantic:
                tag = 'semantic_name_other_scope_or_offset'
            elif len(exact) == 1 and m['type'] == 'float' and not m.get('array') and 'matrix_stride' not in m:
                tag = 'padding_exact_generated_name_offset'
            else:
                tag = 'unclassified'
            c[tag] += 1; members.append((n,tag))
        labels[coord] = (shape,members)
    need(sum(c.values()) == sum(len(x[1]) for x in labels.values()))
    return labels, dict(c)


def bridge(left, right):
    # Only unique exact shape candidates. Same member position in equal layout
    # is a structural provenance candidate, never effective resource identity.
    groups = [defaultdict(list),defaultdict(list)]
    for g,rows in zip(groups,(left,right),strict=True):
        for shape,members in rows.values():g[shape].append(members)
    c = Counter()
    for shape in set(groups[0]) | set(groups[1]):
        a,b = (g.get(shape,[]) for g in groups)
        if len(a) != 1 or len(b) != 1:
            c['unjoined_right_members'] += sum(map(len,b));continue
        for (ln,lt),(rn,rt) in zip(a[0],b[0],strict=True):
            if rn == ln and lt == rt:c['same_name_and_class'] += 1
            elif rt in ('semantic_exact_name_offset','padding_exact_generated_name_offset'):c['right_independently_classified'] += 1
            elif lt == 'semantic_exact_name_offset':c['right_unclassified_semantic_shape_candidate'] += 1
            elif lt == 'padding_exact_generated_name_offset':c['right_unclassified_padding_shape_candidate'] += 1
            else:c['right_unclassified_no_provenance'] += 1
    need(sum(c.values()) == sum(len(x[1]) for x in right.values()))
    return dict(c)


def audit(named, combined, unity, provenance):
    a,na=classify(named,provenance['named'])
    b,nb=classify(combined,provenance['combined'])
    c,nc=classify(unity,provenance['combined'])
    return dict(named=na,combined=nb,unity=nc,named_to_combined_shape_candidates=bridge(a,b),
                combined_to_unity_shape_candidates=bridge(b,c),nested_member_provenance_complete=False,
                effective_binding_verified=False,actual_uniform_values_verified=False,black_root_cause_verified=False)


class Controls(unittest.TestCase):
    def source(self,name='OriginalBlock',slot=2):
        return [dict(name=name,source_slot=slot,variant_size_bytes=16,translated_register_span_bytes=16,
                     members=[dict(name='OriginalColor',index=0)],structs=[],original_named_lanes=[{},None,None,None])]
    def ref(self,block='OriginalBlock',names=('OriginalColor','gt_OriginalBlock_pad1','gt_OriginalBlock_pad2','gt_OriginalBlock_pad3')):
        return dict(entryPoints=[dict(mode='frag')],types={'T':dict(name=block,members=[dict(name=n,type='float',offset=i*4) for i,n in enumerate(names)])},ubos=[dict(name=block,type='T',set=1,binding=0,block_size=16)])
    def test_generator_gap_and_anonymous_bridge(self):
        a=self.ref(names=('OriginalColor','raft921_cb2_pad1','raft921_cb2_pad2','raft921_cb2_pad3'));b=self.ref();c=self.ref('Anonymous',('a','b','c','d'))
        q=audit(a,b,c,dict(named=catalog(self.source(),'frag'),combined=catalog(self.source(),'frag',True)))
        self.assertEqual(q['named'],dict(semantic_exact_name_offset=1,padding_exact_generated_name_offset=3))
        self.assertEqual(q['combined'],q['named']);self.assertEqual(q['unity'],dict(unclassified=4))
        self.assertEqual(q['combined_to_unity_shape_candidates'],dict(right_unclassified_semantic_shape_candidate=1,right_unclassified_padding_shape_candidate=3))
        self.assertNotIn('Original',str(q));self.assertFalse(q['actual_uniform_values_verified'])
    def test_spelling_not_proof(self):
        r=self.ref(names=('OriginalColor','gt_OriginalBlock_pad9','gt_OriginalBlock_pad1','random'))
        _,q=classify(r,catalog(self.source(),'frag',True));self.assertEqual(q,dict(semantic_exact_name_offset=1,unclassified=3))
    def test_scope_and_global_aliases(self):
        for stage,prefix in [('vert','gt_vs_'),('frag','gt_fs_')]:
            cat=catalog(self.source('$Globals'),stage,True)
            r=self.ref(prefix+'raft921_cb2_Globals',('OriginalColor',prefix+'raft921_cb2_pad1',prefix+'raft921_cb2_pad2',prefix+'raft921_cb2_pad3'))
            self.assertEqual(classify(r,cat)[1],dict(semantic_exact_name_offset=1,padding_exact_generated_name_offset=3))
            r['ubos'][0]['name']=r['types']['T']['name']='Other';self.assertEqual(classify(r,cat)[1],dict(semantic_name_other_scope_or_offset=1,unclassified=3))
    def test_struct_gap_not_top_level_padding(self):
        a=self.source();a[0]['members']=[];a[0]['structs']=[dict(name='Struct',index=0,size=16,array_size=0)]
        self.assertEqual(catalog(a,'frag')[0]['members'],[['Struct',0,'semantic']])
    def test_wrong_type_not_padding(self):
        a=self.ref();a['types']['T']['members'][1]['type']='uint'
        self.assertEqual(classify(a,catalog(self.source(),'frag',True))[1],dict(semantic_exact_name_offset=1,unclassified=1,padding_exact_generated_name_offset=2))
    def test_ambiguous_shapes_not_paired(self):
        a=self.ref();a['ubos'].append(dict(a['ubos'][0],binding=1))
        b=self.ref('Other',('a','b','c','d'));cat=catalog(self.source(),'frag',True)
        self.assertEqual(bridge(classify(a,cat)[0],classify(b,cat)[0]),dict(unjoined_right_members=4))
    def test_composed_union_and_emitted_declarations(self):
        v=self.source();v[0].update(variant_size_bytes=32,original_named_lanes=[{}]*4+[None]*4)
        f=self.source();f[0].update(variant_size_bytes=32,translated_register_span_bytes=32,original_named_lanes=[{}]*4+[None]*4)
        # These authored declarations are the exact shape of the generated
        # longer-span shared block; the actual composer control is separate.
        text='cbuffer OriginalBlock {\nfloat4 OriginalColor : packoffset(c0.x);\n'+''.join(
            f'float gt_OriginalBlock_pad{i} : packoffset(c1.{c});\n' for i,c in zip(range(4,8),'xyzw'))+'};\n'
        self.assertEqual(len(catalog(v,'vert',True)[0]['members']),1)
        q=composed_catalog([v,f],text)
        self.assertEqual(len(q[0]['members']),5)
        self.assertEqual(sum(m[2]=='padding' for m in q[0]['members']),4)
        # A different type or offset cannot acquire generated padding provenance.
        changed=text.replace('float gt_OriginalBlock_pad4','uint gt_OriginalBlock_pad4')
        self.assertEqual(len(composed_catalog([v,f],changed)[0]['members']),4)
        changed=text.replace('packoffset(c1.x)','packoffset(c2.x)')
        self.assertEqual(len(composed_catalog([v,f],changed)[0]['members']),4)
        self.assertEqual(composed_catalog([v,f],text.replace('OriginalBlock {','Other {')),[])
    def test_composed_promotion_not_scope_match(self):
        v=self.source('$Globals');f=self.source('$Globals')
        text='cbuffer gt_vs_raft921_cb2_Globals {\nfloat gt_vs_raft921_cb2_pad1 : packoffset(c0.y);\n};\nfloat OriginalColor;'
        self.assertEqual(composed_catalog([v,f],text),[dict(block='gt_vs_raft921_cb2_Globals',members=[['gt_vs_raft921_cb2_pad1',4,'padding']])])
    def test_composed_excluded_prefix_and_malformed(self):
        v=self.source('gt_OriginalBlock');f=self.source('gt_OriginalBlock')
        self.assertIn(['gt_vs_raft921_cb2_pad1',4,'padding'],catalog(v,'vert',True)[0]['members'])
        text='cbuffer gt_OriginalBlock {\nfloat gt_vs_raft921_cb2_pad1 : packoffset(c0.y);\n};\n'
        self.assertEqual(composed_catalog([v,f],text)[0]['members'],[['gt_vs_raft921_cb2_pad1',4,'padding']])
        for bad in (text+text,text.replace('packoffset(c0.y)','register(b0)'),text.replace('float gt_vs_raft921_cb2_pad1 : packoffset(c0.y);','float gt_vs_raft921_cb2_pad1 : packoffset(c0.y);\nfloat Duplicate : packoffset(c0.y);')):
            with self.assertRaises(ValueError):composed_catalog([v,f],bad)
    def test_real_name_collision_rejected(self):
        a=self.source();a[0]['members'].append(dict(name='raft921_cb2_pad1',index=0))
        with self.assertRaises(ValueError):catalog(a,'frag')

if __name__ == '__main__':unittest.main()
