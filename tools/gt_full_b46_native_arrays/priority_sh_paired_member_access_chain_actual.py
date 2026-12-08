"""Read-only census of the exact historical rejected Private access-chain stores.

Reexecute the full pinned reload comparison unchanged. Classify only historical
rejected store occurrences. No new memory edge is followed; component candidates
are not value propagation, executed control, or proof of output causality.
"""
import collections
import json
import re
import sys
import unittest
from unittest.mock import patch
import priority_sh_paired_member_private_reload as old
import priority_sh_private_access_chain as resolver

mem=old.mem
base=old.base
legacy=old.legacy
use=old.use
load=old.load
need=old.need
FIELD="paired_member_access_chain_diagnostic"
PRIOR="20261208-sh-paired-member-private-reload-actual-47960324347.json"
CONTROL="20261208-sh-private-access-chain-controls-actual-47964521132.json"
PARTITION=("whole_only","component_only","both","classified_no_reload","unresolved")
REASONS=("missing_definition","pointer_type","nonliteral_index","index_range",
         "nonconstant_index","index_type","type_scope","struct_index","composite_type",
         "vector_matrix_index","composite_element_type","array_type","array_index",
         "unsupported_composite","child_type","private_root","root_type","initializer",
         "use_bound_or_order","use_scope","cross_block_pointer","chain_bound",
         "chain_result_type","load_type","store_type","pointer_escape_or_other_use",
         "duplicate_access","store_identity","cross_function")
REJECT=("cross_block","disjoint","ancestor_load_unproved","overlapping_write","barrier")
COUNTS=("candidate_members","compared_member_pairs","traced_loads",
        "historical_rejected_load_occurrences","historical_rejected_store_occurrences",
        "exact_reload_candidates","component_reload_candidates","rejected_read_occurrences")
FLAGS=("component_survival_verified","control_feasibility_verified","semantic_identity_verified",
       "runtime_binding_verified","output_causality_verified","new_memory_edges_followed")

def empty():
    q={k:0 for k in COUNTS}
    q.update({k:False for k in FLAGS})
    q.update(store_partition_categories=list(PARTITION),unresolved_reason_categories=list(REASONS),
             rejected_read_categories=list(REJECT),store_partition=[0]*len(PARTITION),
             unresolved_reasons=[0]*len(REASONS),rejected_reads=[0]*len(REJECT),
             component_depth_counts=[0]*resolver.DEPTH)
    return q

def classify_store(idx,j):
    c,r=old.old.root(idx,j)
    need(c==0 and r is not None,"chain_private_root")
    e,_=old.old.private_edges(idx,j,r)
    need(e==2 and old.residual(idx,r)=={0},"chain_historical_residual")
    return resolver.candidates(idx,r[0],j)

def add_store(q,result):
    q["historical_rejected_store_occurrences"]+=1
    status=result["status"]
    whole,parts,rejected=result["exact"],result["components"],result["rejected"]
    if status!="classified":
        need(status in REASONS and not whole and not parts and not rejected,"chain_unknown_reason")
        q["store_partition"][4]+=1
        q["unresolved_reasons"][REASONS.index(status)]+=1
        return
    ids=list(whole)+[v for v,_ in parts]+[v for v,_ in rejected]
    need(len(ids)==len(set(ids))<=resolver.LIMIT,"chain_read_partition")
    kind=2 if whole and parts else 0 if whole else 1 if parts else 3
    q["store_partition"][kind]+=1
    q["exact_reload_candidates"]+=len(whole)
    q["component_reload_candidates"]+=len(parts)
    for _,path in parts:
        need(1<=len(path)<=resolver.DEPTH,"chain_component_depth")
        q["component_depth_counts"][len(path)-1]+=1
    q["rejected_read_occurrences"]+=len(rejected)
    for _,why in rejected:
        need(why in REJECT,"chain_unknown_read_reason")
        q["rejected_reads"][REJECT.index(why)]+=1

def trace_cpu(value,context,q):
    records,variables,uses,idx,types,values,imports,labels=context
    recorder=old.Extension(idx)
    mem.trace(value,records,variables,uses,recorder,types,values,imports,labels)
    q["traced_loads"]+=1
    if not recorder.rejected:
        return
    q["historical_rejected_load_occurrences"]+=1
    need(recorder.families=={0},"chain_residual_scope")
    for j in sorted(recorder.rejected):
        add_store(q,classify_store(idx,j))

