"""Authenticate the non-direct-Function SH boundary; classify private storage and
only admit conservative same-function/block, nonescaping, exact Private reloads.
No executed control, memory SSA, value equivalence, or runtime binding proof.
"""
import collections,sys,unittest
from unittest.mock import patch
import priority_sh_paired_member_local_memory as old
base=old.base
legacy=old.legacy
use=old.use
load=old.load
need=old.need
FIELD="paired_member_private_store_diagnostic"
PRIOR="20261208-sh-paired-member-local-memory-actual-47948265821.json"
ROOT=("private_direct_global","function_direct_uninitialized","function_direct_initialized","variable_invalid_storage_type_or_shape","unresolved_pointer")
EDGE=("private_same_block_candidate","private_invalid_type_scope","private_pointer_escape_or_other_use","private_cross_function","private_no_load_before_overwrite","private_cross_block_only","private_unsupported_barrier")
COUNTS=("candidate_members","compared_member_pairs","cpu_traced_loads","unity_traced_loads","equal_private_signature_multisets","differing_private_signature_multisets")
FLAGS=old.FLAGS
def root(idx,j):
    d,op,v=idx.records[j]
    if d is not None or op!="OpStore" or len(v)!=2:return 4,None
    p,val=v
    if p not in idx.defs or p==val:return 4,None
    vi=idx.defs[p];vd,vo,vv=idx.records[vi]
    if vo!="OpVariable":return 4,None
    if len(vv) not in (2,3) or vv[0] not in idx.defs:return 3,None
    _,po,pv=idx.records[idx.defs[vv[0]]]
    if po!="OpTypePointer" or len(pv)!=2 or pv[0]!=vv[1]:return 3,None
    if vv[1]=="Private" and idx.scope[vi]==(None,None):return 0,(p,pv[1],vi)
    if vv[1]=="Function" and idx.scope[vi][0] is not None:return (1 if len(vv)==2 else 2),None
    return 3,None
def private_edges(idx,j,info):
    p,t,vi=info
    _,_,v=idx.records[j];fn,block=idx.scope[j]
    if fn is None or block is None or vi>=j or idx.value_types.get(v[1])!=t:return 1,()
    direct=[]
    for k in idx.uses[p]:
        d,op,args=idx.records[k]
        if op=="OpStore" and d is None and len(args)==2 and args[0]==p and args[1]!=p:
            if idx.value_types.get(args[1])!=t:return 1,()
        elif op=="OpLoad" and d is not None and args==[t,p] and idx.value_types.get(d)==t:pass
        else:return 2,()
        if idx.scope[k][0]!=fn:return 3,()
        if idx.scope[k][1] is None:return 1,()
        direct.append(k)
    if len(direct)>4096:return 2,()
    loads=[];cross=False;stop=False
    for k in direct:
        if k<=j:continue
        d,op,_=idx.records[k]
        if idx.scope[k]!=(fn,block):
            cross|=op=="OpLoad";continue
        if op=="OpStore":stop=True;break
        loads.append((k,d))
    if not loads:return (5 if cross and not stop else 4),()
    if any(idx.records[k][1] in old.memory.BARRIERS for k in range(j+1,loads[-1][0])):return 6,()
    return 0,tuple(d for _,d in loads)
class Recorder:
    def __init__(self,idx):self.idx=idx;self.roots=set();self.edges_seen=set();self.reloads=set();self.stores=set()
    def edges(self,j):
        cat,r=root(self.idx,j);self.roots.add(cat);self.stores.add(j)
        if cat==0:
            e,ids=private_edges(self.idx,j,r);self.edges_seen.add(e);self.reloads.update(ids)
        # Preserve the exact historical trace; newly classified edges do not
        # affect previous terminal signatures and are not executed dataflow.
        return self.idx.edges(j)
def trace(value,records,variables,uses,idx,types,values,imports,labels):
    recorder=Recorder(idx)
    t,m=old.trace(value,records,variables,uses,recorder,types,values,imports,labels)
    return t,m,tuple(int(i in recorder.roots) for i in range(len(ROOT))),tuple(int(i in recorder.edges_seen) for i in range(len(EDGE))),len(recorder.stores),len(recorder.reloads)
