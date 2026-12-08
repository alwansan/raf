"""Exact historical vec4 mask7 single-store boundary replay.

Classify typed syntactic destinations only. Preserve prior observation and
occurrence multiplicity; no memory edge, value propagation or output causality.
"""
import re
import sys
import unittest
from unittest.mock import patch
import priority_sh_paired_member_component_projection_actual as old
import priority_sh_component_store_boundary as boundary

legacy=old.legacy
base=old.base
need=old.need
FIELD="paired_member_store_boundary_diagnostic"
PRIOR="20261208-sh-paired-member-component-projection-actual-47975299820.json"
CONTROL="20261208-sh-component-store-boundary-controls-actual-47978074306.json"
REASONS=tuple(dict.fromkeys(old.REASONS+(
    "boundary_pointer_type","boundary_storage","boundary_depth","boundary_pointer_identity",
    "boundary_variable","boundary_function_scope","boundary_global_scope","boundary_output_initializer",
    "boundary_initializer","boundary_pointer_operation","boundary_chain_storage_or_depth",
    "boundary_chain_type","boundary_prior_pattern","boundary_load","boundary_seed",
    "boundary_use_identity","boundary_store_operand","boundary_pointee_mismatch","boundary_category")))
COUNTS=("historical_store_boundary_occurrences","classified_store_occurrences",
        "classified_stored_leaf_occurrences","classified_historical_owned_leaf_occurrences",
        "output_historical_owned_leaf_occurrences")
FLAGS=old.FLAGS
VECTORS={"destination_counts":len(boundary.CATEGORIES),"unresolved_reasons":len(REASONS),
         "access_chain_depth_counts":boundary.MAX_DEPTH}
def empty():
    q={k:0 for k in COUNTS};q.update({k:False for k in FLAGS})
    q.update(destination_categories=list(boundary.CATEGORIES),unresolved_reason_categories=list(REASONS))
    q.update({k:[0]*n for k,n in VECTORS.items()})
    return q
def add_store(q,r,expected):
    need(r["prior"]==expected and expected["uses"]==1 and
         expected["accepted_operations"]==[0,0,0] and expected["terminal_uses"]==[0,0,0,0,1],
         "store_boundary_prior_exact")
    q["historical_store_boundary_occurrences"]+=1
    if r["status"]!="classified":
        need(set(r)=={"status","prior"} and r["status"] in REASONS,"store_boundary_reason")
        q["unresolved_reasons"][REASONS.index(r["status"])]+=1
        return
    need(set(r)=={"status","prior","category","path_depth","stored_leaf_count",
                 "historical_owned_leaf_count","output_owned_leaf_count","new_memory_edges_followed",
                 "value_dependency_verified","output_causality_verified","runtime_binding_verified"},
         "store_boundary_schema")
    c=r["category"];d=r["path_depth"]
    need(c in boundary.CATEGORIES and type(d) is int and 0<=d<=boundary.MAX_DEPTH and
         (d>0)==c.endswith("_access_chain"),"store_boundary_path")
    n,h,o=(r[k] for k in ("stored_leaf_count","historical_owned_leaf_count","output_owned_leaf_count"))
    need(type(n) is type(h) is type(o) is int and (n,h,o)==(4,3,3 if c.startswith("output_") else 0),
         "store_boundary_leaves")
    need(all(r[k] is False for k in ("new_memory_edges_followed","value_dependency_verified",
         "output_causality_verified","runtime_binding_verified")),"store_boundary_flags")
    q["destination_counts"][boundary.CATEGORIES.index(c)]+=1
    if d:q["access_chain_depth_counts"][d-1]+=1
    for k,v in zip(COUNTS[1:],(1,n,h,o)):q[k]+=v

def validate(q,p):
    template=empty()
    need(set(q)==set(template) and all(q[k] is False for k in FLAGS),"store_boundary_schema_flags")
    for k in ("destination_categories","unresolved_reason_categories"):need(q[k]==template[k],"store_boundary_labels")
    for k in COUNTS:need(type(q[k]) is int and 0<=q[k]<=50000000,"store_boundary_count")
    for k,n in VECTORS.items():
        need(type(q[k]) is list and len(q[k])==n and all(type(v) is int and 0<=v<=50000000 for v in q[k]),"store_boundary_vector")
    n=q["historical_store_boundary_occurrences"];c=q["classified_store_occurrences"]
    need(n==p["historical_partial_read_occurrences"]==p["projected_read_occurrences"]==
         p["trace_completed_occurrences"]==p["trace_use_occurrences"] and
         p["terminal_uses"]==[0,0,0,0,n] and p["accepted_operations"]==[0,0,0] and
         p["projected_seed_leaves"]==4*n and p["projected_seed_owned_leaves"]==3*n and
         p["mask_counts"]==[n if m==(4,7) else 0 for m in old.MASKS] and
         not any(p["projection_unresolved_reasons"]) and not any(p["trace_unresolved_reasons"]),
         "store_boundary_population")
    d=q["destination_counts"]
    need(c==sum(d) and n==c+sum(q["unresolved_reasons"]) and
         sum(q["access_chain_depth_counts"])==sum(d[1::2]),"store_boundary_partition")
    need(q["classified_stored_leaf_occurrences"]==4*c and q["classified_historical_owned_leaf_occurrences"]==3*c
         and q["output_historical_owned_leaf_occurrences"]==3*sum(d[:2]),"store_boundary_leaf_partition")
    return q

