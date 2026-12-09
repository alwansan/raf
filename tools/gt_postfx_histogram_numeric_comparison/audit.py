"""Private one-kernel original/roundtrip/official Android bundle CPU Vulkan differential."""
import argparse,contextlib,hashlib,io,json,subprocess,tempfile,unittest
from pathlib import Path
from scripts.gt_compute_typed_program_census import OWNERS,PINS,entries,classify_object
from scripts.gt_nonfft_compute_translation import exact_program,module,is_compute
from scripts.gt_nonfft_dxbc_descriptors import scan,resource_points,compare
from scripts.gt_nonfft_constant_buffer_layout import chain,signature
from scripts.gt_nonfft_resource_names import reflect_raw
from scripts.gt_nonfft_image_type_format import image_slots
from scripts.gt_zip2_payloads import fingerprint,safe,manifest
from tools.gt_postfx_histogram_android_bundle.audit import routes,leaves,validate
from scripts.probe_directx_shader_bridge import inspect

def need(b,c):
    if not b:raise ValueError(c)
GROUP=[16,16,1]
CASES=((16,16,0,0),(17,19,1,0),(32,16,2,0),(17,19,1,7))
def source(root,zip2):
    import UnityPy
    records=manifest(zip2);seen=set();hits=[]
    for owner,pin in OWNERS.items():
        p=root/owner;safe(p)
        need(records.get("Raft_Data/"+owner,())[1:]==pin and fingerprint(p)==pin,"owner_pin")
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(p))
            for o in env.file.objects.values():
                if o.type.name!="ComputeShader":continue
                key=(owner,int(o.path_id));need(key in PINS and key not in seen,"source_population");seen.add(key)
                d,n=PINS[key];raw=o.get_raw_data();need(hashlib.sha256(raw).hexdigest()==d,"object_digest")
                tree=o.read_typetree();ks=entries(tree,n)
                if tree.get("m_Name")=="EyeHistogram":
                    need(n==1 and ks[0]["name"]=="KEyeHistogram","source_kernel")
                    q=classify_object(tree,raw,n);need((q["joined"],q["typed"],q["raw_executable"],q["typed_unmatched"],q["raw_unmatched"])==(1,1,1,0,0),"source_program")
                    binary,g=exact_program(ks[0]);need(g==GROUP,"source_group")
                    hits.append((binary,ks[0]))
            del env
        need(fingerprint(p)==pin,"owner_rehash")
    need(seen==set(PINS) and len(hits)==1,"source_target")
    return hits[0]
def reflected_map(j,path):
    ep=j.get("entryPoints");need(type(ep) is list and len(ep)==1 and ep[0].get("mode")=="comp" and ep[0].get("workgroup_size")==GROUP,"entry_point")
    kinds=("ubos","separate_images","ssbos","images")
    # No sampler, extra buffer, combined image or unaccounted descriptor.
    all_kinds=("ubos","ssbos","images","textures","separate_images","separate_samplers","subpass_inputs","push_constants","acceleration_structures","atomic_counters")
    need(sum(len(j.get(k,[])) for k in all_kinds)==3 and len(j.get("ubos",[]))==len(j.get("separate_images",[]))==1 and len(j.get("ssbos",[]))+len(j.get("images",[]))==1,"descriptor_population")
    u=j["ubos"][0];t=j["separate_images"][0];o=(j.get("ssbos",[])+j.get("images",[]))[0]
    for r in (u,t,o):
        need(not r.get("array") and type(r.get("set")) is int and 0<=r["set"]<4 and type(r.get("binding")) is int and 0<=r["binding"]<128,"descriptor_shape")
    need(len({(r["set"],r["binding"]) for r in (u,t,o)})==3,"descriptor_overlap")
    need(u.get("block_size")==16 and t.get("type")=="texture2D","parameter_or_texture_shape")
    # The block is exactly 16 bytes; do not infer original member semantics.
    types=j.get("types",{});ms=types.get(u.get("type"),{}).get("members",[])
    need(len(ms)==1 and ms[0].get("offset")==0 and ms[0].get("type")=="vec4" and ms[0].get("array",[]) in ([],[1]),"parameter_layout")
    texel=bool(j.get("images"))
    if texel:need(o.get("type")=="uimageBuffer" and o.get("format")=="r32ui","texel_shape")
    else:
        mem=types.get(o.get("type"),{}).get("members",[])
        need(len(mem)==1 and mem[0].get("type")=="uint" and mem[0].get("offset")==0 and mem[0].get("array_stride")==4 and mem[0].get("array") in ([0],[64]),"storage_shape")
    need(is_compute(module(path),GROUP),"module_group")
    return [ep[0]["name"],str(u["set"]),str(u["binding"]),str(t["set"]),str(t["binding"]),str(o["set"]),str(o["binding"]),"texel" if texel else "ssbo"]
