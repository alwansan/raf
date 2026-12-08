"""Exact historical partial-overwrite replay plus count-only typed lane projection.

The historical audit remains unchanged. This adapter records masks and structural
SSA use occurrences, not SH dependence, arithmetic, memory edges or execution.
"""
import re
import sys
import unittest
from unittest.mock import patch
import priority_sh_paired_member_overwrite_actual as old
import priority_sh_private_component_projection as project

chain=old.chain
legacy=old.legacy
base=old.base
need=old.need
FIELD="paired_member_component_projection_diagnostic"
PRIOR="20261208-sh-paired-member-overwrite-actual-47971519799.json"
CONTROL="20261208-sh-private-component-projection-controls-actual-47974315226.json"
MASKS=tuple((w,m) for w in (2,3,4) for m in range(1,(1<<w)-1))
REASONS=tuple(dict.fromkeys(old.REASONS+(
    "prior_unresolved","not_partial","projection_read_identity","projection_type_scope",
    "projection_scalar","projection_nonvector","projection_vector_width","projection_vector_element",
    "projection_read_shape","projection_prior_replay","projection_start","projection_start_mask",
    "projection_scan_bound","projection_use_order","projection_use_bound","projection_duplicate_result",
    "projection_trace_partition")))
COUNTS=("historical_partial_read_occurrences","historical_total_leaves","historical_owned_leaves",
        "later_owned_leaves","projected_read_occurrences","projected_seed_leaves",
        "projected_seed_owned_leaves","trace_completed_occurrences","trace_use_occurrences",
        "projected_result_leaf_occurrences")
FLAGS=("value_dependency_verified","new_memory_edges_followed","control_feasibility_verified",
       "semantic_identity_verified","runtime_binding_verified","output_causality_verified")
VECTORS={"mask_counts":len(MASKS),"projection_unresolved_reasons":len(REASONS),
         "trace_unresolved_reasons":len(REASONS),"accepted_operations":len(project.OPS),
         "nonzero_projection_operations":len(project.OPS),"zero_projection_operations":len(project.OPS),
         "terminal_uses":len(project.TERMINALS)}

def empty():
    q={k:0 for k in COUNTS};q.update({k:False for k in FLAGS})
    q.update(mask_categories=[list(x) for x in MASKS],unresolved_reason_categories=list(REASONS),
             opcode_categories=list(project.OPS),terminal_categories=list(project.TERMINALS))
    q.update({k:[0]*n for k,n in VECTORS.items()})
    return q

def add_reason(q,key,reason):
    need(reason in REASONS,"component_unknown_reason")
    q[key][REASONS.index(reason)]+=1

def add_trace(q,r):
    need(set(r)=={"uses","opcode_categories","accepted_operations","nonzero_projection_operations",
         "zero_projection_operations","terminal_categories","terminal_uses","projected_result_leaf_occurrences",
         "value_dependency_verified","new_memory_edges_followed","output_causality_verified","runtime_binding_verified"},
         "component_trace_schema")
    need(r["opcode_categories"]==list(project.OPS) and r["terminal_categories"]==list(project.TERMINALS)
         and all(r[k] is False for k in ("value_dependency_verified","new_memory_edges_followed",
                  "output_causality_verified","runtime_binding_verified")),"component_trace_flags")
    keys=("accepted_operations","nonzero_projection_operations","zero_projection_operations","terminal_uses")
    for k in keys:
        need(type(r[k]) is list and len(r[k])==VECTORS[k] and
             all(type(n) is int and 0<=n<=project.MAX_USES for n in r[k]),"component_trace_vector")
    uses=r["uses"];leaves=r["projected_result_leaf_occurrences"]
    need(type(uses) is int and 0<=uses<=project.MAX_USES and
         uses==sum(r["accepted_operations"])+sum(r["terminal_uses"]) and
         all(a==b+c for a,b,c in zip(r["accepted_operations"],r["nonzero_projection_operations"],r["zero_projection_operations"])),
         "component_trace_partition")
    n=sum(r["nonzero_projection_operations"])
    need(type(leaves) is int and n<=leaves<=4*n,"component_trace_leaves")
    q["trace_completed_occurrences"]+=1;q["trace_use_occurrences"]+=uses
    q["projected_result_leaf_occurrences"]+=leaves
    for k in keys:
        for i,v in enumerate(r[k]):q[k][i]+=v

