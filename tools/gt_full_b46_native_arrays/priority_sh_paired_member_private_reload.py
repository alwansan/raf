"""Follow only the previously admitted exact Private same-block reload candidates.
Retain authenticated prior traces; classify rejected pointer-use families. Syntactic
edges only: no branch execution, lane survival, semantic or output-causality claim.
"""
import collections,sys,unittest
from unittest.mock import patch
import priority_sh_paired_member_private_store as old
mem=old.old
base=old.base
legacy=old.legacy
use=old.use
load=old.load
need=old.need
FIELD="paired_member_private_reload_diagnostic"
PRIOR="20261208-sh-paired-member-private-store-actual-47957435834.json"
RES=("access_chain","pointer_copy","pointer_call","pointer_phi_select","load_store_other_shape","entry_or_annotation","memory_copy_atomic","other")
COUNTS=("candidate_members","compared_member_pairs","cpu_traced_loads","unity_traced_loads","equal_extended_signature_multisets","differing_extended_signature_multisets")
FLAGS=old.FLAGS
def residual(idx,info):
    p,t,_=info
    cats=set()
    for j in idx.uses[p]:
        d,op,args=idx.records[j]
        if op=="OpStore" and d is None and len(args)==2 and args[0]==p and args[1]!=p:continue
        if op=="OpLoad" and d is not None and args==[t,p]:continue
        if op in ("OpAccessChain","OpInBoundsAccessChain","OpPtrAccessChain","OpInBoundsPtrAccessChain"):c=0
        elif op in ("OpCopyObject","OpBitcast"):c=1
        elif op=="OpFunctionCall":c=2
        elif op in ("OpPhi","OpSelect"):c=3
        elif op in ("OpLoad","OpStore"):c=4
        elif op in ("OpEntryPoint","OpName","OpDecorate","OpDecorateId"):c=5
        elif op in ("OpCopyMemory","OpCopyMemorySized") or op.startswith("OpAtomic"):c=6
        else:c=7
        cats.add(c)
    return cats
class Extension:
    def __init__(self,idx,allow=None):
        self.idx=idx;self.allow=allow;self.admitted=set();self.rejected=set();self.families=set();self.edges_seen=set();self.reloads=set();self.stores=set()
    def edges(self,j):
        c,r=old.root(self.idx,j)
        if c!=0:return self.idx.edges(j)
        e,ids=old.private_edges(self.idx,j,r)
        self.edges_seen.add(e);self.stores.add(j)
        if e==2:
            f=residual(self.idx,r)
            if not f:f={7}
            self.families.update(f);self.rejected.add(j)
        if e==0:
            need(bool(ids),"private_empty_reload")
            # First pass records only historical reachable store indices.
            # Extended traversal may follow only these same indices, not
            # discover additional admitted memory edges after the boundary.
            if self.allow is None or j in self.allow:
                self.admitted.add(j);self.reloads.update(ids)
                if self.allow is not None:return 0,ids
        return self.idx.edges(j)
def trace(value,records,variables,uses,idx,types,values,imports,labels):
    before=Extension(idx)
    prior,pm=mem.trace(value,records,variables,uses,before,types,values,imports,labels)
    after=Extension(idx,before.admitted)
    terminal,_=mem.trace(value,records,variables,uses,after,types,values,imports,labels)
    need(after.admitted<=before.admitted and after.reloads<=before.reloads,"extension_boundary")
    return prior,pm,terminal,tuple(int(i in before.families) for i in range(len(RES))),len(before.admitted),len(before.rejected),len(before.reloads),len(after.reloads)
def diagnostic(named,anonymous):
    left,right,pairs=load.paired_members(named,anonymous)
    ls=collections.defaultdict(set);rs=collections.defaultdict(set)
    for a,b,j,_ in pairs:ls[a].add(j);rs[b].add(j)
    lc,lt,lids=use.census_with_ids(named,left,ls);rc,rt,rids=use.census_with_ids(anonymous,right,rs)
    need((lc,lt)==load.census(named,left,ls) and (rc,rt)==load.census(anonymous,right,rs),"reload_load_replay")
    lp=mem.parsed(named);rp=mem.parsed(anonymous)
    q={k:0 for k in COUNTS};q["candidate_members"]=len(pairs)
    q.update(residual_categories=list(RES),terminal_categories=list(mem.CATS),**{k:False for k in FLAGS})
    for x in ("cpu","unity"):
        for k,n in (("prior_terminal",len(mem.CATS)),("prior_memory",len(mem.memory.CATEGORIES)),("extended_terminal",len(mem.CATS)),("residual",len(RES))):q[x+"_"+k+"_presence"]=[0]*n
        for k in ("admitted_store","rejected_store","historical_reload","followed_reload","changed_load","admitted_load","rejected_load"):q[x+"_"+k+"_occurrences"]=0
    for a,b,j,fp in pairs:
        if a in lt or b in rt or fp[1]!=load.SH_FP:continue
        la={p:ids for (k,i,p),ids in lids.items() if k==a and i==j};rb={p:ids for (k,i,p),ids in rids.items() if k==b and i==j}
        if not la or {p:len(v) for p,v in la.items()}!={p:len(v) for p,v in rb.items()}:continue
        q["compared_member_pairs"]+=1
        def sig(groups,context,prefix):
            s=collections.Counter()
            for path,ids in groups.items():
                for i in ids:
                    p,m,t,r,ad,re,rl,fo=trace(i,*context)
                    s[path,t,r,ad,re,rl,fo]+=1;q[prefix+"_traced_loads"]+=1
                    for k,v in (("admitted_store",ad),("rejected_store",re),("historical_reload",rl),("followed_reload",fo),("changed_load",int(p!=t)),("admitted_load",int(ad>0)),("rejected_load",int(re>0))):q[prefix+"_"+k+"_occurrences"]+=v
                    for k,vs in (("prior_terminal",p),("prior_memory",m),("extended_terminal",t),("residual",r)):
                        for j,n in enumerate(vs):q[prefix+"_"+k+"_presence"][j]+=n
            return s
        l=sig(la,lp,"cpu");r=sig(rb,rp,"unity")
        q["equal_extended_signature_multisets" if l==r else "differing_extended_signature_multisets"]+=1
    return q
