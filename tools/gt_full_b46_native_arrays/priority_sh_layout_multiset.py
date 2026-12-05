"""Diagnostic-only descriptor-independent Uniform block layout multiset.
Rekey only temporary disassembly text, never binaries, shader source or runtime
descriptors. Immutable strict parser continues to reject real collisions.
"""
import collections,re,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import priority_sh_structural_layout_actual as legacy
import priority_sh_structural_layout_rejection_diagnostic as rejection
import priority_sh_descriptor_collision as collision
import priority_sh_structural_layout_compiler_canary as strict
import priority_sh_structural_layout_controls as layout

PRIOR="priority-sh-descriptor-collision-actual-47579239429.json"
need=legacy.need
ROOT=re.compile(r"\s*(%[0-9]+)\s+=\s+OpVariable\s+%[0-9]+\s+Uniform\s*")
BIND=re.compile(r"\s*OpDecorate\s+(%[0-9]+)\s+Binding\s+([0-9]+)[ \t]*")

def temporary_keys(text):
    q=collision.census(text)
    lines=text.splitlines()
    roots=[m[1] for line in lines if (m:=ROOT.fullmatch(line))]
    need(len(roots)==len(set(roots))==q["uniform_roots"],"multiset_roots")
    keys={r:i for i,r in enumerate(sorted(roots,key=lambda x:int(x[1:])))}
    edits={};seen=set();out=list(lines)
    for j,line in enumerate(lines):
        m=BIND.fullmatch(line)
        if m is None or m[1] not in keys:continue
        need(m[1] not in seen,"multiset_duplicate_binding")
        seen.add(m[1]);v=str(keys[m[1]])
        out[j]=line[:m.start(2)]+v+line[m.end(2):]
        edits[j]=(m.start(2),v,m[2])
    need(seen==set(keys),"multiset_missing_binding")
    # Exact line-by-line reverse, including all instructions and all other annotations.
    inverse=list(out)
    for j,(start,new,old) in edits.items():
        need(out[j][start:start+len(new)]==new,"multiset_edit")
        inverse[j]=out[j][:start]+old+out[j][start+len(new):]
    need(inverse==lines,"multiset_reverse")
    modified="\n".join(out)+"\n"
    z=collision.census(modified)
    need(z["uniform_roots"]==q["uniform_roots"] and z["named_sh_roots"]==q["named_sh_roots"] and z["collision_groups"]==0,"multiset_rekey_population")
    return modified,q

def fingerprints(text):
    modified,c=temporary_keys(text)
    strict.strict_preflight(modified)
    data=layout.parse(modified)
    need(len(data)==c["uniform_roots"],"multiset_fingerprint_population")
    values=list(data.values())
    # In the already collision-free case, the immutable parser must agree
    # with the scratch-key parser for the entire multiset, including names.
    if c["collision_groups"]==0:
        need(collections.Counter(values)==collections.Counter(layout.parse(text).values()),"multiset_noncollision_drift")
    return values

def compare_layouts(named,anonymous,*,same_scope):
    need(same_scope is True,"scope_not_authenticated")
    a,b=fingerprints(named),fingerprints(anonymous)
    left=collections.defaultdict(list);right=collections.defaultdict(list)
    for fp,names in a:left[fp].append(names)
    for fp,names in b:right[fp].append(names)
    out=dict(named_uniform_roots=len(a),anonymous_uniform_roots=len(b),unique_layout_candidates=0,
        ambiguous_layout_groups=0,ambiguous_named_roots=0,ambiguous_anonymous_roots=0,
        unmatched_named_roots=0,unmatched_anonymous_roots=0,unique_named_sh_member_candidates=0,
        named_sh_member_occurrences=sum(n in layout.SH for _,names in a for n in names),
        descriptor_identity_compared=False,semantic_identity_verified=False,runtime_binding_verified=False)
    for fp in left.keys()|right.keys():
        l,r=left[fp],right[fp]
        if not l or not r:
            out["unmatched_named_roots"]+=len(l);out["unmatched_anonymous_roots"]+=len(r);continue
        if len(l)!=1 or len(r)!=1:
            out["ambiguous_layout_groups"]+=1;out["ambiguous_named_roots"]+=len(l);out["ambiguous_anonymous_roots"]+=len(r);continue
        out["unique_layout_candidates"]+=1
        counts=collections.Counter(l[0])
        out["unique_named_sh_member_candidates"]+=sum(n in layout.SH and counts[n]==1 and (not d or n==d) for n,d in zip(l[0],r[0]))
    need(out["unique_layout_candidates"]+out["ambiguous_named_roots"]+out["unmatched_named_roots"]==len(a),"multiset_left_partition")
    need(out["unique_layout_candidates"]+out["ambiguous_anonymous_roots"]+out["unmatched_anonymous_roots"]==len(b),"multiset_right_partition")
    return out

