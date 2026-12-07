"""Trace bounded typed GLSL math and Phi syntactic edges on authenticated SPIR-V.
No control-flow feasibility, lane survival, runtime descriptor or causal claim.
"""
import collections,sys,unittest
from unittest.mock import patch
import priority_sh_paired_member_insert as old
boundary=old.old
use=old.use
load=old.load
legacy=old.legacy
need=old.need
FIELD="paired_member_flow_diagnostic"
CATS=old.CATS
FLOW=("typed_inserted_scalar","typed_existing_vector","rejected_insert","typed_glsl_same_shape","typed_glsl_reduction","typed_glsl_geometry","rejected_glsl","typed_phi_incoming","rejected_phi")
FLAGS=("component_survival_verified","output_causality_verified","runtime_binding_verified","semantic_identity_verified","control_feasibility_verified")
COUNTS=("candidate_members","compared_member_pairs","equal_flow_signature_multisets","differing_flow_signature_multisets","cpu_traced_loads","unity_traced_loads")
# Fixed public GLSL.std.450 pure float instructions. No unknown or memory ops.
SAME={}
for op in ("Round","RoundEven","Trunc","FAbs","FSign","Floor","Ceil","Fract","Radians","Degrees","Sin","Cos","Tan","Asin","Acos","Atan","Sinh","Cosh","Tanh","Asinh","Acosh","Atanh","Exp","Log","Exp2","Log2","Sqrt","InverseSqrt"):
    SAME[op]=1
for op in ("Atan2","Pow","FMin","FMax","NMin","NMax","Step"):
    SAME[op]=2
for op in ("FClamp","NClamp","FMix","SmoothStep","Fma"):
    SAME[op]=3
def shape(t,types):
    op,v=types.get(t,(None,[]))
    if op=="OpTypeFloat" and v==["32"]:return (t,1)
    if op=="OpTypeVector" and len(v)==2 and v[1] in ("2","3","4") and types.get(v[0])==("OpTypeFloat",["32"]):return (v[0],int(v[1]))
    return None
def glsl(value,rec,types,values,imports):
    d,op,v=rec
    if op!="OpExtInst":return None
    if d is None or len(v)<4 or v[1] not in imports or value not in v[3:] or value in v[:3]:return 6
    t,_,name,*args=v
    sh=shape(t,types)
    if sh is None or values.get(d)!=t:return 6
    ts=[values.get(a) for a in args]
    if name in SAME and len(args)==SAME[name] and all(x==t for x in ts):return 3
    if name in ("Length","Distance") and sh[1]==1 and len(args)==(1 if name=="Length" else 2) and len(set(ts))==1:
        a=shape(ts[0],types)
        if a is not None and a[0]==t and a[1]>1:return 4
    if sh[1]>1:
        if name=="Normalize" and ts==[t]:return 5
        if name=="Cross" and sh[1]==3 and ts==[t,t]:return 5
        if name=="Reflect" and ts==[t,t]:return 5
        if name=="FaceForward" and ts==[t,t,t]:return 5
        if name=="Refract" and ts==[t,t,sh[0]]:return 5
    return 6
def phi(value,rec,types,values,labels):
    d,op,v=rec
    if op!="OpPhi":return None
    if d is None or len(v)<3 or len(v)%2!=1 or len(v)>257 or value not in v[1::2] or value in v[2::2] or value==v[0]:return 8
    t=v[0];incoming=v[1::2];parents=v[2::2]
    if shape(t,types) is None or values.get(d)!=t or any(values.get(i)!=t for i in incoming) or len(set(parents))!=len(parents) or any(i not in labels for i in parents):return 8
    # This is a syntactic incoming edge, not proof of the selected predecessor.
    return 7
def trace(value,records,variables,uses,limit=128):
    types,values=old.typed(records);imports=boundary.imports(records)
    labels={d for d,op,v in records if d and op=="OpLabel" and not v}
    pending=[(value,())];seen=set();term=set();flow=set();residual=set()
    while pending:
        v,anc=pending.pop()
        if v in anc:term.add("budget_or_cycle");continue
        if v in seen:continue
        if len(seen)>=limit:term.add("budget_or_cycle");break
        seen.add(v);js=uses.get(v,[])
        if not js:term.add("dead_end")
        for j in js:
            rec=records[j];t,d=use.classify_use(v,rec,variables)
            if t=="unsupported_use":
                cat=old.insertion(v,rec,types,values)
                if cat is None:cat=glsl(v,rec,types,values,imports)
                if cat is None:cat=phi(v,rec,types,values,labels)
                if cat is not None:
                    flow.add(cat)
                    if cat in (0,1,3,4,5,7):t=None;d=rec[0]
                if t=="unsupported_use":residual.add(boundary.family(v,rec,imports))
            if t:term.add(t)
            elif d is not None:
                if len(pending)>=4096:term.add("budget_or_cycle");break
                pending.append((d,anc+(v,)))
    return tuple(int(t in term) for t in CATS),tuple(int(i in flow) for i in range(len(FLOW))),tuple(int(i in residual) for i in range(len(boundary.CATS)))
