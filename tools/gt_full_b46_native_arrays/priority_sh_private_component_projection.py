"""Source-free typed surviving-lane projection and structural SSA census.

Last syntactic store ownership is not evidence of SH value dependence. Track
only selected scalar/vector lanes through exact extract/shuffle/construct.
Other uses are terminal diagnostics, never new memory edges. No execution,
original shader, semantic equivalence or output-causality claim.
"""
import collections
import heapq
import unittest
import priority_sh_private_overwrite_provenance as prior
from priority_sh_function_local_store import Index,BARRIERS

old=prior.old
need=old.need
OPS=("OpCompositeExtract","OpVectorShuffle","OpCompositeConstruct")
TERMINALS=("unsupported_operation","invalid_structural_shape","cross_scope","barrier","store_boundary")
MAX_USES=4096
MAX_SCAN=500000

def shape(idx,t,before):
    i,op,a=old.definition(idx,t)
    need(i<before and idx.scope[i]==(None,None),"projection_type_scope")
    if op in ("OpTypeFloat","OpTypeInt","OpTypeBool"):
        need(prior.leaves(idx,t,before)==[()],"projection_scalar")
        return (t,1,False)
    need(op=="OpTypeVector" and len(a)==2,"projection_nonvector")
    n=old.decimal(a[1],4);need(2<=n<=4,"projection_vector_width")
    scalar,width,vector=shape(idx,a[0],i)
    need(width==1 and not vector,"projection_vector_element")
    return (scalar,n,True)

def projection(idx,root,historical,load_id):
    """Replay exact prior leaf classification, then independently find last owners."""
    p=prior.classify(idx,root,historical,load_id)
    if p["status"]!="classified":
        return {"status":"prior_unresolved","prior":p}
    if p["state"]!="partially_replaced":
        return {"status":"not_partial","prior":p}
    try:
        paths,accesses=old.root_closure(idx,root)
        reads=[r for r in accesses if r[1]=="load" and r[3]==load_id]
        need(len(reads)==1,"projection_read_identity")
        j,_,lp,_=reads[0];_,_,a=idx.records[j]
        t=a[0];scalar,n,vector=shape(idx,t,j)
        need(vector and n==p["leaf_count"] and paths[a[1]]==(lp,t),"projection_read_shape")
        writes=[(k,path) for k,op,path,_ in accesses if historical<k<j and op=="store"
                and idx.scope[k]==idx.scope[j] and old.relation(path,lp)!="disjoint"]
        owners=[]
        for lane in range(n):
            leaf=lp+(lane,)
            owners.append(next((k for k,path in reversed(writes) if prior.cover(path,leaf)),historical))
        c=collections.Counter(owners);h=c.pop(historical,0)
        mask=sum(1<<i for i,k in enumerate(owners) if k==historical)
        need(0<mask<(1<<n)-1 and h==mask.bit_count()==p["historical_leaf_count"]
             and n-h==p["replaced_leaf_count"] and len(writes)==p["overlapping_store_count"]
             and len(c)==p["effective_later_store_count"]
             and len(writes)-len(c)==p["fully_superseded_later_store_count"]
             and tuple(sorted(c.values()))==p["later_owner_leaf_counts"],"projection_prior_replay")
        return {"status":"classified","prior":p,"width":n,"surviving_mask":mask,
                "value_dependency_verified":False,"new_memory_edges_followed":False}
    except old.Unresolved as e:
        return {"status":str(e),"prior":p}

def operand(idx,value,j,scope):
    i,op,a=old.definition(idx,value)
    need(i<j and (idx.scope[i]==scope or idx.scope[i]==(None,None)),"projection_operand_scope")
    t=idx.value_types.get(value)
    need(t is not None and len(a)>0 and a[0]==t,"projection_operand_type")
    return shape(idx,t,j)

def structural(idx,j,known):
    d,op,a=idx.records[j];scope=idx.scope[j]
    need(d is not None and len(a)>=2 and idx.value_types.get(d)==a[0],"projection_result")
    scalar,n,vec=shape(idx,a[0],j)
    def item(value):
        s,w,v=operand(idx,value,j,scope)
        m=known.get(value,0)
        need(type(m) is int and 0<=m<(1<<w),"projection_mask")
        return s,w,v,m
    if op=="OpCompositeExtract":
        need(len(a)==3 and not vec and n==1,"projection_extract_shape")
        s,w,v,m=item(a[1]);need(v and s==scalar,"projection_extract_type")
        lane=old.decimal(a[2],w-1)
        return (m>>lane)&1
    if op=="OpVectorShuffle":
        need(vec and len(a)==3+n,"projection_shuffle_shape")
        s,w,v,m=item(a[1]);ss,ww,vv,mm=item(a[2])
        need(v and vv and s==ss==scalar,"projection_shuffle_type")
        merged=m|(mm<<w);out=0
        for lane,x in enumerate(a[3:]):
            k=old.decimal(x,4294967295)
            if k==4294967295:continue
            need(k<w+ww,"projection_shuffle_selector")
            out|=((merged>>k)&1)<<lane
        return out
    if op=="OpCompositeConstruct":
        need(vec and 2<=len(a)-1<=4,"projection_construct_shape")
        offset=0;out=0
        for value in a[1:]:
            s,w,_,m=item(value)
            need(s==scalar and offset+w<=n,"projection_construct_type")
            out|=m<<offset;offset+=w
        need(offset==n,"projection_construct_width")
        return out
    raise old.Unresolved("projection_opcode")