def compare(named,anonymous):
    old=collision.compare(named,anonymous)
    try:
        q=compare_layouts(named,anonymous,same_scope=True)
        diagnostic=dict(state="temporary_key_full_layout_candidates",reason="none",counts=q)
    except ValueError as e:
        diagnostic=dict(state="unsupported_or_incomplete",reason=rejection.fixed_reason(e),counts=None)
    return dict(**old,descriptor_independent_diagnostic=diagnostic)

def prior():
    p=legacy.read(legacy.BASE/PRIOR);q=p["observed"]
    need(p["run"]==47579239429 and p["conclusion"]=="success" and p["new_controls_passed"]==10,"multiset_prior")
    need(q["admitted_layout_stages"]==0 and q["collision_stage_pairs"]==8 and q["full_prior_interface_routes_reproduced"]==16 and q["source_unchanged"] is True,"multiset_prior_counts")
    need(len(q["stage_reports"])==8 and all(r["candidate_counts"] is None and r["cpu_descriptor_census"]["collision_groups"]==1 and r["unity_descriptor_census"]["collision_groups"]==0 for r in q["stage_reports"]),"multiset_prior_partition")
    return q

def actual(a,out):
    q=prior()
    with patch.object(legacy,"compare_pair",compare):rejection.original_actual(a,out)
    rows=out["stage_reports"];old={(r["arm"],r["mask"],r["stage"]):r for r in q["stage_reports"]}
    need(len(rows)==len(old)==8,"multiset_actual_population")
    for r in rows:
        need({k:v for k,v in r.items() if k!="descriptor_independent_diagnostic"}==old[r["arm"],r["mask"],r["stage"]],"multiset_prior_replay")
        d=r["descriptor_independent_diagnostic"]["counts"]
        if d is not None:
            need(d["named_uniform_roots"]==r["cpu_descriptor_census"]["uniform_roots"] and d["anonymous_uniform_roots"]==r["unity_descriptor_census"]["uniform_roots"],"multiset_actual_root_population")
    need(out["admitted_layout_stages"]==0 and out["unsupported_layout_stages"]==8,"multiset_strict_no_admission")
    out.update(status="OBSERVED_AUTHENTICATED_SH_DESCRIPTOR_INDEPENDENT_LAYOUT_CANDIDATES",
        prior_collision_reproduced=True,full_layout_gate_unchanged=True,
        diagnostic_only=True,temporary_disassembly_keys_only=True,
        diagnostic_candidate_stage_pairs=sum(r["descriptor_independent_diagnostic"]["counts"] is not None for r in rows))