def diagnostic(named,anonymous):
    left,right,pairs=load.paired_members(named,anonymous);ls=collections.defaultdict(set);rs=collections.defaultdict(set)
    for a,b,j,_ in pairs:ls[a].add(j);rs[b].add(j)
    lc,lt,lids=use.census_with_ids(named,left,ls);rc,rt,rids=use.census_with_ids(anonymous,right,rs)
    need((lc,lt)==load.census(named,left,ls) and (rc,rt)==load.census(anonymous,right,rs),"flow_load_replay")
    lp=use.use_records(named);rp=use.use_records(anonymous)
    out={k:0 for k in COUNTS};out["candidate_members"]=len(pairs)
    out.update(terminal_categories=list(CATS),flow_categories=list(FLOW),residual_categories=list(boundary.CATS),**{k:False for k in FLAGS})
    for prefix in ("cpu","unity"):
        for k,n in (("terminal",len(CATS)),("flow",len(FLOW)),("residual",len(boundary.CATS))):out[prefix+"_"+k+"_presence"]=[0]*n
    for a,b,j,fp in pairs:
        if a in lt or b in rt or fp[1]!=load.SH_FP:continue
        la={p:ids for (k,i,p),ids in lids.items() if k==a and i==j};rb={p:ids for (k,i,p),ids in rids.items() if k==b and i==j}
        if not la or {p:len(v) for p,v in la.items()}!={p:len(v) for p,v in rb.items()}:continue
        out["compared_member_pairs"]+=1
        def signatures(groups,parsed,prefix):
            sig=collections.Counter()
            for path,ids in groups.items():
                for i in ids:
                    t,d,e=trace(i,*parsed);sig[path,t,d,e]+=1;out[prefix+"_traced_loads"]+=1
                    for k,vals in (("terminal",t),("flow",d),("residual",e)):
                        for j,n in enumerate(vals):out[prefix+"_"+k+"_presence"][j]+=n
            return sig
        l=signatures(la,lp,"cpu");r=signatures(rb,rp,"unity")
        out["equal_flow_signature_multisets" if l==r else "differing_flow_signature_multisets"]+=1
    return out
def validate(q,p):
    extra=tuple(prefix+"_"+k+"_presence" for prefix in ("cpu","unity") for k in ("terminal","flow","residual"))
    need(set(q)==set(COUNTS+FLAGS+extra+("terminal_categories","flow_categories","residual_categories")),"flow_schema")
    need(q["terminal_categories"]==list(CATS) and q["flow_categories"]==list(FLOW) and q["residual_categories"]==list(boundary.CATS),"flow_categories")
    need(all(q[k] is False for k in FLAGS) and all(type(q[k]) is int and 0<=q[k]<=500000 for k in COUNTS),"flow_flags_counts")
    need(q["candidate_members"]==p["candidate_members"] and q["compared_member_pairs"]==p["compared_member_pairs"] and q["equal_flow_signature_multisets"]+q["differing_flow_signature_multisets"]==q["compared_member_pairs"],"flow_partition")
    for prefix in ("cpu","unity"):
        n=q[prefix+"_traced_loads"];need(n==p[prefix+"_traced_loads"],"flow_prior_loads")
        for k,count in (("terminal",len(CATS)),("flow",len(FLOW)),("residual",len(boundary.CATS))):
            r=q[prefix+"_"+k+"_presence"];need(len(r)==count and all(type(v) is int and 0<=v<=n for v in r),"flow_presence")
        t=q[prefix+"_terminal_presence"];r=q[prefix+"_residual_presence"]
        need(sum(t)>=n and sum(r)>=t[6] and all(x<=t[6] for x in r),"flow_terminal_partition")
    return q
def compare(named,anonymous):
    r=old.compare(named,anonymous);return dict(**r,**{FIELD:validate(diagnostic(named,anonymous),r[old.FIELD])})
def prior():
    old.prior();p=legacy.read(old.old.old.old.ROOT/"20261207-sh-paired-member-insert-actual-47927514553.json")
    need(p["run"]==47927514553 and p["job"]==147006733979 and p["conclusion"]=="success" and p["cleanup_pass"] is True,"flow_prior_receipt")
    q=p["observed"];t=q["paired_member_insert_totals"]
    need(q["prior_member_boundary_exact_replay"] is True and q["paired_member_insert_stage_pairs"]==8 and t["cpu_insert_presence"]==t["unity_insert_presence"]==[48,32,0] and t["cpu_residual_presence"][0]==t["unity_residual_presence"][0]==30 and t["cpu_residual_presence"][3]==t["unity_residual_presence"][3]==24,"flow_prior")
    return q