PRES=(("prior_terminal",len(mem.CATS)),("prior_memory",len(mem.memory.CATEGORIES)),("extended_terminal",len(mem.CATS)),("residual",len(RES)))
OCC=("admitted_store","rejected_store","historical_reload","followed_reload","changed_load","admitted_load","rejected_load")
def validate(q,p):
    keys=tuple(x+"_"+k+"_presence" for x in ("cpu","unity") for k,_ in PRES)+tuple(x+"_"+k+"_occurrences" for x in ("cpu","unity") for k in OCC)
    need(set(q)==set(COUNTS+FLAGS+keys+("residual_categories","terminal_categories")),"reload_schema")
    need(q["residual_categories"]==list(RES) and q["terminal_categories"]==list(mem.CATS) and all(q[k] is False for k in FLAGS),"reload_flags")
    need(all(type(q[k]) is int and 0<=q[k]<=500000 for k in COUNTS),"reload_counts")
    need(q["candidate_members"]==p["candidate_members"] and q["compared_member_pairs"]==p["compared_member_pairs"] and q["equal_extended_signature_multisets"]+q["differing_extended_signature_multisets"]==q["compared_member_pairs"],"reload_partition")
    for x in ("cpu","unity"):
        n=q[x+"_traced_loads"];need(n==p[x+"_traced_loads"],"reload_prior_load")
        for k in ("terminal","memory"):need(q[x+"_prior_"+k+"_presence"]==p[x+"_"+k+"_presence"],"reload_prior_trace")
        for k,l in PRES:
            v=q[x+"_"+k+"_presence"];need(len(v)==l and all(type(z) is int and 0<=z<=n for z in v),"reload_presence")
        e=p[x+"_edge_presence"];r=q[x+"_residual_presence"]
        need(all(v<=e[2] for v in r) and sum(r)>=e[2],"reload_residual")
        v={k:q[x+"_"+k+"_occurrences"] for k in OCC}
        need(all(type(z) is int and 0<=z<=10000000 for z in v.values()),"reload_occurrences")
        need(v["admitted_load"]==e[0] and v["rejected_load"]==e[2] and v["admitted_store"]>=e[0] and v["rejected_store"]>=e[2],"reload_previous_edges")
        need(v["historical_reload"]==p[x+"_candidate_reload_occurrences"] and v["followed_reload"]<=v["historical_reload"] and v["changed_load"]<=v["admitted_load"],"reload_boundary")
        need(sum(q[x+"_extended_terminal_presence"])>=n,"reload_terminals")
    return q
def compare(named,anonymous):
    q=old.compare(named,anonymous)
    return dict(q,**{FIELD:validate(diagnostic(named,anonymous),q[old.FIELD])})
def prior():
    old.prior()
    p=legacy.read(base.ROOT/PRIOR);q=p["observed"];t=q["paired_member_private_store_totals"]
    need(p["run"]==47957435834 and p["job"]==147110872009 and p["conclusion"]=="success" and p["cleanup_pass"] is True and p["independent_aggregate_pass"] is True,"reload_prior_receipt")
    need(q["admitted_layout_stages"]==0 and t["cpu_root_presence"]==[54,0,0,0,0] and t["cpu_edge_presence"]==[30,0,24,0,0,0,0] and t["cpu_candidate_reload_occurrences"]==30,"reload_prior_population")
    return q
def totals(rows,field,counts,flags,labels,pres,occ=()):
    q={k:sum(r[field][k] for r in rows) for k in counts};q.update(labels,**{k:False for k in flags})
    for x in ("cpu","unity"):
        for k,n in pres:
            f=x+"_"+k+"_presence";q[f]=[sum(r[field][f][i] for r in rows) for i in range(n)]
        for k in occ:
            f=x+"_"+k+"_occurrences";q[f]=sum(r[field][f] for r in rows)
    return q
