"""Authenticate the exact observed direct Output store population's interface.

Preserve all historical census fields. Count (Location, Index) coordinates
separately per stage from read/store occurrence multiplicity. Coordinates
are declared SPIR-V slots only, not actual framebuffer attachment identity.
"""
import re
import sys
import unittest
import weakref
from unittest.mock import patch
import priority_sh_paired_member_store_boundary_actual as old
import priority_sh_fragment_output_interface as interface

legacy=old.legacy
base=old.base
need=old.need
FIELD="paired_member_output_interface_diagnostic"
PRIOR="20261208-sh-paired-member-store-boundary-actual-47979299891.json"
CONTROL="20261208-sh-fragment-output-interface-controls-actual-47982079493.json"
REASONS=tuple(dict.fromkeys(old.REASONS+(
    "interface_decoration_shape","interface_duplicate_decoration","interface_builtin_token",
    "interface_unknown_decoration","interface_indirect_decoration","interface_conflicting_decoration",
    "interface_builtin_not_vec4_color","interface_location_missing","interface_component_vec4",
    "interface_entry_population","interface_fragment_entry","interface_entry_name",
    "interface_entry_function","interface_entry_ids","interface_output_not_listed",
    "interface_variable","interface_prior_boundary","interface_float32_vec4","interface_scope_bound",
    "interface_annotated_load_use")))
SLOTS=tuple((loc,i) for loc in range(interface.MAX_LOCATION+1) for i in (0,1))
COUNTS=("historical_direct_output_occurrences","classified_interface_occurrences",
        "declared_lane_occurrences","historical_owned_lane_occurrences",
        "explicit_component_occurrences","explicit_index_occurrences",
        "distinct_stage_slot_coordinates")
FLAGS=tuple(dict.fromkeys(old.FLAGS+interface.FLAGS))
VECTORS={"slot_occurrence_counts":len(SLOTS),"slot_stage_presence_counts":len(SLOTS),
         "unresolved_reasons":len(REASONS)}

def empty():
    q={k:0 for k in COUNTS};q.update({k:False for k in FLAGS})
    q.update(slot_categories=[list(x) for x in SLOTS],unresolved_reason_categories=list(REASONS))
    q.update({k:[0]*n for k,n in VECTORS.items()})
    return q

def add_store(q,r,expected):
    need(r["prior"]==expected and expected["status"]=="classified" and
         expected["category"]=="output_direct" and expected["path_depth"]==0 and
         expected["stored_leaf_count"]==4 and expected["historical_owned_leaf_count"]==
         expected["output_owned_leaf_count"]==3,"output_interface_prior_exact")
    q["historical_direct_output_occurrences"]+=1
    if r["status"]!="classified":
        need(set(r)=={"status","prior"} and r["status"] in REASONS,"output_interface_reason")
        q["unresolved_reasons"][REASONS.index(r["status"])]+=1
        return
    need(set(r)==set(("status","prior","location","index","explicit_component","explicit_index",
                    "entry_interface_population","declared_lane_mask","historical_lane_mask")+interface.FLAGS),
         "output_interface_schema")
    need(all(r[k] is False for k in interface.FLAGS),"output_interface_flags")
    loc,i=r["location"],r["index"]
    need(type(loc) is type(i) is int and (loc,i) in SLOTS and
         type(r["explicit_component"]) is type(r["explicit_index"]) is bool and
         (i==0 or r["explicit_index"]),"output_interface_slot")
    need(type(r["entry_interface_population"]) is int and
         1<=r["entry_interface_population"]<=interface.MAX_INTERFACE and
         r["declared_lane_mask"]==15 and r["historical_lane_mask"]==7,"output_interface_lanes")
    slot=SLOTS.index((loc,i))
    if q["slot_occurrence_counts"][slot]==0:
        q["slot_stage_presence_counts"][slot]=1
        q["distinct_stage_slot_coordinates"]+=1
    q["slot_occurrence_counts"][slot]+=1
    q["classified_interface_occurrences"]+=1
    q["declared_lane_occurrences"]+=4
    q["historical_owned_lane_occurrences"]+=3
    q["explicit_component_occurrences"]+=int(r["explicit_component"])
    q["explicit_index_occurrences"]+=int(r["explicit_index"])

