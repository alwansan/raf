"""Private exact-name and descriptor-shape census of compiler reflection.

Compare authenticated CPU-generated HLSL reflection against independently
decoded Unity SPIR-V reflection. Names and shapes remain private. Numeric
binding relocations are reported separately; they are not inferred errors.
No guessed alias, descriptor ownership, upload, original program equivalence,
or in-game parity claim.
"""
import json,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from scripts.t3_spirv_interface_name_drift import read_reflection

KINDS=("ubos","ssbos","separate_images","separate_samplers","textures","images",
       "subpass_inputs","push_constants","atomic_counters","acceleration_structures")
META=frozenset(("entryPoints","types","inputs","outputs","specialization_constants"))
ROW_FIELDS=frozenset(("name","type","set","binding","array","array_size_is_literal","block_size","readonly","writeonly","format","input_attachment_index"))
MEMBER_FIELDS=frozenset(("name","type","offset","array","array_size_is_literal","array_stride","matrix_stride","row_major","col_major"))
TYPE_FIELDS=frozenset(("name","members"))
def need(ok):
    if not ok:raise ValueError("resource_reflection_shape_unproven")
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def fields(row,keys):
    need(type(row) is dict and set(row)<=keys)
    return {k:v for k,v in row.items() if k not in ("name","type","set","binding")}
def typename(t,types,depth=0):
    need(type(t) is str and 0<len(t)<=256 and depth<=8)
    if t not in types:
        need(not t.startswith("_"))
        return {"type":t},{"type":t}
    z=types[t];need(type(z) is dict and set(z)<=TYPE_FIELDS and type(z.get("members")) is list and len(z["members"])<=512)
    structural=[];named=[]
    for m in z["members"]:
        x=fields(m,MEMBER_FIELDS)
        a,b=typename(m["type"],types,depth+1)
        structural.append({**x,"type":a})
        named.append({**x,"type":b,"name":m.get("name","")})
    return {"members":structural},{"members":named}
def snapshot(raw):
    need(type(raw) is dict)
    types=raw.get("types",{});need(type(types) is dict and len(types)<=4096)
    rows=[];c=Counter()
    c["unsupported_reflection_groups"]=len(set(raw)-META-set(KINDS))
    for kind in KINDS:
        group=raw.get(kind,[]);need(type(group) is list and len(group)<=512)
        for row in group:
            c["total_resources"]+=1;c[kind+"_resources"]+=1
            try:
                x=fields(row,ROW_FIELDS)
                a,b=typename(row["type"],types)
                name=row.get("name","");need(type(name) is str and len(name)<=512)
                pos=[row.get("set"),row.get("binding")]
                need(all(v is None or type(v) is int and 0<=v<=65535 for v in pos))
                rows.append({"kind":kind,"name":name,"shape":canonical({**x,"type":a}),"named_shape":canonical({**x,"type":b}),"position":pos})
            except (ValueError,KeyError,TypeError):
                c["unsupported_resource_rows"]+=1
    return {"rows":rows,"counts":dict(c)}
def compare(cpu,unity):
    c=Counter()
    for label,p in (("cpu",cpu),("unity",unity)):
        for k,n in p["counts"].items():c[label+"_"+k]+=n
        need(len(p["rows"])+p["counts"].get("unsupported_resource_rows",0)==p["counts"].get("total_resources",0))
    def index(p,label):
        rows=p["rows"];pop=Counter((x["kind"],x["name"]) for x in rows)
        c[label+"_unnamed_rows"]+=sum(not x["name"] for x in rows)
        c[label+"_duplicate_named_rows"]+=sum(bool(x["name"]) and pop[x["kind"],x["name"]]>1 for x in rows)
        return {(x["kind"],x["name"]):x for x in rows if x["name"] and pop[x["kind"],x["name"]]==1}
    a=index(cpu,"cpu");b=index(unity,"unity")
    c["cpu_only_unique_names"]+=len(a.keys()-b.keys());c["unity_only_unique_names"]+=len(b.keys()-a.keys())
    for k in a.keys()&b.keys():
        x,y=a[k],b[k];kind=k[0]
        c["unique_exact_name_matches"]+=1;c[kind+"_unique_exact_name_matches"]+=1
        equal=x["shape"]==y["shape"]
        c["exact_name_shape_match" if equal else "exact_name_shape_drift"]+=1
        c[kind+"_exact_name_shape_match" if equal else kind+"_exact_name_shape_drift"]+=1
        c["exact_name_named_layout_match" if x["named_shape"]==y["named_shape"] else "exact_name_named_layout_drift"]+=1
        c["exact_name_descriptor_position_match" if x["position"]==y["position"] else "exact_name_descriptor_position_drift"]+=1
    shapes=lambda p:Counter((x["kind"],x["shape"]) for x in p["rows"])
    x,y=shapes(cpu),shapes(unity)
    c["shape_multiset_cpu_only"]+=sum((x-y).values());c["shape_multiset_unity_only"]+=sum((y-x).values())
    unsupported=sum(c[p+"_"+k] for p in ("cpu","unity") for k in ("unsupported_reflection_groups","unsupported_resource_rows"))
    ambiguous=sum(c[p+"_"+k] for p in ("cpu","unity") for k in ("unnamed_rows","duplicate_named_rows"))
    if unsupported:state="unsupported_reflection"
    elif ambiguous:state="ambiguous_names"
    elif c["cpu_only_unique_names"] or c["unity_only_unique_names"]:state="name_population_drift"
    elif c["exact_name_shape_drift"] or c["exact_name_named_layout_drift"]:state="named_layout_drift"
    elif c["exact_name_descriptor_position_drift"]:state="exact_named_layout_descriptor_relocation"
    else:state="exact_named_layout_and_descriptor_position"
    return state,c