def add_read(q,idx,root,store,load_id,expected):
    p=project.projection(idx,root,store,load_id)
    need(p["prior"]==expected and expected["status"]=="classified" and expected["state"]=="partially_replaced",
         "component_prior_exact")
    q["historical_partial_read_occurrences"]+=1
    for k,v in (("historical_total_leaves","leaf_count"),("historical_owned_leaves","historical_leaf_count"),
                ("later_owned_leaves","replaced_leaf_count")):q[k]+=expected[v]
    if p["status"]!="classified":
        need(set(p)=={"status","prior"},"component_unresolved_schema")
        add_reason(q,"projection_unresolved_reasons",p["status"]);return
    need(set(p)=={"status","prior","width","surviving_mask","value_dependency_verified","new_memory_edges_followed"} and
         p["value_dependency_verified"] is False and p["new_memory_edges_followed"] is False,"component_mask_schema")
    w,m=p["width"],p["surviving_mask"]
    need(type(w) is int and type(m) is int and (w,m) in MASKS and w==expected["leaf_count"]
         and m.bit_count()==expected["historical_leaf_count"],"component_mask")
    q["projected_read_occurrences"]+=1;q["projected_seed_leaves"]+=w;q["projected_seed_owned_leaves"]+=m.bit_count()
    q["mask_counts"][MASKS.index((w,m))]+=1
    try:r=project.trace(idx,load_id,m)
    except project.old.Unresolved as e:
        add_reason(q,"trace_unresolved_reasons",str(e));return
    add_trace(q,r)

def capture_store(idx,j,old_q,original,q):
    captured=[];classify=old.provenance.classify
    def observe(index,root,historical,load_id):
        result=classify(index,root,historical,load_id)
        captured.append((index,root,historical,load_id,result))
        return result
    with patch.object(old.provenance,"classify",observe):
        r=original(idx,j,old_q,chain.classify_store)
    need(len(captured)==len(r["rejected"]) and
         all(x[0] is idx and x[2]==j and x[3]==read[0] and read[1]=="overlapping_write"
             for x,read in zip(captured,r["rejected"])),"component_capture_occurrences")
    for args in captured:add_read(q,*args)
    return r

def validate(q,p):
    template=empty()
    need(set(q)==set(template) and all(q[k] is False for k in FLAGS),"component_schema")
    for k in ("mask_categories","unresolved_reason_categories","opcode_categories","terminal_categories"):
        need(q[k]==template[k],"component_labels")
    for k in COUNTS:need(type(q[k]) is int and 0<=q[k]<=50000000,"component_count")
    for k,n in VECTORS.items():
        need(type(q[k]) is list and len(q[k])==n and all(type(v) is int and 0<=v<=50000000 for v in q[k]),"component_vector")
    n=q["historical_partial_read_occurrences"];m=q["projected_read_occurrences"];t=q["trace_completed_occurrences"]
    need(p["read_partition"]==[n,0,0,0] and n==p["historical_overlap_read_occurrences"]==p["classified_read_occurrences"],
         "component_historical_population")
    need(q["historical_total_leaves"]==p["total_read_leaves"] and
         q["historical_owned_leaves"]==p["historical_store_owned_leaves"] and
         q["later_owned_leaves"]==p["later_store_owned_leaves"],"component_historical_leaves")
    need(n==m+sum(q["projection_unresolved_reasons"]) and m==t+sum(q["trace_unresolved_reasons"])
         and m==sum(q["mask_counts"]),"component_read_partition")
    w=sum(w*v for (w,_),v in zip(MASKS,q["mask_counts"]))
    s=sum(mask.bit_count()*v for (_,mask),v in zip(MASKS,q["mask_counts"]))
    need(w==q["projected_seed_leaves"]<=q["historical_total_leaves"] and
         s==q["projected_seed_owned_leaves"]<=q["historical_owned_leaves"] and
         w-s<=q["later_owned_leaves"],"component_mask_partition")
    if m==n:need(w==q["historical_total_leaves"] and s==q["historical_owned_leaves"],"component_full_projection")
    need(q["trace_use_occurrences"]==sum(q["accepted_operations"])+sum(q["terminal_uses"])<=t*project.MAX_USES
         and all(a==b+c for a,b,c in zip(q["accepted_operations"],q["nonzero_projection_operations"],q["zero_projection_operations"])),
         "component_trace_total")
    a=sum(q["nonzero_projection_operations"])
    need(a<=q["projected_result_leaf_occurrences"]<=4*a,"component_result_leaves")
    return q

