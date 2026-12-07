"""Bounded typed OpCompositeInsert syntactic edge after exact boundary replay.
No component survival, value dependency, descriptor identity or output causality.
"""
import collections,sys,unittest
from unittest.mock import patch
import priority_sh_paired_member_boundary as old
use=old.use
load=old.load
legacy=old.legacy
need=old.need
FIELD="paired_member_insert_diagnostic"
CATS=("dead_end","direct_output_store","direct_local_store","other_store","control_use","return_use","unsupported_use","budget_or_cycle")
INSERT=("inserted_scalar","existing_vector","rejected_insert")
FLAGS=("component_survival_verified","output_causality_verified","runtime_binding_verified","semantic_identity_verified")
COUNTS=("candidate_members","compared_member_pairs","equal_insert_signature_multisets","differing_insert_signature_multisets","cpu_traced_loads","unity_traced_loads")
def typed(records):
    types={};values={}
    for dst,op,v in records:
        if dst is None:continue
        if op.startswith("OpType"):types[dst]=(op,v)
    for dst,op,v in records:
        if dst and not op.startswith("OpType") and v and v[0] in types:
            values[dst]=v[0]
    return types,values
def insertion(value,record,types,values):
    dst,op,v=record
    if op!="OpCompositeInsert":return None
    if dst is None or len(v)!=4 or value not in v[1:3] or value==v[0] or v[1]==v[2]:return 2
    t,sc,vec,i=v
    k,parts=types.get(t,(None,[]))
    if k!="OpTypeVector" or len(parts)!=2 or parts[1] not in ("2","3","4"):return 2
    component,n=parts
    if types.get(component)!=( "OpTypeFloat",["32"]):return 2
    if values.get(dst)!=t or values.get(sc)!=component or values.get(vec)!=t:return 2
    if not i.isascii() or not i.isdecimal() or len(i)>2 or not 0<=int(i)<int(n):return 2
    return 0 if value==sc else 1
def trace(value,records,variables,uses,limit=128):
    types,values=typed(records);pending=[(value,())];seen=set();term=set();insert=set();residual=set()
    glsl=old.imports(records)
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
                cat=insertion(v,rec,types,values)
                if cat is not None:
                    insert.add(cat)
                    if cat<2:t=None;d=rec[0]
                if t=="unsupported_use":residual.add(old.family(v,rec,glsl))
            if t:term.add(t)
            elif d is not None:
                if len(pending)>=4096:term.add("budget_or_cycle");break
                pending.append((d,anc+(v,)))
    return tuple(int(t in term) for t in CATS),tuple(int(i in insert) for i in range(len(INSERT))),tuple(int(i in residual) for i in range(len(old.CATS)))
def diagnostic(named,anonymous):
    left,right,pairs=load.paired_members(named,anonymous);ls=collections.defaultdict(set);rs=collections.defaultdict(set)
    for a,b,j,_ in pairs:ls[a].add(j);rs[b].add(j)
    lc,lt,lids=use.census_with_ids(named,left,ls);rc,rt,rids=use.census_with_ids(anonymous,right,rs)
    need((lc,lt)==load.census(named,left,ls) and (rc,rt)==load.census(anonymous,right,rs),"insert_load_replay")
    lp=use.use_records(named);rp=use.use_records(anonymous)
    out={k:0 for k in COUNTS};out["candidate_members"]=len(pairs)
    out.update(terminal_categories=list(CATS),insert_categories=list(INSERT),residual_categories=list(old.CATS),**{k:False for k in FLAGS})
    for prefix in ("cpu","unity"):
        for k,n in (("terminal",len(CATS)),("insert",len(INSERT)),("residual",len(old.CATS))):out[prefix+"_"+k+"_presence"]=[0]*n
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
                    for k,vals in (("terminal",t),("insert",d),("residual",e)):
                        for j,n in enumerate(vals):out[prefix+"_"+k+"_presence"][j]+=n
            return sig
        l=signatures(la,lp,"cpu");r=signatures(rb,rp,"unity")
        out["equal_insert_signature_multisets" if l==r else "differing_insert_signature_multisets"]+=1
    return out