def validate(q,p,stages=1):
    template=empty()
    need(set(q)==set(template) and all(q[k] is False for k in FLAGS),"output_interface_schema_flags")
    for k in ("slot_categories","unresolved_reason_categories"):need(q[k]==template[k],"output_interface_labels")
    for k in COUNTS:need(type(q[k]) is int and 0<=q[k]<=50000000,"output_interface_count")
    for k,n in VECTORS.items():
        need(type(q[k]) is list and len(q[k])==n and all(type(v) is int and 0<=v<=50000000 for v in q[k]),"output_interface_vector")
    n=q["historical_direct_output_occurrences"];c=q["classified_interface_occurrences"]
    need(n==p["historical_store_boundary_occurrences"]==p["classified_store_occurrences"] and
         p["destination_counts"]==[n,0,0,0,0,0] and
         p["classified_stored_leaf_occurrences"]==4*n and
         p["classified_historical_owned_leaf_occurrences"]==p["output_historical_owned_leaf_occurrences"]==3*n and
         not any(p["unresolved_reasons"]) and not any(p["access_chain_depth_counts"]),"output_interface_population")
    occ=q["slot_occurrence_counts"];present=q["slot_stage_presence_counts"]
    need(n==c+sum(q["unresolved_reasons"]) and c==sum(occ) and
         q["distinct_stage_slot_coordinates"]==sum(present) and
         all((v==0)==(p==0) and p<=min(v,stages) for v,p in zip(occ,present)),
         "output_interface_partition")
    need(q["declared_lane_occurrences"]==4*c and q["historical_owned_lane_occurrences"]==3*c and
         q["explicit_component_occurrences"]<=c and sum(occ[1::2])<=q["explicit_index_occurrences"]<=c,
         "output_interface_leaf_partition")
    return q

def totals(rows):
    q=empty()
    for k in COUNTS:q[k]=sum(r[FIELD][k] for r in rows)
    for k,n in VECTORS.items():q[k]=[sum(r[FIELD][k][i] for r in rows) for i in range(n)]
    return q

def prior():
    old.prior()
    p=legacy.read(base.ROOT/PRIOR);c=legacy.read(base.ROOT/CONTROL)
    need(p["run"]==47979299891 and p["job"]==147184436445 and p["conclusion"]=="success" and
         p["cleanup_pass"] is True and p["independent_aggregate_pass"] is True and p["exact_prior_aggregate_replayed"] is True,"output_interface_prior")
    need(c["run"]==47982079493 and c["job"]==147193543536 and c["conclusion"]=="success" and
         c["controls_passed"]==25 and c["source_free"] is True and c["private_source_absent"] is True,"output_interface_controls")
    q=p["observed"];t=q["paired_member_store_boundary_totals"]
    need(len(q["stage_reports"])==8 and q["admitted_layout_stages"]==0 and q["unsupported_layout_stages"]==8 and
         t["historical_store_boundary_occurrences"]==t["classified_store_occurrences"]==24 and
         t["destination_counts"]==[24,0,0,0,0,0] and not any(t["unresolved_reasons"]) and
         t["classified_stored_leaf_occurrences"]==96 and t["output_historical_owned_leaf_occurrences"]==72 and
         all(t[k] is False for k in old.FLAGS),"output_interface_prior_population")
    return q

RETAIN={"OpEntryPoint","OpDecorate","OpMemberDecorate"}
MEM=old.old.chain.mem