def calibrate():
    source="""Texture2D<float4> gtTex : register(t2);
SamplerState gtSampler : register(s3);
cbuffer gtBuffer : register(b4) { float4 gtTint; };
float4 main(float2 uv : TEXCOORD0) : SV_Target { return gtTex.Sample(gtSampler,uv)*gtTint; }
"""
    with tempfile.TemporaryDirectory(prefix="gt-resource-authored-") as t:
        h=Path(t)/"authored.hlsl";b=Path(t)/"authored.spv";h.write_text(source)
        for cmd in (["glslangValidator","-V","-D","--target-env","vulkan1.1","-S","frag","-e","main","-o",str(b),str(h)],["spirv-val","--target-env","vulkan1.1",str(b)]):
            need(subprocess.run(cmd,capture_output=True,timeout=60).returncode==0)
        p=snapshot(read_reflection(b))
        need(p["counts"].get("total_resources")==3 and p["counts"].get("ubos_resources")==1 and p["counts"].get("separate_images_resources")==1 and p["counts"].get("separate_samplers_resources")==1)
        state,c=compare(p,p);need(state=="exact_named_layout_and_descriptor_position" and c["unique_exact_name_matches"]==3)
    return True
class Controls(unittest.TestCase):
    def fixture(self,offset=0,binding=4,name="buf",member="val"):
        return {"types":{"_1":{"name":"block","members":[{"name":member,"type":"vec4","offset":offset}]}},"ubos":[{"name":name,"type":"_1","block_size":16,"set":0,"binding":binding}]}
    def test_exact(self):
        x=snapshot(self.fixture());self.assertEqual(compare(x,x)[0],"exact_named_layout_and_descriptor_position")
    def test_relocated(self):
        a,b=snapshot(self.fixture()),snapshot(self.fixture(binding=9));self.assertEqual(compare(a,b)[0],"exact_named_layout_descriptor_relocation")
    def test_offset(self):
        a,b=snapshot(self.fixture()),snapshot(self.fixture(offset=4));self.assertEqual(compare(a,b)[0],"named_layout_drift")
    def test_member_name(self):
        a,b=snapshot(self.fixture()),snapshot(self.fixture(member="other"));state,c=compare(a,b);self.assertEqual(state,"named_layout_drift");self.assertEqual(c["exact_name_shape_match"],1)
    def test_no_alias(self):
        a,b=snapshot(self.fixture()),snapshot(self.fixture(name="other"));state,c=compare(a,b);self.assertEqual(state,"name_population_drift");self.assertEqual(c["shape_multiset_cpu_only"],0);self.assertEqual(c["unique_exact_name_matches"],0)
    def test_duplicate(self):
        x=self.fixture();x["ubos"]*=2;self.assertEqual(compare(snapshot(x),snapshot(x))[0],"ambiguous_names")
    def test_unknown_field(self):
        x=self.fixture();x["ubos"][0]["unknown"]=1;self.assertEqual(compare(snapshot(x),snapshot(x))[0],"unsupported_reflection")
    def test_unknown_group(self):
        x=self.fixture();x["new_kind"]=[];self.assertEqual(compare(snapshot(x),snapshot(x))[0],"unsupported_reflection")
if __name__=="__main__":
    assert calibrate()
    print("GT_AUTHORED_RESOURCE_REFLECTION_CALIBRATION=PASS")
