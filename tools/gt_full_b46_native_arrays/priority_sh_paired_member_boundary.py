"""Locate unsupported SH SSA use boundaries; never extend dataflow by guessing."""
import collections,sys,unittest
from unittest.mock import patch
import priority_sh_paired_member_use_actual as old
use=old.use
load=use.load
legacy=old.legacy
need=old.need
FIELD="paired_member_boundary_diagnostic"
CATS=("extinst_glsl450_value_operand","extinst_other_or_shape","function_call_argument","phi_incoming_value","composite_insert_value","vector_extract_or_insert_dynamic","store_other_shape","arithmetic_or_conversion_other","image_or_sampling","access_chain_or_pointer","control_other_shape","composite_or_vector_other","other")
FLAGS=("semantic_identity_verified","runtime_binding_verified","output_causality_verified")
COUNTS=("candidate_members","compared_member_pairs","equal_boundary_signature_multisets","differing_boundary_signature_multisets","cpu_traced_loads","unity_traced_loads")
def imports(records):
    return {d for d,op,v in records if d and op=="OpExtInstImport" and v==['"GLSL.std.450"']}
def family(value,record,glsl):
    d,op,v=record
    if op=="OpExtInst":
        return 0 if d is not None and len(v)>=4 and v[1] in glsl and value in v[3:] and value not in v[:3] else 1
    if op=="OpFunctionCall" and d is not None and len(v)>=3 and value in v[2:] and value not in v[:2]:return 2
    if op=="OpPhi" and d is not None and len(v)>=3 and len(v)%2==1 and value in v[1::2] and value not in v[2::2] and v[0]!=value:return 3
    if op=="OpCompositeInsert" and d is not None and len(v)>=4 and value in v[1:3] and v[0]!=value and all(x.isdecimal() for x in v[3:]):return 4
    if op in ("OpVectorExtractDynamic","OpVectorInsertDynamic"):return 5
    if op=="OpStore":return 6
    if op.startswith(("OpF","OpSConvert","OpUConvert","OpConvert","OpIAdd","OpISub","OpIMul","OpSDiv","OpUDiv","OpBit","OpShift","OpLogical","OpMatrix","OpVectorTimes","OpDot")):return 7
    if op.startswith(("OpImage","OpSampledImage")):return 8
    if op in ("OpAccessChain","OpInBoundsAccessChain","OpPtrAccessChain","OpInBoundsPtrAccessChain","OpLoad","OpCopyMemory","OpArrayLength"):return 9
    if op.startswith(("OpBranch","OpSwitch","OpReturn","OpLoopMerge","OpSelectionMerge","OpPhi","OpFunctionCall")):return 10
    if op.startswith(("OpComposite","OpVector")):return 11
    return 12
def trace(value,records,variables,uses,limit=128):
    # Same admitted transfer rules and traversal bound as prior; only
    # categorize the unsupported terminals, retaining direct vs deeper.
    glsl=imports(records);pending=[(value,())];seen=set();term=set();direct=set();deeper=set()
    while pending:
        v,anc=pending.pop()
        if v in anc:term.add("budget_or_cycle");continue
        if v in seen:continue
        if len(seen)>=limit:term.add("budget_or_cycle");break
        seen.add(v);js=uses.get(v,[])
        if not js:term.add("dead_end")
        for j in js:
            rec=records[j];t,d=use.classify_use(v,rec,variables)
            if t:
                term.add(t)
                if t=="unsupported_use":(direct if v==value else deeper).add(family(v,rec,glsl))
            elif d is not None:
                if len(pending)>=4096:term.add("budget_or_cycle");break
                pending.append((d,anc+(v,)))
    signature=tuple(int(t in term) for t in use.TERMINALS)
    need(signature==use.trace(value,records,variables,uses,limit=limit),"boundary_old_trace_replay")
    need(bool(direct or deeper)==bool(signature[6]),"boundary_unsupported_partition")
    return signature,tuple(int(i in direct) for i in range(len(CATS))),tuple(int(i in deeper) for i in range(len(CATS)))