def actual(a,out):
    prev=prior();prior_rows={base.key(r):r for r in prev["stage_reports"]}
    with patch.object(legacy,"compare_pair",compare):base.rejection.original_actual(a,out)
    rows=out["stage_reports"];need(len(rows)==8 and {base.key(r) for r in rows}==set(prior_rows),"reload_stage_population")
    before=[{k:v for k,v in r.items() if k!=FIELD} for r in rows]
    for r,b in zip(rows,before):
        need(b==prior_rows[base.key(r)],"reload_exact_prior_stage");validate(r[FIELD],r[old.FIELD])
    # Rebuild every historical aggregate from observed stage rows.
    localrows=[{k:v for k,v in r.items() if k!=old.FIELD} for r in before]
    replay=mem.replay_prior(out,localrows,mem.prior())
    local=totals(localrows,mem.FIELD,mem.COUNTS,mem.FLAGS,dict(terminal_categories=list(mem.CATS),memory_categories=list(mem.memory.CATEGORIES)),(("terminal",len(mem.CATS)),("memory",len(mem.memory.CATEGORIES))))
    mem.validate(local,replay["paired_member_flow_totals"])
    replay.update(stage_reports=localrows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_LOCAL_MEMORY_DIAGNOSTIC",prior_member_flow_exact_replay=True,paired_member_local_memory_stage_pairs=8,paired_member_local_memory_totals=local)
    need(replay==old.prior(),"reload_prior_memory_aggregate")
    priv=totals(before,old.FIELD,old.COUNTS,old.FLAGS,dict(root_categories=list(old.ROOT),private_edge_categories=list(old.EDGE)),(("root",len(old.ROOT)),("edge",len(old.EDGE)),("terminal",len(mem.CATS)),("memory",len(mem.memory.CATEGORIES))),("store","candidate_reload"))
    old.validate(priv,local)
    replay.update(stage_reports=before,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_PRIVATE_STORE_DIAGNOSTIC",prior_member_local_memory_exact_replay=True,paired_member_private_store_stage_pairs=8,paired_member_private_store_totals=priv)
    need(replay==prev,"reload_exact_prior_aggregate")
    t=totals(rows,FIELD,COUNTS,FLAGS,dict(residual_categories=list(RES),terminal_categories=list(mem.CATS)),PRES,OCC)
    validate(t,priv)
    out.update(replay,stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_PRIVATE_RELOAD_DIAGNOSTIC",prior_member_private_store_exact_replay=True,paired_member_private_reload_stage_pairs=8,paired_member_private_reload_totals=t)
class Controls(unittest.TestCase):
    def fixture(self,body):
        s="%1 = OpTypeFloat 32\n%2 = OpTypePointer Private %1\n%3 = OpConstant %1 1\n%4 = OpConstant %1 2\n%5 = OpVariable %2 Private\n%20 = OpTypePointer Output %1\n%21 = OpVariable %20 Output\n%6 = OpFunction %1 None %7\n%8 = OpLabel\n"+body+"OpReturn\nOpFunctionEnd\n"
        return trace("%3",*mem.parsed(s))
    def test_exact_forward(self):
        p,m,t,r,a,b,l,f=self.fixture("OpStore %5 %3\n%9 = OpLoad %1 %5\nOpStore %21 %9\n")
        self.assertEqual((p[1],p[2],t[1],t[2],a,b,l,f),(0,1,1,1,1,0,1,1))
    def test_overwrite(self):self.assertEqual(self.fixture("OpStore %5 %3\nOpStore %5 %4\n%9 = OpLoad %1 %5\nOpStore %21 %9\n")[-4:],(0,0,0,0))
    def test_alias(self):
        p,m,t,r,a,b,l,f=self.fixture("OpStore %5 %3\n%10 = OpCopyObject %2 %5\n%9 = OpLoad %1 %5\nOpStore %21 %9\n")
        self.assertEqual((p,t,r[1],a,b,l,f),(p,p,1,0,1,0,0))
    def test_access_chain(self):
        p,m,t,r,a,b,l,f=self.fixture("OpStore %5 %3\n%10 = OpAccessChain %2 %5 %3\n")
        self.assertEqual((p,t,r[0],b),(p,p,1,1))
    def test_call(self):self.assertEqual(self.fixture("OpStore %5 %3\n%10 = OpFunctionCall %1 %22 %5\n")[3][2],1)
    def test_cross_block(self):self.assertEqual(self.fixture("OpStore %5 %3\nOpBranch %10\n%10 = OpLabel\n%9 = OpLoad %1 %5\nOpStore %21 %9\n")[-1],0)
    def test_barrier(self):self.assertEqual(self.fixture("OpStore %5 %3\nOpMemoryBarrier %3 %4\n%9 = OpLoad %1 %5\nOpStore %21 %9\n")[-1],0)
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_pair(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s));self.assertTrue(all(r[FIELD][k] is False for k in FLAGS))
    def test_invalid_population(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s));r[FIELD]["cpu_traced_loads"]+=1
        with self.assertRaises(ValueError):validate(r[FIELD],r[old.FIELD])
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_PRIVATE_RELOAD_FIXTURE_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior();legacy.actual=actual;raise SystemExit(legacy.main())
