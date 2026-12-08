"""Count-only exact historical overlap-rejected read provenance diagnostic.

Reexecute the complete prior access-chain audit unchanged. Capture only its
classified overlapping reads; no new memory edge or value dependence is
admitted. Preserve occurrence multiplicity, not unique shader instruction count.
"""
import json
import re
import sys
import unittest
from unittest.mock import patch
import priority_sh_paired_member_access_chain_actual as chain
import priority_sh_private_overwrite_provenance as provenance

legacy=chain.legacy
base=chain.base
need=chain.need
FIELD="paired_member_overwrite_provenance_diagnostic"
PRIOR="20261208-sh-paired-member-access-chain-actual-47966052539.json"
CONTROL="20261208-sh-private-overwrite-provenance-controls-actual-47970225679.json"
PARTITION=("partially_replaced","fully_replaced_single_later_store","fully_replaced_multiple_later_stores","unresolved")
REASONS=tuple(dict.fromkeys(chain.REASONS+(
    "prior_root_unresolved","not_historical_overlap","access_identity","scope","historical_coverage",
    "barrier","load_identity","leaf_type_scope","leaf_scalar_type","leaf_bound","leaf_struct_count",
    "leaf_composite_shape","leaf_composite_count","leaf_array_shape","leaf_array_count",
    "leaf_unsupported_type","leaf_population","prior_overlap_missing","coverage_budget",
    "overlap_without_leaf","historical_overlap_not_replaced","owner_partition")))
COUNTS=("historical_overlap_read_occurrences","classified_read_occurrences","total_read_leaves",
        "historical_store_owned_leaves","later_store_owned_leaves","overlapping_later_store_occurrences",
        "effective_later_store_occurrences","fully_superseded_later_store_occurrences")
FLAGS=("value_dependency_verified","new_memory_edges_followed","control_feasibility_verified",
       "semantic_identity_verified","runtime_binding_verified","output_causality_verified")

def empty():
    q={k:0 for k in COUNTS};q.update({k:False for k in FLAGS})
    q.update(partition_categories=list(PARTITION),unresolved_reason_categories=list(REASONS),
             read_partition=[0]*len(PARTITION),unresolved_reasons=[0]*len(REASONS))
    return q

def add_read(q,r):
    q["historical_overlap_read_occurrences"]+=1
    if r["status"]!="classified":
        need(set(r)=={"status","state"} and r["state"]=="unresolved" and r["status"] in REASONS,"overwrite_reason")
        q["read_partition"][3]+=1;q["unresolved_reasons"][REASONS.index(r["status"])]+=1
        return
    fields=("leaf_count","historical_leaf_count","replaced_leaf_count","overlapping_store_count",
            "effective_later_store_count","fully_superseded_later_store_count")
    need(set(r)==set(fields+("status","state","later_owner_leaf_counts","single_later_store_covers_read",
                             "value_dependency_verified","new_memory_edges_followed")),"overwrite_result_schema")
    n,h,l,w,e,s=(r[k] for k in fields)
    need(all(type(v) is int and v>=0 for v in (n,h,l,w,e,s)) and 1<=n<=provenance.MAX_LEAVES and
         n==h+l and l>0 and w==e+s and 1<=e<=w<=chain.resolver.LIMIT,"overwrite_leaf_partition")
    owners=r["later_owner_leaf_counts"]
    need(type(owners) is tuple and len(owners)==e and all(type(v) is int and v>0 for v in owners)
         and tuple(sorted(owners))==owners and sum(owners)==l,"overwrite_owner_partition")
    need(r["state"]==("partially_replaced" if h else "fully_replaced") and
         r["single_later_store_covers_read"] is bool(not h and e==1)
         and r["value_dependency_verified"] is False and r["new_memory_edges_followed"] is False,"overwrite_state")
    q["read_partition"][0 if h else 1 if e==1 else 2]+=1
    for k,v in zip(COUNTS[1:],(1,n,h,l,w,e,s)):q[k]+=v

def capture_store(idx,j,q,original):
    r=original(idx,j)
    # The completed historical audit found exactly one rejected overlap read
    # per store occurrence and zero whole/descendant reload candidates.
    need(r["status"]=="classified" and not r["exact"] and not r["components"]
         and len(r["rejected"])==1 and r["rejected"][0][1]=="overlapping_write","overwrite_prior_store")
    c,root=chain.old.old.root(idx,j)
    need(c==0 and root is not None,"overwrite_private_root")
    load_id=r["rejected"][0][0]
    add_read(q,provenance.classify(idx,root[0],j,load_id))
    return r

