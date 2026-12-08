"""Bounded leaf-level last-write provenance for historical overlapping reads.

Only typed nonescaping Private paths already accepted by the pinned closure.
Do not treat a partial overwrite as a whole-value reload. A leaf origin denotes
a syntactic store occurrence, not proof that its value depends on SH or executes.
No original acquisition, new dataflow edge, value equivalence or runtime claim.
"""
import collections
import unittest
import priority_sh_private_access_chain as old
from priority_sh_function_local_store import Index, BARRIERS

MAX_LEAVES=1024
MAX_STEPS=1000000
STATES=("all_historical","partially_replaced","fully_replaced")
def need(v,why):old.need(v,why)

def leaves(idx,t,before,path=(),depth=0,budget=None):
    if budget is None:budget=[0]
    budget[0]+=1
    need(budget[0]<=MAX_LEAVES*2 and depth<=old.DEPTH,"leaf_bound")
    i,op,a=old.definition(idx,t)
    need(i<before and idx.scope[i]==(None,None),"leaf_type_scope")
    if op in ("OpTypeFloat","OpTypeInt","OpTypeBool"):
        need((op=="OpTypeFloat" and a in (["16"],["32"],["64"])) or
             (op=="OpTypeInt" and len(a)==2 and a[0] in ("8","16","32","64") and a[1] in ("0","1")) or
             (op=="OpTypeBool" and not a),"leaf_scalar_type")
        return [path]
    if op=="OpTypeStruct":
        count=len(a);need(0<count<=256,"leaf_struct_count")
    elif op in ("OpTypeVector","OpTypeMatrix"):
        need(len(a)==2,"leaf_composite_shape")
        count=old.decimal(a[1],4);need(2<=count<=4,"leaf_composite_count")
    elif op=="OpTypeArray":
        need(len(a)==2,"leaf_array_shape")
        count=old.constant_index(idx,a[1],i);need(0<count<=MAX_LEAVES,"leaf_array_count")
    else:raise old.Unresolved("leaf_unsupported_type")
    out=[]
    for n in range(count):
        child=old.element_type(idx,t,n,before)
        out.extend(leaves(idx,child,i,path+(n,),depth+1,budget))
        need(len(out)<=MAX_LEAVES,"leaf_bound")
    return out

def cover(write,leaf):
    return len(write)<=len(leaf) and leaf[:len(write)]==write

def classify(idx,root,historical,load_id):
    """One historically overlap-rejected read. No use of later stores as SH edges."""
    try:
        previous=old.candidates(idx,root,historical)
        need(previous["status"]=="classified","prior_root_unresolved")
        need((load_id,"overlapping_write") in previous["rejected"],"not_historical_overlap")
        paths,accesses=old.root_closure(idx,root)
        hist=[r for r in accesses if r[0]==historical and r[1]=="store"]
        reads=[r for r in accesses if r[1]=="load" and r[3]==load_id]
        need(len(hist)==len(reads)==1,"access_identity")
        h,_,hp,_=hist[0];j,_,lp,_=reads[0]
        fn,block=idx.scope[h]
        need(h<j and idx.scope[j]==(fn,block) and fn is not None and block is not None,"scope")
        need(old.relation(hp,lp) in ("same","ancestor"),"historical_coverage")
        # The previous resolver checks overlap before barriers; an overlap
        # reason alone does not imply a barrier-free path.
        need(not any(idx.records[k][1] in BARRIERS or idx.records[k][1].startswith("OpAtomic")
                     for k in range(h+1,j)),"barrier")
        d,op,args=idx.records[j]
        need(d==load_id and op=="OpLoad" and len(args)==2 and args[1] in paths,"load_identity")
        path,t=paths[args[1]]
        need(path==lp and args[0]==t,"load_type")
        lp_leaves=leaves(idx,t,j,lp)
        need(0<len(lp_leaves)<=MAX_LEAVES and len(set(lp_leaves))==len(lp_leaves),"leaf_population")
        writes=[(k,p) for k,op,p,_ in accesses if h<k<j and op=="store" and idx.scope[k]==(fn,block)
                and old.relation(p,lp)!="disjoint"]
        need(bool(writes),"prior_overlap_missing")
        need(len(writes)*len(lp_leaves)<=MAX_STEPS,"coverage_budget")
        # A valid full historical write covers all read leaves. Subsequent
        # writes can replace only covered leaves; later disjoint writes cannot.
        owners={leaf:h for leaf in lp_leaves}
        touched=set()
        for k,p in writes:
            covered=[leaf for leaf in lp_leaves if cover(p,leaf)]
            need(bool(covered),"overlap_without_leaf")
            for leaf in covered:owners[leaf]=k;touched.add(k)
        count=collections.Counter(owners.values())
        surviving=count.get(h,0)
        replaced=len(lp_leaves)-surviving
        need(replaced>0,"historical_overlap_not_replaced")
        state=STATES[1] if surviving else STATES[2]
        last=tuple(sorted((k,n) for k,n in count.items() if k!=h))
        need(sum(n for _,n in last)==replaced and all(k in touched for k,_ in last),"owner_partition")
        return {"status":"classified","state":state,"leaf_count":len(lp_leaves),
                "historical_leaf_count":surviving,"replaced_leaf_count":replaced,
                "overlapping_store_count":len(writes),"effective_later_store_count":len(last),
                "fully_superseded_later_store_count":len(writes)-len(last),
                "later_owner_leaf_counts":tuple(sorted(n for _,n in last)),
                "single_later_store_covers_read":bool(not surviving and len(last)==1),
                "value_dependency_verified":False,"new_memory_edges_followed":False}
    except old.Unresolved as e:
        return {"status":str(e),"state":"unresolved"}

