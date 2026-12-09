"""Private original ordinal12 named candidate; no original payload is published."""
import argparse,contextlib,io,json,re,subprocess,unittest
from pathlib import Path
from scripts.gt_volumetric_extra_pass_binding_join import (
    join,TARGET,select,need,manifest,fingerprint,safe,SHADER_OWNERS,ORIGINAL_SHADER_OBJECTS,
    decoded_platforms,records,linked_program,stage_variants)
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.gt_original_921_cb_layout import bind_constant_buffers,constant_buffer_lanes
from scripts.gt_original_921_cb_hlsl import rebind_constant_buffers,verify_offsets
from scripts.gt_resource_register_contract import registered_resources,texture_sampler_bindings
from scripts.w1_recover_graphics_programs import command
from scripts.w1_recover_depth_passes import reflection,interfaces_match

def named_resources(source,common,names,layout):
    bindings=texture_sampler_bindings(source,common,names,layout["resources"])
    mapping={r["kind"]+str(r["slot"]):("sampler" if r["kind"]=="s" else "")+r["source_texture_name"] for r in bindings}
    need(len(mapping)==len(bindings) and len(set(mapping.values()))==len(mapping),"resource_mapping")
    if mapping:
        pattern=re.compile(r"\bregister\s*\([^)]*\)|\b(?:"+"|".join(re.escape(k) for k in mapping)+r")\b")
        source=pattern.sub(lambda m:mapping.get(m[0],m[0]),source)
    need({m[2] for m in registered_resources(source)}==set(mapping.values()),"resource_census")
    return source,len(mapping)

def resource_name_matches(source,ref):
    expected={(m[3],int(m[4])):m[2] for m in registered_resources(source)}
    actual={}
    for family,kind in (("separate_images","t"),("separate_samplers","s")):
        for row in ref.get(family,[]):
            key=(kind,row["binding"])
            need(row["set"]==0 and key not in actual,"descriptor_identity")
            actual[key]=row["name"]
    return sum(actual.get(k)==n for k,n in expected.items()),len(expected),len(actual)

def stage_candidate(p,entries,stage,folder):
    prog=p["progVertex" if stage==1 else "progFragment"]
    bucket,i,meta=stage_variants(prog)[0]
    code,_=linked_program(meta,entries,stage)
    layout={};parse_parameter_blob(entries[prog["m_ParameterBlobIndices"][bucket][i]][1],private_layout=layout)
    names={i:n for n,i in p["m_NameIndices"]};common=prog["m_CommonParameters"]
    folder.mkdir(mode=0o700)
    dx=folder/"source.dxbc";spv=folder/"source.spv";hlsl=folder/"source.hlsl"
    cp=folder/"named.hlsl";binary=folder/"named.spv";dx.write_bytes(code)
    row=dict(stage=stage,source_translation=False,named_candidate_constructed=False,candidate_compile=False,
        candidate_valid=False,source_members_expected=None,source_member_offsets_exact=None,
        texture_sampler_names_expected=None,texture_sampler_names_exact=None,
        texture_sampler_reflected=None,interface_exact=None,resource_slots_exact=None,status="source_translation")
    if not command(["vkd3d-compiler","-x","dxbc-tpf","-b","spirv-binary","-o",str(spv),str(dx)]):return row,None
    if not command(["spirv-val","--target-env","vulkan1.1",str(spv)]):return row,None
    if not command(["spirv-cross",str(spv),"--hlsl","--shader-model","50","--output",str(hlsl)]):return row,None
    row["source_translation"]=True;row["status"]="named_construction"
    try:
        need(0<hlsl.stat().st_size<=1048576,"hlsl_size")
        source=hlsl.read_text(encoding="utf-8")
        buffers=bind_constant_buffers(source,common,names,layout)
        need(len(buffers)==len(common["m_ConstantBuffers"]),"source_cb_population")
        for b in buffers:b["original_named_lanes"]=constant_buffer_lanes(b)
        row["source_members_expected"]=sum(len(b["members"])+len(b["structs"]) for b in buffers)
        source,count=named_resources(source,common,names,layout)
        row["texture_sampler_names_expected"]=count
        source=rebind_constant_buffers(source,buffers)
        cp.write_text(source,encoding="utf-8")
    except (ValueError,KeyError,TypeError,IndexError,OSError):return row,None
    row["named_candidate_constructed"]=True;row["status"]="candidate_compile"
    suffix="vert" if stage==1 else "frag"
    if not command(["glslangValidator","-V","-D","--hlsl-offsets","-Od","-S",suffix,"-e","main","-o",str(binary),str(cp)]):return row,None
    row["candidate_compile"]=True;row["status"]="candidate_validation"
    if not command(["spirv-val","--target-env","vulkan1.1",str(binary)]):return row,None
    row["candidate_valid"]=True;row["status"]="candidate_reflection"
    try:
        r=subprocess.run(["spirv-cross",str(binary),"--reflect"],capture_output=True,timeout=30,check=False)
        need(r.returncode==0 and 0<len(r.stdout)<=1048576,"reflection")
        rr=json.loads(r.stdout);orig=reflection(spv);candidate=reflection(binary)
        row["interface_exact"]=orig["inputs"]==candidate["inputs"] and orig["outputs"]==candidate["outputs"]
        row["resource_slots_exact"]=orig["resource_slots"]==candidate["resource_slots"]
        n,expected,seen=resource_name_matches(source,rr)
        need(expected==row["texture_sampler_names_expected"],"resource_replay")
        row["texture_sampler_names_exact"]=n;row["texture_sampler_reflected"]=seen
        try:row["source_member_offsets_exact"]=verify_offsets(rr,buffers)
        except (ValueError,KeyError,TypeError,IndexError):pass
    except (ValueError,KeyError,TypeError,IndexError,OSError,subprocess.TimeoutExpired):return row,None
    row["status"]="exact_named_candidate" if (
        row["source_member_offsets_exact"]==row["source_members_expected"] and
        row["texture_sampler_names_exact"]==row["texture_sampler_names_expected"]==row["texture_sampler_reflected"] and
        row["interface_exact"] and row["resource_slots_exact"]) else "reflection_mismatch_or_unadmitted"
    return row,candidate