def diagnostic(named,anonymous):
    left,right,pairs=load.paired_members(named,anonymous)
    ls=collections.defaultdict(set);rs=collections.defaultdict(set)
    for a,b,j,_ in pairs:ls[a].add(j);rs[b].add(j)
    lc,lt,lids=use.census_with_ids(named,left,ls);rc,rt,rids=use.census_with_ids(anonymous,right,rs)
    need((lc,lt)==load.census(named,left,ls) and (rc,rt)==load.census(anonymous,right,rs),"chain_load_replay")
    context=mem.parsed(named)
    q=empty();q["candidate_members"]=len(pairs)
    for a,b,j,fp in pairs:
        if a in lt or b in rt or fp[1]!=load.SH_FP:continue
        la={p:ids for (k,i,p),ids in lids.items() if k==a and i==j}
        rb={p:ids for (k,i,p),ids in rids.items() if k==b and i==j}
        if not la or {p:len(v) for p,v in la.items()}!={p:len(v) for p,v in rb.items()}:continue
        q["compared_member_pairs"]+=1
        for ids in la.values():
            for value in ids:trace_cpu(value,context,q)
    return q

VECTORS={"store_partition":len(PARTITION),"unresolved_reasons":len(REASONS),
         "rejected_reads":len(REJECT),"component_depth_counts":resolver.DEPTH}

def validate(q,p):
    template=empty()
    need(set(q)==set(template) and all(q[k] is False for k in FLAGS),"chain_schema_flags")
    for k in ("store_partition_categories","unresolved_reason_categories","rejected_read_categories"):
        need(q[k]==template[k],"chain_labels")
    for k in COUNTS:need(type(q[k]) is int and 0<=q[k]<=50000000,"chain_count")
    for k,n in VECTORS.items():
        need(isinstance(q[k],list) and len(q[k])==n and all(type(v) is int and 0<=v<=50000000 for v in q[k]),"chain_vector")
    for k in ("candidate_members","compared_member_pairs"):
        need(q[k]==p[k],"chain_member_population")
    need(q["traced_loads"]==p["cpu_traced_loads"],"chain_traced_population")
    n=q["historical_rejected_load_occurrences"];s=q["historical_rejected_store_occurrences"]
    need(n==p["cpu_rejected_load_occurrences"]==p["cpu_residual_presence"][0] and
         s==p["cpu_rejected_store_occurrences"] and n==s and
         all(v==0 for v in p["cpu_residual_presence"][1:]),"chain_rejected_population")
    w,c,b,z,u=q["store_partition"]
    need(w+c+b+z+u==s and sum(q["unresolved_reasons"])==u,"chain_store_partition")
    need(sum(q["component_depth_counts"])==q["component_reload_candidates"] and
         sum(q["rejected_reads"])==q["rejected_read_occurrences"],"chain_read_partition")
    need(q["exact_reload_candidates"]>=w+b and q["component_reload_candidates"]>=c+b and
         (q["exact_reload_candidates"]==0)==(w+b==0) and
         (q["component_reload_candidates"]==0)==(c+b==0),"chain_candidate_partition")
    return q

def totals(rows):
    q=empty()
    for k in COUNTS:q[k]=sum(r[FIELD][k] for r in rows)
    for k,n in VECTORS.items():q[k]=[sum(r[FIELD][k][i] for r in rows) for i in range(n)]
    return q

def prior():
    old.prior()
    p=legacy.read(base.ROOT/PRIOR);c=legacy.read(base.ROOT/CONTROL)
    need(p["run"]==47960324347 and p["job"]==147120724141 and p["conclusion"]=="success"
         and p["cleanup_pass"] is True and p["independent_aggregate_pass"] is True,"chain_prior")
    need(c["run"]==47964521132 and c["job"]==147134971359 and c["conclusion"]=="success"
         and c["controls_passed"]==24 and c["source_free"] is True and c["private_source_absent"] is True,
         "chain_control_receipt")
    q=p["observed"];t=q["paired_member_private_reload_totals"]
    need(len(q["stage_reports"])==8 and q["admitted_layout_stages"]==0 and q["unsupported_layout_stages"]==8
         and t["cpu_followed_reload_occurrences"]==30 and t["cpu_rejected_load_occurrences"]==24
         and t["cpu_residual_presence"]==[24,0,0,0,0,0,0,0],"chain_prior_population")
    return q

def attach(rows,captures):
    """Join captured comparison to exact prior row, independent of call order.

    Identical comparison signatures are allowed only if all candidate results
    agree; consume exactly one capture for each row.
    """
    pending=list(captures);result=[]
    for row in rows:
        matches=[i for i,(r,d) in enumerate(pending) if all(k in row and row[k]==v for k,v in r.items())]
        need(bool(matches),"chain_capture_missing")
        values=[pending[i][1] for i in matches]
        need(all(v==values[0] for v in values),"chain_capture_ambiguous")
        r,d=pending.pop(matches[0])
        result.append(dict(row,**{FIELD:validate(d,row[old.FIELD])}))
    need(not pending,"chain_capture_surplus")
    return result