def fixture(body,load_id="%l"):
    records=[];types={}
    for line in (old.HEADER+body+"\nOpReturn\nOpFunctionEnd\n").splitlines():
        a=line.split()
        if not a:continue
        if len(a)>=3 and a[1]=="=":
            d,op,v=a[0],a[2],a[3:]
            if op in old.CHAINS or op in {"OpConstant","OpConstantComposite","OpVariable","OpLoad","OpCopyObject","OpSpecConstant","OpUndef"}:types[d]=v[0]
        else:d,op,v=None,a[0],a[1:]
        records.append((d,op,v))
    idx=Index(records,types)
    h=next(i for i,(_,op,_) in enumerate(records) if op=="OpStore")
    return classify(idx,"%root",h,load_id)

W=old.WHOLE
V=old.VEC
X=old.X
Y=old.Y
SX="OpStore %px %x\n"
SY="OpStore %py %y\n"
LV="%l = OpLoad %v %p\n"
LS="%l = OpLoad %s %root\n"
LX="%l = OpLoad %f %px\n"
A="%ap = OpAccessChain %pa %root %one\n"
SA="OpStore %ap %arr\n"

class Controls(unittest.TestCase):
    def expect(self,body,n,s,r,owners):
        q=fixture(body)
        self.assertEqual((q["status"],q["leaf_count"],q["historical_leaf_count"],q["replaced_leaf_count"],q["later_owner_leaf_counts"]),("classified",n,s,r,owners))
        self.assertFalse(q["value_dependency_verified"] or q["new_memory_edges_followed"])
        self.assertEqual(q["state"],"partially_replaced" if s else "fully_replaced")
        return q
    def test_scalar_full(self):self.assertTrue(self.expect(W+V+X+SX+LX,1,0,1,(1,))["single_later_store_covers_read"])
    def test_vector_partial(self):self.expect(W+V+X+SX+LV,2,1,1,(1,))
    def test_struct_partial(self):self.expect(W+V+X+SX+LS,6,5,1,(1,))
    def test_vector_two_writes(self):self.assertFalse(self.expect(W+V+X+Y+SX+SY+LV,2,0,2,(1,1))["single_later_store_covers_read"])
    def test_full_replacement(self):self.assertTrue(self.expect(W+V+"OpStore %p %vec\n"+LV,2,0,2,(2,))["single_later_store_covers_read"])
    def test_ancestor_replacement(self):self.assertTrue(self.expect(W+W+V+X+LX,1,0,1,(1,))["single_later_store_covers_read"])
    def test_full_struct_replacement(self):self.expect(W+W+LS,6,0,6,(6,))
    def test_partial_array(self):self.expect(W+A+SA+LS,6,2,4,(4,))
    def test_composite_later_mix(self):self.expect(W+V+X+"OpStore %p %vec\n"+SX+LV,2,0,2,(1,1))
    def test_later_superseded(self):
        q=self.expect(W+V+X+SX+SX+LV,2,1,1,(1,))
        self.assertEqual((q["overlapping_store_count"],q["effective_later_store_count"],q["fully_superseded_later_store_count"]),(2,1,1))
    def test_ancestor_supersedes_all(self):
        q=self.expect(W+V+X+Y+SX+SY+W+LV,2,0,2,(2,))
        self.assertEqual(q["fully_superseded_later_store_count"],2)
    def test_disjoint_ignored(self):
        q=self.expect(W+V+X+Y+SX+SY+LX,1,0,1,(1,))
        self.assertEqual(q["overlapping_store_count"],1)
    def test_after_read_ignored(self):self.expect(W+V+X+SX+LV+W,2,1,1,(1,))
    def test_same_value_not_resurrected(self):self.expect(W+W+LS,6,0,6,(6,))
    def test_barrier_even_after_overlap(self):self.assertEqual(fixture(W+V+X+SX+"OpMemoryBarrier %zero %one\n"+LV)["status"],"barrier")
    def test_call_before_overlap(self):self.assertEqual(fixture(W+V+X+"%call = OpFunctionCall %f %g\n"+SX+LV)["status"],"barrier")
    def test_cross_block_rejected(self):self.assertEqual(fixture(W+V+X+SX+"OpBranch %b2\n%b2 = OpLabel\n"+LS)["status"],"not_historical_overlap")
    def test_disjoint_not_overlap(self):self.assertEqual(fixture(W+V+X+Y+SY+LX)["status"],"not_historical_overlap")
    def test_not_overwritten(self):self.assertEqual(fixture(W+V+X+LX)["status"],"not_historical_overlap")
    def test_ancestor_read_not_admitted(self):self.assertEqual(fixture(V+X+SX+W+LS)["status"],"not_historical_overlap")
    def test_escape(self):self.assertEqual(fixture(W+V+X+SX+LV+"%copy = OpCopyObject %pv %p\n")["status"],"prior_root_unresolved")
    def test_dynamic_path(self):self.assertEqual(fixture(W+"%d = OpUndef %i\n%p = OpAccessChain %pv %root %d\n"+LS)["status"],"prior_root_unresolved")
    def test_wrong_type(self):self.assertEqual(fixture(W+V+X+"OpStore %px %vec\n"+LV)["status"],"prior_root_unresolved")
    def test_missing_load(self):self.assertEqual(fixture(W+V+X+SX+LV,"%missing")["status"],"not_historical_overlap")

if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_SH_PRIVATE_OVERWRITE_PROVENANCE_FIXTURE_PASS="+str(r.testsRun))
    raise SystemExit(0 if r.wasSuccessful() else 2)
