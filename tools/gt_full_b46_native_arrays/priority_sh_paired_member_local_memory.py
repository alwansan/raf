"""Same-run paired SH local-memory diagnostic, not runtime or output causality."""
import collections,sys,unittest
from unittest.mock import patch
import priority_sh_paired_member_flow as old
import priority_sh_function_local_store as memory
use=old.use
load=old.load
legacy=old.legacy
need=old.need
base=old.old.old.old.old
FIELD="paired_member_local_memory_diagnostic"
CATS=old.CATS
FLAGS=old.FLAGS
COUNTS=("candidate_members","compared_member_pairs","equal_memory_signature_multisets","differing_memory_signature_multisets","cpu_traced_loads","unity_traced_loads")
PRIOR="20261207-sh-paired-member-flow-actual-47931413737.json"
CONTROL="20261208-sh-function-local-store-controls-actual-47941877402.json"

def trace(value,records,variables,uses,idx,types,values,imports,labels,limit=128):
    pending=[(value,())];seen=set();term=set();categories=set();flows=set()
    while pending:
        v,anc=pending.pop()
        if v in anc:term.add("budget_or_cycle");continue
        if v in seen:continue
        if len(seen)>=limit:term.add("budget_or_cycle");break
        seen.add(v);js=uses.get(v,[])
        if not js:term.add("dead_end")
        for j in js:
            rec=records[j];t,d=use.classify_use(v,rec,variables)
            if t=="direct_local_store":
                cat,edges=idx.edges(j);categories.add(cat)
                # Retain the original local-store terminal as a distinct
                # observation even when a bounded reload is admitted.
                term.add(t)
                if cat==0:
                    need(bool(edges),"memory_empty_admission")
                    for edge in edges:
                        if len(pending)>=4096:term.add("budget_or_cycle");break
                        pending.append((edge,anc+(v,)))
                continue
            if t=="unsupported_use":
                cat=old.old.insertion(v,rec,types,values)
                if cat is None:cat=old.glsl(v,rec,types,values,imports)
                if cat is None:cat=old.phi(v,rec,types,values,labels)
                if cat is not None and cat in (0,1,3,4,5,7):t=None;d=rec[0]
            if t:term.add(t)
            elif d is not None:
                if len(pending)>=4096:term.add("budget_or_cycle");break
                pending.append((d,anc+(v,)))
        # Reaching stores are not a proof of executed control or output values.
    return tuple(int(t in term) for t in CATS),tuple(int(i in categories) for i in range(len(memory.CATEGORIES)))

def parsed(text):
    records,variables,uses=use.use_records(text)
    types,values=old.old.typed(records)
    imports=old.boundary.imports(records)
    labels={d for d,op,v in records if d and op=="OpLabel" and not v}
    return records,variables,uses,memory.Index(records,values),types,values,imports,labels

def diagnostic(named,anonymous):
    left,right,pairs=load.paired_members(named,anonymous)
    ls=collections.defaultdict(set);rs=collections.defaultdict(set)
    for a,b,j,_ in pairs:ls[a].add(j);rs[b].add(j)
    lc,lt,lids=use.census_with_ids(named,left,ls);rc,rt,rids=use.census_with_ids(anonymous,right,rs)
    need((lc,lt)==load.census(named,left,ls) and (rc,rt)==load.census(anonymous,right,rs),"memory_load_replay")
    lp=parsed(named);rp=parsed(anonymous)
    out={k:0 for k in COUNTS};out["candidate_members"]=len(pairs)
    out.update(terminal_categories=list(CATS),memory_categories=list(memory.CATEGORIES),**{k:False for k in FLAGS})
    for prefix in ("cpu","unity"):
        for k,n in (("terminal",len(CATS)),("memory",len(memory.CATEGORIES))):out[prefix+"_"+k+"_presence"]=[0]*n
    for a,b,j,fp in pairs:
        if a in lt or b in rt or fp[1]!=load.SH_FP:continue
        la={p:ids for (k,i,p),ids in lids.items() if k==a and i==j};rb={p:ids for (k,i,p),ids in rids.items() if k==b and i==j}
        if not la or {p:len(v) for p,v in la.items()}!={p:len(v) for p,v in rb.items()}:continue
        out["compared_member_pairs"]+=1
        def signatures(groups,context,prefix):
            sig=collections.Counter()
            for path,ids in groups.items():
                for i in ids:
                    t,m=trace(i,*context);sig[path,t,m]+=1;out[prefix+"_traced_loads"]+=1
                    for k,v in (("terminal",t),("memory",m)):
                        for j,n in enumerate(v):out[prefix+"_"+k+"_presence"][j]+=n
            return sig
        l=signatures(la,lp,"cpu");r=signatures(rb,rp,"unity")
        out["equal_memory_signature_multisets" if l==r else "differing_memory_signature_multisets"]+=1
    return out

