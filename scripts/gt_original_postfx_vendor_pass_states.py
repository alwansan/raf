"""Compare original and official vendor pass names and explicit state only."""
import argparse,contextlib,io,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts.gt_original_postfx_vendor_topology import (
    need,compare as topology,original_counts,vendor_counts,manifest,fingerprint,safe,
    SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,sources,download,
)
from scripts.b49_shaderlab_pass_contract import remove_comments,mask_quoted_strings,SHADER_OPEN,TAG_OPEN
from scripts.w1_depth_shaderlab import property_name,val,COMPARE
STATE=(("ZWrite","zWrite",{0:"Off",1:"On"}),("ZTest","zTest",{k:v for k,v in COMPARE.items() if k!=0}),
       ("Cull","culling",{0:"Off",1:"Front",2:"Back"}),("ZClip","zClip",{0:"Off",1:"On"}),
       ("AlphaToMask","alphaToMask",{0:"Off",1:"On"}))
NAME_CATS=("both_unnamed","exact_explicit","case_only","vendor_named_original_unnamed",
           "vendor_unnamed_original_named","different","unadmitted")
STATE_CATS=("vendor_omitted","vendor_unadmitted","original_unadmitted","literal_exact","literal_different",
            "property_exact","property_different","literal_property_mismatch")
PROVENANCE=("omitted","subshader_explicit","pass_explicit","unadmitted")
TOKEN=re.compile(r'"(?:\\.|[^"\\])*"|\[[^\]\r\n]*\]|[A-Za-z_][A-Za-z_0-9]*|[^\s]')
PROGRAM=re.compile(r"\b(?:CGPROGRAM|CGINCLUDE|HLSLPROGRAM|HLSLINCLUDE|ENDCG|ENDHLSL)\b")
def blank(s):return "".join(c if c in "\r\n" else " " for c in s)
def without_programs(text):
    s=remove_comments(text);masked=mask_quoted_strings(text);out=[];active=None;pos=0
    for m in PROGRAM.finditer(masked):
        token=m.group()
        if active is None:
            need(token not in ("ENDCG","ENDHLSL"),"program_scope")
            active=(m.start(),"ENDCG" if token.startswith("CG") else "ENDHLSL")
        else:
            need(token==active[1],"program_scope")
            i=active[0];out.extend((s[pos:i],blank(s[i:m.end()])));pos=m.end();active=None
    need(active is None,"program_scope");out.append(s[pos:]);return "".join(out)
def scopes(text):
    s=without_programs(text);masked=mask_quoted_strings(s)
    opens={m.end()-1:"shader" for m in SHADER_OPEN.finditer(s)}
    opens.update({m.end()-1:m[1].lower() for m in TAG_OPEN.finditer(masked)})
    stack=[];groups=[];roots=0
    for i,c in enumerate(masked):
        if c=="{":
            k=opens.get(i,"other");parent=stack[-1][0] if stack else None
            if (k=="shader" and parent is not None or k=="subshader" and parent!="shader" or k=="pass" and parent!="subshader"):k="other"
            if k=="shader":roots+=1
            stack.append([k,i,[],[]])
        elif c=="}":
            need(bool(stack),"brace")
            k,start,children,passes=stack.pop()
            direct=s[start+1:i]
            for a,b in reversed(children):
                x,y=a-start-1,b-start-1;direct=direct[:x]+blank(direct[x:y])+direct[y:]
            if k=="pass":
                need(bool(stack) and stack[-1][0]=="subshader","pass_scope");stack[-1][3].append(direct)
            if k=="subshader":groups.append((direct,passes))
            if stack:
                a=start
                if k in ("pass","subshader"):
                    m=re.search(r"\b(?:Pass|SubShader)\s*$",masked[stack[-1][1]+1:start])
                    need(m is not None,"scope_keyword");a=stack[-1][1]+1+m.start()
                stack[-1][2].append((a,i+1))
    need(not stack and roots==1 and bool(groups),"brace");return groups
def declarations(text,cmd):
    ts=TOKEN.findall(text);return [ts[i+1] if i+1<len(ts) else None for i,t in enumerate(ts) if t==cmd]
def explicit_name(text):
    a=declarations(text,"Name")
    if not a:return ("absent",None)
    if len(a)!=1 or not isinstance(a[0],str) or not re.fullmatch(r'"[^"\\\r\n]{1,256}"',a[0]):return ("invalid",None)
    return ("named",a[0][1:-1])
def orig_name(state):
    if type(state) is not dict or type(state.get("m_Name")) is not str:return ("invalid",None)
    n=state["m_Name"]
    if not n:return ("absent",None)
    if len(n)>256 or any(c in n for c in "\0\r\n"):return ("invalid",None)
    return ("named",n)
