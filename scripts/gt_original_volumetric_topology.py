"""Original volumetric Shader48 versus verified vendor AND derived compatibility candidate.
Never call the added half-resolution pass original merely because counts agree.
Private original names, identifiers and shader payloads remain in runner only.
"""
import argparse,contextlib,io,json,unittest
from collections import defaultdict
from pathlib import Path
from scripts.gt_original_postfx_vendor_topology import (
    need,compare,original_counts,vendor_counts,manifest,fingerprint,safe,
    SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,CATS,
)
from scripts.gt_original_postfx_vendor_pass_states import (
    compare_states,scopes,explicit_name,orig_name,name_kind,effective,orig_value,state_kind,STATE,
)
from scripts.restore_volumetric_shaders import EXPECTED,sources,download,combined_half_pass

NAMES=tuple(name for name,_ in EXPECTED.values())
FLAGS=dict(original_program_identity_verified=False,original_extra_pass_program_verified=False,
           runtime_subshader_selection_verified=False,original_export_verified=False,
           original_identifiers_exported=False,original_payload_exported=False,
           unity=False,production=False,device=False,XAPK=False)

def matched(vendor,original,name):
    q=compare({name:vendor},{name:original.get(name,[])})
    return q["category_counts"].index(1)

def summarize(raw,derived,original):
    need(set(raw)==set(derived)==set(NAMES),"vendor_population")
    need(all(raw[n]==derived[n] for n in NAMES[1:]),"unexpected_candidate_delta")
    need(derived[NAMES[0]]==combined_half_pass(raw[NAMES[0]],raw[NAMES[1]]),"unexpected_candidate_delta")
    rows=[]
    for n in NAMES:
        a,b=raw[n],derived[n]
        hits=original.get(n,[])
        u,d=matched(a,original,n),matched(b,original,n)
        oc=original_counts(hits[0]) if len(hits)==1 else None
        uc,dc=vendor_counts(a),vendor_counts(b)
        row=dict(upstream_topology_category=u,candidate_topology_category=d,
                 original_subshader_pass_counts=oc,upstream_subshader_pass_counts=uc,
                 candidate_subshader_pass_counts=dc,
                 candidate_pass_states=compare_states({n:b},{n:hits}) if d==5 else None,
                 candidate_is_derived_compatibility=n==NAMES[0],
                 extra_pass_ordinal_state=None)
        if n==NAMES[0] and d==5 and oc==[13] and uc==[12] and dc==[13]:
            # Only ordinal state of the extra candidate, never semantic parity.
            try:
                groups=scopes(b);need(len(groups)==1 and len(groups[0][1])==13,"scope")
                sub,passes=groups[0]
                st=hits[0]["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][12].get("m_State")
                row["extra_pass_ordinal_state"]=dict(
                    name_category=name_kind(explicit_name(passes[12]),orig_name(st)),
                    state_categories=[state_kind(effective(sub,passes[12],cmd,vals)[0],
                        orig_value(st,key,vals)) for cmd,key,vals in STATE],
                    ordinal_only=True)
            except ValueError:
                pass
        rows.append(row)
    return dict(status="OBSERVED_ORIGINAL_VOLUMETRIC_VENDOR_AND_DERIVED_TOPOLOGY",
                public_candidate_names=list(NAMES),category_columns=list(CATS),rows=rows,
                vendor_shader_count=3,extra_pass_authored_not_vendor=True,
                extra_pass_ordinal_index=12,**FLAGS)

def run(a):
    import UnityPy
    records=manifest(a.zip2);pins={};original=defaultdict(list);n=0;unreadable=0
    for name,pin in SHADER_OWNERS.items():
        key="Raft_Data/"+name;p=a.source/name;safe(p)
        need(key in records and records[key][1:]==pin and fingerprint(p)==pin,"original_pin")
        pins[p]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p))
            for obj in env.file.objects.values():
                if obj.type.name!="Shader":continue
                n+=1;need(n<=ORIGINAL_SHADER_OBJECTS,"source_population")
                try:t=obj.read_typetree(check_read=True)
                except Exception:unreadable+=1;continue
                pf=t.get("m_ParsedForm") if type(t) is dict else None
                name=pf.get("m_Name") if type(pf) is dict else None
                if type(name) is not str or not 0<len(name)<=1024 or any(c in name for c in "\0\r\n"):
                    unreadable+=1;continue
                # Count every readable identity; retain private trees only for
                # the three exact known public candidates.
                if name in NAMES:original[name].append(t)
            del env
        need(fingerprint(p)==pin,"original_rehash")
    need(n==ORIGINAL_SHADER_OBJECTS and unreadable==0,"original_population")
    captured={}
    def read(path):
        value=download(path);captured[path]=value;return value
    derived,notice=sources(json.loads(a.vendor_manifest.read_text(encoding="utf-8")),read)
    need(set(captured)==set(EXPECTED)|{"LICENSE"} and notice==captured["LICENSE"],"vendor_population")
    raw={name:captured[path].decode("utf-8-sig") for path,(name,_) in EXPECTED.items()}
    result=summarize(raw,derived,original)
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"original_rehash")
    result.update(original_shader_objects=n,unreadable_original_shader_names=unreadable,
                  original_owners_rehashed=len(pins),original_owner_bytes=sum(x[0] for x in pins.values()),
                  vendor_blob_hashes_verified=True,source_rehashed=True)
    return result

