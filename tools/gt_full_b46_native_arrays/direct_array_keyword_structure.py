"""Source-only keyword relation census for the five original array shaders.

Find lossless Cartesian decompositions of *observed* keyword sets, and
classify exact source VS identity / one-bit orphan projections. A factorized
relation is NOT evidence for Unity pragma grouping, global/local scope or
missing FS selection. Never emit fallback routes, mutate source or publish
private keyword names, program hashes, metadata or source bytes.
"""
import argparse,contextlib,hashlib,json,tempfile,unittest
from collections import Counter
from itertools import combinations
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts.gt_original_921_semantics import verify_varyings
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate
need=gate.need
BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
PASS="OBSERVED_ORIGINAL_ARRAY_KEYWORD_STRUCTURE"
MAX_FACTOR_NAMES=15

def relation(keys):
    need(type(keys) is list and keys and all(type(x) is frozenset for x in keys)
         and len(keys)==len(set(keys)),"relation_population")
    return set(keys)

def factors(keys):
    """Lossless product: cardinality equality with exact disjoint projections."""
    rows=relation(keys);always=set.intersection(*(set(x) for x in rows))
    variable={frozenset(x-always) for x in rows}
    names=sorted(set().union(*variable))
    if len(names)>MAX_FACTOR_NAMES:return always,None
    def split(rel,ns):
        if len(ns)<=1:return [(frozenset(ns),rel)] if ns else []
        first=ns[0]
        for n in range(len(ns)-1):
            for rest in combinations(ns[1:],n):
                left=frozenset((first,*rest));right=frozenset(ns)-left
                a={x&left for x in rel};b={x&right for x in rel}
                if len(a)*len(b)==len(rel):
                    return split(a,sorted(left))+split(b,sorted(right))
        return [(frozenset(ns),rel)]
    fs=split(variable,names)
    count=1;rebuild={frozenset()}
    for _,r in fs:
        count*=len(r);rebuild={a|b for a in rebuild for b in r}
    need(count==len(variable) and rebuild==variable,"factorization_not_exact")
    return always,fs

def relation_census(keys):
    fixed,fs=factors(keys);out=Counter(fixed_keywords=len(fixed),routes=len(keys))
    if fs is None:out["factorization_bound_exceeded"]+=1;return out
    out["lossless_factorized_passes"]+=1
    out["factor_dimensions"]+=len(fs)
    for names,r in fs:
        if len(names)==1 and r=={frozenset(),names}:kind="independent_binary_dimension"
        elif all(len(x)<=1 for x in r) and set().union(*r)==set(names):
            kind="exclusive_optional_dimension" if frozenset() in r else "exclusive_required_dimension"
        else:kind="correlated_dimension_unproved_pragma"
        out[kind]+=1
    out["passes_with_correlated_dimension"]+=int(bool(out["correlated_dimension_unproved_pragma"]))
    return out

def indices(meta):
    a=meta.get("m_KeywordIndices")
    need(type(a) is list and all(type(i) is int and i>=0 for i in a) and len(a)==len(set(a))
         and not meta.get("m_GlobalKeywordIndices") and not meta.get("m_LocalKeywordIndices"),"source_keyword_indices")
    return frozenset(a)
def param_identity(parsed,table,key,cache):
    si,pi,stage,bucket,ordinal=key
    p=parsed["m_SubShaders"][si]["m_Passes"][pi]["progVertex" if stage==1 else "progFragment"]
    idx=abi.parameter_index(p,bucket,ordinal,table)
    if idx not in cache:cache[idx]=hashlib.sha256(table[idx][1]).digest()
    return cache[idx]