def totals(rows):
    q=empty()
    for k in COUNTS:q[k]=sum(r[FIELD][k] for r in rows)
    for k,n in VECTORS.items():q[k]=[sum(r[FIELD][k][i] for r in rows) for i in range(n)]
    return q

def prior():
    old.prior()
    p=legacy.read(base.ROOT/PRIOR);c=legacy.read(base.ROOT/CONTROL)
    need(p["run"]==47975299820 and p["job"]==147171114143 and p["conclusion"]=="success" and
         p["cleanup_pass"] is True and p["independent_aggregate_pass"] is True and p["exact_prior_aggregate_replayed"] is True,"store_boundary_prior")
    need(c["run"]==47978074306 and c["job"]==147180346076 and c["conclusion"]=="success" and
         c["controls_passed"]==20 and c["source_free"] is True and c["private_source_absent"] is True,"store_boundary_controls")
    q=p["observed"];t=q["paired_member_component_projection_totals"]
    need(len(q["stage_reports"])==8 and q["admitted_layout_stages"]==0 and q["unsupported_layout_stages"]==8 and
         t["historical_partial_read_occurrences"]==24 and t["terminal_uses"]==[0,0,0,0,24] and
         t["projected_seed_owned_leaves"]==72 and t["projected_seed_leaves"]==96 and all(t[k] is False for k in FLAGS),
         "store_boundary_prior_population")
    return q

def capture_read(q,idx,root,store,load_id,expected,original,new_q):
    captures=[];trace=old.project.trace
    def record(index,value,mask):
        r=trace(index,value,mask);captures.append((index,value,mask,r));return r
    with patch.object(old.project,"trace",record):original(q,idx,root,store,load_id,expected)
    need(len(captures)==1,"store_boundary_trace_capture")
    i,v,m,r=captures[0]
    need(i is idx and v==load_id and m==7,"store_boundary_trace_identity")
    add_store(new_q,boundary.classify(i,v,m),r)

def attach(rows,captures):
    pending=list(captures);out=[]
    for row in rows:
        matches=[i for i,(sig,p,d,q,new) in enumerate(pending) if all(k in row and row[k]==v for k,v in sig.items()) and
                 row[old.chain.FIELD]==p and row[old.old.FIELD]==d and row[old.FIELD]==q]
        need(bool(matches),"store_boundary_capture_missing")
        values=[pending[i][4] for i in matches]
        need(all(v==values[0] for v in values),"store_boundary_capture_ambiguous")
        _,_,_,q,new=pending.pop(matches[0])
        out.append(dict(row,**{FIELD:validate(new,q)}))
    need(not pending,"store_boundary_capture_surplus")
    return out

def actual(a,out):
    previous=prior();by_identity={};captured=[]
    original_read=old.add_read;original_attach=old.attach
    def capture(q,idx,root,store,load_id,expected):
        k=id(q)
        if k not in by_identity:by_identity[k]=(q,empty())
        owner,new_q=by_identity[k];need(owner is q,"store_boundary_identity")
        return capture_read(q,idx,root,store,load_id,expected,original_read,new_q)
    def join(rows,items):
        for sig,p,d,q in items:
            pair=by_identity.pop(id(q),None)
            if pair is None:new_q=empty()
            else:
                owner,new_q=pair;need(owner is q,"store_boundary_join_identity")
            captured.append((sig,p,d,q,validate(new_q,q)))
        need(not by_identity,"store_boundary_unjoined_stage")
        return original_attach(rows,items)
    with patch.object(old,"add_read",capture),patch.object(old,"attach",join):
        old.actual(a,out)
    need(out==previous,"store_boundary_full_prior_replay")
    rows=attach(out["stage_reports"],captured);t=validate(totals(rows),previous["paired_member_component_projection_totals"])
    need(t["historical_store_boundary_occurrences"]==24 and
         all(r[FIELD]["historical_store_boundary_occurrences"]==(12 if r["mask"]==3 and r["stage"]=="fragment" else 0) for r in rows),
         "store_boundary_exact_population")
    out.update(stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_STORE_BOUNDARY_DIAGNOSTIC",
               prior_component_projection_exact_replay=True,paired_member_store_boundary_stage_pairs=8,
               paired_member_store_boundary_totals=t)