def validate(q,p):
    t=empty()
    need(set(q)==set(t) and all(q[k] is False for k in FLAGS),"overwrite_schema_flags")
    need(q["partition_categories"]==t["partition_categories"] and q["unresolved_reason_categories"]==t["unresolved_reason_categories"],"overwrite_labels")
    for k in COUNTS:need(type(q[k]) is int and 0<=q[k]<=50000000,"overwrite_count")
    for k in ("read_partition","unresolved_reasons"):
        need(type(q[k]) is list and len(q[k])==len(t[k]) and all(type(v) is int and 0<=v<=50000000 for v in q[k]),"overwrite_vector")
    a,b,c,u=q["read_partition"]
    n=q["historical_overlap_read_occurrences"];v=q["classified_read_occurrences"]
    need(n==p["historical_rejected_store_occurrences"]==p["historical_rejected_load_occurrences"]==
         p["rejected_read_occurrences"]==p["rejected_reads"][3] and p["rejected_reads"]==[0,0,0,n,0]
         and p["store_partition"]==[0,0,0,n,0] and p["exact_reload_candidates"]==p["component_reload_candidates"]==0,
         "overwrite_historical_population")
    need(a+b+c+u==n and a+b+c==v and sum(q["unresolved_reasons"])==u,"overwrite_read_partition")
    h=q["historical_store_owned_leaves"];l=q["later_store_owned_leaves"]
    w=q["overlapping_later_store_occurrences"];e=q["effective_later_store_occurrences"];s=q["fully_superseded_later_store_occurrences"]
    need(q["total_read_leaves"]==h+l and v<=l<=v*provenance.MAX_LEAVES and
         a<=h<=a*(provenance.MAX_LEAVES-1) and
         q["total_read_leaves"]<=v*provenance.MAX_LEAVES,"overwrite_leaf_total")
    need(v+c<=e<=l and e<=w<=v*chain.resolver.LIMIT and w==e+s,"overwrite_later_total")
    return q

def totals(rows):
    q=empty()
    for k in COUNTS:q[k]=sum(r[FIELD][k] for r in rows)
    for k in ("read_partition","unresolved_reasons"):q[k]=[sum(r[FIELD][i][j] for r in rows) for j in range(len(q[k])) for i in (k,)]
    return q

def prior():
    chain.prior()
    p=legacy.read(base.ROOT/PRIOR);c=legacy.read(base.ROOT/CONTROL)
    need(p["run"]==47966052539 and p["job"]==147140046585 and p["conclusion"]=="success" and
         p["cleanup_pass"] is True and p["independent_aggregate_pass"] is True and p["exact_prior_aggregate_replayed"] is True,"overwrite_prior")
    need(c["run"]==47970225679 and c["job"]==147154144501 and c["conclusion"]=="success" and
         c["controls_passed"]==24 and c["source_free"] is True and c["private_source_absent"] is True,"overwrite_controls")
    q=p["observed"];t=q["paired_member_access_chain_totals"]
    need(len(q["stage_reports"])==8 and q["admitted_layout_stages"]==0 and q["unsupported_layout_stages"]==8 and
         t["historical_rejected_store_occurrences"]==24 and t["store_partition"]==[0,0,0,24,0] and
         t["rejected_reads"]==[0,0,0,24,0] and all(t[k] is False for k in chain.FLAGS),"overwrite_prior_population")
    return q

def attach(rows,captures):
    pending=list(captures);out=[]
    for row in rows:
        matches=[i for i,(sig,p,detail) in enumerate(pending) if
                 all(k in row and row[k]==v for k,v in sig.items()) and row[chain.FIELD]==p]
        need(bool(matches),"overwrite_capture_missing")
        values=[pending[i][2] for i in matches]
        need(all(v==values[0] for v in values),"overwrite_capture_ambiguous")
        _,p,d=pending.pop(matches[0])
        out.append(dict(row,**{FIELD:validate(d,p)}))
    need(not pending,"overwrite_capture_surplus")
    return out