def boundary(named,anonymous):
    left,right,pairs=load.paired_members(named,anonymous);ls=collections.defaultdict(set);rs=collections.defaultdict(set)
    for a,b,j,_ in pairs:ls[a].add(j);rs[b].add(j)
    lc,lt,lids=use.census_with_ids(named,left,ls);rc,rt,rids=use.census_with_ids(anonymous,right,rs)
    need((lc,lt)==load.census(named,left,ls) and (rc,rt)==load.census(anonymous,right,rs),"boundary_load_replay")
    lp=use.use_records(named);rp=use.use_records(anonymous)
    out={k:0 for k in COUNTS};out["candidate_members"]=len(pairs)
    out.update(categories=list(CATS),**{k:False for k in FLAGS})
    for prefix in ("cpu","unity"):
        for depth in ("direct","deeper"):out[prefix+"_"+depth+"_presence"]=[0]*len(CATS)
        out[prefix+"_unsupported_loads"]=0
    for a,b,j,fp in pairs:
        if a in lt or b in rt or fp[1]!=load.SH_FP:continue
        la={p:ids for (k,i,p),ids in lids.items() if k==a and i==j}
        rb={p:ids for (k,i,p),ids in rids.items() if k==b and i==j}
        if not la or {p:len(v) for p,v in la.items()}!={p:len(v) for p,v in rb.items()}:continue
        out["compared_member_pairs"]+=1
        def signatures(groups,parsed,prefix):
            sig=collections.Counter()
            for path,ids in groups.items():
                for i in ids:
                    t,d,e=trace(i,*parsed);sig[path,t,d,e]+=1
                    out[prefix+"_traced_loads"]+=1;out[prefix+"_unsupported_loads"]+=t[6]
                    for depth,vals in (("direct",d),("deeper",e)):
                        for k,n in enumerate(vals):out[prefix+"_"+depth+"_presence"][k]+=n
            return sig
        l=signatures(la,lp,"cpu");r=signatures(rb,rp,"unity")
        out["equal_boundary_signature_multisets" if l==r else "differing_boundary_signature_multisets"]+=1
    return out
def validate(q,p):
    extras=tuple(prefix+"_"+depth+"_presence" for prefix in ("cpu","unity") for depth in ("direct","deeper"))+("cpu_unsupported_loads","unity_unsupported_loads")
    need(set(q)==set(COUNTS+FLAGS+extras+("categories",)) and q["categories"]==list(CATS),"boundary_schema")
    need(all(q[k] is False for k in FLAGS),"boundary_no_admission")
    need(all(type(q[k]) is int and 0<=q[k]<=500000 for k in COUNTS+("cpu_unsupported_loads","unity_unsupported_loads")),"boundary_counts")
    need(q["candidate_members"]==p["candidate_members"] and q["compared_member_pairs"]==p["equal_use_signature_multisets"]+p["differing_use_signature_multisets"] and q["equal_boundary_signature_multisets"]+q["differing_boundary_signature_multisets"]==q["compared_member_pairs"],"boundary_member_partition")
    for prefix in ("cpu","unity"):
        n=q[prefix+"_unsupported_loads"]
        need(q[prefix+"_traced_loads"]==p[prefix+"_traced_loads"] and n==p[prefix+"_terminal_presence"][6],"boundary_prior_loads")
        rr=[q[prefix+"_"+depth+"_presence"] for depth in ("direct","deeper")]
        need(all(len(r)==len(CATS) and all(type(x) is int and 0<=x<=n for x in r) for r in rr) and sum(map(sum,rr))>=n,"boundary_presence")
    return q
def compare(named,anonymous):
    r=old.compare(named,anonymous);return dict(**r,**{FIELD:validate(boundary(named,anonymous),r[old.FIELD])})
def prior():
    old.prior();p=legacy.read(old.old.ROOT/"20261207-sh-paired-member-use-actual-47920041678.json")
    need(p["run"]==47920041678 and p["job"]==146980262566 and p["conclusion"]=="success" and p["cleanup_pass"] is True,"boundary_prior_receipt")
    q=p["observed"];need(q["prior_member_load_exact_replay"] is True and q["paired_member_use_stage_pairs"]==8 and q["paired_member_use_totals"]["cpu_terminal_presence"][6]==q["paired_member_use_totals"]["unity_terminal_presence"][6]==54,"boundary_prior")
    return q