def vendor_outer_shape(j):
    # The prior actual public module has exactly these four descriptor classes.
    # Keep original three-class admission separate; no extra descriptors allowed.
    ep=j.get("entryPoints",[])
    need(len(ep)==1 and ep[0].get("mode")=="comp" and ep[0].get("workgroup_size")==GROUP,"vendor_entry")
    kinds=("ubos","separate_images","ssbos","separate_samplers")
    all_kinds=("ubos","ssbos","images","textures","separate_images","separate_samplers","subpass_inputs","push_constants","acceleration_structures","atomic_counters")
    need(all(len(j.get(k,[]))==int(k in kinds) for k in all_kinds),"vendor_population")
    u,t,o,s=(j[k][0] for k in kinds)
    rows=(u,t,o,s)
    for r in rows:
        need(not r.get("array") and type(r.get("set")) is int and 0<=r["set"]<4 and type(r.get("binding")) is int and 0<=r["binding"]<128,"vendor_descriptor_shape")
    need(len({(r["set"],r["binding"]) for r in rows})==4,"vendor_overlap")
    types=j.get("types",{})
    need(u.get("block_size")==16 and t.get("type")=="texture2D" and s.get("type")=="sampler","vendor_parameter_texture_sampler")
    ms=types.get(u.get("type"),{}).get("members",[])
    need(len(ms)==1 and ms[0].get("offset")==0 and ms[0].get("type")=="vec4" and ms[0].get("array",[]) in ([],[1]),"vendor_parameter_layout")
    outer=types.get(o.get("type"),{}).get("members",[])
    need(o.get("block_size")==0 and len(outer)==1 and outer[0].get("offset")==0 and outer[0].get("array")==[0] and outer[0].get("array_stride")==4,"vendor_outer_storage")
    return [ep[0]["name"],str(u["set"]),str(u["binding"]),str(t["set"]),str(t["binding"]),str(o["set"]),str(o["binding"]),"ssbo",str(s["set"]),str(s["binding"])]
def vendor_shape(j):
    # Retained historical reflection-only control; not the actual module admission.
    args=vendor_outer_shape(j)
    types=j.get("types",{});o=j["ssbos"][0]
    outer=types[o["type"]]["members"]
    inner=types.get(outer[0].get("type"),{}).get("members",[])
    need(len(inner)==1 and inner[0].get("offset")==0 and inner[0].get("type")=="uint" and not inner[0].get("array"),"vendor_inner_storage")
    return args
def public_word_abi(path,args):
    from tools.gt_postfx_histogram_numeric_comparison.storage_abi import AbiError,word_layout
    try:
        q=word_layout(path.read_bytes(),int(args[5]),int(args[6]))
    except AbiError as e:
        print("GT_HISTOGRAM_PUBLIC_WORD_ABI_REJECT="+str(e),flush=True)
        raise ValueError("vendor_word_abi") from None
    print("GT_HISTOGRAM_PUBLIC_WORD_ABI "+json.dumps(q,sort_keys=True),flush=True)
    return q
def vendor_map(j,path):
    args=vendor_outer_shape(j)
    need(is_compute(module(path),GROUP),"module_group")
    public_word_abi(path,args)
    return args
