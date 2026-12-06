"""Conservative direct sampled-component alias / floating multiply census.

Input must already be independently validated SPIR-V, with an authenticated
named texture descriptor coordinate. Report only lexical relationships, not
executed operations, complete dataflow, output influence or encoding parity.
In particular, an unobserved component is NOT proved unused.
"""
import collections,struct,unittest
CHANNELS="RGBA"
SAMPLES=frozenset((87,88,89,90,91,92,93,94,96,97))
SPARSE=frozenset(range(305,316))|{320}
LIMIT=2*1024*1024

def need(x):
    if not x:raise ValueError("sample_component_contract")

def instructions(raw):
    need(type(raw) is bytes and 20<=len(raw)<=LIMIT and len(raw)%4==0)
    w=struct.unpack("<"+"I"*(len(raw)//4),raw)
    need(w[0]==0x07230203 and 0<w[3]<=2000000 and w[4]==0)
    i=5
    while i<len(w):
        n=w[i]>>16;op=w[i]&65535
        need(n>0 and i+n<=len(w))
        yield op,w[i+1:i+n]
        i+=n

def direct_component_census(raw,target):
    need(type(target) is tuple and len(target)==2 and all(type(x) is int and 0<=x<2**32 for x in target))
    ins=list(instructions(raw));types={};decor={};loads={};pairs={};samples=[];unknown=0
    for op,a in ins:
        if op==22:
            need(len(a)==2 and a[0] not in types);types[a[0]]=(1,a[1])
        elif op==23:
            need(len(a)==3 and a[0] not in types and 2<=a[2]<=4);types[a[0]]=(a[2],a[1])
        elif op==71 and len(a)>=2 and a[1] in (33,34):
            need(len(a)==3);d=decor.setdefault(a[0],{});need(a[1] not in d);d[a[1]]=a[2]
        elif op==61:
            need(len(a)>=3 and a[1] not in loads);loads[a[1]]=a[2]
        elif op==86:
            need(len(a)==4 and a[1] not in pairs);pairs[a[1]]=(a[2],a[3])
        elif op in SAMPLES:
            need(len(a)>=4);samples.append((op,a))
        elif op in SPARSE:unknown+=1
    def coord(value):
        d=decor.get(loads.get(value),{})
        return (d[34],d[33]) if set(d)=={33,34} else None
    def width(t):
        x=types.get(t)
        if x is None:return None
        n,k=x
        if n==1:return 1 if k==32 else None
        return n if types.get(k)==(1,32) else None
    targets={}
    for op,a in samples:
        p=pairs.get(a[2]);c,s=map(coord,p) if p is not None else (None,None)
        if c is None or s is None:unknown+=1;continue
        if c!=target:continue
        # Only ordinary vec4 floating sample return, not gather or Dref.
        if op not in (87,88) or width(a[0])!=4:
            unknown+=1;continue
        need(a[1] not in targets);targets[a[1]]=tuple((a[1],k) for k in range(4))
    if unknown or len(targets)!=1:
        return dict(status="INCONCLUSIVE",target_direct_vec4_sites=len(targets),unresolved_sample_sites=unknown,
                    complete_dataflow=False,executed_samples_verified=False,channel_consumption_verified=False)
    # Alias maps are deliberately exact and lane-local. Opaque instructions
    # never create aliases; do not promote a taint into an equality.
    aliases=dict(targets);alias_counts=collections.Counter();mul_counts=collections.Counter()
    mul_sites=0;known_lanes=0
    def get(i,n):
        if i not in aliases:return (None,)*n
        a=aliases[i];need(len(a)==n);return a
    def put(r,vals):
        need(r not in aliases);vals=tuple(vals)
        if any(x is not None for x in vals):
            aliases[r]=vals
            for x in vals:
                if x is not None:alias_counts[CHANNELS[x[1]]]+=1
    for op,a in ins:
        if op==83 and len(a)==3: # CopyObject
            n=width(a[0])
            if n is not None:put(a[1],get(a[2],n))
        elif op==81 and len(a)==4 and width(a[0])==1: # direct vector extract
            if a[2] in aliases:
                v=aliases[a[2]];need(a[3]<len(v));put(a[1],(v[a[3]],))
        elif op==79 and len(a)>=5: # VectorShuffle
            n=width(a[0])
            if n is None or not (a[2] in aliases or a[3] in aliases):continue
            # VectorShuffle operand widths may differ. With only one known
            # operand, do not guess the other width or index offset.
            if a[2] not in aliases or a[3] not in aliases:continue
            v=aliases[a[2]]+aliases[a[3]];need(len(a)==4+n)
            need(all(k==0xffffffff or k<len(v) for k in a[4:]))
            put(a[1],(None if k==0xffffffff else v[k] for k in a[4:]))
        elif op==80 and len(a)>=3: # CompositeConstruct of known scalar aliases
            n=width(a[0])
            if n is None or n<=1:continue
            if len(a)==2+n and all(x in aliases and len(aliases[x])==1 for x in a[2:]):
                put(a[1],(aliases[x][0] for x in a[2:]))
        elif op==82 and len(a)==5: # direct vector insert
            n=width(a[0])
            if n is None or n<=1 or a[3] not in aliases:continue
            v=list(get(a[3],n));need(a[4]<n)
            v[a[4]]=get(a[2],1)[0];put(a[1],v)
        elif op==133 and len(a)==4: # FMul scalar or componentwise vector
            n=width(a[0])
            if n is None:continue
            x,y=get(a[2],n),get(a[3],n);pairs_here=[]
            for l,r in zip(x,y):
                if l is not None or r is not None:known_lanes+=1
                if l is not None and r is not None and l[0]==r[0]:
                    key="".join(CHANNELS[i] for i in sorted((l[1],r[1])))
                    mul_counts[key]+=1;pairs_here.append(key)
            if pairs_here:mul_sites+=1
    return dict(status="OBSERVED_DIRECT_COMPONENT_ALIASES",target_direct_vec4_sites=1,unresolved_sample_sites=0,
        exact_alias_lane_counts=dict(sorted(alias_counts.items())),direct_same_sample_fmul_lane_counts=dict(sorted(mul_counts.items())),
        direct_same_sample_fmul_instruction_sites=mul_sites,fmul_lanes_with_any_exact_sample_alias=known_lanes,
        direct_R_times_A_observed=mul_counts["RA"]>0,
        complete_dataflow=False,executed_samples_verified=False,channel_consumption_verified=False,
        original_encoding_verified=False,game_runtime=False)

# Authored structurally encoded controls, not executable SPIR-V. Actual
# modules require separate spirv-val and exact original named metadata gates.
def module(*rows):
    w=[0x07230203,0x00010300,0,1000,0]
    for op,a in rows:w.extend((((len(a)+1)<<16)|op,*a))
    return struct.pack("<"+"I"*len(w),*w)

def sample_rows():
    return [(22,(1,32)),(23,(2,1,4)),(23,(3,1,2)),
        (71,(10,34,0)),(71,(10,33,5)),(71,(11,34,0)),(71,(11,33,6)),
        (61,(90,12,10)),(61,(91,13,11)),(86,(92,14,12,13)),(87,(2,20,14,99))]

class Controls(unittest.TestCase):
    def test_scalar_swap_product(self):
        r=sample_rows()+[(81,(1,21,20,0)),(81,(1,22,20,3)),(83,(1,23,22)),(133,(1,24,23,21))]
        q=direct_component_census(module(*r),(0,5))
        self.assertTrue(q["direct_R_times_A_observed"])
        self.assertEqual(q["direct_same_sample_fmul_lane_counts"],{"RA":1})
        self.assertFalse(q["complete_dataflow"])
    def test_vector_shuffle_product(self):
        r=sample_rows()+[(79,(3,21,20,20,0,1)),(79,(3,22,20,20,3,5)),(133,(3,23,21,22))]
        q=direct_component_census(module(*r),(0,5))
        self.assertEqual(q["direct_same_sample_fmul_lane_counts"],{"GG":1,"RA":1})
    def test_opaque_and_different_descriptor(self):
        r=sample_rows()+[(81,(1,21,20,0)),(81,(1,22,20,3)),(129,(1,23,21,99)),(133,(1,24,23,22))]
        q=direct_component_census(module(*r),(0,5))
        self.assertFalse(q["direct_R_times_A_observed"])
        self.assertFalse(q["channel_consumption_verified"])
        self.assertEqual(direct_component_census(module(*r),(0,6))["status"],"INCONCLUSIVE")
    def test_unresolved_sample_and_invalid(self):
        r=sample_rows()+[(87,(2,25,99,98))]
        self.assertEqual(direct_component_census(module(*r),(0,5))["status"],"INCONCLUSIVE")
        with self.assertRaises(ValueError):direct_component_census(b"bad",(0,5))

if __name__=="__main__":unittest.main()