def totals(rows):
    q=empty()
    for k in COUNTS:q[k]=sum(r[FIELD][k] for r in rows)
    for k,n in VECTORS.items():q[k]=[sum(r[FIELD][k][i] for r in rows) for i in range(n)]
    return q

def prior():
    old.prior()
    p=legacy.read(base.ROOT/PRIOR);c=legacy.read(base.ROOT/CONTROL)
    need(p["run"]==47971519799 and p["job"]==147158506263 and p["conclusion"]=="success" and
         p["cleanup_pass"] is True and p["independent_aggregate_pass"] is True and p["exact_prior_aggregate_replayed"] is True,"component_prior")
    need(c["run"]==47974315226 and c["job"]==147167879259 and c["conclusion"]=="success" and
         c["controls_passed"]==26 and c["source_free"] is True and c["private_source_absent"] is True,"component_controls")
    q=p["observed"];t=q["paired_member_overwrite_totals"]
    need(len(q["stage_reports"])==8 and q["admitted_layout_stages"]==0 and q["unsupported_layout_stages"]==8
         and t["read_partition"]==[24,0,0,0] and t["total_read_leaves"]==96
         and t["historical_store_owned_leaves"]==72 and t["later_store_owned_leaves"]==24
         and all(t[k] is False for k in old.FLAGS),"component_prior_population")
    return q

def attach(rows,captures):
    pending=list(captures);out=[]
    for row in rows:
        matches=[i for i,(sig,p,detail,q) in enumerate(pending) if
                 all(k in row and row[k]==v for k,v in sig.items()) and
                 row[chain.FIELD]==p and row[old.FIELD]==detail]
        need(bool(matches),"component_capture_missing")
        values=[pending[i][3] for i in matches]
        need(all(v==values[0] for v in values),"component_capture_ambiguous")
        _,_,detail,q=pending.pop(matches[0])
        out.append(dict(row,**{FIELD:validate(q,detail)}))
    need(not pending,"component_capture_surplus")
    return out

def actual(a,out):
    previous=prior();by_identity={};captured=[]
    original_store=old.capture_store;original_attach=old.attach
    def capture(idx,j,detail,original):
        # Hold the actual historical stage object, not just its recycled id.
        k=id(detail)
        if k not in by_identity:by_identity[k]=(detail,empty())
        owner,q=by_identity[k];need(owner is detail,"component_stage_identity")
        # Preserve the exact comparator callback supplied by the historical audit.
        need(original is chain.classify_store or callable(original),"component_original_callback")
        def invoke(i,s,d,ignored):return original_store(i,s,d,original)
        return capture_store(idx,j,detail,invoke,q)
    def join(rows,items):
        for sig,p,d in items:
            pair=by_identity.pop(id(d),None)
            if pair is None:q=empty()
            else:
                owner,q=pair;need(owner is d,"component_join_identity")
            captured.append((sig,p,d,validate(q,d)))
        need(not by_identity,"component_unjoined_stage")
        return original_attach(rows,items)
    with patch.object(old,"capture_store",capture),patch.object(old,"attach",join):
        old.actual(a,out)
    need(out==previous,"component_full_prior_replay")
    rows=attach(out["stage_reports"],captured)
    t=validate(totals(rows),previous["paired_member_overwrite_totals"])
    need(t["historical_partial_read_occurrences"]==24 and
         all(r[FIELD]["historical_partial_read_occurrences"]==(12 if r["mask"]==3 and r["stage"]=="fragment" else 0) for r in rows),
         "component_exact_population")
    out.update(stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_COMPONENT_PROJECTION_DIAGNOSTIC",
               prior_overwrite_exact_replay=True,paired_member_component_projection_stage_pairs=8,
               paired_member_component_projection_totals=t)