def name_kind(a,b):
    if "invalid" in (a[0],b[0]):return 6
    if a[0]==b[0]=="absent":return 0
    if a[0]=="absent":return 4
    if b[0]=="absent":return 3
    return 1 if a[1]==b[1] else 2 if a[1].upper()==b[1].upper() else 5
def vendor_value(text,cmd,values):
    rows=declarations(text,cmd)
    if not rows:return ("omitted",None)
    if len(rows)!=1 or not isinstance(rows[0],str):return ("invalid",None)
    v=rows[0]
    if v in values.values():return ("literal",v)
    if re.fullmatch(r"\[[A-Za-z_]\w*\]",v):return ("property",v[1:-1])
    return ("invalid",None)
def effective(sub,ps,cmd,values):
    p=vendor_value(ps,cmd,values)
    if p[0]!="omitted":return (p,3 if p[0]=="invalid" else 2)
    s=vendor_value(sub,cmd,values)
    return (s,0 if s[0]=="omitted" else 3 if s[0]=="invalid" else 1)
def orig_value(state,key,values):
    try:
        r=state[key];p=property_name(r)
        if p is not None:return ("property",p)
        v=val(r)
        if type(v) not in (int,float) or v not in values:return ("invalid",None)
        return ("literal",values[v])
    except (KeyError,TypeError,ValueError):return ("invalid",None)
def state_kind(a,b):
    if a[0]=="omitted":return 0
    if a[0]=="invalid":return 1
    if b[0]=="invalid":return 2
    if a[0]!=b[0]:return 7
    if a[0]=="literal":return 3 if a[1]==b[1] else 4
    return 5 if a[1]==b[1] else 6
