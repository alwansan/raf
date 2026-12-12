"""Bounded static sample-consumer census for the authenticated Case2 fragment.
Counts instructions, not executed paths, fetches, texels, or runtime bindings.
No private names, descriptor coordinates, IDs, or bytes enter the output.
"""
import json
import struct
import unittest
from collections import Counter

# Core non-sparse sample/gather instructions; query and extraction are separate.
SAMPLE = {87:'implicit',88:'explicit',89:'dref_implicit',90:'dref_explicit',
          91:'proj_implicit',92:'proj_explicit',93:'proj_dref_implicit',
          94:'proj_dref_explicit',96:'gather',97:'dref_gather'}
OTHER = {100:'image_extract',105:'query_lod'}
UNKNOWN = 'unresolved'


def need(ok):
    if not ok:
        raise ValueError('wm02_sample_consumption_schema')


def nonclaims():
    return dict(static_core_non_sparse_only=True, direct_operand_only=True,
                actual_sample_execution_verified=False,
                actual_gpu_descriptor_values_verified=False,
                black_root_cause_verified=False, game_runtime=False)


def census(raw, mapping, slots, signature):
    need(type(raw) is bytes and 20<=len(raw)<=2*1024**2 and len(raw)%4==0)
    w=struct.unpack('<'+'I'*(len(raw)//4),raw)
    need(w[0]==0x07230203 and w[3]>0 and w[4]==0)
    saved={s['name']:s['texture'] for s in slots}
    need(len(saved)==len(slots)==5 and len(mapping)==7 and len(set(mapping.values()))==7)
    need(all(type(x) is int and -1<=x<2 for x in saved.values()))
    need(sorted(x for x in saved.values() if x>=0)==[0,1])
    deco={};loads={};pairs={};sites=[];i=5
    while i<len(w):
        n=w[i]>>16;op=w[i]&65535
        need(n>0 and i+n<=len(w));a=w[i+1:i+n];i+=n
        if op==71 and n==4 and a[1] in (33,34):
            d=deco.setdefault(a[0],{});need(a[1] not in d);d[a[1]]=a[2]
        elif op==61 and n>=4:
            need(a[1] not in loads and a[1] not in pairs);loads[a[1]]=a[2]
        elif op==86:
            need(n==5 and a[1] not in pairs and a[1] not in loads);pairs[a[1]]=(a[2],a[3])
        elif op in SAMPLE or op in OTHER:
            need(n>=(4 if op==100 else 5));sites.append((op,a[2]))
        need(len(deco)+len(loads)+len(pairs)+len(sites)<=65536)
    def coord(v):
        d=deco.get(loads.get(v),{})
        return (d[34],d[33]) if set(d)=={33,34} else None
    def category(c):
        need(c in mapping);name=mapping[c]
        return 'not_saved_exact_name' if name not in saved else 'saved_null' if saved[name]==-1 else 'saved_nonnull'
    edges=Counter();labels={};unknown=0
    for k,(image,sampler) in pairs.items():
        a,b=coord(image),coord(sampler)
        if a is None or b is None:
            labels[k]=UNKNOWN;unknown+=1
        else:
            edges[a,b]+=1;labels[k]=category(a)
    expected=Counter((tuple(a),tuple(b)) for a,b in signature['pairs'])
    need(len(pairs)==signature['total'] and unknown==signature['unknown'] and edges==expected)
    consumed=Counter();counts=Counter();kinds=Counter();other=Counter()
    for op,k in sites:
        label=labels.get(k,UNKNOWN)
        if op in SAMPLE:
            kinds[SAMPLE[op]]+=1;counts[label]+=1
            if k in labels:consumed[k]+=1
        else:
            other[OTHER[op]+'__'+label]+=1
    no_site=Counter(labels[k] for k in pairs if consumed[k]==0)
    multi=Counter(labels[k] for k in pairs if consumed[k]>1)
    return dict(nonclaims(),measurement_complete=True,constructed_pairs=len(pairs),
                constructed_pairs_by_slot=dict(Counter(labels.values())),
                recognized_sample_sites=sum(counts.values()),sample_sites_by_slot=dict(counts),
                sample_site_kinds=dict(kinds),other_direct_consumer_sites=dict(other),
                pairs_without_recognized_direct_sample_site=dict(no_site),
                pairs_with_multiple_recognized_direct_sample_sites=dict(multi),
                prior_construction_multiset_exact=True)


def optional_census(raw, mapping, slots, signature):
    """Supplement only: never weaken or replace historical admission gates."""
    try:
        return census(raw,mapping,slots,signature)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError,struct.error):
        return dict(nonclaims(),measurement_complete=False)


class Controls(unittest.TestCase):
    def fixture(self):
        def ins(op,*a):return [(len(a)+1)<<16|op,*a]
        words=[0x07230203,0x00010000,0,128,0]
        for i in range(3):
            words+=ins(71,10+i,34,0)+ins(71,10+i,33,i)+ins(61,1,20+i,10+i)
        words+=ins(71,13,34,0)+ins(71,13,33,9)+ins(61,2,23,13)
        for i in range(3):words+=ins(86,3,30+i,20+i,23)
        words+=ins(87,4,40,30,50)+ins(88,4,41,30,50,2,60)+ins(96,4,42,31,50,60)
        words+=ins(105,4,43,32,50)+ins(100,1,44,32)
        raw=struct.pack('<'+'I'*len(words),*words)
        mapping={(0,i):'Private'+str(i) for i in range(7)}
        slots=[dict(name='Private'+str(i),texture=x) for i,x in enumerate((0,-1,-1,1,-1))]
        slots[2]['name']='OtherPrivate'
        sig=dict(total=3,unknown=0,pairs=[[[0,i],[0,9]] for i in range(3)])
        return raw,mapping,slots,sig
    def test_direct_reuse_and_non_sample_consumers(self):
        q=census(*self.fixture())
        self.assertEqual(q['sample_sites_by_slot'],dict(saved_nonnull=2,saved_null=1))
        self.assertEqual(q['pairs_with_multiple_recognized_direct_sample_sites'],dict(saved_nonnull=1))
        self.assertEqual(q['pairs_without_recognized_direct_sample_site'],dict(not_saved_exact_name=1))
        self.assertEqual(q['other_direct_consumer_sites'],dict(query_lod__not_saved_exact_name=1,image_extract__not_saved_exact_name=1))
        self.assertFalse(q['actual_sample_execution_verified']);self.assertNotIn('Private',json.dumps(q))
    def test_unresolved_consumer_not_assigned(self):
        raw,*rest=self.fixture();raw+=struct.pack('<5I',(5<<16)|87,4,45,99,50)
        q=census(raw,*rest);self.assertEqual(q['sample_sites_by_slot']['unresolved'],1)
    def test_wrong_construction_multiset(self):
        raw,m,s,g=self.fixture();g['pairs'][0][1][1]=8
        with self.assertRaises(ValueError):census(raw,m,s,g)
    def test_duplicate_result(self):
        raw,*rest=self.fixture();raw+=struct.pack('<5I',(5<<16)|86,3,30,20,23)
        with self.assertRaises(ValueError):census(raw,*rest)
    def test_truncated_instruction(self):
        raw,*rest=self.fixture()
        with self.assertRaises(ValueError):census(raw[:-4],*rest)
    def test_unresolved_construction(self):
        raw,m,s,g=self.fixture();raw+=struct.pack('<5I',(5<<16)|86,3,33,99,23)
        g['total']+=1;g['unknown']+=1
        q=census(raw,m,s,g);self.assertEqual(q['constructed_pairs_by_slot']['unresolved'],1)
        self.assertEqual(q['pairs_without_recognized_direct_sample_site']['unresolved'],1)

    def test_optional_valid(self):
        args=self.fixture();self.assertEqual(optional_census(*args),census(*args))
    def test_optional_failure_is_not_zero_measurement(self):
        raw,*rest=self.fixture();q=optional_census(raw[:-4],*rest)
        self.assertEqual(q,dict(nonclaims(),measurement_complete=False))
        self.assertNotIn('recognized_sample_sites',q)


if __name__=='__main__':unittest.main()