class Controls(unittest.TestCase):
    def historical(self,n):
        q=old.empty();q.update(historical_partial_read_occurrences=n,projected_read_occurrences=n,
            trace_completed_occurrences=n,trace_use_occurrences=n,terminal_uses=[0,0,0,0,n],
            projected_seed_leaves=4*n,projected_seed_owned_leaves=3*n,
            mask_counts=[n if m==(4,7) else 0 for m in old.MASKS])
        return q
    def row(self,body):
        r=boundary.fixture(body);q=empty();add_store(q,r,r["prior"])
        return validate(q,self.historical(1))
    def test_direct(self):
        q=self.row(boundary.LOAD+boundary.STORE);self.assertEqual(q["destination_counts"],[1,0,0,0,0,0])
        self.assertEqual(q["output_historical_owned_leaf_occurrences"],3)
    def test_access_chain(self):
        q=self.row(boundary.LOAD+boundary.CHAIN+"OpStore %p %l\n")
        self.assertEqual(q["destination_counts"],[0,1,0,0,0,0]);self.assertEqual(q["access_chain_depth_counts"][0],1)
    def test_private(self):
        q=self.row(boundary.LOAD+"OpStore %root %l\n");self.assertEqual(q["destination_counts"],[0,0,1,0,0,0])
        self.assertEqual(q["output_historical_owned_leaf_occurrences"],0)
    def test_unknown(self):
        q=self.row(boundary.LOAD+"OpStore %input %l\n")
        self.assertEqual(q["unresolved_reasons"][REASONS.index("boundary_storage")],1)
    def test_tampered_prior(self):
        r=boundary.fixture(boundary.LOAD+boundary.STORE)
        with self.assertRaises(ValueError):add_store(empty(),r,dict(r["prior"],uses=2))
    def test_tampered_total(self):
        q=self.row(boundary.LOAD+boundary.STORE)
        with self.assertRaises(ValueError):validate(dict(q,output_historical_owned_leaf_occurrences=0),self.historical(1))
    def test_join(self):
        p=old.chain.empty();d=old.old.empty();q=self.historical(0);new=empty()
        a={old.chain.FIELD:p,old.old.FIELD:d,old.FIELD:q,"route":1};b={**a,"route":2}
        self.assertEqual(totals(attach([a,b],[(b,p,d,q,new),(a,p,d,q,new)])),new)
        with self.assertRaises(ValueError):attach([a,b],[(a,p,d,q,new)])
        with self.assertRaises(ValueError):attach([a],[(a,p,d,q,new),(a,p,d,q,new)])
    def test_ambiguous(self):
        p=old.chain.empty();d=old.old.empty();q=self.historical(1);a={old.chain.FIELD:p,old.old.FIELD:d,old.FIELD:q}
        u=self.row(boundary.LOAD+boundary.STORE);v=self.row(boundary.LOAD+"OpStore %root %l\n")
        with self.assertRaises(ValueError):attach([a,a],[(a,p,d,q,u),(a,p,d,q,v)])
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_numeric_capture(self):
        # Construct a genuine historical partial-overwrite fixture with four
        # lanes and overwrite only lane three; use the pinned numeric parser.
        h=boundary.HEADER.replace("%two = OpConstant %i 2\n","%two = OpConstant %i 2\n%three = OpConstant %i 3\n")
        h=h.replace("%root = OpVariable %pp Private\n","%pf = OpTypePointer Private %f\n%x = OpConstant %f 1\n%vec = OpConstantComposite %v %x %x %x %x\n%root = OpVariable %pp Private\n")
        src=h+"OpStore %root %vec\n%p = OpAccessChain %pf %root %three\nOpStore %p %x\n"+boundary.LOAD+boundary.STORE+"OpReturn\nOpFunctionEnd\n"
        ids={}
        def number(m):
            k=m.group()
            if k not in ids:ids[k]="%"+str(len(ids)+1)
            return ids[k]
        idx=old.chain.mem.parsed(re.sub(r"%[A-Za-z][A-Za-z0-9]*",number,src))[3]
        j=next(j for j,(_,op,_) in enumerate(idx.records) if op=="OpStore")
        expected=old.old.provenance.classify(idx,ids["%root"],j,ids["%l"])
        q=old.empty();new=empty()
        capture_read(q,idx,ids["%root"],j,ids["%l"],expected,old.add_read,new)
        self.assertEqual(validate(new,q)["destination_counts"],[1,0,0,0,0,0])

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_STORE_BOUNDARY_ADAPTER_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