def original(raw,k,helper,compiler,work):
    e=k["variantMap"][0][1];d=scan(raw,helper);need(d is not None and len(d)==3,"source_descriptor_population")
    pts=resource_points(k);a,b=compare(pts,d)
    need([len(x) for x in pts]==[1,0,1,1,0] and all(x[0]==len(pts[i]) and sum(x[1:])==0 for i,x in enumerate(a)) and all(sum(x[1:])==0 for x in b),"source_descriptor_join")
    need(e["textures"][0].get("name")=="_Source" and e["outBuffers"][0].get("name")=="_Histogram","source_resource_names")
    ja,jb=chain(raw,GROUP,d,compiler,work)
    pa=work/"direct.spv";pb=work/"roundtrip.spv"
    ma=reflected_map(ja,pa);mb=reflected_map(jb,pb)
    # Explicit A map from sorted authenticated DXBC class/space/register tuples.
    want=[str(sorted(d).index(next(x for x in d if x[0]==c))) for c in (0,2,3)]
    need(ma[2:7:2]==mb[2:7:2]==want and ma[1:6:2]==mb[1:6:2]==["0"]*3,"explicit_binding_join")
    need(signature(ja,int(want[0]))==signature(jb,int(want[0])),"roundtrip_layout")
    return pa,ma,pb,mb
def vendor(project,work,prior,mapper=reflected_map):
    import UnityPy
    p=project/"ProbeResults/Private/histogram";safe(p)
    objs=[o for o in UnityPy.load(str(p)).objects if o.type.name=="ComputeShader"];need(len(objs)==1,"vendor_population")
    r=routes(objs[0].read_typetree())[0]
    # Require exact bytes from the already-proven raw Android gather module.
    pin=prior["observed"]["vulkan_modules"][0];need(pin["encoding"]=="raw_spirv" and pin["group"]==GROUP,"prior_module")
    matches=[]
    for raw in leaves(r):
        at=raw.find(b"\x03\x02\x23\x07",0,min(len(raw),260))
        if at<0:continue
        for pad in range(4):
            if pad and raw[-pad:]!=b"\0"*pad:continue
            payload=raw[at:len(raw)-pad if pad else len(raw)]
            if len(payload)==pin["bytes"] and hashlib.sha256(payload).hexdigest()==pin["sha256"]:matches.append(payload)
    need(len(matches)==1,"vendor_module_pin")
    p=work/"vendor.spv";p.write_bytes(matches[0]);validate(matches[0],GROUP,work)
    j=reflect_raw(p)
    # Public shader source has exactly one uniform, one sampled texture and one
    # histogram UAV. Unique compiled classes, no reliance on debug names.
    return p,mapper(j,p)
def dispatch(runner,path,args,case):
    p=subprocess.run([str(runner),str(path),*args,*map(str,case)],capture_output=True,timeout=60)
    need(p.returncode==0 and len(p.stdout)<=4096,"dispatch_failed")
    s=p.stdout.split();need(len(s)==64 and all(x.isdigit() and len(x)<=10 for x in s),"dispatch_output")
    a=list(map(int,s));initial=case[3]
    need(all(initial<=x<=initial+64*case[0]*case[1] for x in a),"dispatch_bounds")
    delta=sum(a)-64*initial;need(0<delta<=64*case[0]*case[1],"dispatch_nontrivial")
    return a,delta
def compare_bins(a,b):
    need(len(a)==len(b)==64,"comparison_count")
    return dict(different_bins=sum(x!=y for x,y in zip(a,b)),max_absolute_difference=max(abs(x-y) for x,y in zip(a,b)),sum_absolute_difference=sum(abs(x-y) for x,y in zip(a,b)))