def compare_states(vendors,original):
    names=Counter();states=[Counter() for _ in STATE];provs=[Counter() for _ in STATE]
    coverage=Counter();total=0;unadmitted=0;sub_count=0
    for name,text in vendors.items():
        candidates=original[name];need(len(candidates)==1,"prior_name")
        t=candidates[0];orig=t["m_ParsedForm"]["m_SubShaders"];counts=original_counts(t)
        need(counts==vendor_counts(text),"prior_topology")
        total+=sum(counts);sub_count+=len(counts)
        try:
            g=scopes(text);need([len(ps) for _,ps in g]==counts,"scope_counts")
        except ValueError:
            unadmitted+=1;coverage[0]+=sum(counts);names[6]+=sum(counts)
            for r,p in zip(states,provs):r[1]+=sum(counts);p[3]+=sum(counts)
            continue
        coverage[1]+=sum(counts)
        for (sub,passes),o in zip(g,orig):
            for text,p in zip(passes,o["m_Passes"]):
                st=p.get("m_State");names[name_kind(explicit_name(text),orig_name(st))]+=1
                for i,(cmd,key,values) in enumerate(STATE):
                    a,pro=effective(sub,text,cmd,values)
                    provs[i][pro]+=1;states[i][state_kind(a,orig_value(st,key,values))]+=1
    need(0<total<=14*128*128 and sum(names.values())==total and all(sum(x.values())==total for x in states+provs),"state_partition")
    return dict(pass_count=total,subshader_count=sub_count,vendor_parser_unadmitted_shaders=unadmitted,
        pass_scope_columns=["unadmitted","exact_ordered_scope_counts"],pass_scope_counts=[coverage[0],coverage[1]],
        name_columns=list(NAME_CATS),name_counts=[names[k] for k in range(len(NAME_CATS))],
        state_rows=[x[0] for x in STATE],state_columns=list(STATE_CATS),
        state_counts=[[c[k] for k in range(len(STATE_CATS))] for c in states],
        provenance_columns=list(PROVENANCE),provenance_counts=[[c[k] for k in range(len(PROVENANCE))] for c in provs],
        default_values_inferred=False,full_render_state_parity_verified=False,original_program_identity_verified=False,
        runtime_subshader_selection_verified=False,original_export_verified=False,unity=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def fixture(self,sub="",ps=""):
        return 'Shader "fixture" { SubShader { '+sub+' Pass { '+ps+' CGPROGRAM\n float4 frag(){return 0;}\n ENDCG } } }'
    def test_lexical_scope(self):
        g=scopes(self.fixture('Cull Back','Name "EXACT" Cull Off'))
        self.assertEqual(len(g),1);self.assertEqual(explicit_name(g[0][1][0]),("named","EXACT"))
        self.assertEqual(effective(g[0][0],g[0][1][0],"Cull",STATE[2][2]),(("literal","Off"),2))
    def test_inherited(self):
        g=scopes(self.fixture("ZWrite Off","Name \"X\""));self.assertEqual(effective(g[0][0],g[0][1][0],"ZWrite",STATE[0][2]),(("literal","Off"),1))
    def test_comment_ignored(self):
        g=scopes(self.fixture("/* ZWrite On */","// Cull Front\n Name \"X\""));self.assertEqual(effective(g[0][0],g[0][1][0],"Cull",STATE[2][2]),(("omitted",None),0))
    def test_nested_ignored(self):
        g=scopes(self.fixture("",'Tags { "Name"="wrong" "Cull"="Off" } Stencil { Cull Off } Name "X"'))
        self.assertEqual(explicit_name(g[0][1][0]),("named","X"));self.assertEqual(vendor_value(g[0][1][0],"Cull",STATE[2][2]),("omitted",None))
    def test_program_ignored(self):
        g=scopes(self.fixture("",'Name "X"').replace("return 0;","int Cull; return 0;"))
        self.assertEqual(vendor_value(g[0][1][0],"Cull",STATE[2][2]),("omitted",None))
    def test_duplicate_unadmitted(self):self.assertEqual(vendor_value("Cull Front Cull Back","Cull",STATE[2][2]),("invalid",None))
    def test_property(self):self.assertEqual(state_kind(vendor_value("Cull [_Cull]","Cull",STATE[2][2]),orig_value({"culling":{"name":"_Cull","val":0}},"culling",STATE[2][2])),5)
    def test_property_different(self):self.assertEqual(state_kind(("property","_A"),("property","_B")),6)
    def test_no_default(self):self.assertEqual(state_kind(("omitted",None),("literal","On")),0)
    def test_original_inherit_unadmitted(self):self.assertEqual(orig_value({"zTest":{"name":"<noninit>","val":0}},"zTest",STATE[1][2]),("invalid",None))
    def test_mismatch(self):self.assertEqual(state_kind(("literal","Off"),("literal","On")),4)
    def test_case_only(self):self.assertEqual(name_kind(("named","FOO"),("named","foo")),2)
    def test_names_absent(self):self.assertEqual(name_kind(("absent",None),("absent",None)),0)
    def test_original_name_missing(self):self.assertEqual(orig_name({}),("invalid",None))
    def test_multiple_subshaders(self):
        text=self.fixture("Cull Back","Name \"X\"").replace(" } } }"," } } SubShader { Cull Off Pass { CGPROGRAM\n #pragma vertex vert\n ENDCG } } }")
        self.assertEqual([len(x[1]) for x in scopes(text)],[1,1])
    def test_program_malformed(self):
        with self.assertRaisesRegex(ValueError,"program_scope"):scopes(self.fixture().replace("ENDCG","ENDHLSL"))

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
    q=topology(vendor,original)
    # Unreadable objects can hide duplicate exact names, so any nonzero
    # unreadable population makes the name-based comparison inadmissible.
    need(unreadable==0,"unreadable_original_shader_name")
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"original_rehash")
    q.update(status="OBSERVED_ORIGINAL_POSTFX_VENDOR_TOPOLOGY",original_shader_objects=n,
             unreadable_original_shader_names=unreadable,original_owners_rehashed=len(pins),
             original_owner_bytes=sum(x[0] for x in pins.values()),vendor_blob_hashes_verified=True,
             vendor_include_count=len(includes),source_rehashed=True)
    prior=json.loads(a.prior.read_text(encoding="utf-8"))
    need(prior["run"]==48217821607 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] is True and prior["private_cleanup_pass"] is True and q==prior["observed"],"prior_topology")
    result=compare_states(vendor,original)
    need(all(fingerprint(p)==pin for p,pin in pins.items()),"original_rehash")
    return dict(status="OBSERVED_ORIGINAL_POSTFX_VENDOR_PASS_STATES",prior_topology=q,pass_states=result,
                source_rehashed=True,production=False,device=False,XAPK=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","vendor-manifest","prior","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_ORIGINAL_POSTFX_VENDOR_PASS_STATES_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        need(all(getattr(a,k) is not None for k in ("source","zip2","vendor_manifest","prior","output")),"args")
        for v in (a.source,a.zip2,a.vendor_manifest,a.prior,a.output):safe(v)
        need(not a.output.exists() and not a.output.is_relative_to(a.source) and not a.output.is_relative_to(a.zip2),"scope")
        q=run(a)
        with a.output.open("x",encoding="utf-8") as f:json.dump(q,f,sort_keys=True)
        print("GT_ORIGINAL_POSTFX_VENDOR_PASS_STATES "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        allow={"args","scope","original_pin","original_rehash","source_population","population_partition","vendor_population","unreadable_original_shader_name","partition","prior_topology","state_partition","prior_name"}
        code=e.args[0] if type(e) is ValueError and len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allow else type(e).__name__
        print("GT_ORIGINAL_POSTFX_VENDOR_PASS_STATES_INCONCLUSIVE="+code);return 2
if __name__=="__main__":raise SystemExit(main())