def annotated_index(text,idx):
    # Restore only the deliberately filtered interface annotations into a
    # separate index; every remaining record and scope must replay exactly.
    need(type(text) is str and 0<len(text)<=64*1024*1024,"output_interface_text_bound")
    ignore=MEM.use.IGNORE
    need(RETAIN<=ignore,"output_interface_parser_contract")
    records=[];projection=[];positions=[]
    for raw in text.splitlines():
        line=raw.strip()
        if not line or line.startswith(";"):continue
        a=line.split();dst=None
        if len(a)>=3 and a[1]=="=":
            dst=a[0];need(MEM.use.ID.fullmatch(dst) is not None,"output_interface_result_id");a=a[2:]
        op,*v=a
        if op in ignore and op not in RETAIN:continue
        if op in RETAIN:
            need(dst is None,"output_interface_annotation_result")
        else:
            projection.append((dst,op,v));positions.append(len(records))
        records.append((dst,op,v))
        need(len(records)<=interface.MAX_SCAN,"output_interface_record_bound")
    need(projection==idx.records,"output_interface_parser_replay")
    annotated=interface.Index(records,idx.value_types)
    need([annotated.scope[j] for j in positions]==idx.scope,"output_interface_scope_replay")
    need(all(annotated.defs[k]==positions[v] for k,v in idx.defs.items()),"output_interface_definitions_replay")
    need(all(annotated.scope[j]==(None,None) for j,(_,op,_) in enumerate(records) if op in RETAIN),
         "output_interface_annotation_scope")
    return annotated,positions

def classify_annotated(idx,annotated,positions,load_id,mask,expected):
    # The historical classifier is authenticated on its unchanged index.
    # The sidecar is for annotations only; do not feed those annotations
    # into the prior SSA trace or change its acceptance policy.
    need(old.boundary.classify(idx,load_id,mask)==expected,"output_interface_boundary_replay")
    vi=idx.defs[load_id];j=idx.uses[load_id][0]
    need(annotated.defs[load_id]==positions[vi] and annotated.records[positions[j]]==idx.records[j]
         and annotated.uses[load_id].count(positions[j])==1,"output_interface_store_replay")
    if annotated.uses[load_id]!=[positions[j]]:
        return {"status":"interface_annotated_load_use","prior":expected}
    def prior(index,value,m):
        need(index is annotated and value==load_id and m==mask,"output_interface_sidecar_identity")
        return expected
    with patch.object(old.boundary,"classify",prior):
        return interface.classify(annotated,load_id,mask)

def capture_read(q,idx,root,store,load_id,expected,original,new_q,callback,extra,sidecar):
    records=[];classify=old.boundary.classify
    def record(index,value,mask):
        r=classify(index,value,mask);records.append((index,value,mask,r));return r
    with patch.object(old.boundary,"classify",record):
        callback(q,idx,root,store,load_id,expected,original,new_q)
    need(len(records)==1,"output_interface_capture")
    i,v,m,r=records[0]
    need(i is idx and v==load_id and m==7,"output_interface_identity")
    annotated,positions=sidecar
    add_store(extra,classify_annotated(i,annotated,positions,v,m,r),r)

def attach(rows,captures):
    pending=list(captures);out=[]
    for row in rows:
        matches=[i for i,(sig,p,d,q,new,extra) in enumerate(pending)
                 if all(k in row and row[k]==v for k,v in sig.items()) and
                 row[old.old.chain.FIELD]==p and row[old.old.old.FIELD]==d and
                 row[old.old.FIELD]==q and row[old.FIELD]==new]
        need(bool(matches),"output_interface_capture_missing")
        values=[pending[i][5] for i in matches]
        need(all(v==values[0] for v in values),"output_interface_capture_ambiguous")
        _,_,_,_,new,extra=pending.pop(matches[0])
        out.append(dict(row,**{FIELD:validate(extra,new)}))
    need(not pending,"output_interface_capture_surplus")
    return out

