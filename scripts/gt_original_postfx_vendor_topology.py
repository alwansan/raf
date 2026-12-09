"""Original PC Shader48 vs authenticated public PostFX v1 pass topology.
Exact names are only a candidate join, not original program identity.
No private identifiers, shader source/bytecode, or raw asset data published.
"""
import argparse,contextlib,io,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts.a12_probe_original_blur_passes import SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS
from scripts.gt_zip2_payloads import manifest,fingerprint,safe
from scripts.restore_postfx_shaders import sources,download
from scripts.b49_shaderlab_pass_contract import pass_coverage,mask_quoted_strings

CATS=("original_name_absent","original_name_ambiguous","vendor_structure_unadmitted",
      "original_structure_unadmitted","subshader_pass_counts_differ","exact_ordered_pass_counts_only")
def need(ok,code):
    if not ok:raise ValueError(code)

def original_counts(tree):
    if type(tree) is not dict:return None
    p=tree.get("m_ParsedForm")
    if type(p) is not dict:return None
    subs=p.get("m_SubShaders")
    if type(subs) is not list or not 0<len(subs)<=128:return None
    out=[]
    for s in subs:
        if type(s) is not dict:return None
        ps=s.get("m_Passes")
        if type(ps) is not list or not 0<len(ps)<=128:return None
        if any(type(x) is not dict or type(x.get("m_Type")) is not int or x["m_Type"]!=0 for x in ps):return None
        out.append(len(ps))
    return out

def vendor_counts(text):
    if type(text) is not str or not 0<len(text)<=128*1024:return None
    # Do not claim equivalence if external UsePass or GrabPass is present.
    if re.search(r"\b(?:UsePass|GrabPass)\b",mask_quoted_strings(text)):return None
    p=pass_coverage(text)
    if not p["all_subshaders_programmed"]:return None
    counts=p["subshader_pass_counts"]
    return counts if 0<len(counts)<=128 and all(0<x<=128 for x in counts) else None

def compare(vendors,original):
    c=Counter();matched=0
    for name,text in vendors.items():
        candidates=original.get(name,[])
        if not candidates:kind=0
        elif len(candidates)!=1:kind=1
        else:
            matched+=1
            a=vendor_counts(text);b=original_counts(candidates[0])
            kind=2 if a is None else 3 if b is None else 4 if a!=b else 5
        c[kind]+=1
    need(sum(c.values())==len(vendors) and matched==sum(c[x] for x in range(2,6)),"partition")
    return dict(category_columns=list(CATS),category_counts=[c[k] for k in range(6)],
                vendor_shader_count=len(vendors),unique_exact_name_candidates=matched,
                exact_ordered_subshader_pass_count_matches=c[5],
                original_program_identity_verified=False,original_pass_name_order_verified=False,
                runtime_subshader_selection_verified=False,original_export_verified=False,
                unity=False,production=False,device=False,XAPK=False)

def run(a):
    import UnityPy
    records=manifest(a.zip2);pins={};original=defaultdict(list);n=0;unreadable=0
    for name,pin in SHADER_OWNERS.items():
        key="Raft_Data/"+name;p=a.source/name;safe(p)
        need(key in records and records[key][1:]==pin and fingerprint(p)==pin,"original_pin")
        pins[p]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p));objs=env.file.objects
            for obj in objs.values():
                if obj.type.name!="Shader":continue
                n+=1;need(n<=ORIGINAL_SHADER_OBJECTS,"source_population")
                try:t=obj.read_typetree(check_read=True)
                except Exception:unreadable+=1;continue
                pf=t.get("m_ParsedForm") if type(t) is dict else None
                name=pf.get("m_Name") if type(pf) is dict else None
                if type(name) is not str or not 0<len(name)<=1024 or any(c in name for c in "\0\r\n"):
                    unreadable+=1;continue
                original[name].append(t)
            del env
        need(fingerprint(p)==pin,"original_rehash")
    need(n==ORIGINAL_SHADER_OBJECTS and n==sum(len(x) for x in original.values())+unreadable,"population_partition")
    vendor,includes,_=sources(json.loads(a.vendor_manifest.read_text(encoding="utf-8")),download)
    need(len(vendor)==len(includes)==14,"vendor_population")
    q=compare(vendor,original)
    # Unreadable objects can hide duplicate exact names, so any nonzero
    # unreadable population makes the name-based comparison inadmissible.
    need(unreadable==0,"unreadable_original_shader_name")
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"original_rehash")
    q.update(status="OBSERVED_ORIGINAL_POSTFX_VENDOR_TOPOLOGY",original_shader_objects=n,
             unreadable_original_shader_names=unreadable,original_owners_rehashed=len(pins),
             original_owner_bytes=sum(x[0] for x in pins.values()),vendor_blob_hashes_verified=True,
             vendor_include_count=len(includes),source_rehashed=True)
    return q