def observe(a):
    prior=json.loads(a.prior.read_text());layout=json.loads(a.layout.read_text())
    need(prior["run"]==48285535506 and prior["conclusion"]=="success" and prior["independent_aggregate_pass"] is True and prior["private_cleanup_pass"] is True,"prior")
    need(layout["run"]==48278589821 and layout["conclusion"]=="success","layout")
    import UnityPy
    manifest_rows=manifest(a.zip2);pins={};matches=[];n=0
    for owner,pin in SHADER_OWNERS.items():
        f=a.source/owner;safe(f);need(manifest_rows.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(f)==pin,"source_pin")
        pins[f]=pin
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(f))
            for obj in env.file.objects.values():
                if obj.type.name!="Shader":continue
                n+=1;need(n<=ORIGINAL_SHADER_OBJECTS,"population")
                t=obj.read_typetree(check_read=True)
                name=t.get("m_ParsedForm",{}).get("m_Name")
                need(type(name) is str and 0<len(name)<=1024 and not any(c in name for c in "\0\r\n"),"name")
                if name==TARGET:matches.append(t)
            del env
        need(fingerprint(f)==pin,"rehash")
    need(n==ORIGINAL_SHADER_OBJECTS and len(matches)==1,"population")
    t=matches[0];p=select(t);tables=[records(s) for platform,s in decoded_platforms(t) if platform==4]
    need(len(tables)==1,"table")
    need(join(p,tables[0],layout["observed"])==prior["observed"]["stage_rows"],"binding_replay")
    rows=[];refs=[]
    for stage in (1,0):
        row,ref=stage_candidate(p,tables[0],stage,a.private/str(stage))
        rows.append(row);refs.append(ref)
    need(all(fingerprint(f)==pin for f,pin in pins.items()),"rehash")
    return dict(status="OBSERVED_ORIGINAL_VOLUMETRIC_NAMED_CANDIDATE",prior_binding_replay=True,
        original_shader_objects=n,original_owners_rehashed=len(pins),original_owner_bytes=sum(p[0] for p in pins.values()),
        original_pass_ordinal=12,source_rehashed=True,stage_rows=rows,
        paired_candidate_interface=interfaces_match(*refs) if all(x is not None for x in refs) else None,
        runtime_parameter_semantics_verified=False,original_numeric_visual_verified=False,
        original_vendor_candidate_equivalence_verified=False,private_names_or_payload_exported=False,
        unity=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def fixture(self):
        return ("Texture2D<float4> t0 : register(t2);\nSamplerState s0 : register(s3);\nfloat4 f(float2 uv) { return t0.Sample(s0, uv); }\n",
            {"m_TextureParams":[{"m_NameIndex":0,"m_Index":0,"m_SamplerIndex":0}]},{0:"AuthoredTexture"},{"resources":[]})
    def test_rename(self):
        s,c,n,l=self.fixture();r,num=named_resources(s,c,n,l)
        self.assertEqual(num,2)
        self.assertIn("AuthoredTexture : register(t2)",r)
        self.assertIn("AuthoredTexture.Sample(samplerAuthoredTexture",r)
    def test_wrong_slot(self):
        s,c,n,l=self.fixture();c["m_TextureParams"][0]["m_Index"]=1
        with self.assertRaises(ValueError):named_resources(s,c,n,l)
    def test_register_preserved(self):
        s,c,n,l=self.fixture();s=s.replace("register(t2)","register(t0)").replace("register(s3)","register(s0)")
        r,_=named_resources(s,c,n,l);self.assertIn("register(t0)",r);self.assertIn("register(s0)",r)
    def test_reflection_exact(self):
        s,c,n,l=self.fixture();r,_=named_resources(s,c,n,l)
        q={"separate_images":[{"set":0,"binding":2,"name":"AuthoredTexture"}],"separate_samplers":[{"set":0,"binding":3,"name":"samplerAuthoredTexture"}]}
        self.assertEqual(resource_name_matches(r,q),(2,2,2))
        q["separate_samplers"][0]["name"]="Wrong"
        self.assertEqual(resource_name_matches(r,q),(1,2,2))
    def test_reflection_collision(self):
        s,c,n,l=self.fixture();r,_=named_resources(s,c,n,l)
        q={"separate_images":[{"set":0,"binding":2,"name":"A"}]*2}
        with self.assertRaises(ValueError):resource_name_matches(r,q)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","prior","layout","private","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_VOLUMETRIC_NAMED_CANDIDATE_CONTROLS_PASS="+str(r.testsRun));return
    try:
        q=observe(a)
        with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_VOLUMETRIC_NAMED_CANDIDATE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        print("GT_VOLUMETRIC_NAMED_CANDIDATE_INCONCLUSIVE "+type(e).__name__)
        raise SystemExit(2)
if __name__=="__main__":main()