def actual(a,out):
    previous=prior();old_rows={old.old.key(r):r for r in previous["stage_reports"]}
    with patch.object(legacy,"compare_pair",compare):old.old.rejection.original_actual(a,out)
    rows=out["stage_reports"];need(len(rows)==8 and {old.old.key(r) for r in rows}==set(old_rows),"boundary_population")
    for r in rows:
        need({k:v for k,v in r.items() if k!=FIELD}==old_rows[old.old.key(r)],"boundary_prior_row_replay")
        validate(r[FIELD],r[old.FIELD])
    replay=dict(out,stage_reports=[{k:v for k,v in r.items() if k!=FIELD} for r in rows])
    replay.update({k:previous[k] for k in ("status","prior_layout_multiset_reproduced","full_layout_gate_unchanged","diagnostic_only","paired_member_load_stage_pairs","paired_member_load_totals","descriptor_identity_compared","runtime_binding_verified","prior_member_load_exact_replay","paired_member_use_stage_pairs","paired_member_use_totals","output_causality_verified")})
    need(replay==previous,"boundary_full_prior_replay")
    totals={k:sum(r[FIELD][k] for r in rows) for k in COUNTS+("cpu_unsupported_loads","unity_unsupported_loads")}
    totals.update(categories=list(CATS),**{k:False for k in FLAGS})
    for prefix in ("cpu","unity"):
        for depth in ("direct","deeper"):
            k=prefix+"_"+depth+"_presence";totals[k]=[sum(r[FIELD][k][i] for r in rows) for i in range(len(CATS))]
    validate(totals,previous["paired_member_use_totals"])
    out.update(replay,stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_BOUNDARY_DIAGNOSTIC",prior_member_use_exact_replay=True,paired_member_boundary_stage_pairs=8,paired_member_boundary_totals=totals)
BASE=load.FIX+load.WHOLE
class Controls(unittest.TestCase):
    def check(self,extra):
        return trace("%31",*use.use_records(BASE+extra))
    def test_extinst(self):
        t,d,e=self.check('%90 = OpExtInstImport "GLSL.std.450"\n%40 = OpExtInst %2 %90 Fma %31 %22 %23\n')
        self.assertEqual((t[6],d[0],sum(e)),(1,1,0))
    def test_other_extinst(self):self.assertEqual(self.check("%40 = OpExtInst %2 %90 Fma %31 %22 %23\n")[1][1],1)
    def test_deeper(self):self.assertEqual(self.check("%40 = OpCopyObject %2 %31\n%41 = OpFunctionCall %2 %90 %40\n")[2][2],1)
    def test_phi(self):self.assertEqual(self.check("%40 = OpPhi %2 %31 %90\n")[1][3],1)
    def test_insert(self):self.assertEqual(self.check("%40 = OpCompositeInsert %2 %31 %22 0\n")[1][4],1)
    def test_store(self):self.assertEqual(self.check("OpStore %40 %31 Aligned 4\n")[1][6],1)
    def test_math(self):self.assertEqual(self.check("%40 = OpFOrdLessThanEqual %31 %22 %23\n")[1][7],1)
    def test_image(self):self.assertEqual(self.check("%40 = OpImageSampleImplicitLod %2 %22 %31\n")[1][8],1)
    def test_pointer(self):self.assertEqual(self.check("%40 = OpAccessChain %24 %22 %31\n")[1][9],1)
    def test_unknown(self):self.assertEqual(self.check("%40 = OpUnknown %2 %31\n")[1][12],1)
    def test_multi(self):
        t,d,e=self.check("%40 = OpPhi %2 %31 %90\n%41 = OpCopyObject %2 %31\n%42 = OpFunctionCall %2 %90 %41\n")
        self.assertEqual((d[3],e[2],t[6]),(1,1,1))
    def test_zero(self):self.assertEqual(sum(self.check("")[1])+sum(self.check("")[2]),0)
    def test_pair_equal(self):
        a=BASE+"%40 = OpPhi %2 %31 %90\n";q=compare(a,load.layout.stripped(a));self.assertEqual(q[FIELD]["equal_boundary_signature_multisets"],1)
    def test_pair_different(self):
        a=BASE+"%40 = OpPhi %2 %31 %90\n";b=load.layout.stripped(BASE)+"%40 = OpFunctionCall %2 %90 %31\n";q=compare(a,b);self.assertEqual(q[old.FIELD]["equal_use_signature_multisets"],1);self.assertEqual(q[FIELD]["differing_boundary_signature_multisets"],1)
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_bad_partition(self):
        q=compare(BASE,load.layout.stripped(BASE));q[FIELD]["cpu_unsupported_loads"]=1
        with self.assertRaises(ValueError):validate(q[FIELD],q[old.FIELD])
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_BOUNDARY_FIXTURE_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior();legacy.actual=actual;raise SystemExit(legacy.main())