def projection_state(orphan,candidates,metadata,program,parameter,compatible):
    """Count nearest one-bit strict subsets, with no invented associations."""
    om=metadata(orphan);ok=indices(om)
    same_scope=[]
    for v,f in candidates:
        vm=metadata(v)
        if v[:2]==orphan[:2] and v[3]==orphan[3] and vm.get("m_ShaderHardwareTier")==om.get("m_ShaderHardwareTier"):
            same_scope.append((v,f))
    nearest=[(v,f) for v,f in same_scope if indices(metadata(v))<ok and len(ok-indices(metadata(v)))==1]
    good=[(v,f) for v,f in nearest if compatible(orphan,f)]
    exact_vs=[(v,f) for v,f in good if program(v)==program(orphan) and parameter(v)==parameter(orphan)]
    out=Counter(one_bit_subset_candidates=len(nearest),signature_compatible_candidates=len(good),exact_vertex_code_and_parameter_candidates=len(exact_vs))
    for label,values in (("one_bit",nearest),("compatible",good),("exact_vertex",exact_vs)):
        out[label+("_none" if not values else "_unique" if len(values)==1 else "_multiple")]+=1
    # Identical fragment bytes alone are insufficient: include its own
    # parameter record, source pass/bucket/tier. No output chosen here.
    distinct={(program(f),parameter(f)) for v,f in good}
    out["compatible_fragment_code_parameter_groups"]+=len(distinct)
    out["compatible_fragment_identity_unique"]+=int(len(distinct)==1)
    out["unique_exact_vertex_projection"]+=int(len(exact_vs)==1)
    return out

def actual(a,out):
    p=json.loads((BASE/"direct-array-combined-pin-actual-47374904650.json").read_text())
    need(p["actual_run"]==47374904650 and p["conclusion"]=="success" and p["observed"]["all_binary_pairs_verified"] is True,"prior_source_cohort")
    known=zip2.manifest(a.zip2);names=["Raft_Data/"+n for n in direct.OWNERS]
    out["phase"]="source_acquisition"
    with tempfile.TemporaryDirectory(prefix="gt-array-keyword-structure-private-",dir=a.out.parent) as tmp:
        root=Path(tmp)/"source";acq=zip2.stage(a.zip2,root,names,byte_budget=zip2.MAX_BYTES)
        need(acq["files_selected"]==82 and acq["original_bytes_verified"]==819595355,"source_acquisition")
        out["phase"]="source_keyword_relations";cohort,codes=abi.load_cohort(root,known)
        paired=Counter();all_vertex=Counter();orphan_stats=Counter();flags=Counter();passes=Counter();scope=Counter()
        for _,(parsed,table,rows,pairs,consumers,npass,nsub) in sorted(cohort.items()):
            pairlist,orphans,passrows=abi.layout_records(parsed,rows,pairs)
            packet,_=keyword_routes(parsed,pairlist,orphans,passrows)
            routes=candidate.exact_route_pairs(parsed,rows,pairs,packet)
            # Full original packet already verifies pair and orphan keyword
            # identities. Rejoin exact source occurrence keys independently.
            used={k for pair in pairs for k in pair}
            orphan_keys=[k for k in rows if k not in used]
            need(len(orphan_keys)==len(orphans) and all(k[2]==1 for k in orphan_keys),"orphan_population")
            metadata=lambda k:json.loads(rows[k][0])
            program=lambda k:rows[k][2]
            cache={}
            parameter=lambda k:param_identity(parsed,table,k,cache)
            def compatible(v,f):
                try:verify_varyings(codes[program(v)],codes[program(f)]);return True
                except ValueError:return False
            for row in packet:
                coord=(row["subshader"],row["pass"]);group=routes[coord]
                keys=[frozenset(r["enabled"]) for r in row["routes"]]
                missing=[frozenset(x) for x in row["unmatched_vertex_keywords"]]
                need(len(group)==len(keys) and not set(keys)&set(missing),"packet_scope")
                paired.update(relation_census(keys));all_vertex.update(relation_census(keys+missing))
                flags.update(x["serialized_flag"] for x in row["keyword_universe"])
                passes["passes_with_orphans" if missing else "passes_without_orphans"]+=1
                scope.update(passes=1,paired_routes=len(keys),unpaired_vertex=len(missing))
                os=[k for k in orphan_keys if k[:2]==coord]
                need(len(os)==len(missing),"orphan_pass_scope")
                for orphan in os:orphan_stats.update(projection_state(orphan,group,metadata,program,parameter,compatible))
            scope.update(shaders=1,weighted_slots=consumers)
        need(scope=={"shaders":5,"passes":20,"paired_routes":401,"unpaired_vertex":72,"weighted_slots":28}
             and sum(orphan_stats[k] for k in ("one_bit_none","one_bit_unique","one_bit_multiple"))==72,"source_scope")
        out.update(source_scope=dict(scope),paired_relation_counts=dict(paired),full_vertex_relation_counts=dict(all_vertex),
                   source_keyword_flag_byte_counts=dict(flags),pass_orphan_counts=dict(passes),orphan_projection_counts=dict(orphan_stats))
        out["phase"]="source_rehash";need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_unchanged")
        out["source_unchanged"]=True
    out.update(status=PASS,phase="complete",private_cleanup=True)