def actual(a,out):
    previous=prior();base=old.old.old.old;old_rows={base.key(r):r for r in previous["stage_reports"]}
    with patch.object(legacy,"compare_pair",compare):base.rejection.original_actual(a,out)
    rows=out["stage_reports"];need(len(rows)==8 and {base.key(r) for r in rows}==set(old_rows),"flow_population")
    for r in rows:
        need({k:v for k,v in r.items() if k!=FIELD}==old_rows[base.key(r)],"flow_exact_prior_row")
        validate(r[FIELD],r[old.FIELD])
    replay=dict(out,stage_reports=[{k:v for k,v in r.items() if k!=FIELD} for r in rows])
    derived=("status","prior_layout_multiset_reproduced","full_layout_gate_unchanged","diagnostic_only","paired_member_load_stage_pairs","paired_member_load_totals","descriptor_identity_compared","runtime_binding_verified","prior_member_load_exact_replay","paired_member_use_stage_pairs","paired_member_use_totals","output_causality_verified","prior_member_use_exact_replay","paired_member_boundary_stage_pairs","paired_member_boundary_totals","prior_member_boundary_exact_replay","paired_member_insert_stage_pairs","paired_member_insert_totals","component_survival_verified")
    replay.update({k:previous[k] for k in derived});need(replay==previous,"flow_full_prior_replay")
    totals={k:sum(r[FIELD][k] for r in rows) for k in COUNTS}
    totals.update(terminal_categories=list(CATS),flow_categories=list(FLOW),residual_categories=list(boundary.CATS),**{k:False for k in FLAGS})
    for prefix in ("cpu","unity"):
        for k,n in (("terminal",len(CATS)),("flow",len(FLOW)),("residual",len(boundary.CATS))):
            x=prefix+"_"+k+"_presence";totals[x]=[sum(r[FIELD][x][i] for r in rows) for i in range(n)]
    validate(totals,previous["paired_member_insert_totals"])
    out.update(replay,stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_FLOW_DIAGNOSTIC",prior_member_insert_exact_replay=True,paired_member_flow_stage_pairs=8,paired_member_flow_totals=totals,control_feasibility_verified=False)
BASE=old.BASE+'%90 = OpExtInstImport "GLSL.std.450"\n'
PHI="%91 = OpLabel\n%92 = OpLabel\n%5 = OpPhi %2 %4 %91 %4 %92\n"
class Controls(unittest.TestCase):
    def runtrace(self,value,extra):return trace(value,*use.use_records(BASE+extra))
    def test_sqrt(self):self.assertEqual(self.runtrace("%4","%5 = OpExtInst %2 %90 Sqrt %4\n")[1][3],1)
    def test_fma(self):self.assertEqual(self.runtrace("%4","%5 = OpExtInst %2 %90 Fma %4 %4 %4\n")[1][3],1)
    def test_length(self):self.assertEqual(self.runtrace("%4","%5 = OpExtInst %1 %90 Length %4\n")[1][4],1)
    def test_normalize(self):self.assertEqual(self.runtrace("%4","%5 = OpExtInst %2 %90 Normalize %4\n")[1][5],1)
    def test_bad_cross(self):self.assertEqual(self.runtrace("%4","%5 = OpExtInst %2 %90 Cross %4 %4\n")[1][6],1)
    def test_bad_arity(self):self.assertEqual(self.runtrace("%4","%5 = OpExtInst %2 %90 Fma %4 %4\n")[1][6],1)
    def test_bad_type(self):self.assertEqual(self.runtrace("%4","%5 = OpExtInst %2 %90 Fma %4 %3 %4\n")[1][6],1)
    def test_unknown_opcode(self):self.assertEqual(self.runtrace("%4","%5 = OpExtInst %2 %90 Modf %4 %4\n")[1][6],1)
    def test_unproved_import(self):self.assertEqual(self.runtrace("%4","%5 = OpExtInst %2 %89 Sqrt %4\n")[1][6],1)
    def test_phi(self):self.assertEqual(self.runtrace("%4",PHI)[1][7],1)
    def test_phi_missing_label(self):self.assertEqual(self.runtrace("%4",PHI.replace("%4 %92","%4 %93"))[1][8],1)
    def test_phi_duplicate_label(self):self.assertEqual(self.runtrace("%4",PHI.replace("%4 %92","%4 %91"))[1][8],1)
    def test_phi_wrong_type(self):self.assertEqual(self.runtrace("%4",PHI.replace("%4 %92","%3 %92"))[1][8],1)
    def test_phi_cycle(self):
        s=PHI.replace("%4 %92","%6 %92")+"%6 = OpCopyObject %2 %5\n"
        self.assertEqual(self.runtrace("%4",s)[0][7],1)
    def test_flow_store(self):
        s=old.INS+"%6 = OpExtInst %2 %90 Normalize %5\n%99 = OpVariable %98 Output\nOpStore %99 %6\n"
        t,f,_=self.runtrace("%4",s);self.assertEqual((t[1],f[1],f[5]),(1,1,1))
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_false_flags(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s));self.assertTrue(all(r[FIELD][k] is False for k in FLAGS))
    def test_invalid_partition(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s));r[FIELD]["cpu_traced_loads"]=2
        with self.assertRaises(ValueError):validate(r[FIELD],r[old.FIELD])
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_FLOW_FIXTURE_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior();legacy.actual=actual;raise SystemExit(legacy.main())