def validate(q,p):
    extra=tuple(prefix+"_"+k+"_presence" for prefix in ("cpu","unity") for k in ("terminal","insert","residual"))
    need(set(q)==set(COUNTS+FLAGS+extra+("terminal_categories","insert_categories","residual_categories")),"insert_schema")
    need(q["terminal_categories"]==list(CATS) and q["insert_categories"]==list(INSERT) and q["residual_categories"]==list(old.CATS),"insert_categories")
    need(all(q[k] is False for k in FLAGS) and all(type(q[k]) is int and 0<=q[k]<=500000 for k in COUNTS),"insert_flags_counts")
    need(q["candidate_members"]==p["candidate_members"] and q["compared_member_pairs"]==p["compared_member_pairs"] and q["equal_insert_signature_multisets"]+q["differing_insert_signature_multisets"]==q["compared_member_pairs"],"insert_partition")
    for prefix in ("cpu","unity"):
        n=q[prefix+"_traced_loads"];need(n==p[prefix+"_traced_loads"],"insert_prior_loads")
        for k,count in (("terminal",len(CATS)),("insert",len(INSERT)),("residual",len(old.CATS))):
            r=q[prefix+"_"+k+"_presence"];need(len(r)==count and all(type(v) is int and 0<=v<=n for v in r),"insert_presence")
        t=q[prefix+"_terminal_presence"];r=q[prefix+"_residual_presence"]
        need(sum(t)>=n and sum(r)>=t[6] and all(x<=t[6] for x in r),"insert_terminal_partition")
    return q
def compare(named,anonymous):
    r=old.compare(named,anonymous);return dict(**r,**{FIELD:validate(diagnostic(named,anonymous),r[old.FIELD])})
def prior():
    old.prior();p=legacy.read(old.old.old.ROOT/"20261207-sh-paired-member-boundary-actual-47923808909.json")
    need(p["run"]==47923808909 and p["job"]==146993642523 and p["conclusion"]=="success" and p["cleanup_pass"] is True,"insert_prior_receipt")
    q=p["observed"];need(q["prior_member_use_exact_replay"] is True and q["paired_member_boundary_stage_pairs"]==8,"insert_prior")
    t=q["paired_member_boundary_totals"];need(t["cpu_deeper_presence"][0]==t["unity_deeper_presence"][0]==6 and t["cpu_deeper_presence"][4]==t["unity_deeper_presence"][4]==48,"insert_prior_boundary")
    return q