class Controls(unittest.TestCase):
    def keys(self,*rows):return [frozenset(x) for x in rows]
    def test_independent(self):
        c=relation_census(self.keys("", "A","B","AB"))
        self.assertEqual(c["independent_binary_dimension"],2)
    def test_exclusive_optional(self):
        c=relation_census(self.keys("", "A","B"))
        self.assertEqual(c["exclusive_optional_dimension"],1)
    def test_exclusive_required(self):
        c=relation_census(self.keys("A","B"))
        self.assertEqual(c["exclusive_required_dimension"],1)
    def test_correlated(self):
        c=relation_census(self.keys("", "AB"))
        self.assertEqual(c["correlated_dimension_unproved_pragma"],1)
    def test_fixed_and_optional(self):
        c=relation_census(self.keys("A","AB"))
        self.assertEqual(c["fixed_keywords"],1);self.assertEqual(c["independent_binary_dimension"],1)
    def test_product(self):
        c=relation_census(self.keys("", "A","B","C","AC","BC"))
        self.assertEqual(c["independent_binary_dimension"],1);self.assertEqual(c["exclusive_optional_dimension"],1)
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"relation_population"):relation_census(self.keys("A","A"))
    def test_projection(self):
        o=(0,0,1,None,3);v=(0,0,1,None,1);f=(0,0,0,None,2)
        meta={o:{"m_KeywordIndices":[1,2]},v:{"m_KeywordIndices":[1]},f:{"m_KeywordIndices":[1]}}
        c=projection_state(o,[(v,f)],meta.__getitem__,lambda k:0,lambda k:0,lambda v,f:True)
        self.assertEqual(c["unique_exact_vertex_projection"],1)
    def test_projection_no_invention(self):
        o=(0,0,1,None,3);v=(0,0,1,None,1);f=(0,0,0,None,2)
        meta={o:{"m_KeywordIndices":[1,2]},v:{"m_KeywordIndices":[1]},f:{"m_KeywordIndices":[1]}}
        c=projection_state(o,[(v,f)],meta.__getitem__,lambda k:k,lambda k:k,lambda v,f:False)
        self.assertEqual(c["one_bit_unique"],1);self.assertEqual(c["compatible_none"],1)
def main():
    p=argparse.ArgumentParser();p.add_argument("--zip2",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE_ORIGINAL_ARRAY_KEYWORD_STRUCTURE",phase="start",source_keyword_names_exported=False,
             original_payload_exported=False,original_runtime_keyword_selection_verified=False,orphan_route_synthesized=False,
             pragma_grouping_verified=False,keyword_scope_verified=False,unity=False,production=False,device=False,XAPK=False)
    try:
        with (a.out.parent/"gt-array-keyword-structure-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):actual(a,out)
    except Exception:out["rejection"]="private_contract_unproven"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_DIRECT_ARRAY_KEYWORD_STRUCTURE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==PASS else 2
if __name__=="__main__":raise SystemExit(main())