def validate(q,p):
    extra=tuple(x+"_"+k+"_presence" for x in ("cpu","unity") for k in ("terminal","memory"))
    need(set(q)==set(COUNTS+FLAGS+extra+("terminal_categories","memory_categories")),"memory_schema")
    need(q["terminal_categories"]==list(CATS) and q["memory_categories"]==list(memory.CATEGORIES),"memory_categories")
    need(all(q[k] is False for k in FLAGS) and all(type(q[k]) is int and 0<=q[k]<=500000 for k in COUNTS),"memory_flags")
    need(q["candidate_members"]==p["candidate_members"] and q["compared_member_pairs"]==p["compared_member_pairs"] and q["equal_memory_signature_multisets"]+q["differing_memory_signature_multisets"]==q["compared_member_pairs"],"memory_partition")
    for x in ("cpu","unity"):
        n=q[x+"_traced_loads"];need(n==p[x+"_traced_loads"],"memory_prior_loads")
        t=q[x+"_terminal_presence"];m=q[x+"_memory_presence"]
        need(len(t)==len(CATS) and len(m)==len(memory.CATEGORIES) and all(type(v) is int and 0<=v<=n for v in t+m),"memory_counts")
        need(sum(t)>=n and all(v<=t[2] for v in m) and t[2]>=p[x+"_terminal_presence"][2],"memory_terminal_partition")
    return q

def compare(named,anonymous):
    r=old.compare(named,anonymous)
    return dict(**r,**{FIELD:validate(diagnostic(named,anonymous),r[old.FIELD])})

def prior():
    old.prior()
    p=legacy.read(base.ROOT/PRIOR);c=legacy.read(base.ROOT/CONTROL)
    need(p["run"]==47931413737 and p["job"]==147020532891 and p["conclusion"]=="success" and p["cleanup_pass"] is True,"memory_prior_receipt")
    need(c["run"]==47941877402 and c["job"]==147057205834 and c["conclusion"]=="success" and c["controls_passed"]==18 and c["source_free"] and c["private_source_absent"],"memory_control_receipt")
    q=p["observed"];t=q["paired_member_flow_totals"]
    need(q["paired_member_flow_stage_pairs"]==8 and q["admitted_layout_stages"]==0 and t["cpu_traced_loads"]==t["unity_traced_loads"]==54 and t["cpu_terminal_presence"][2]==t["unity_terminal_presence"][1]==54,"memory_prior_population")
    return q

def replay_prior(out,rows,previous):
    derived=("status","prior_layout_multiset_reproduced","full_layout_gate_unchanged","diagnostic_only","paired_member_load_stage_pairs","paired_member_load_totals","descriptor_identity_compared","runtime_binding_verified","prior_member_load_exact_replay","paired_member_use_stage_pairs","paired_member_use_totals","output_causality_verified","prior_member_use_exact_replay","paired_member_boundary_stage_pairs","paired_member_boundary_totals","prior_member_boundary_exact_replay","paired_member_insert_stage_pairs","paired_member_insert_totals","component_survival_verified","prior_member_insert_exact_replay","paired_member_flow_stage_pairs","paired_member_flow_totals","control_feasibility_verified")
    replay=dict(out,stage_reports=[{k:v for k,v in r.items() if k!=FIELD} for r in rows])
    replay.update({k:previous[k] for k in derived})
    need(replay==previous,"memory_full_prior_replay")
    return replay