def actual(a,out):
    previous=prior();base=old.old.old;old_rows={base.key(r):r for r in previous["stage_reports"]}
    with patch.object(legacy,"compare_pair",compare):base.rejection.original_actual(a,out)
    rows=out["stage_reports"];need(len(rows)==8 and {base.key(r) for r in rows}==set(old_rows),"insert_stage_population")
    for r in rows:
        need({k:v for k,v in r.items() if k!=FIELD}==old_rows[base.key(r)],"insert_exact_prior_row")
        validate(r[FIELD],r[old.FIELD])
    replay=dict(out,stage_reports=[{k:v for k,v in r.items() if k!=FIELD} for r in rows])
    derived=("status","prior_layout_multiset_reproduced","full_layout_gate_unchanged","diagnostic_only","paired_member_load_stage_pairs","paired_member_load_totals","descriptor_identity_compared","runtime_binding_verified","prior_member_load_exact_replay","paired_member_use_stage_pairs","paired_member_use_totals","output_causality_verified","prior_member_use_exact_replay","paired_member_boundary_stage_pairs","paired_member_boundary_totals")
    replay.update({k:previous[k] for k in derived});need(replay==previous,"insert_full_prior_replay")
    totals={k:sum(r[FIELD][k] for r in rows) for k in COUNTS}
    totals.update(terminal_categories=list(CATS),insert_categories=list(INSERT),residual_categories=list(old.CATS),**{k:False for k in FLAGS})
    for prefix in ("cpu","unity"):
        for k,n in (("terminal",len(CATS)),("insert",len(INSERT)),("residual",len(old.CATS))):
            x=prefix+"_"+k+"_presence";totals[x]=[sum(r[FIELD][x][i] for r in rows) for i in range(n)]
    validate(totals,previous["paired_member_boundary_totals"])
    out.update(replay,stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_INSERT_DIAGNOSTIC",prior_member_boundary_exact_replay=True,paired_member_insert_stage_pairs=8,paired_member_insert_totals=totals,component_survival_verified=False)
# Separate genuinely typed authored scalar/vector fixtures; no original module.
BASE="%1 = OpTypeFloat 32\n%2 = OpTypeVector %1 4\n%3 = OpConstant %1 1\n%4 = OpConstantComposite %2 %3 %3 %3 %3\n"
INS="%5 = OpCompositeInsert %2 %3 %4 1\n"
class Controls(unittest.TestCase):
    def runtrace(self,value,extra):return trace(value,*use.use_records(BASE+extra))
    def test_scalar(self):self.assertEqual(self.runtrace("%3",INS)[1][0],1)
    def test_vector(self):self.assertEqual(self.runtrace("%4",INS)[1],(0,1,0))
    def test_out_of_range(self):self.assertEqual(self.runtrace("%4",INS.replace(" 1\n"," 4\n"))[1],(0,0,1))
    def test_nested_index(self):self.assertEqual(self.runtrace("%4",INS.replace(" 1\n"," 1 0\n"))[1][2],1)
    def test_wrong_scalar(self):self.assertEqual(self.runtrace("%4",INS.replace("%3 %4","%4 %4"))[1][2],1)
    def test_wrong_result(self):self.assertEqual(self.runtrace("%4",INS.replace("Insert %2","Insert %1"))[1][2],1)
    def test_nonfloat_vector(self):
        s=BASE.replace("OpTypeFloat 32","OpTypeInt 32 0")+INS
        self.assertEqual(trace("%4",*use.use_records(s))[1][2],1)
    def test_glsl_stays_unsupported(self):
        s=BASE+INS+'%90 = OpExtInstImport "GLSL.std.450"\n%6 = OpExtInst %2 %90 Fma %5 %4 %4\n'
        self.assertEqual(trace("%4",*use.use_records(s))[2][0],1)
    def test_terminal_store(self):
        s=INS+"%90 = OpVariable %99 Output\nOpStore %90 %5\n"
        self.assertEqual(self.runtrace("%4",s)[0][1],1)
    def test_dead_end(self):self.assertEqual(self.runtrace("%4",INS)[0][0],1)
    def test_direct_unknown(self):self.assertEqual(self.runtrace("%4","%5 = OpUnknown %2 %4\n")[0][6],1)
    def test_overwrite_no_proof(self):
        s=INS+"%6 = OpCompositeInsert %2 %3 %5 1\nOpReturnValue %6\n"
        t,d,e=self.runtrace("%4",s);self.assertEqual((t[5],d[1]),(1,1))
    def test_pair_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_no_identity(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s))[FIELD]
        self.assertTrue(all(r[k] is False for k in FLAGS))
    def test_partition(self):
        s=load.FIX+load.WHOLE;r=compare(s,load.layout.stripped(s));r[FIELD]["cpu_traced_loads"]=2
        with self.assertRaises(ValueError):validate(r[FIELD],r[old.FIELD])
    def test_budget(self):self.assertEqual(trace("%4",*use.use_records(BASE+INS),limit=1)[0][7],1)
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_INSERT_FIXTURE_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior();legacy.actual=actual;raise SystemExit(legacy.main())