class Controls(unittest.TestCase):
    def pair(self,a,b):return compare_layouts(a,b,same_scope=True)
    def test_collision_distinct(self):
        a=layout.FIX+collision.DISTINCT;b=layout.stripped(a).replace("OpDecorate %13 Binding 2","OpDecorate %13 Binding 3")
        q=self.pair(a,b);self.assertEqual((q["unique_layout_candidates"],q["unique_named_sh_member_candidates"]),(2,1))
    def test_duplicate_fingerprint_ambiguous(self):
        a=layout.FIX+collision.EXTRA;q=self.pair(a,layout.stripped(a).replace("OpDecorate %13 Binding 2","OpDecorate %13 Binding 3"))
        self.assertEqual((q["unique_layout_candidates"],q["ambiguous_layout_groups"],q["ambiguous_named_roots"],q["ambiguous_anonymous_roots"]),(0,1,2,2))
    def test_offset_difference(self):
        q=self.pair(layout.FIX,layout.stripped(layout.FIX).replace("Offset 16","Offset 32"))
        self.assertEqual((q["unmatched_named_roots"],q["unmatched_anonymous_roots"],q["unique_layout_candidates"]),(1,1,0))
    def test_unrelated_annotations_preserved(self):
        a=layout.FIX+collision.DISTINCT+"OpDecorate %98 Binding 2\n%99 = OpLoad %1 %98\n"
        modified,c=temporary_keys(a)
        self.assertIn("OpDecorate %98 Binding 2\n%99 = OpLoad %1 %98\n",modified)
        self.assertEqual(c["uniform_roots"],2)
    def test_binding_renumber_no_identity_claim(self):
        q=self.pair(layout.FIX,layout.stripped(layout.FIX).replace("Binding 2","Binding 99"))
        self.assertEqual(q["unique_layout_candidates"],1)
        self.assertFalse(q["descriptor_identity_compared"] or q["semantic_identity_verified"] or q["runtime_binding_verified"])
    def test_missing_descriptor(self):
        with self.assertRaises(ValueError):fingerprints(layout.FIX.replace("OpDecorate %12 Binding 2\n",""))
    def test_duplicate_annotation(self):
        with self.assertRaises(ValueError):fingerprints(layout.FIX+"OpDecorate %12 Binding 2\n")
    def test_missing_offset_not_hidden(self):
        with self.assertRaisesRegex(ValueError,"member_offset"):fingerprints(layout.FIX.replace("OpMemberDecorate %10 1 Offset 16\n","")+collision.DISTINCT)
    def test_unknown_annotation_rejected(self):
        with self.assertRaises(ValueError):fingerprints(layout.FIX+"OpDecorate %10 CPacked\n")
    def test_conflicting_member_name(self):
        q=self.pair(layout.FIX,layout.FIX.replace('"unity_SHAr"','"conflicting"'))
        self.assertEqual(q["unique_named_sh_member_candidates"],0)
    def test_unauthenticated(self):
        with self.assertRaises(ValueError):compare_layouts(layout.FIX,layout.FIX,same_scope=False)
    def test_strict_gate_unchanged(self):
        a=layout.FIX+collision.DISTINCT;b=layout.stripped(a).replace("OpDecorate %13 Binding 2","OpDecorate %13 Binding 3")
        q=compare(a,b)
        self.assertIsNone(q["candidate_counts"]);self.assertEqual(q["descriptor_independent_diagnostic"]["counts"]["unique_layout_candidates"],2)
    def test_prior(self):self.assertEqual(len(prior()["stage_reports"]),8)

class CompilerControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory(prefix="authored-sh-multiset-");cls.addClassCleanup(tmp.cleanup)
        root=Path(tmp.name)
        source="""#version 450
layout(std140,set=0,binding=2) uniform A { vec4 unity_SHAr; float extra; } a;
layout(std140,set=0,binding=3) uniform B { vec2 payload; } b;
layout(location=0) out vec4 result;
void main(){result=a.unity_SHAr+vec4(a.extra)+vec4(b.payload,0.0,0.0);}
"""
        cls.named,cls.anonymous=strict.compile_pair(root,"distinct",source)
        cls.duplicate,cls.duplicate_anon=strict.compile_pair(root,"duplicate",strict.source(duplicate=True))
    def test_real_noncollision_multiset(self):
        q=compare_layouts(self.named,self.anonymous,same_scope=True)
        self.assertEqual((q["unique_layout_candidates"],q["unique_named_sh_member_candidates"]),(2,1))
    def test_real_compiled_scratch_collision(self):
        # Only a synthetic disassembly fixture is aliased; never a binary.
        a,n=re.subn(r"(?m)^(\s*OpDecorate %\d+ Binding )3\s*$",r"\g<1>2",self.named)
        self.assertEqual(n,1)
        self.assertEqual(collision.census(a)["collision_groups"],1)
        q=compare(a,self.anonymous)
        self.assertIsNone(q["candidate_counts"])
        self.assertEqual(q["descriptor_independent_diagnostic"]["counts"],compare_layouts(self.named,self.anonymous,same_scope=True))
    def test_real_duplicate_layout(self):
        q=compare_layouts(self.duplicate,self.duplicate_anon,same_scope=True)
        self.assertEqual((q["unique_layout_candidates"],q["ambiguous_layout_groups"],q["ambiguous_named_roots"],q["ambiguous_anonymous_roots"]),(0,1,2,2))

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1] in {"selftest","compiler-selftest"}:
        cls=Controls if sys.argv[1]=="selftest" else CompilerControls
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
        if r.wasSuccessful():print("GT_SH_LAYOUT_MULTISET_"+("FIXTURE" if cls is Controls else "COMPILER")+"_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    prior()
    legacy.actual=actual
    raise SystemExit(legacy.main())
