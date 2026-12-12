"""Private Case2 texture declaration/default census, not a runtime binding test.
Use the already authenticated selected draw and full source property envelope.
Publish counts only; never emit property names, values, coordinates or bytes.
"""
from collections import Counter
import copy
import json
import unittest

FIELDS={'m_Name','m_Description','m_Attributes','m_Type','m_Flags','m_DefTexture',
        'm_DefValue[0]','m_DefValue[1]','m_DefValue[2]','m_DefValue[3]'}
DEFAULTS={'':'empty','white':'white','black':'black','gray':'neutral','grey':'neutral',
          'linearGrey':'neutral','bump':'normal','red':'other_standard'}


def need(x):
    if not x:raise ValueError('wm02_case2_texture_default_schema')


def packed(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)


def census(expected,actual,slots,mapping,sig):
    need(type(expected) is list and type(actual) is list and len(expected)==len(actual)==16)
    need(packed(expected)==packed(actual))
    props={};texture={}
    for p in actual:
        need(type(p) is dict and set(p)==FIELDS)
        n=p['m_Name'];t=p['m_Type'];d=p['m_DefTexture']
        need(type(n) is str and bool(n) and n not in props and type(t) is int and 0<=t<=4)
        need(type(d) is dict and set(d)=={'m_DefaultName','m_TexDim'} and type(d['m_TexDim']) is int)
        props[n]=t
        if t==4:
            need(1<=d['m_TexDim']<=6 and type(d['m_DefaultName']) is str and d['m_DefaultName'] in DEFAULTS)
            texture[n]=DEFAULTS[d['m_DefaultName']]
    need(len(texture)==5 and type(slots) is list and len(slots)==5)
    saved={s['name']:s['texture'] for s in slots};need(len(saved)==5)
    need(all(type(n) is str and n and type(i) is int and -1<=i<2 for n,i in saved.items()))
    need(sorted(i for i in saved.values() if i>=0)==[0,1])
    need(type(mapping) is dict and len(mapping)==7 and len(set(mapping.values()))==7)
    def label(n):
        state='not_saved' if n not in saved else 'saved_null' if saved[n]==-1 else 'saved_nonnull'
        declaration='declared_texture' if n in texture else 'declared_nontexture' if n in props else 'undeclared'
        return state+'__'+declaration
    def by_default(names):
        # Only serialized builtin-name categories, never effective fallback texels.
        return dict(Counter(texture[n] for n in names if n in texture and saved.get(n,-1)==-1))
    names=list(mapping.values())
    need(all(type(n) is str and n for n in names))
    def mapped(c):
        need(type(c) in (list,tuple) and len(c)==2 and tuple(c) in mapping)
        return mapping[tuple(c)]
    sample=sig['sampled_pairs'];direct=sig['image_accesses']
    need(sample['total']==len(sample['pairs'])+sample['unknown'] and direct['total']==len(direct['rows'])+direct['unknown'])
    sampled=[mapped(x[0]) for x in sample['pairs']];access=[mapped(x[1]) for x in direct['rows']]
    return dict(property_rows_exact=True,declared_texture_rows=len(texture),saved_slot_names_equal_declared_textures=set(saved)==set(texture),
                saved_slots=dict(Counter(label(n) for n in saved)),static_descriptors=dict(Counter(label(n) for n in names)),
                static_sampled_edges=dict(Counter(label(n) for n in sampled)),static_direct_image_ops=dict(Counter(label(n) for n in access)),
                unassigned_declared_descriptor_default_categories=by_default(names),
                unassigned_declared_sampled_edge_default_categories=by_default(sampled),
                unknown_sampled_edges=sample['unknown'],unknown_direct_ops=direct['unknown'],
                static_edges_not_executed_path_proof=True,actual_default_texture_values_verified=False,
                actual_gpu_descriptor_values_verified=False,black_root_cause_verified=False,game_runtime=False)


def audit(packet,rp,parsed,mapping,sig,slots):
    need(packet['case_index']==2)
    return census(rp['expected']['properties'],parsed['m_PropInfo']['m_Props'],slots,mapping,sig)


class Controls(unittest.TestCase):
    def fixture(self):
        def prop(n,t,d=''):
            return {'m_Name':n,'m_Description':'private','m_Attributes':[],'m_Type':t,'m_Flags':0,
                    'm_DefValue[0]':0,'m_DefValue[1]':0,'m_DefValue[2]':0,'m_DefValue[3]':0,
                    'm_DefTexture':{'m_DefaultName':d,'m_TexDim':2 if t==4 else 0}}
        p=[prop('P'+str(i),4,d) for i,d in enumerate(('white','black','gray','bump',''))]+[prop('N'+str(i),2) for i in range(11)]
        slots=[dict(name='P'+str(i),texture=x) for i,x in enumerate((0,1,-1,-1,-1))]
        names=['P0','P1','P2','P3','U0','U1','U2'];m={(0,i):n for i,n in enumerate(names)}
        edges=[[[0,i],[0,9]] for i in [0,0,0,1,1,1,2,2,3,3,4,4,5,5,6,6]]
        s=dict(sampled_pairs=dict(total=16,unknown=0,pairs=edges),image_accesses=dict(total=0,unknown=0,rows=[]))
        return p,copy.deepcopy(p),slots,m,s
    def test_join(self):
        q=census(*self.fixture());self.assertTrue(q['saved_slot_names_equal_declared_textures'])
        self.assertEqual(q['static_descriptors'],dict(saved_nonnull__declared_texture=2,saved_null__declared_texture=2,not_saved__undeclared=3))
        self.assertEqual(q['static_sampled_edges'],dict(saved_nonnull__declared_texture=6,saved_null__declared_texture=4,not_saved__undeclared=6))
        self.assertEqual(q['unassigned_declared_sampled_edge_default_categories'],dict(neutral=2,normal=2))
        self.assertFalse(q['actual_default_texture_values_verified']);self.assertNotIn('P0',str(q))
    def test_property_drift(self):
        a,b,*z=self.fixture();b[2]['m_DefTexture']['m_DefaultName']='black'
        with self.assertRaises(ValueError):census(a,b,*z)
    def test_unassigned_is_not_unknown(self):
        a,b,slots,m,s=self.fixture();slots[-1]['name']='SavedButUndeclared';m[(0,4)]='P4'
        q=census(a,b,slots,m,s);self.assertFalse(q['saved_slot_names_equal_declared_textures'])
        self.assertEqual(q['static_descriptors']['not_saved__declared_texture'],1)
        self.assertEqual(q['unassigned_declared_descriptor_default_categories']['empty'],1)
    def test_bad_default_and_mapping(self):
        a,b,*z=self.fixture();a[2]['m_DefTexture']['m_DefaultName']=b[2]['m_DefTexture']['m_DefaultName']='private_path'
        with self.assertRaises(ValueError):census(a,b,*z)
        a,b,slots,m,s=self.fixture();m[(0,6)]='P0'
        with self.assertRaises(ValueError):census(a,b,slots,m,s)
    def test_unknown_edges(self):
        a,b,slots,m,s=self.fixture();s['sampled_pairs']['pairs'].pop();s['sampled_pairs']['unknown']=1
        q=census(a,b,slots,m,s);self.assertEqual(q['unknown_sampled_edges'],1)
        self.assertEqual(sum(q['static_sampled_edges'].values()),15)
    def test_bad_cardinality(self):
        a,b,slots,m,s=self.fixture();slots[0]['texture']=1
        with self.assertRaises(ValueError):census(a,b,slots,m,s)

if __name__=='__main__':unittest.main()
