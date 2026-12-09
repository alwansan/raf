"""Authored-only packed Vulkan coordinate calibration; no inference from counts."""
import argparse,contextlib,io,json,struct,tempfile,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,sha,module_records
from tools.gt_volumetric_unity.compiled_reflection import reflect,paired
from tools.gt_volumetric_unity.authored_name_canary import name_table,arrays,common_rows,blob_rows
from tools.gt_volumetric_unity.byte_provenance import capture
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants

# Unique type per pass is an independent authored identity anchor. Single-resource
# passes are training; dual-resource passes held out. Same-type pairs unadmitted.
ARMS=((("A","2D"),),(("B","Cube"),),(("A","2D"),("B","Cube")),(("C","Cube"),("D","2D")))
def make_shader():
    s='Shader "Hidden/GTAuthoredPackedBindingCanary" {\nProperties {\n'
    for name,kind in (("A","2D"),("B","Cube"),("C","Cube"),("D","2D")):
        default='"white"' if kind=="2D" else '""'
        s+=f'_GTPacked{name} ("{name}", {kind}) = {default} {{}}\n'
    s+='}\nSubShader {\n'
    for arm in ARMS:
        s+='''Pass {
ZWrite Off Cull Off
HLSLPROGRAM
#pragma target 3.5
#pragma vertex vert
#pragma fragment frag
#pragma only_renderers vulkan
struct V { float4 p : POSITION; float2 uv : TEXCOORD0; };
struct F { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
F vert(V v) { F o; o.p=v.p; o.uv=v.uv; return o; }
'''
        terms=[]
        for i,(name,kind) in enumerate(arm):
            tex="_GTPacked"+name
            s+=f'Texture{kind}<float4> {tex};\nSamplerState sampler{tex};\n'
            uv="f.uv" if kind=="2D" else "float3(f.uv,1.0)"
            terms.append(f'{tex}.Sample(sampler{tex},{uv})*{0.25 if i==0 else 0.75}')
        s+='float4 frag(F f) : SV_Target { return '+' + '.join(terms)+'; }\nENDHLSL\n}\n'
    return s+'}\n}\n'
SHADER=make_shader()
def u32(x):
    need(type(x) is int and -(1<<31)<=x<1<<32,"word_range")
    return x&0xffffffff
def word(x):
    u=u32(x)
    return dict(serialized=x,unsigned=u,signed=u if u<1<<31 else u-(1<<32),hex=f"{u:08x}")