class Controls(unittest.TestCase):
    def vendor(self,groups):
        return 'Shader "fixture" {'+"".join("SubShader {"+"".join("Pass { CGPROGRAM\n #pragma vertex vert\n ENDCG }" for _ in range(x))+"}" for x in groups)+"}"
    def original(self,groups,typ=0):
        return {"m_ParsedForm":{"m_Name":"fixture","m_SubShaders":[{"m_Passes":[{"m_Type":typ} for _ in range(n)]} for n in groups]}}
    def test_exact(self):self.assertEqual(compare({"fixture":self.vendor([2,1])},{"fixture":[self.original([2,1])]})["category_counts"],[0,0,0,0,0,1])
    def test_wrong_order(self):self.assertEqual(compare({"fixture":self.vendor([1,2])},{"fixture":[self.original([2,1])]})["category_counts"],[0,0,0,0,1,0])
    def test_no_name(self):self.assertEqual(compare({"fixture":self.vendor([1])},{"Fixture":[self.original([1])]})["category_counts"],[1,0,0,0,0,0])
    def test_ambiguous(self):self.assertEqual(compare({"fixture":self.vendor([1])},{"fixture":[self.original([1]),self.original([1])]})["category_counts"],[0,1,0,0,0,0])
    def test_unprogrammed(self):self.assertIsNone(vendor_counts('Shader "fixture" { SubShader { Pass {} } }'))
    def test_usepass(self):self.assertIsNone(vendor_counts(self.vendor([1]).replace("SubShader {",'SubShader { UsePass "Other/X" ')))
    def test_grabpass(self):self.assertIsNone(vendor_counts(self.vendor([1]).replace("SubShader {","SubShader { GrabPass {} ")))
    def test_comment_ignored(self):self.assertEqual(vendor_counts(self.vendor([1])+" // UsePass"),[1])
    def test_nonstandard_original(self):self.assertIsNone(original_counts(self.original([1],1)))
    def test_bool_type_rejected(self):self.assertIsNone(original_counts(self.original([1],False)))
    def test_zero_pass_original(self):self.assertIsNone(original_counts(self.original([0])))
    def test_no_identity_claim(self):self.assertFalse(compare({"fixture":self.vendor([1])},{"fixture":[self.original([1])]})["original_program_identity_verified"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","vendor-manifest","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_ORIGINAL_POSTFX_VENDOR_TOPOLOGY_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        need(all(getattr(a,k) is not None for k in ("source","zip2","vendor_manifest","output")),"args")
        for v in (a.source,a.zip2,a.vendor_manifest,a.output):safe(v)
        need(not a.output.exists() and not a.output.is_relative_to(a.source) and not a.output.is_relative_to(a.zip2),"scope")
        q=run(a)
        with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
        print("GT_ORIGINAL_POSTFX_VENDOR_TOPOLOGY "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        allow={"args","scope","original_pin","original_rehash","source_population","population_partition","vendor_population","unreadable_original_shader_name","partition"}
        code=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allow else type(e).__name__
        print("GT_ORIGINAL_POSTFX_VENDOR_TOPOLOGY_INCONCLUSIVE="+code);return 2
if __name__=="__main__":raise SystemExit(main())