def actual(a,out):
    previous=prior();old_rows={base.key(r):r for r in previous["stage_reports"]}
    with patch.object(legacy,"compare_pair",compare):base.rejection.original_actual(a,out)
    rows=out["stage_reports"];need(len(rows)==8 and {base.key(r) for r in rows}==set(old_rows),"memory_population")
    for r in rows:
        need({k:v for k,v in r.items() if k!=FIELD}==old_rows[base.key(r)],"memory_prior_stage")
        validate(r[FIELD],r[old.FIELD])
    replay=replay_prior(out,rows,previous)
    totals={k:sum(r[FIELD][k] for r in rows) for k in COUNTS}
    totals.update(terminal_categories=list(CATS),memory_categories=list(memory.CATEGORIES),**{k:False for k in FLAGS})
    for x in ("cpu","unity"):
        for k,n in (("terminal",len(CATS)),("memory",len(memory.CATEGORIES))):
            f=x+"_"+k+"_presence";totals[f]=[sum(r[FIELD][f][i] for r in rows) for i in range(n)]
    validate(totals,previous["paired_member_flow_totals"])
    out.update(replay,stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_LOCAL_MEMORY_DIAGNOSTIC",prior_member_flow_exact_replay=True,paired_member_local_memory_stage_pairs=8,paired_member_local_memory_totals=totals)

class Controls(unittest.TestCase):
    def fixture(self,body):
        s="%1 = OpTypeFloat 32\n%2 = OpTypePointer Function %1\n%3 = OpTypePointer Output %1\n%4 = OpConstant %1 1\n%5 = OpVariable %3 Output\n%6 = OpFunction %1 None %7\n%8 = OpLabel\n%9 = OpVariable %2 Function\n"+body+"OpReturn\nOpFunctionEnd\n"
        return trace("%4",*parsed(s))
    def test_forward_output(self):
        t,m=self.fixture("OpStore %9 %4\n%10 = OpLoad %1 %9\nOpStore %5 %10\n")
        self.assertEqual((t[1],t[2],m[0]),(1,1,1))
    def test_overwrite(self):
        t,m=self.fixture("OpStore %9 %4\n%11 = OpConstant %1 2\nOpStore %9 %11\n%10 = OpLoad %1 %9\nOpStore %5 %10\n")
        self.assertEqual((t[1],t[2],m[5]),(0,1,1))
    def test_no_load(self):
        t,m=self.fixture("OpStore %9 %4\n")
        self.assertEqual((t[1],m[5]),(0,1))
    def test_cross_block(self):
        t,m=self.fixture("OpStore %9 %4\nOpBranch %11\n%11 = OpLabel\n%10 = OpLoad %1 %9\nOpStore %5 %10\n")
        self.assertEqual((t[1],m[6]),(0,1))
    def test_pointer_escape(self):
        t,m=self.fixture("OpStore %9 %4\n%11 = OpCopyObject %2 %9\n%10 = OpLoad %1 %9\nOpStore %5 %10\n")
        self.assertEqual((t[1],m[3]),(0,1))
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_rejected_aggregate_regression(self):
        p=prior();f=legacy.read(base.ROOT/"20261208-sh-paired-member-local-memory-failure-47943399969.json")
        need(f["run"]==47943399969 and f["conclusion"]=="failure","rejected_receipt")
        q=dict(f["rejected_observation"]);need(q.pop("rejection")=="private_contract_unproved","rejected_marker")
        self.assertEqual(replay_prior(q,q["stage_reports"],p),p)
    def test_unexpected_prior_key_rejected(self):
        p=prior();q=dict(legacy.read(base.ROOT/"20261208-sh-paired-member-local-memory-failure-47943399969.json")["rejected_observation"]);q.pop("rejection");q["unexpected"]=True
        with self.assertRaises(ValueError):replay_prior(q,q["stage_reports"],p)
    def test_pair(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s))
        self.assertTrue(all(r[FIELD][k] is False for k in FLAGS))
    def test_invalid_partition(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s));r[FIELD]["cpu_traced_loads"]+=1
        with self.assertRaises(ValueError):validate(r[FIELD],r[old.FIELD])
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_LOCAL_MEMORY_FIXTURE_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior();legacy.actual=actual;raise SystemExit(legacy.main())