def instructions(raw):
    need(20<=len(raw)<=16*1024**2 and len(raw)%4==0,"extent")
    w=struct.unpack("<"+"I"*(len(raw)//4),raw)
    need(w[0]==0x07230203,"magic")
    i=5
    while i<len(w):
        size,op=w[i]>>16,w[i]&65535
        need(size>0 and i+size<=len(w),"instruction")
        yield op,w[i+1:i+size]
        i+=size
def paired_descriptors(raw,reflection):
    """Resolve direct OpLoad -> OpSampledImage to decorated uniform variables.
    No unsupported pointer or array traversal; fail closed if graph differs."""
    decorations={};variables=set();loads={};copies={};samples=[]
    for op,a in instructions(raw):
        if op==71 and len(a)>=2 and a[1] in (33,34):
            need(len(a)==3,"decoration")
            d=decorations.setdefault(a[0],{});need(a[1] not in d,"duplicate_decoration");d[a[1]]=a[2]
        elif op==59:
            need(len(a)>=3,"variable")
            if a[2]==0:variables.add(a[1]) # UniformConstant
        elif op==61:
            need(len(a)>=3,"load");loads[a[1]]=a[2]
        elif op==83:
            need(len(a)==3,"copy");copies[a[1]]=a[2]
        elif op==86:
            need(len(a)==4,"sampled_image");samples.append((a[2],a[3]))
    def root(x):
        seen=set()
        while x in copies or x in loads:
            need(x not in seen and len(seen)<32,"root_cycle");seen.add(x)
            x=copies[x] if x in copies else loads[x]
        need(x in variables and set(decorations.get(x,{}))=={33,34},"direct_descriptor")
        d=decorations[x];return d[34],d[33]
    def family(k):
        rows=reflection.get(k,[]);out={}
        for r in rows:
            key=(r["set"],r["binding"])
            need(all(type(x) is int and x>=0 for x in key) and key not in out and not r.get("array"),"reflection_coordinate")
            out[key]=r["type"]
        return out
    images=family("separate_images");samplers=family("separate_samplers")
    need(not set(images)&set(samplers),"descriptor_collision")
    pairs={(root(i),root(s)) for i,s in samples}
    need({i for i,_ in pairs}==set(images) and {s for _,s in pairs}==set(samplers),"sample_population")
    need(len(pairs)==len(images)==len(samplers),"one_to_one")
    return {images[i]:(i,s) for i,s in pairs} if len(set(images.values()))==len(images) else None
def anchored(arm,serialized,pairs):
    need(pairs is not None,"type_ambiguity")
    expected={"_GTPacked"+n:"texture"+k for n,k in arm}
    need(set(serialized)==set(expected) and set(pairs)==set(expected.values()),"identity_population")
    rows=[]
    for n,k in expected.items():
        need(len(serialized[n])==1,"duplicate_serialized_texture")
        x,y,dim=serialized[n][0];i,s=pairs[k]
        rows.append(dict(name=n,kind=k,serialized_dimension=dim,image_word=word(x),sampler_word=word(y),
                         image_coordinate=list(i),sampler_coordinate=list(s)))
    return rows
def hypotheses(rows,key,coord):
    """Enumerate simple nonoverlapping contiguous fields; report all survivors.
    Fit on singleton passes only, validate dual passes independently. No fitted
    constants, offsets, permutation, or post-hoc choice of a decoder."""
    train=[r for r in rows if r["pass"]<2];test=[r for r in rows if r["pass"]>=2]
    need(train and test,"split")
    fields=[(shift,width) for width in range(1,17) for shift in range(33-width)]
    def get(r,f):return (r[key]["unsigned"]>>f[0])&((1<<f[1])-1)
    def fits(rs,f,k):return all(get(r,f)==r[coord][k] for r in rs)
    sets=[f for f in fields if fits(train,f,0)];bindings=[f for f in fields if fits(train,f,1)]
    def mask(f):return ((1<<f[1])-1)<<f[0]
    both=[(s,b) for s in sets for b in bindings if not mask(s)&mask(b)]
    survivors=[(s,b) for s,b in both if fits(test,s,0) and fits(test,b,1)]
    # Even one surviving projection is not a proven general encoding: higher
    # set/binding bits may never vary. Expose observed variation and all counts.
    return dict(training_pairs=len(both),held_out_pairs=len(survivors),
                set_values=sorted({r[coord][0] for r in rows}),binding_values=sorted({r[coord][1] for r in rows}),
                word_values=sorted({r[key]["unsigned"] for r in rows}),
                set_fields=sorted({s for s,b in survivors}),binding_fields=sorted({b for s,b in survivors}),
                examples=[[list(s),list(b)] for s,b in survivors[:16]],general_decoder_proven=False)
def observe(a):
    import UnityPy
    p=a.private
    need(read(p/"editor-output-private",256).decode().strip()==a.run,"run_guard")
    need(read(p/"editor-exit-code",32).decode().strip()=="0","editor_exit")
    q=json.loads(read(p/"diagnostic-private.json",16384))
    need(q["runId"]==a.run and q["arm"]=="authored" and q["unityVersion"]=="2021.3.45f2","editor_identity")
    need(all(q[k] is True for k in ("guardVerified","androidVulkanOnly","assetsRemoved","sourceUnchanged","bundleBuilt","manifestPresent","shaderErrorChecked")),"editor_gate")
    need(q["gamePlayerBuilt"] is False and q["shaderHasError"] is False and q["passCount"]==len(ARMS) and q["compilerErrors"]==0 and q["phase"]=="complete","shader_gate")
    need(read(p/"input-private.shader",65536)==SHADER.encode() and sha(p/"input-private.shader",65536)==q["sourceSha256"],"source")
    need(all(x["asset_relation"]=="exact" for x in capture(p)["stages"]),"snapshots")
    need(not any((a.project/"Assets").rglob("*.shader")) and not any((a.project/"Assets").rglob("*.mat")),"assets_cleanup")
    bundle=p/"bundle/gtprobe"
    need(sha(bundle,128*1024**2)==q["bundleSha256"] and bundle.stat().st_size==q["bundleBytes"],"bundle")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
    matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/GTAuthoredPackedBindingCanary"]
    need(len(matches)==1 and list(matches[0]["platforms"])==[18],"shader_identity")
    t=matches[0];subs=t["m_ParsedForm"]["m_SubShaders"]
    need(len(subs)==1 and len(subs[0]["m_Passes"])==len(ARMS),"pass_count")
    tables=list(decoded_platforms(t));need(len(tables)==1 and tables[0][0]==18,"platform")
    entries=records(tables[0][1]);cache={};out=[];rows=[];validated=set()
    with tempfile.TemporaryDirectory(dir=p) as tmp:
        for pi,(pass_,arm) in enumerate(zip(subs[0]["m_Passes"],ARMS,strict=True)):
            names=name_table(pass_["m_NameIndices"]);v=stage_variants(pass_["progVertex"]);f=stage_variants(pass_["progFragment"])
            reflections=[];route_rows=[];pass_rows=[]
            for model,route_list,prog in ((0,v,pass_["progVertex"]),(4,f or v,pass_["progFragment"] if f else pass_["progVertex"])):
                need(len(route_list)==3,"route_population")
                unique={}
                for bucket,i,meta in route_list:
                    need(not any(meta.get(k) for k in ("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices")),"keywords")
                    idx=meta["m_BlobIndex"];need(type(idx) is int and 0<=idx<len(entries),"blob_index")
                    if idx not in cache:cache[idx]=module_records(entries[idx][1],a.decoder)
                    found=[m for models,m in cache[idx] if model in models];need(len(found)==1,"stage_module")
                    raw=found[0]
                    if raw not in unique:
                        target=Path(tmp)/f"{pi}-{model}-{len(unique)}.spv";target.write_bytes(raw)
                        unique[raw]=reflect(target,model);validated.add(raw)
                    if model==4:
                        _,textures=common_rows(prog,names)
                        coords=paired_descriptors(raw,unique[raw])
                        r=anchored(arm,textures,coords)
                        # Same identity must be retained across all three player routes.
                        if pass_rows:need(r==pass_rows,"route_drift")
                        else:pass_rows=r
                        b=blob_rows(entries,prog,bucket,i)
                        need(b is not None,"parameter_blob")
                        route_rows.append(dict(bucket=bucket,index=i,blob_member_records=sum(map(len,b[0].values())),
                            blob_texture_records=sum(map(len,b[1].values())),blob_sampler_records=sum(map(len,b[2].values()))))
                need(len(unique)==1,"unique_stage")
                reflections.append(next(iter(unique.values())))
            pair=paired(*reflections);need(pair["matched"] and pair["fragment_inputs"]>0,"paired_interface")
            need(len(pass_rows)==len(arm),"anchored_rows")
            rows.extend(dict(r,pass_=pi,**{"pass":pi}) for r in pass_rows)
            out.append(dict(ordinal=pi,stage_routes=6,paired_interface=pair,resources=pass_rows,parameter_routes=route_rows))
    return dict(status="OBSERVED_AUTHORED_PACKED_BINDING",run=a.run,source_free=True,source_snapshots_exact=6,
                validated_unique_modules=len(validated),stage_routes=len(ARMS)*6,pass_rows=out,
                image_hypotheses=hypotheses(rows,"image_word","image_coordinate"),
                sampler_hypotheses=hypotheses(rows,"sampler_word","sampler_coordinate"),
                authored_identity_anchored=True,original_binding_verified=False,runtime_parameter_semantics_verified=False,
                production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_word_signed(self):self.assertEqual(word(-1)["unsigned"],0xffffffff)
    def test_word_unsigned(self):self.assertEqual(word(0x80000000)["signed"],-(1<<31))
    def test_word_invalid(self):
        with self.assertRaises(ValueError):word(1<<32)
    def fixture(self):
        return (("A","2D"),("B","Cube")),{"_GTPackedA":[(0,1,2)],"_GTPackedB":[(2,3,4)]},{"texture2D":((0,0),(0,1)),"textureCube":((0,2),(0,3))}
    def test_anchors(self):
        a,b,c=self.fixture();self.assertEqual([r["image_coordinate"] for r in anchored(a,b,c)],[[0,0],[0,2]])
    def test_wrong_population(self):
        a,b,c=self.fixture();del c["textureCube"]
        with self.assertRaises(ValueError):anchored(a,b,c)
    def test_same_count_wrong_identity(self):
        a,b,c=self.fixture();c["texture3D"]=c.pop("textureCube")
        with self.assertRaises(ValueError):anchored(a,b,c)
    def test_duplicate_serialized(self):
        a,b,c=self.fixture();b["_GTPackedA"]*=2
        with self.assertRaises(ValueError):anchored(a,b,c)
    def test_ambiguous_type(self):
        a,b,c=self.fixture()
        with self.assertRaises(ValueError):anchored(a,b,None)
    def test_hypothesis(self):
        rows=[{"pass":i,"image_word":word((s<<8)|b),"image_coordinate":[s,b]} for i,(s,b) in enumerate(((1,2),(2,1),(3,4),(4,3)))]
        h=hypotheses(rows,"image_word","image_coordinate");self.assertGreater(h["held_out_pairs"],0);self.assertFalse(h["general_decoder_proven"])
    def test_held_out_rejection(self):
        rows=[{"pass":i,"image_word":word(w),"image_coordinate":[s,b]} for i,(w,s,b) in enumerate(((0,0,0),(0,0,0),(0,1,1)))]
        self.assertEqual(hypotheses(rows,"image_word","image_coordinate")["held_out_pairs"],0)
    def graph(self,wrong=False):
        def op(n,*a):return [(len(a)+1)<<16|n,*a]
        w=[0x07230203,0x10000,0,100,0]
        for x in (op(71,1,34,0),op(71,1,33,2),op(71,2,34,0),op(71,2,33,3),op(59,10,1,0),op(59,11,2,0),op(61,12,3,1),op(61,13,4,2),op(86,14,5,3,3 if wrong else 4)):w.extend(x)
        return struct.pack("<"+"I"*len(w),*w),{"separate_images":[dict(set=0,binding=2,type="texture2D")],"separate_samplers":[dict(set=0,binding=3,type="sampler")]}
    def test_graph(self):
        raw,r=self.graph();self.assertEqual(paired_descriptors(raw,r),{"texture2D":((0,2),(0,3))})
    def test_graph_wrong_sampler(self):
        raw,r=self.graph(True)
        with self.assertRaises(ValueError):paired_descriptors(raw,r)
    def test_graph_collision(self):
        raw,r=self.graph();r["separate_samplers"][0]["binding"]=2
        with self.assertRaises(ValueError):paired_descriptors(raw,r)
    def test_graph_missing_pair(self):
        raw,r=self.graph();r["separate_images"].append(dict(set=0,binding=4,type="textureCube"))
        with self.assertRaises(ValueError):paired_descriptors(raw,r)
    def test_shader(self):self.assertEqual(SHADER.count("HLSLPROGRAM"),4)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--selftest",action="store_true");ap.add_argument("--emit-shader",type=Path)
    for k in ("private","project","decoder","output"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run");a=ap.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_PACKED_BINDING_CONTROLS_PASS="+str(r.testsRun));return
    if a.emit_shader:
        with a.emit_shader.open("x") as f:f.write(SHADER)
        return
    try:q=observe(a)
    except Exception as e:q=dict(status="INCONCLUSIVE_AUTHORED_PACKED_BINDING",category=type(e).__name__,reason=str(e)[:120],production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_PACKED_BINDING "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()