def actual(a,out):
    previous=prior();captures=[];original_compare=old.compare
    def compare_and_capture(named,anonymous):
        result=original_compare(named,anonymous)
        detail=validate(diagnostic(named,anonymous),result[old.FIELD])
        captures.append((result,detail))
        return result
    with patch.object(old,"compare",compare_and_capture):
        old.actual(a,out)
    need(out==previous,"chain_full_prior_replay")
    rows=attach(out["stage_reports"],captures)
    t=validate(totals(rows),previous["paired_member_private_reload_totals"])
    need(t["historical_rejected_load_occurrences"]==24 and t["historical_rejected_store_occurrences"]==24,"chain_exact_population")
    need(all(r[FIELD]["historical_rejected_load_occurrences"]==(12 if r["mask"]==3 and r["stage"]=="fragment" else 0) for r in rows),"chain_stage_partition")
    out.update(stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_ACCESS_CHAIN_DIAGNOSTIC",
               prior_member_private_reload_exact_replay=True,paired_member_access_chain_stage_pairs=8,
               paired_member_access_chain_totals=t)

class Controls(unittest.TestCase):
    def fixture(self,body):
        # Adapt the exact authored resolver fixtures to numeric disassembly IDs
        # accepted by the historical parser; this is not original SPIR-V.
        source=resolver.HEADER+body+"\nOpReturn\nOpFunctionEnd\n"
        ids={}
        def number(m):
            k=m.group()
            if k not in ids:ids[k]="%"+str(len(ids)+1)
            return ids[k]
        source=re.sub(r"%[A-Za-z][A-Za-z0-9]*",number,source)
        context=mem.parsed(source);idx=context[3]
        j=next(j for j,(_,op,_) in enumerate(idx.records) if op=="OpStore")
        return classify_store(idx,j)
    def test_component(self):
        q=empty();add_store(q,self.fixture(resolver.WHOLE+resolver.VEC+resolver.X+resolver.LX))
        self.assertEqual((q["store_partition"],q["component_reload_candidates"],q["component_depth_counts"][1]),([0,1,0,0,0],1,1))
    def test_both(self):
        q=empty();add_store(q,self.fixture(resolver.WHOLE+resolver.VEC+resolver.X+resolver.LX+"%whole = OpLoad %s %root\n"))
        self.assertEqual((q["store_partition"],q["exact_reload_candidates"],q["component_reload_candidates"]),([0,0,1,0,0],1,1))
    def test_overlap(self):
        q=empty();add_store(q,self.fixture(resolver.WHOLE+resolver.VEC+resolver.X+"OpStore %px %x\n"+resolver.LX))
        self.assertEqual((q["store_partition"],q["rejected_reads"][3]),([0,0,0,1,0],1))
    def test_dynamic(self):
        q=empty();add_store(q,self.fixture(resolver.WHOLE+"%d = OpUndef %i\n%p = OpAccessChain %pv %root %d\n"))
        self.assertEqual((q["store_partition"][4],q["unresolved_reasons"][REASONS.index("nonconstant_index")]),(1,1))
    def test_invalid_reason(self):
        with self.assertRaises(ValueError):add_store(empty(),dict(status="private_raw_identifier",exact=(),components=(),rejected=()))
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_empty_partition(self):
        q=empty();p=dict(candidate_members=0,compared_member_pairs=0,cpu_traced_loads=0,cpu_rejected_load_occurrences=0,cpu_rejected_store_occurrences=0,cpu_residual_presence=[0]*8)
        self.assertEqual(validate(q,p),q)
        q["historical_rejected_store_occurrences"]=1
        with self.assertRaises(ValueError):validate(q,p)
    def test_capture_join(self):
        q=empty();p=dict(candidate_members=0,compared_member_pairs=0,cpu_traced_loads=0,cpu_rejected_load_occurrences=0,cpu_rejected_store_occurrences=0,cpu_residual_presence=[0]*8)
        a={old.FIELD:p,"route":1};b={old.FIELD:p,"route":2}
        self.assertEqual(len(attach([a,b],[(b,q),(a,q)])),2)
        with self.assertRaises(ValueError):attach([a,b],[(a,q)])
        with self.assertRaises(ValueError):attach([a],[(a,q),(a,q)])
    def test_capture_ambiguous(self):
        p=dict(candidate_members=0,compared_member_pairs=0,cpu_traced_loads=0,cpu_rejected_load_occurrences=0,cpu_rejected_store_occurrences=0,cpu_residual_presence=[0]*8)
        a={old.FIELD:p};q=empty();r=dict(q,component_reload_candidates=1)
        with self.assertRaises(ValueError):attach([a,a],[(a,q),(a,r)])

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_ACCESS_CHAIN_ADAPTER_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