def actual(a,out):
    previous=prior();diagnostics=[];joined=[]
    original_diag=chain.diagnostic;original_store=chain.classify_store;original_attach=chain.attach
    def diagnostic(named,anonymous):
        detail=empty()
        def capture(idx,j):return capture_store(idx,j,detail,original_store)
        with patch.object(chain,"classify_store",capture):
            result=original_diag(named,anonymous)
        diagnostics.append((result,validate(detail,result)))
        return result
    def join(rows,captures):
        need(len(captures)==len(diagnostics),"overwrite_capture_count")
        for (sig,p),(observed,d) in zip(captures,diagnostics):
            need(p==observed,"overwrite_capture_order")
            joined.append((sig,p,d))
        return original_attach(rows,captures)
    with patch.object(chain,"diagnostic",diagnostic),patch.object(chain,"attach",join):
        chain.actual(a,out)
    need(out==previous,"overwrite_full_prior_replay")
    rows=attach(out["stage_reports"],joined)
    t=validate(totals(rows),previous["paired_member_access_chain_totals"])
    need(t["historical_overlap_read_occurrences"]==24 and
         all(r[FIELD]["historical_overlap_read_occurrences"]==(12 if r["mask"]==3 and r["stage"]=="fragment" else 0) for r in rows),
         "overwrite_exact_population")
    out.update(stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_OVERWRITE_PROVENANCE_DIAGNOSTIC",
               prior_access_chain_exact_replay=True,paired_member_overwrite_stage_pairs=8,
               paired_member_overwrite_totals=t)

class Controls(unittest.TestCase):
    def row(self,body):
        q=empty();add_read(q,provenance.fixture(body));return q
    def test_partial(self):
        q=self.row(provenance.W+provenance.V+provenance.X+provenance.SX+provenance.LV)
        self.assertEqual(q["read_partition"],[1,0,0,0])
        self.assertEqual(q["historical_store_owned_leaves"],1)
    def test_full_single(self):
        q=self.row(provenance.W+provenance.V+"OpStore %p %vec\n"+provenance.LV)
        self.assertEqual(q["read_partition"],[0,1,0,0])
    def test_full_multiple(self):
        q=self.row(provenance.W+provenance.V+provenance.X+provenance.Y+provenance.SX+provenance.SY+provenance.LV)
        self.assertEqual(q["read_partition"],[0,0,1,0])
    def test_unresolved(self):
        q=self.row(provenance.W+provenance.V+provenance.X+provenance.SX+"OpMemoryBarrier %zero %one\n"+provenance.LV)
        self.assertEqual(q["read_partition"],[0,0,0,1])
        self.assertEqual(q["unresolved_reasons"][REASONS.index("barrier")],1)
    def test_raw_reason_rejected(self):
        with self.assertRaises(ValueError):add_read(empty(),{"status":"raw_private_id","state":"unresolved"})
    def test_numeric_capture(self):
        src=chain.resolver.HEADER+provenance.W+provenance.V+provenance.X+provenance.SX+provenance.LV+"\nOpReturn\nOpFunctionEnd\n"
        ids={}
        def number(m):
            k=m.group()
            if k not in ids:ids[k]="%"+str(len(ids)+1)
            return ids[k]
        idx=chain.mem.parsed(re.sub(r"%[A-Za-z][A-Za-z0-9]*",number,src))[3]
        j=next(j for j,(_,op,_) in enumerate(idx.records) if op=="OpStore")
        q=empty();r=capture_store(idx,j,q,chain.classify_store)
        self.assertEqual(r,chain.classify_store(idx,j))
        self.assertEqual(q["read_partition"],[1,0,0,0])
    def historical(self,n):
        p=chain.empty();p.update(historical_rejected_store_occurrences=n,historical_rejected_load_occurrences=n,
            rejected_read_occurrences=n,rejected_reads=[0,0,0,n,0],store_partition=[0,0,0,n,0])
        return p
    def test_validate(self):
        q=self.row(provenance.W+provenance.V+provenance.X+provenance.SX+provenance.LV)
        self.assertEqual(validate(q,self.historical(1)),q)
        with self.assertRaises(ValueError):validate(dict(q,historical_store_owned_leaves=0),self.historical(1))
        with self.assertRaises(ValueError):validate(q,self.historical(2))
    def test_join(self):
        p=self.historical(0);a={chain.FIELD:p,"route":1};b={chain.FIELD:p,"route":2};q=empty()
        rows=attach([a,b],[(b,p,q),(a,p,q)])
        self.assertEqual(totals(rows),q)
        with self.assertRaises(ValueError):attach([a,b],[(a,p,q)])
        with self.assertRaises(ValueError):attach([a],[(a,p,q),(a,p,q)])
    def test_ambiguous(self):
        p=self.historical(1);a={chain.FIELD:p}
        q=self.row(provenance.W+provenance.V+provenance.X+provenance.SX+provenance.LV)
        r=self.row(provenance.W+provenance.V+provenance.X+provenance.SX+provenance.LX)
        with self.assertRaises(ValueError):attach([a,a],[(a,p,q),(a,p,r)])
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_OVERWRITE_ADAPTER_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