def diagnostic(named,anonymous):
    left,right,pairs=load.paired_members(named,anonymous)
    ls=collections.defaultdict(set);rs=collections.defaultdict(set)
    for a,b,j,_ in pairs:ls[a].add(j);rs[b].add(j)
    lc,lt,lids=use.census_with_ids(named,left,ls);rc,rt,rids=use.census_with_ids(anonymous,right,rs)
    need((lc,lt)==load.census(named,left,ls) and (rc,rt)==load.census(anonymous,right,rs),"private_load_replay")
    lp=old.parsed(named);rp=old.parsed(anonymous)
    q={k:0 for k in COUNTS};q["candidate_members"]=len(pairs)
    q.update(root_categories=list(ROOT),private_edge_categories=list(EDGE),**{k:False for k in FLAGS})
    for x in ("cpu","unity"):
        for k,n in (("root",len(ROOT)),("edge",len(EDGE)),("terminal",len(old.CATS)),("memory",len(old.memory.CATEGORIES))):q[x+"_"+k+"_presence"]=[0]*n
        q[x+"_store_occurrences"]=q[x+"_candidate_reload_occurrences"]=0
    for a,b,j,fp in pairs:
        if a in lt or b in rt or fp[1]!=load.SH_FP:continue
        la={p:ids for (k,i,p),ids in lids.items() if k==a and i==j};rb={p:ids for (k,i,p),ids in rids.items() if k==b and i==j}
        if not la or {p:len(v) for p,v in la.items()}!={p:len(v) for p,v in rb.items()}:continue
        q["compared_member_pairs"]+=1
        def sig(groups,context,prefix):
            s=collections.Counter()
            for path,ids in groups.items():
                for i in ids:
                    t,m,r,e,st,rl=trace(i,*context);s[path,t,m,r,e,st,rl]+=1
                    q[prefix+"_traced_loads"]+=1;q[prefix+"_store_occurrences"]+=st;q[prefix+"_candidate_reload_occurrences"]+=rl
                    for k,vs in (("root",r),("edge",e),("terminal",t),("memory",m)):
                        for j,n in enumerate(vs):q[prefix+"_"+k+"_presence"][j]+=n
            return s
        l=sig(la,lp,"cpu");r=sig(rb,rp,"unity")
        q["equal_private_signature_multisets" if l==r else "differing_private_signature_multisets"]+=1
    return q
def validate(q,p):
    extra=tuple(x+"_"+k+"_presence" for x in ("cpu","unity") for k in ("root","edge","terminal","memory"))+tuple(x+"_"+k+"_occurrences" for x in ("cpu","unity") for k in ("store","candidate_reload"))
    need(set(q)==set(COUNTS+FLAGS+extra+("root_categories","private_edge_categories")),"private_schema")
    need(q["root_categories"]==list(ROOT) and q["private_edge_categories"]==list(EDGE) and all(q[k] is False for k in FLAGS),"private_flags")
    need(all(type(q[k]) is int and 0<=q[k]<=500000 for k in COUNTS),"private_counts")
    need(q["candidate_members"]==p["candidate_members"] and q["compared_member_pairs"]==p["compared_member_pairs"] and q["equal_private_signature_multisets"]+q["differing_private_signature_multisets"]==q["compared_member_pairs"],"private_partition")
    for x in ("cpu","unity"):
        n=q[x+"_traced_loads"];need(n==p[x+"_traced_loads"],"private_prior_load")
        for k in ("terminal","memory"):need(q[x+"_"+k+"_presence"]==p[x+"_"+k+"_presence"],"private_prior_trace")
        r=q[x+"_root_presence"];e=q[x+"_edge_presence"];t=q[x+"_terminal_presence"][2]
        need(len(r)==len(ROOT) and len(e)==len(EDGE) and all(type(v) is int and 0<=v<=t for v in r) and sum(r)>=t and all(type(v) is int and 0<=v<=r[0] for v in e) and sum(e)>=r[0],"private_presence")
        s=q[x+"_store_occurrences"];l=q[x+"_candidate_reload_occurrences"]
        need(type(s) is int and t<=s<=10000000 and type(l) is int and e[0]<=l<=10000000 and (l==0)==(e[0]==0),"private_occurrences")
    return q
def compare(named,anonymous):
    q=old.compare(named,anonymous)
    return dict(q,**{FIELD:validate(diagnostic(named,anonymous),q[old.FIELD])})
def prior():
    old.prior()
    p=legacy.read(base.ROOT/PRIOR);q=p["observed"];t=q["paired_member_local_memory_totals"]
    need(p["run"]==47948265821 and p["job"]==147079316785 and p["conclusion"]=="success" and p["cleanup_pass"] is True and p["exact_prior_aggregate_replayed"] is True,"private_prior_receipt")
    need(q["admitted_layout_stages"]==0 and q["paired_member_local_memory_stage_pairs"]==8 and t["cpu_memory_presence"]==[0,54,0,0,0,0,0,0] and t["unity_memory_presence"]==[0]*8,"private_prior_population")
    return q