def run(a):
    r=json.loads(a.prior.read_text());need(r["run"]==48232967195 and r["conclusion"]=="success" and r["private_cleanup_pass"],"prior")
    q=json.loads(a.flow.read_text());need(q["run"]==48235477422 and q["observed"]["flow"]["reset_precedes_every_normal_dispatch_entry"] and q["observed"]["flow"]["same_buffer_storage_expression_no_explicit_store"],"flow")
    from tools.gt_postfx_histogram_numeric_comparison.public_oracle_join import reference,observation,bins_hash
    expected=reference(json.loads(a.oracle.read_text()))
    preflight=json.loads(a.preflight.read_text())
    need(preflight["status"]=="OBSERVED_PUBLIC_HISTOGRAM_WORD_ABI_AND_NUMERIC" and preflight["oracle_run"]==48244521667 and preflight["dispatches"]==4 and not preflight["original_source_read"],"public_preflight")
    raw,k=source(a.source,a.zip2)
    with tempfile.TemporaryDirectory(prefix="histogram-numeric-",dir=a.scratch) as td:
        work=Path(td);pa,ma,pb,mb=original(raw,k,a.helper,a.compiler,work)
        print("GT_HISTOGRAM_ORIGINAL_STRICT_MAP_PASS",flush=True)
        pv,mv=vendor(a.project,work,r,mapper=vendor_map)
        print("GT_HISTOGRAM_PUBLIC_FOUR_DESCRIPTOR_MAP_PASS",flush=True)
        word=public_word_abi(pv,mv)
        rows=[]
        for i,c in enumerate(CASES):
            arms=[]
            for label,path,args in (("original",pa,ma),("roundtrip",pb,mb),("public",pv,mv)):
                print("GT_HISTOGRAM_DISPATCH_START case="+str(i)+" arm="+label,flush=True)
                bins,delta=dispatch(a.runner,path,args,c)
                print("GT_HISTOGRAM_DISPATCH_PASS case="+str(i)+" arm="+label+" delta="+str(delta),flush=True)
                arms.append((bins,delta))
            (aa,ad),(bb,bd),(vv,vd)=arms
            public=observation(i,c,vv,vd,expected[i])
            need(public==preflight["case_rows"][i],"public_replay")
            rows.append(dict(case=i,width=c[0],height=c[1],seed=c[2],initial=c[3],original_delta=ad,roundtrip_delta=bd,vendor_delta=vd,original_vs_roundtrip=compare_bins(aa,bb),original_vs_vendor=compare_bins(aa,vv),public_reference=public,original_vs_authored_public=compare_bins(aa,expected[i]),roundtrip_vs_authored_public=compare_bins(bb,expected[i])))
    need(all(fingerprint(a.source/n)==p for n,p in OWNERS.items()),"source_rehash")
    return dict(status="OBSERVED_POSTFX_HISTOGRAM_CPU_VULKAN_NUMERIC_COMPARISON",original_objects_authenticated=9,source_owners=3,exact_original_kernel=1,explicit_original_binding_join=True,official_prior_module_sha_verified=True,public_four_descriptor_map=True,public_sampler_bound=True,public_word_stride4=True,public_word_layout=word,public_preflight_replayed=True,public_oracle_run=48244521667,source_rehashed=True,cpu_vulkan=True,dispatches=12,comparison_cases=rows,original_roundtrip_exact_cases=sum(x["original_vs_roundtrip"]["different_bins"]==0 for x in rows),original_vendor_exact_cases=sum(x["original_vs_vendor"]["different_bins"]==0 for x in rows),whole_program_equivalence=False,original_runtime_verified=False,android_device=False,production=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_compare_exact(self):self.assertEqual(compare_bins([0]*64,[0]*64)["different_bins"],0)
    def test_compare_different(self):self.assertEqual(compare_bins([1]*64,[2]*64),dict(different_bins=64,max_absolute_difference=1,sum_absolute_difference=64))
    def test_count(self):
        with self.assertRaisesRegex(ValueError,"comparison_count"):compare_bins([0]*63,[0]*64)
    def test_cases(self):self.assertEqual(len(CASES),4);self.assertEqual(CASES[1][:3],CASES[3][:3]);self.assertNotEqual(CASES[1][3],CASES[3][3])
    def test_extra_descriptor(self):
        with self.assertRaisesRegex(ValueError,"descriptor_population"):reflected_map(dict(entryPoints=[dict(mode="comp",workgroup_size=GROUP)],ubos=[{}],separate_images=[{}],ssbos=[{}],separate_samplers=[{}]),Path("unused"))
    def vendor_fixture(self):
        def row(t,b,**kw):return dict(type=t,set=0,binding=b,**kw)
        return dict(entryPoints=[dict(mode="comp",workgroup_size=GROUP,name="main")],
                    ubos=[row("_u",0,block_size=16)],separate_images=[row("texture2D",1)],
                    ssbos=[row("_o",2,block_size=0)],separate_samplers=[row("sampler",3)],
                    types={"_u":{"members":[dict(type="vec4",offset=0)]},
                           "_o":{"members":[dict(type="_b",offset=0,array=[0],array_stride=4)]},
                           "_b":{"members":[dict(type="uint",offset=0)]}})
    def test_vendor_valid(self):
        self.assertEqual(vendor_shape(self.vendor_fixture()),["main","0","0","0","1","0","2","ssbo","0","3"])
    def test_vendor_missing_sampler(self):
        j=self.vendor_fixture();j["separate_samplers"]=[]
        with self.assertRaisesRegex(ValueError,"vendor_population"):vendor_shape(j)
    def test_vendor_extra_descriptor(self):
        j=self.vendor_fixture();j["images"]=[dict(type="uimageBuffer",set=0,binding=4)]
        with self.assertRaisesRegex(ValueError,"vendor_population"):vendor_shape(j)
    def test_vendor_wrong_stride(self):
        j=self.vendor_fixture();j["types"]["_o"]["members"][0]["array_stride"]=8
        with self.assertRaisesRegex(ValueError,"vendor_outer_storage"):vendor_shape(j)
    def test_vendor_wrong_scalar(self):
        j=self.vendor_fixture();j["types"]["_b"]["members"][0]["type"]="float"
        with self.assertRaisesRegex(ValueError,"vendor_inner_storage"):vendor_shape(j)
    def test_vendor_collision(self):
        j=self.vendor_fixture();j["separate_samplers"][0]["binding"]=1
        with self.assertRaisesRegex(ValueError,"vendor_overlap"):vendor_shape(j)
    def test_wrong_group(self):
        with self.assertRaisesRegex(ValueError,"entry_point"):reflected_map(dict(entryPoints=[dict(mode="comp",workgroup_size=[16,1,1])]),Path("unused"))
def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("source","zip2","project","scratch","prior","flow","runner","helper","compiler","out","oracle","preflight"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_POSTFX_HISTOGRAM_NUMERIC_CONTROLS_PASS="+str(r.testsRun))
        return 0 if r.wasSuccessful() else 2
    try:
        for p in (a.source,a.zip2,a.project,a.scratch,a.prior,a.flow,a.runner,a.helper,a.compiler,a.out,a.oracle,a.preflight):safe(p)
        need(not a.out.exists() and not a.out.is_relative_to(a.source),"output_scope")
        q=run(a)
        with a.out.open("x") as o:json.dump(q,o,sort_keys=True)
        print("GT_POSTFX_HISTOGRAM_NUMERIC "+json.dumps(q,sort_keys=True));return 0
    except Exception as e:
        allowed={"owner_pin","source_population","object_digest","source_kernel","source_program","source_group","owner_rehash","source_target","entry_point","vendor_entry","vendor_population","vendor_descriptor_shape","vendor_overlap","vendor_parameter_texture_sampler","vendor_parameter_layout","vendor_outer_storage","vendor_inner_storage","vendor_word_abi","public_preflight","public_replay","oracle_receipt","oracle_replay","oracle_bin_shape","descriptor_population","descriptor_shape","descriptor_overlap","parameter_or_texture_shape","parameter_layout","texel_shape","storage_shape","module_group","source_descriptor_population","source_descriptor_join","source_resource_names","explicit_binding_join","roundtrip_layout","vendor_population","prior_module","vendor_module_pin","dispatch_failed","dispatch_output","dispatch_bounds","dispatch_nontrivial","comparison_count","prior","flow","source_rehash","output_scope","contract"}
        print("GT_POSTFX_HISTOGRAM_NUMERIC_INCONCLUSIVE="+(str(e) if type(e) is ValueError and str(e) in allowed else type(e).__name__));return 2
if __name__=="__main__":raise SystemExit(main())