def actual(a,out):
    previous=prior();by_identity={};captured=[]
    original_capture=old.capture_read;original_attach=old.attach
    original_parse=MEM.parsed;sidecars=weakref.WeakKeyDictionary()
    def parse(text):
        context=original_parse(text);sidecars[context[3]]=text
        return context
    def capture(q,idx,root,store,load_id,expected,original,new_q):
        k=id(new_q)
        if k not in by_identity:by_identity[k]=(new_q,empty())
        owner,extra=by_identity[k];need(owner is new_q,"output_interface_stage_identity")
        need(idx in sidecars,"output_interface_source_capture")
        text=sidecars[idx]
        if isinstance(text,str):
            text=annotated_index(text,idx);sidecars[idx]=text
        return capture_read(q,idx,root,store,load_id,expected,original,new_q,original_capture,extra,text)
    def join(rows,items):
        for sig,p,d,q,new in items:
            pair=by_identity.pop(id(new),None)
            if pair is None:extra=empty()
            else:
                owner,extra=pair;need(owner is new,"output_interface_join_identity")
            captured.append((sig,p,d,q,new,validate(extra,new)))
        need(not by_identity,"output_interface_unjoined_stage")
        return original_attach(rows,items)
    with patch.object(MEM,"parsed",parse),patch.object(old,"capture_read",capture),patch.object(old,"attach",join):
        old.actual(a,out)
    need(out==previous,"output_interface_full_prior_replay")
    rows=attach(out["stage_reports"],captured)
    t=validate(totals(rows),previous["paired_member_store_boundary_totals"],len(rows))
    need(t["historical_direct_output_occurrences"]==24 and
         all(r[FIELD]["historical_direct_output_occurrences"]==(12 if r["mask"]==3 and r["stage"]=="fragment" else 0) for r in rows),
         "output_interface_exact_population")
    out.update(stage_reports=rows,status="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_OUTPUT_INTERFACE_DIAGNOSTIC",
               prior_store_boundary_exact_replay=True,paired_member_output_interface_stage_pairs=8,
               paired_member_output_interface_totals=t)

