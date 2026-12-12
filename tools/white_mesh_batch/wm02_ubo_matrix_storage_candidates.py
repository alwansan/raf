"""Supplement strict UBO comparison with a narrow square-matrix storage census.
Actual GT common-metadata calibration: 48350270664. Not a variant decoder.
Equal storage is not orientation, semantic identity, runtime values or repair.
"""
from collections import Counter, defaultdict
import unittest
try:
    from tools.white_mesh_batch import wm02_ubo_layout_boundary as boundary
except ModuleNotFoundError:
    import wm02_ubo_layout_boundary as boundary

# Exact stage/set/binding/size/bias-count tuples, not their Cartesian product.
# Derived from all 14 actual authored blocks, receipt 08b2f317dd95cd3180957c8cee1f8ae32559e16a.
DOMAIN = frozenset({
    ('vert',1,1,80,1), ('frag',1,0,80,1), ('vert',1,2,80,1),
    ('vert',1,1,96,2), ('vert',1,2,96,2), ('vert',1,3,112,3),
    ('vert',1,4,80,1), ('vert',1,3,96,2), ('vert',1,2,112,3),
    ('vert',1,1,128,4),
})


def is_matrix(m):
    _, array, stride, t = m
    return (not array and stride is None and len(t)==3 and t[0]=='mat4'
            and t[1]==16 and type(t[2]) is bool)


def is_storage(m):
    _, array, stride, t = m
    return array==(4,) and stride==16 and t==('vec4',)


def storage_key(shape):
    size, array, members = shape
    return size, array, tuple((m[0],(4,),16,('vec4',)) if is_matrix(m) else m
                              for m in members)


def domain_match(stage, coord, shape, changed):
    size, array, members = shape
    if array or changed!=1 or not members or members[0][0]!=0 or not is_storage(members[0]):
        return False
    biases = members[1:]
    if not all(m==(64+16*i,(),None,('vec4',)) for i,m in enumerate(biases)):
        return False
    return size==64+16*len(biases) and (stage,*coord,size,len(biases)) in DOMAIN


def census(stage, left, right):
    if stage not in ('vert','frag'):
        raise ValueError('wm02_matrix_storage_stage')
    for ref in (left,right):
        ep=ref['entryPoints']
        if type(ep) is not list or len(ep)!=1 or ep[0]['mode']!=stage:
            raise ValueError('wm02_matrix_storage_stage')
    groups=[defaultdict(list),defaultdict(list)]
    for g,ref in zip(groups,(left,right),strict=True):
        for coord,shape,_ in boundary.inventory(ref):
            g[storage_key(shape)].append((coord,shape))
    c=Counter()
    for k in set(groups[0])|set(groups[1]):
        a,b=(g.get(k,[]) for g in groups)
        if not a or not b:
            c['unmatched_right_blocks']+=len(b);continue
        if len(a)!=1 or len(b)!=1:
            c['ambiguous_right_blocks']+=len(b);continue
        _,ls=a[0];rc,rs=b[0]
        if ls==rs:
            c['strict_shape_equal_blocks']+=1;continue
        changed=0;valid=True
        for lm,rm in zip(ls[2],rs[2],strict=True):
            if lm==rm:continue
            if lm[0]==rm[0] and is_matrix(lm) and is_storage(rm):changed+=1
            else:valid=False;break
        if not valid or not changed:
            c['other_shape_drift_blocks']+=1;continue
        c['unique_matrix_storage_candidate_blocks']+=1
        c['matrix_to_vec4_array_members']+=changed
        c['within_exact_gt_common_fixture_shape_domain' if domain_match(stage,rc,rs,changed)
          else 'outside_exact_gt_common_fixture_shape_domain']+=1
    return dict(counts=dict(c),common_fixture_domain_only=True,
                actual_serialized_common_metadata_verified=False,variant_decoder_verified=False,
                matrix_orientation_verified=False,effective_binding_verified=False,
                uniform_values_verified=False,white_mesh_repair_verified=False)


class Controls(unittest.TestCase):
    def ref(self,stage='vert',binding=1,lowered=False,major=False,bias=1):
        m=dict(name='PrivateM',type='mat4',offset=0,matrix_stride=16,row_major=major)
        if lowered:m=dict(name='Anonymous',type='vec4',offset=0,array=[4],array_size_is_literal=[True],array_stride=16)
        fields=[m]+[dict(name='PrivateB'+str(i),type='vec4',offset=64+16*i) for i in range(bias)]
        return dict(entryPoints=[dict(mode=stage)],types={'T':dict(name='PrivateBlock',members=fields)},
                    ubos=[dict(name='PrivateBlock',type='T',set=1,binding=binding,block_size=64+16*bias)])
    def test_positive_and_no_admission(self):
        a,b=self.ref(),self.ref(lowered=True);q=census('vert',a,b)
        self.assertFalse(boundary.compare(a,b)['layout_multiset_exact'])
        self.assertEqual(q['counts']['within_exact_gt_common_fixture_shape_domain'],1)
        self.assertEqual(q['counts']['matrix_to_vec4_array_members'],1)
        self.assertFalse(q['matrix_orientation_verified']);self.assertFalse(q['variant_decoder_verified']);self.assertNotIn('Private',str(q))
    def test_non_cartesian_domain(self):
        a,b=self.ref(bias=4),self.ref(bias=4,binding=4,lowered=True)
        self.assertEqual(census('vert',a,b)['counts']['outside_exact_gt_common_fixture_shape_domain'],1)
    def test_fragment_domain(self):
        a,b=self.ref('frag',0),self.ref('frag',0,True)
        self.assertEqual(census('frag',a,b)['counts']['within_exact_gt_common_fixture_shape_domain'],1)
        b['ubos'][0]['binding']=1
        self.assertEqual(census('frag',a,b)['counts']['outside_exact_gt_common_fixture_shape_domain'],1)
    def test_no_orientation_or_reverse_alias(self):
        a,b=self.ref(),self.ref(major=True)
        self.assertEqual(census('vert',a,b)['counts']['other_shape_drift_blocks'],1)
        b=self.ref(lowered=True)
        self.assertEqual(census('vert',b,a)['counts']['other_shape_drift_blocks'],1)
        self.assertEqual(census('vert',b,b)['counts']['strict_shape_equal_blocks'],1)
    def test_ambiguity(self):
        a,b=self.ref(),self.ref(lowered=True);a['ubos'].append(dict(a['ubos'][0],binding=2))
        self.assertEqual(census('vert',a,b)['counts']['ambiguous_right_blocks'],1)
    def test_other_shape_drift_not_hidden(self):
        a,b=self.ref(),self.ref(lowered=True);b['types']['T']['members'][1]['type']='uvec4'
        self.assertEqual(census('vert',a,b)['counts']['unmatched_right_blocks'],1)
    def test_stage_mismatch(self):
        with self.assertRaises(ValueError):census('vert',self.ref(),self.ref('frag',0,True))


if __name__=='__main__':unittest.main()