def actual(a,out):
    previous=prior();prior_rows={base.key(r):r for r in previous["stage_reports"]}
    with patch.object(legacy,"compare_pair",compare):base.rejection.original_actual(a,out)
    rows=out["stage_reports"];need(len(rows)==8 and {base.key(r) for r in rows}==set(prior_rows),"private_population")
    for r in rows:
        need({k:v for k,v in r.items() if k!=FIELD}==prior_rows[base.key(r)],"private_prior_stage")
        validate(r[FIELD],r[old.FIELD])
    old_rows=[{k:v for k,v in r.items() if k!=FIELD} for r in rows]
    replay=old.replay_prior(out,old_rows,old.prior())
    # Exact old totals computed from actual rows, not copied over an unknown result.
    t={k:sum(r[old.FIELD][k] for r in old_rows) for k in old.COUNTS}
    t.update(terminal_categories=list(old.CATS),memory_categories=list(old.memory.CATEGORIES),**{k:False for k in old.FLAGS})
    for x in ("cpu","unity"):
        for k,n in (("terminal",len(old.CATS)),("memory",len(old.memory.CATEGORIES))):
            f=x+"_"+k+"_presence";t[f]=[sum(r[old.FIELD][f][i] for r in old_rows) for i in range(n)]
    old.validate(t,replay["paired_member_flow_totals"])
    replay.update(stage_reports=old_rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_LOCAL_MEMORY_DIAGNOSTIC",prior_member_flow_exact_replay=True,paired_member_local_memory_stage_pairs=8,paired_member_local_memory_totals=t)
    need(replay==previous,"private_exact_prior_aggregate")
    totals={k:sum(r[FIELD][k] for r in rows) for k in COUNTS}
    totals.update(root_categories=list(ROOT),private_edge_categories=list(EDGE),**{k:False for k in FLAGS})
    for x in ("cpu","unity"):
        for k,n in (("root",len(ROOT)),("edge",len(EDGE)),("terminal",len(old.CATS)),("memory",len(old.memory.CATEGORIES))):
            f=x+"_"+k+"_presence";totals[f]=[sum(r[FIELD][f][i] for r in rows) for i in range(n)]
        for k in ("store","candidate_reload"):
            f=x+"_"+k+"_occurrences";totals[f]=sum(r[FIELD][f] for r in rows)
    validate(totals,t)
    out.update(replay,stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_PRIVATE_STORE_DIAGNOSTIC",prior_member_local_memory_exact_replay=True,paired_member_private_store_stage_pairs=8,paired_member_private_store_totals=totals)
class Controls(unittest.TestCase):
    def fixture(self,body,storage="Private",initializer=False):
        s="%1 = OpTypeFloat 32\n%2 = OpTypePointer "+storage+" %1\n%3 = OpConstant %1 1\n%4 = OpConstant %1 2\n"
        variable="%5 = OpVariable %2 "+storage+(" %3" if initializer else "")+"\n"
        if storage=="Private":s+=variable
        s+="%6 = OpFunction %1 None %7\n%8 = OpLabel\n"
        if storage!="Private":s+=variable
        s+=body+"OpReturn\nOpFunctionEnd\n"
        return trace("%3",*old.parsed(s))
    def test_private(self):
        _,m,r,e,s,l=self.fixture("OpStore %5 %3\n%9 = OpLoad %1 %5\n")
        self.assertEqual((m[1],r[0],e[0],s,l),(1,1,1,1,1))
    def test_private_initializer(self):
        _,m,r,e,s,l=self.fixture("OpStore %5 %3\n%9 = OpLoad %1 %5\n",initializer=True)
        self.assertEqual((m[1],r[0],e[0],s,l),(1,1,1,1,1))
    def test_function(self):self.assertEqual(self.fixture("OpStore %5 %3\n%9 = OpLoad %1 %5\n","Function")[2],(0,1,0,0,0))
    def test_function_initializer(self):self.assertEqual(self.fixture("OpStore %5 %3\n%9 = OpLoad %1 %5\n","Function",True)[2],(0,0,1,0,0))
    def test_overwrite(self):self.assertEqual(self.fixture("OpStore %5 %3\nOpStore %5 %4\n%9 = OpLoad %1 %5\n")[3][4],1)
    def test_cross_block(self):self.assertEqual(self.fixture("OpStore %5 %3\nOpBranch %10\n%10 = OpLabel\n%9 = OpLoad %1 %5\n")[3][5],1)
    def test_call(self):self.assertEqual(self.fixture("OpStore %5 %3\n%10 = OpFunctionCall %1 %20\n%9 = OpLoad %1 %5\n")[3][6],1)
    def test_alias(self):self.assertEqual(self.fixture("OpStore %5 %3\n%10 = OpCopyObject %2 %5\n%9 = OpLoad %1 %5\n")[3][2],1)
    def test_cross_function(self):
        text="%1 = OpTypeFloat 32\n%2 = OpTypePointer Private %1\n%3 = OpConstant %1 1\n%5 = OpVariable %2 Private\n%6 = OpFunction %1 None %7\n%8 = OpLabel\nOpStore %5 %3\n%9 = OpLoad %1 %5\nOpReturn\nOpFunctionEnd\n%10 = OpFunction %1 None %7\n%11 = OpLabel\n%12 = OpLoad %1 %5\nOpReturn\nOpFunctionEnd\n"
        self.assertEqual(trace("%3",*old.parsed(text))[3][3],1)
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_pair(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s));self.assertTrue(all(r[FIELD][k] is False for k in FLAGS))
    def test_reject_partition(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s));r[FIELD]["cpu_traced_loads"]+=1
        with self.assertRaises(ValueError):validate(r[FIELD],r[old.FIELD])
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_PRIVATE_STORE_FIXTURE_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior();legacy.actual=actual;raise SystemExit(legacy.main())