def trace(idx,load_id,mask):
    """Track masks only through structural SSA operators in the same block.

    Unknown operands may contribute other lanes, but those lanes are never
    marked as known. An overwritten lane can never be resurrected by this trace.
    Count uses per instruction, not operand multiplicity. No store traversal.
    """
    i,op,a=old.definition(idx,load_id);scope=idx.scope[i]
    need(op=="OpLoad" and len(a)==2 and scope[0] is not None and scope[1] is not None,"projection_start")
    _,n,vec=shape(idx,a[0],i)
    need(vec and type(mask) is int and 0<mask<(1<<n)-1,"projection_start_mask")
    need(len(idx.records)<=MAX_SCAN,"projection_scan_bound")
    known={load_id:mask};pending=[];enqueued=set()
    def queue(v):
        for j in idx.uses[v]:
            need(j>idx.defs[v],"projection_use_order")
            if j not in enqueued:
                enqueued.add(j);need(len(enqueued)<=MAX_USES,"projection_use_bound")
                heapq.heappush(pending,j)
    queue(load_id)
    barriers=[j for j in range(i+1,len(idx.records)) if idx.scope[j]==scope
              and (idx.records[j][1] in BARRIERS or idx.records[j][1].startswith("OpAtomic"))]
    barrier=min(barriers,default=len(idx.records))
    steps=[0]*len(OPS);nonzero=[0]*len(OPS);zero=[0]*len(OPS);terminal=[0]*len(TERMINALS)
    projected_leaves=0
    while pending:
        j=heapq.heappop(pending)
        d,op,a=idx.records[j]
        if idx.scope[j]!=scope:terminal[2]+=1;continue
        if j>=barrier:terminal[3]+=1;continue
        if op=="OpStore":terminal[4]+=1;continue
        if op not in OPS:terminal[0]+=1;continue
        k=OPS.index(op)
        try:m=structural(idx,j,known)
        except old.Unresolved:terminal[1]+=1;continue
        steps[k]+=1
        if not m:zero[k]+=1;continue
        need(d not in known,"projection_duplicate_result")
        known[d]=m;projected_leaves+=m.bit_count();nonzero[k]+=1;queue(d)
    need(sum(steps)+sum(terminal)==len(enqueued) and all(a==b+c for a,b,c in zip(steps,nonzero,zero)),"projection_trace_partition")
    return {"uses":len(enqueued),"opcode_categories":list(OPS),"accepted_operations":steps,
            "nonzero_projection_operations":nonzero,"zero_projection_operations":zero,
            "terminal_categories":list(TERMINALS),"terminal_uses":terminal,
            "projected_result_leaf_occurrences":projected_leaves,
            "value_dependency_verified":False,"new_memory_edges_followed":False,
            "output_causality_verified":False,"runtime_binding_verified":False}

def fixture(body,load_id="%l"):
    records=[];types={}
    typed=old.CHAINS|set(OPS)|{"OpConstant","OpConstantComposite","OpVariable","OpLoad","OpCopyObject","OpSpecConstant","OpUndef","OpFAdd"}
    for line in (old.HEADER+body+"\nOpReturn\nOpFunctionEnd\n").splitlines():
        a=line.split()
        if not a:continue
        if len(a)>=3 and a[1]=="=":
            d,op,v=a[0],a[2],a[3:]
            if op in typed:types[d]=v[0]
        else:d,op,v=None,a[0],a[1:]
        records.append((d,op,v))
    idx=Index(records,types)
    h=next(i for i,(_,op,_) in enumerate(records) if op=="OpStore")
    return idx,projection(idx,"%root",h,load_id)

BASE=prior.W+prior.V+prior.X+prior.Y
LEFT=BASE+prior.SX+prior.LV
RIGHT=BASE+prior.SY+prior.LV
EX0="%a0 = OpCompositeExtract %f %l 0\n"
EX1="%a1 = OpCompositeExtract %f %l 1\n"