class Controls(unittest.TestCase):
    # Exercise actual candidate composition with a bounded source-free fixture.
    def shader(self,name,n):
        text='Shader "'+name+'" { SubShader {\n'
        text+='CGINCLUDE\n// v2fUpsample BilateralUpsample sampler_HalfResColor sampler_HalfResDepthBuffer\nENDCG\n'
        text+=''.join('Pass { CGPROGRAM\n#pragma vertex vert\n#pragma fragment frag\n// source *= main.w; source.xyz += main.xyz;\nENDCG }\n' for _ in range(n))
        return text+'}\n}\n'
    def original(self,n):
        return {"m_ParsedForm":{"m_SubShaders":[{"m_Passes":[{"m_Type":0,"m_State":{"m_Name":""}} for _ in range(n)]}]}}
    def fixture(self):
        raw={name:self.shader(name,n) for name,n in EXPECTED.values()}
        d=dict(raw);d[NAMES[0]]=combined_half_pass(raw[NAMES[0]],raw[NAMES[1]])
        return raw,d,{n:[self.original(k)] for n,k in zip(NAMES,(13,1,5))}
    def test_extension_topology_distinct(self):
        a,b,c=self.fixture();q=summarize(a,b,c)
        self.assertEqual([r["upstream_topology_category"] for r in q["rows"]],[4,5,5])
        self.assertEqual([r["candidate_topology_category"] for r in q["rows"]],[5,5,5])
        self.assertIsNotNone(q["rows"][0]["extra_pass_ordinal_state"])
    def test_upstream_only(self):
        a,b,c=self.fixture();c[NAMES[0]]=[self.original(12)]
        q=summarize(a,b,c)["rows"][0]
        self.assertEqual((q["upstream_topology_category"],q["candidate_topology_category"]),(5,4))
        self.assertIsNone(q["candidate_pass_states"]);self.assertIsNone(q["extra_pass_ordinal_state"])
    def test_name_absent(self):
        a,b,c=self.fixture();del c[NAMES[1]]
        q=summarize(a,b,c)["rows"][1];self.assertEqual(q["candidate_topology_category"],0)
    def test_duplicate_name(self):
        a,b,c=self.fixture();c[NAMES[2]].append(self.original(5))
        self.assertEqual(summarize(a,b,c)["rows"][2]["candidate_topology_category"],1)
    def test_original_unadmitted(self):
        a,b,c=self.fixture();c[NAMES[0]][0]["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]["m_Type"]=2
        self.assertEqual(summarize(a,b,c)["rows"][0]["candidate_topology_category"],3)
    def test_candidate_changed(self):
        a,b,c=self.fixture();b[NAMES[0]]+="\n"
        with self.assertRaisesRegex(ValueError,"unexpected_candidate_delta"):summarize(a,b,c)
    def test_other_program_changed(self):
        a,b,c=self.fixture();b[NAMES[1]]+="\n"
        with self.assertRaisesRegex(ValueError,"unexpected_candidate_delta"):summarize(a,b,c)
    def test_scope(self):
        a,b,c=self.fixture();q=summarize(a,b,c)
        self.assertTrue(all(q[k] is False for k in FLAGS));self.assertTrue(q["extra_pass_authored_not_vendor"])
    def test_private_identifier_not_exposed(self):
        a,b,c=self.fixture();c[NAMES[0]][0]["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]["m_State"]["m_Name"]="private_test"
        self.assertNotIn("private_test",json.dumps(summarize(a,b,c)))
    def test_ordinal_only(self):
        a,b,c=self.fixture();q=summarize(a,b,c)["rows"][0]["extra_pass_ordinal_state"]
        self.assertTrue(q["ordinal_only"]);self.assertEqual(len(q["state_categories"]),5)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","vendor-manifest","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_ORIGINAL_VOLUMETRIC_TOPOLOGY_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        need(all(getattr(a,k) is not None for k in ("source","zip2","vendor_manifest","output")),"args")
        for p in (a.source,a.zip2,a.vendor_manifest,a.output):safe(p)
        need(not a.output.exists() and not a.output.is_relative_to(a.source) and not a.output.is_relative_to(a.zip2),"scope")
        q=run(a)
        with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
        print("GT_ORIGINAL_VOLUMETRIC_TOPOLOGY "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        allow={"args","scope","original_pin","original_rehash","source_population","original_population","vendor_population","unexpected_candidate_delta"}
        code=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allow else type(e).__name__
        print("GT_ORIGINAL_VOLUMETRIC_TOPOLOGY_INCONCLUSIVE="+code);return 2
if __name__=="__main__":raise SystemExit(main())