class Controls(unittest.TestCase):
    def row(self,body):
        idx,p=project.fixture(body)
        h=next(i for i,(_,op,_) in enumerate(idx.records) if op=="OpStore")
        q=empty();add_read(q,idx,"%root",h,"%l",p["prior"])
        historical=old.empty();old.add_read(historical,p["prior"])
        return validate(q,historical),historical
    def test_mask_left(self):
        q,p=self.row(project.LEFT+project.EX1)
        self.assertEqual(q["mask_counts"][MASKS.index((2,2))],1)
        self.assertEqual(q["nonzero_projection_operations"],[1,0,0])
    def test_mask_right(self):
        q,p=self.row(project.RIGHT+project.EX0)
        self.assertEqual(q["mask_counts"][MASKS.index((2,1))],1)
    def test_nonvector(self):
        q,p=self.row(project.BASE+project.prior.SX+project.prior.LS)
        self.assertEqual(q["projection_unresolved_reasons"][REASONS.index("projection_nonvector")],1)
    def test_trace_boundary(self):
        q,p=self.row(project.LEFT+project.EX1+"%sum = OpFAdd %f %a1 %x\n")
        self.assertEqual(q["terminal_uses"][0],1)
    def test_no_use(self):
        q,p=self.row(project.LEFT)
        self.assertEqual((q["trace_completed_occurrences"],q["trace_use_occurrences"]),(1,0))
    def test_tampered_totals(self):
        q,p=self.row(project.LEFT+project.EX1)
        with self.assertRaises(ValueError):validate(dict(q,projected_seed_owned_leaves=0),p)
    def test_unknown_reason(self):
        with self.assertRaises(ValueError):add_reason(empty(),"projection_unresolved_reasons","raw_private_value")
    def test_join(self):
        p=chain.empty();d=old.empty();q=empty()
        a={chain.FIELD:p,old.FIELD:d,"route":1};b={chain.FIELD:p,old.FIELD:d,"route":2}
        self.assertEqual(totals(attach([a,b],[(b,p,d,q),(a,p,d,q)])),q)
        with self.assertRaises(ValueError):attach([a,b],[(a,p,d,q)])
        with self.assertRaises(ValueError):attach([a],[(a,p,d,q),(a,p,d,q)])
    def test_ambiguous(self):
        p=chain.empty();q,d=self.row(project.LEFT);r,_=self.row(project.RIGHT)
        a={chain.FIELD:p,old.FIELD:d}
        with self.assertRaises(ValueError):attach([a,a],[(a,p,d,q),(a,p,d,r)])
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_numeric_capture(self):
        src=chain.resolver.HEADER+project.LEFT+project.EX1+"\nOpReturn\nOpFunctionEnd\n"
        ids={}
        def number(m):
            k=m.group()
            if k not in ids:ids[k]="%"+str(len(ids)+1)
            return ids[k]
        idx=chain.mem.parsed(re.sub(r"%[A-Za-z][A-Za-z0-9]*",number,src))[3]
        j=next(j for j,(_,op,_) in enumerate(idx.records) if op=="OpStore")
        p=old.empty();q=empty()
        r=capture_store(idx,j,p,old.capture_store,q)
        self.assertEqual(r,chain.classify_store(idx,j));self.assertEqual(validate(q,p)["projected_read_occurrences"],1)

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_COMPONENT_PROJECTION_ADAPTER_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