class Controls(unittest.TestCase):
    def historical(self,n):
        q=old.empty();q.update(historical_store_boundary_occurrences=n,classified_store_occurrences=n,
            classified_stored_leaf_occurrences=4*n,classified_historical_owned_leaf_occurrences=3*n,
            output_historical_owned_leaf_occurrences=3*n,destination_counts=[n,0,0,0,0,0])
        return q
    def row(self,*items):
        q=empty()
        for r in items:add_store(q,r,r["prior"])
        return validate(q,self.historical(len(items)))
    def test_one(self):
        q=self.row(interface.fixture());self.assertEqual((q["slot_occurrence_counts"][0],q["distinct_stage_slot_coordinates"]),(1,1))
    def test_repeated(self):
        r=interface.fixture();q=self.row(r,r,r);self.assertEqual((q["slot_occurrence_counts"][0],q["slot_stage_presence_counts"][0],q["distinct_stage_slot_coordinates"]),(3,1,1))
    def test_distinct_index(self):
        q=self.row(interface.fixture(),interface.fixture("OpDecorate %out Location 0\nOpDecorate %out Index 1\n"))
        self.assertEqual((q["slot_occurrence_counts"][:2],q["distinct_stage_slot_coordinates"],q["explicit_index_occurrences"]),([1,1],2,1))
    def test_unresolved(self):
        q=self.row(interface.fixture(""));self.assertEqual((q["classified_interface_occurrences"],q["unresolved_reasons"][REASONS.index("interface_location_missing")]),(0,1))
    def test_tampered_prior(self):
        r=interface.fixture()
        with self.assertRaises(ValueError):add_store(empty(),r,dict(r["prior"],path_depth=1))
    def test_tampered_presence(self):
        q=self.row(interface.fixture(),interface.fixture());q["slot_stage_presence_counts"][0]=2;q["distinct_stage_slot_coordinates"]=2
        with self.assertRaises(ValueError):validate(q,self.historical(2))
    def test_stage_totals(self):
        q=self.row(interface.fixture());t=totals([{FIELD:q},{FIELD:q}])
        self.assertEqual((t["slot_occurrence_counts"][0],t["distinct_stage_slot_coordinates"]),(2,2))
        validate(t,self.historical(2),2)
    def test_join(self):
        p=old.old.chain.empty();d=old.old.old.empty();q=old.old.empty();n=self.historical(0);e=empty()
        a={old.old.chain.FIELD:p,old.old.old.FIELD:d,old.old.FIELD:q,old.FIELD:n,"route":1};b={**a,"route":2}
        self.assertEqual(totals(attach([a,b],[(b,p,d,q,n,e),(a,p,d,q,n,e)])),e)
        with self.assertRaises(ValueError):attach([a,b],[(a,p,d,q,n,e)])
        with self.assertRaises(ValueError):attach([a],[(a,p,d,q,n,e),(a,p,d,q,n,e)])
    def test_ambiguous(self):
        p=old.old.chain.empty();d=old.old.old.empty();q=old.old.empty();n=self.historical(1)
        a={old.old.chain.FIELD:p,old.old.old.FIELD:d,old.old.FIELD:q,old.FIELD:n}
        x=self.row(interface.fixture());y=self.row(interface.fixture("OpDecorate %out Location 2\n"))
        with self.assertRaises(ValueError):attach([a,a],[(a,p,d,q,n,x),(a,p,d,q,n,y)])
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)
    def test_numeric_capture(self):
        b=old.boundary
        h=b.HEADER.replace("%two = OpConstant %i 2\n","%two = OpConstant %i 2\n%three = OpConstant %i 3\n")
        h=h.replace("%root = OpVariable %pp Private\n","%pf = OpTypePointer Private %f\n%x = OpConstant %f 1\n%vec = OpConstantComposite %v %x %x %x %x\n%root = OpVariable %pp Private\n")
        src='OpEntryPoint Fragment %fn "main" %out\nOpDecorate %out Location 0\n'+h+"OpStore %root %vec\n%p = OpAccessChain %pf %root %three\nOpStore %p %x\n"+b.LOAD+b.STORE+"OpReturn\nOpFunctionEnd\n"
        ids={}
        def number(m):
            k=m.group()
            if k not in ids:ids[k]="%"+str(len(ids)+1)
            return ids[k]
        text=re.sub(r"%[A-Za-z][A-Za-z0-9]*",number,src)
        idx=MEM.parsed(text)[3]
        sidecar=annotated_index(text,idx)
        j=next(j for j,(_,op,_) in enumerate(idx.records) if op=="OpStore")
        expected=old.old.old.provenance.classify(idx,ids["%root"],j,ids["%l"])
        q=old.old.empty();new=old.empty();extra=empty()
        capture_read(q,idx,ids["%root"],j,ids["%l"],expected,old.old.add_read,new,old.capture_read,extra,sidecar)
        self.assertEqual(validate(extra,new)["slot_occurrence_counts"][0],1)
    def test_sidecar_projection_drift(self):
        text="%1 = OpTypeFloat 32\n"
        idx=MEM.parsed(text)[3]
        with self.assertRaises(ValueError):annotated_index(text.replace("32","64"),idx)
    def test_sidecar_restores_ignored_annotations(self):
        text='OpEntryPoint Fragment %3 "main" %2\nOpDecorate %2 Location 0\n%1 = OpTypeFloat 32\n'
        idx=MEM.parsed(text)[3];annotated,positions=annotated_index(text,idx)
        self.assertEqual([r[1] for r in annotated.records],["OpEntryPoint","OpDecorate","OpTypeFloat"])
        self.assertEqual(positions,[2]);self.assertEqual([r[1] for r in idx.records],["OpTypeFloat"])

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_PAIRED_MEMBER_OUTPUT_INTERFACE_ADAPTER_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