class Controls(unittest.TestCase):
    def analyze(self,body):
        idx,q=fixture(body)
        self.assertEqual(q["status"],"classified")
        self.assertFalse(q["value_dependency_verified"] or q["new_memory_edges_followed"])
        r=trace(idx,"%l",q["surviving_mask"])
        self.assertFalse(r["value_dependency_verified"] or r["output_causality_verified"] or r["new_memory_edges_followed"])
        return q,r
    def test_left_replaced(self):self.assertEqual(self.analyze(LEFT)[0]["surviving_mask"],2)
    def test_right_replaced(self):self.assertEqual(self.analyze(RIGHT)[0]["surviving_mask"],1)
    def test_full_replaced(self):self.assertEqual(fixture(BASE+prior.SX+prior.SY+prior.LV)[1]["status"],"not_partial")
    def test_struct_not_admitted(self):self.assertEqual(fixture(BASE+prior.SX+prior.LS)[1]["status"],"projection_nonvector")
    def test_barrier_prior(self):self.assertEqual(fixture(BASE+prior.SX+"OpMemoryBarrier %zero %one\n"+prior.LV)[1]["status"],"prior_unresolved")
    def test_extract_retained(self):self.assertEqual(self.analyze(LEFT+EX1)[1]["nonzero_projection_operations"],[1,0,0])
    def test_extract_replaced(self):self.assertEqual(self.analyze(LEFT+EX0)[1]["zero_projection_operations"],[1,0,0])
    def test_extract_bounds(self):self.assertEqual(self.analyze(LEFT+"%ex = OpCompositeExtract %f %l 2\n")[1]["terminal_uses"][1],1)
    def test_extract_type(self):self.assertEqual(self.analyze(LEFT+"%ex = OpCompositeExtract %i %l 1\n")[1]["terminal_uses"][1],1)
    def test_shuffle_reverse(self):
        q,r=self.analyze(LEFT+"%s2 = OpVectorShuffle %v %l %vec 1 0\n%ex = OpCompositeExtract %f %s2 0\n")
        self.assertEqual(r["nonzero_projection_operations"],[1,1,0])
    def test_shuffle_killed(self):self.assertEqual(self.analyze(LEFT+"%s2 = OpVectorShuffle %v %l %vec 0 2\n")[1]["zero_projection_operations"],[0,1,0])
    def test_shuffle_duplicate_operand(self):
        q,r=self.analyze(LEFT+"%s2 = OpVectorShuffle %v %l %l 1 3\n")
        self.assertEqual((r["uses"],r["projected_result_leaf_occurrences"]),(1,2))
    def test_shuffle_undef(self):self.assertEqual(self.analyze(LEFT+"%s2 = OpVectorShuffle %v %l %vec 4294967295 1\n")[1]["projected_result_leaf_occurrences"],1)
    def test_shuffle_bad_selector(self):self.assertEqual(self.analyze(LEFT+"%s2 = OpVectorShuffle %v %l %vec 4 1\n")[1]["terminal_uses"][1],1)
    def test_construct(self):
        q,r=self.analyze(LEFT+EX1+"%v2 = OpCompositeConstruct %v %x %a1\n")
        self.assertEqual(r["nonzero_projection_operations"],[1,0,1])
    def test_construct_both(self):
        q,r=self.analyze(LEFT+EX1+"%v2 = OpCompositeConstruct %v %a1 %a1\n")
        self.assertEqual(r["projected_result_leaf_occurrences"],3)
    def test_construct_bad_width(self):self.assertEqual(self.analyze(LEFT+EX1+"%v2 = OpCompositeConstruct %v %a1 %x %y\n")[1]["terminal_uses"][1],1)
    def test_construct_bad_type(self):self.assertEqual(self.analyze(LEFT+EX1+"%v2 = OpCompositeConstruct %v %a1 %zero\n")[1]["terminal_uses"][1],1)
    def test_join_two_operands(self):
        q,r=self.analyze(LEFT+EX1+"%a2 = OpCompositeExtract %f %l 1\n%v2 = OpCompositeConstruct %v %a1 %a2\n")
        self.assertEqual((r["uses"],r["projected_result_leaf_occurrences"]),(3,4))
    def test_no_resurrection(self):
        q,r=self.analyze(LEFT+EX0+"%v2 = OpCompositeConstruct %v %a0 %a0\n")
        self.assertEqual((r["uses"],r["projected_result_leaf_occurrences"]),(1,0))
    def test_arithmetic_terminal(self):self.assertEqual(self.analyze(LEFT+EX1+"%sum = OpFAdd %f %a1 %x\n")[1]["terminal_uses"][0],1)
    def test_store_terminal(self):self.assertEqual(self.analyze(LEFT+"OpStore %p %l\n")[1]["terminal_uses"][4],1)
    def test_cross_block(self):self.assertEqual(self.analyze(LEFT+"OpBranch %b2\n%b2 = OpLabel\n"+EX1)[1]["terminal_uses"][2],1)
    def test_trace_barrier(self):self.assertEqual(self.analyze(LEFT+"OpMemoryBarrier %zero %one\n"+EX1)[1]["terminal_uses"][3],1)
    def test_no_use(self):self.assertEqual(self.analyze(LEFT)[1]["uses"],0)
    def test_bad_seed_mask(self):
        idx,q=fixture(LEFT)
        for m in (0,3,4,True):
            with self.subTest(mask=m),self.assertRaises(ValueError):trace(idx,"%l",m)

if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():print("GT_SH_PRIVATE_COMPONENT_PROJECTION_FIXTURE_PASS="+str(r.testsRun))
    raise SystemExit(0 if r.wasSuccessful() else 2)
