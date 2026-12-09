"""Authored same-type image identity by independent explicit LOD dataflow; stage-local UBO context."""
import argparse,contextlib,io,json,tempfile,unittest,struct
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,sha,module_records
from tools.gt_volumetric_unity.compiled_reflection import reflect,paired
from tools.gt_volumetric_unity.authored_name_canary import name_table,common_rows,blob_rows
from tools.gt_volumetric_unity.authored_packed_binding_canary import instructions,word
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants
from tools.gt_volumetric_unity.byte_provenance import STAGES
from tools.gt_volumetric_unity.authored_packed_shader_batch import admitted_editor,diagnostic

# The sample LOD, not declaration order, resource count, or packed word, anchors the identity.
# Opposite LOD assignments and declaration order deliberately intervene independently.
LOD=(0.25,1.25)
def stage_names(i,model):
    if model==0 and i<2:return {}
    prefix="_GTDataV" if model==0 else "_GTDataF"
    names=(prefix+"A",prefix+"B")
    return dict(zip(names,LOD if i%2==0 else LOD[::-1],strict=True))
def member_name(model):return "_GTDataVShift" if model==0 else "_GTDataFTint"
def block_name(model):return "GTDataVertex" if model==0 else "GTDataFragment"
def fixtures():
    out=[]
    for i in range(4):
        v,f=stage_names(i,0),stage_names(i,4)
        names=list(v)+list(f)
        if i in (1,2):names.reverse()
        s='Shader "Hidden/GTPackedBatch'+str(i)+'" {\nProperties {\n'
        for n in names:s+=f'{n} ("{n}", 2D) = "white" {{}}\n'
        s+='''_GTDataVShift ("Vertex shift", Vector) = (0,0,0,0)
_GTDataFTint ("Fragment tint", Vector) = (1,1,1,1)
}
SubShader { Pass {
ZWrite Off Cull Off
HLSLPROGRAM
#pragma target 3.5
#pragma vertex vert
#pragma fragment frag
#pragma only_renderers vulkan
cbuffer GTDataVertex { float4 _GTDataVShift; };
cbuffer GTDataFragment { float4 _GTDataFTint; };
struct V { float4 p : POSITION; float2 uv : TEXCOORD0; };
struct F { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
'''
        for n in names:s+=f'Texture2D<float4> {n};\nSamplerState sampler{n};\n'
        def term(n,l,uv):return f'{n}.SampleLevel(sampler{n},{uv},{l})'
        ve="v.p+_GTDataVShift"
        if v:ve+=" + 0.01*("+" + ".join(term(n,l,"v.uv") for n,l in v.items())+")"
        s+="F vert(V v) { F o; o.p="+ve+"; o.uv=v.uv; return o; }\n"
        s+="float4 frag(F f) : SV_Target { return ("+" + ".join(term(n,l,"f.uv") for n,l in f.items())+")*_GTDataFTint; }\nENDHLSL\n} }\n}\n"
        out.append(s)
    return out
FIXTURES=fixtures()

def coordinates(reflection,family):
    result={}
    for r in reflection.get(family,[]):
        key=(r["set"],r["binding"])
        need(all(type(x) is int and 0<=x<=65535 for x in key) and key not in result and not r.get("array"),"reflection_coordinate")
        result[key]=r
    return result

def lod_pairs(raw,reflection,expected_lods):
    """Follow direct OpLoad/CopyObject -> OpSampledImage -> explicit sample with float LOD.
    Unsupported instruction shapes remain unadmitted; no order-based fallback."""
    decorations={};variables=set();loads={};copies={};sampled={};samples=[];floats=set();constants={}
    for op,a in instructions(raw):
        if op==71 and len(a)>=2 and a[1] in (33,34):
            need(len(a)==3,"decoration");d=decorations.setdefault(a[0],{});need(a[1] not in d,"duplicate_decoration");d[a[1]]=a[2]
        elif op==59:
            need(len(a)>=3,"variable")
            if a[2]==0:variables.add(a[1])
        elif op==61:
            need(len(a)>=3,"load");loads[a[1]]=a[2]
        elif op==83:
            need(len(a)==3,"copy");copies[a[1]]=a[2]
        elif op==22 and len(a)==2 and a[1]==32:floats.add(a[0])
        elif op==43 and len(a)==3:constants[a[1]]=(a[0],a[2])
        elif op==86:
            need(len(a)==4 and a[1] not in sampled,"sampled_image");sampled[a[1]]=(a[2],a[3])
        elif op==88:
            # Image operands mask exactly Lod (2), no unsupported offset/bias.
            need(len(a)==6 and a[4]==2,"explicit_lod_operands");samples.append((a[2],a[5]))
        elif 87<=op<=97:
            need(False,"unsupported_image_sample")
    def follow(x,include_load):
        seen=set()
        while x in copies or (include_load and x in loads):
            need(x not in seen and len(seen)<32,"root_cycle");seen.add(x)
            x=copies[x] if x in copies else loads[x]
        return x
    def root(x):
        x=follow(x,True);need(x in variables and set(decorations.get(x,{}))=={33,34},"direct_descriptor")
        d=decorations[x];return d[34],d[33]
    images=coordinates(reflection,"separate_images");samplers=coordinates(reflection,"separate_samplers")
    need(all(r["type"]=="texture2D" for r in images.values()),"image_type")
    need(all(r["type"]=="sampler" for r in samplers.values()),"sampler_type")
    need(not set(images)&set(samplers),"descriptor_collision")
    need(len(samples)==len(sampled)==len(images)==len(samplers)==len(expected_lods),"sample_population")
    result={};used=set()
    for sample,lod in samples:
        sample=follow(sample,False);lod=follow(lod,False)
        need(sample in sampled and sample not in used and lod in constants,"sample_anchor")
        used.add(sample);typ,bits=constants[lod]
        need(typ in floats,"lod_type")
        value=struct.unpack("<f",struct.pack("<I",bits))[0]
        need(value in expected_lods and value not in result,"lod_identity")
        a,b=sampled[sample];result[value]=(root(a),root(b))
    need(set(result)==set(expected_lods) and {i for i,_ in result.values()}==set(images) and {s for _,s in result.values()}==set(samplers),"one_to_one")
    return result

def bounded(w,coord):
    # Only this literal prefix relation, not a general decoder. No name inference.
    return coord[0]==0 and 0<=coord[1]<65536 and w["unsigned"]==0x08000000+coord[1]
def texture_rows(expected,serialized,pairs,model):
    need(set(pairs)==set(expected.values()),"lod_population")
    out=[]
    for n,lod in expected.items():
        need(len(serialized.get(n,[]))==1,"serialized_texture_identity")
        x,y,dim=serialized[n][0];need(dim==2,"serialized_texture_dimension")
        i,s=pairs[lod];iw,sw=word(x),word(y)
        out.append(dict(name=n,lod=lod,model=model,image_coordinate=list(i),sampler_coordinate=list(s),image_word=iw,sampler_word=sw,
                        image_literal_relation=bounded(iw,i),sampler_literal_relation=bounded(sw,s)))
    return out

def block_row(model,serialized,reflection):
    name=member_name(model);rows=serialized.get(name,[])
    need(len(rows)==1,"serialized_member_identity")
    offset,typ,dim,array_size,block,bindings=rows[0]
    need(block==block_name(model) and offset==0 and typ==0 and dim==4 and array_size in (0,1) and len(bindings)==1,"serialized_member_layout")
    blocks=coordinates(reflection,"ubos")
    need(len(blocks)==1,"ubo_population")
    coord,r=next(iter(blocks.items()))
    m=reflection["types"][r["type"]]["members"]
    need(len(m)==1 and m[0].get("offset")==0 and m[0].get("type")=="vec4" and not m[0].get("array") and r.get("block_size")==16,"ubo_layout")
    need(not (set(blocks)&(set(coordinates(reflection,"separate_images"))|set(coordinates(reflection,"separate_samplers")))),"ubo_descriptor_collision")
    w=word(bindings[0])
    return dict(model=model,member=name,block=block,offset=offset,type="vec4",block_size=16,coordinate=list(coord),word=w,literal_relation=bounded(w,coord))

def summarize(rows):
    return dict(texture_pairs=len(rows),image_literal_matches=sum(r["image_literal_relation"] for r in rows),
                sampler_literal_matches=sum(r["sampler_literal_relation"] for r in rows),
                image_bindings=sorted({tuple(r["image_coordinate"]) for r in rows}),
                sampler_bindings=sorted({tuple(r["sampler_coordinate"]) for r in rows}))

def snapshot_gate(p):
    root=p/"batch-snapshots"
    need(root.is_dir() and not root.is_symlink() and {x.name for x in root.iterdir()}==set(STAGES),"snapshot_population")
    for stage in STAGES:
        d=root/stage
        need(d.is_dir() and not d.is_symlink(),"snapshot_directory")
        expected={"complete"}|{f"{kind}-{i}.bytes" for i in range(4) for kind in ("input","asset")}
        need({x.name for x in d.iterdir()}==expected and read(d/"complete",32)==b"complete","snapshot_members")
        for i,s in enumerate(FIXTURES):
            need(read(d/f"input-{i}.bytes",65536)==read(d/f"asset-{i}.bytes",65536)==s.encode(),"snapshot_drift")


def observe(a):
    import UnityPy
    p=a.private
    need(read(p/"editor-output-private",256).decode().strip()==a.run,"run_guard")
    need(read(p/"editor-exit-code",32).decode().strip()=="0","editor_exit")
    q=json.loads(read(p/"batch-result.json",16384));admitted_editor(q,a.run)
    for i,s in enumerate(FIXTURES):need(read(p/f"input-{i}.shader",65536)==s.encode(),"source")
    snapshot_gate(p)
    need(not any((a.project/"Assets").rglob("*.shader")) and not any((a.project/"Assets").rglob("*.mat")),"assets_cleanup")
    bundle=p/"bundle/gtprobe"
    need(sha(bundle,128*1024**2)==q["bundleSha256"] and bundle.stat().st_size==q["bundleBytes"],"bundle")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
    targets={f"Hidden/GTPackedBatch{i}" for i in range(4)};by={}
    for t in trees:
        n=t["m_ParsedForm"]["m_Name"]
        if n in targets:
            need(n not in by,"duplicate_shader");by[n]=t
    need(set(by)==targets,"shader_population")
    out=[];rows=[];blocks=[];validated=set()
    with tempfile.TemporaryDirectory(dir=p) as tmp:
        for pi in range(4):
            t=by[f"Hidden/GTPackedBatch{pi}"]
            need(list(t["platforms"])==[18],"platform")
            subs=t["m_ParsedForm"]["m_SubShaders"]
            need(len(subs)==1 and len(subs[0]["m_Passes"])==1,"pass_count")
            tables=list(decoded_platforms(t));need(len(tables)==1 and tables[0][0]==18,"platform_table")
            entries=records(tables[0][1]);cache={};pass_=subs[0]["m_Passes"][0]
            names=name_table(pass_["m_NameIndices"]);v=stage_variants(pass_["progVertex"]);f=stage_variants(pass_["progFragment"])
            reflections=[];stage_rows=[]
            for model,route_list,prog in ((0,v,pass_["progVertex"]),(4,f or v,pass_["progFragment"] if f else pass_["progVertex"])):
                expected=stage_names(pi,model);need(len(route_list)==3,"route_population")
                unique={};observed=None;routes=[]
                for bucket,i,meta in route_list:
                    need(not any(meta.get(k) for k in ("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices")),"keywords")
                    idx=meta["m_BlobIndex"];need(type(idx) is int and 0<=idx<len(entries),"blob_index")
                    if idx not in cache:cache[idx]=module_records(entries[idx][1],a.decoder)
                    found=[m for models,m in cache[idx] if model in models];need(len(found)==1,"stage_module")
                    raw=found[0]
                    if raw not in unique:
                        target=Path(tmp)/f"{pi}-{model}-{len(unique)}.spv";target.write_bytes(raw)
                        unique[raw]=reflect(target,model);validated.add(raw)
                    q=unique[raw];members,textures=common_rows(prog,names)
                    all_names=set(stage_names(pi,0))|set(stage_names(pi,4))
                    need(set(textures)<=all_names and set(expected)<=set(textures),"serialized_texture_population")
                    need(set(members)<={member_name(0),member_name(4)},"serialized_member_population")
                    pair=lod_pairs(raw,q,set(expected.values()))
                    rr=texture_rows(expected,textures,pair,model);block=block_row(model,members,q)
                    current=dict(resources=rr,ubo=block)
                    if observed is not None:need(current==observed,"route_drift")
                    else:observed=current
                    blob=blob_rows(entries,prog,bucket,i);need(blob is not None,"parameter_blob")
                    routes.append(dict(bucket=bucket,index=i,blob_records=[sum(map(len,b.values())) for b in blob]))
                need(len(unique)==1 and observed is not None,"unique_stage")
                reflections.append(next(iter(unique.values())))
                rows.extend(observed["resources"]);blocks.append(observed["ubo"])
                stage_rows.append(dict(model=model,scope="combined_vertex_table" if model==4 and not f else "stage",routes=routes,**observed))
            pair=paired(*reflections);need(pair["matched"] and pair["fragment_inputs"]>0,"paired_interface")
            out.append(dict(ordinal=pi,stage_routes=6,paired_interface=pair,stages=stage_rows))
    need(len(rows)==12 and len(blocks)==8,"total_population")
    return dict(status="OBSERVED_AUTHORED_SAME_TYPE_LOD_DATAFLOW",run=a.run,source_free=True,source_snapshots_exact=24,
                accepted_shaders=4,validated_unique_modules=len(validated),stage_routes=24,pass_rows=out,
                vertex=summarize([r for r in rows if r["model"]==0]),fragment=summarize([r for r in rows if r["model"]==4]),
                ubo_rows=len(blocks),ubo_literal_matches=sum(r["literal_relation"] for r in blocks),
                general_decoder_proven=False,original_binding_verified=False,runtime_parameter_semantics_verified=False,
                production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def graph(self,swap=False,invalid=False,duplicate=False):
        def op(n,*a):return [(len(a)+1)<<16|n,*a]
        w=[0x07230203,0x10000,0,200,0]
        for j in range(4):
            w+=op(71,j+1,34,0)+op(71,j+1,33,j)+op(59,20,j+1,0)+op(61,21,j+11,j+1)
        w+=op(22,30,32)
        for k,x in enumerate(LOD):w+=op(43,30,31+k,struct.unpack("<I",struct.pack("<f",x))[0])
        w+=op(86,40,41,11,13)+op(86,40,42,12,14)
        w+=op(88,50,51,41,60,4 if invalid else 2,32 if swap else 31)
        w+=op(88,50,52,42,60,2,32 if duplicate or not swap else 31)
        return struct.pack("<"+"I"*len(w),*w),{"separate_images":[dict(set=0,binding=i,type="texture2D") for i in (0,1)],"separate_samplers":[dict(set=0,binding=i,type="sampler") for i in (2,3)]}
    def test_graph(self):
        r,q=self.graph();self.assertEqual(lod_pairs(r,q,set(LOD)),{0.25:((0,0),(0,2)),1.25:((0,1),(0,3))})
    def test_swapped_lod(self):
        r,q=self.graph(swap=True);self.assertEqual(lod_pairs(r,q,set(LOD))[0.25],((0,1),(0,3)))
    def test_duplicate_lod(self):
        r,q=self.graph(swap=True,duplicate=True)
        with self.assertRaises(ValueError):lod_pairs(r,q,set(LOD))
    def test_unsupported_mask(self):
        r,q=self.graph(invalid=True)
        with self.assertRaises(ValueError):lod_pairs(r,q,set(LOD))
    def test_wrong_type(self):
        r,q=self.graph();q["separate_images"][0]["type"]="textureCube"
        with self.assertRaises(ValueError):lod_pairs(r,q,set(LOD))
    def test_wrong_pair_population(self):
        r,q=self.graph();q["separate_samplers"].pop()
        with self.assertRaises(ValueError):lod_pairs(r,q,set(LOD))
    def test_descriptor_collision(self):
        r,q=self.graph();q["separate_samplers"][0]["binding"]=0
        with self.assertRaises(ValueError):lod_pairs(r,q,set(LOD))
    def test_marker_literal(self):self.assertTrue(bounded(word(0x08000003),(0,3)))
    def test_wrong_marker(self):self.assertFalse(bounded(word(0x18000003),(0,3)))
    def test_wrong_set(self):self.assertFalse(bounded(word(0x08000003),(1,3)))
    def test_wrong_binding(self):self.assertFalse(bounded(word(0x08000003),(0,4)))
    def test_same_count_wrong_mapping(self):
        r,q=self.graph();pairs=lod_pairs(r,q,set(LOD));expected={"A":0.25,"B":1.25}
        sr={"A":[(0x08000001,0x08000003,2)],"B":[(0x08000000,0x08000002,2)]}
        self.assertEqual(summarize(texture_rows(expected,sr,pairs,4))["image_literal_matches"],0)
    def test_ubo(self):
        m={member_name(0):[(0,0,4,0,block_name(0),(0x08000004,))]}
        q={"ubos":[dict(type="_1",set=0,binding=4,block_size=16)],"types":{"_1":{"members":[dict(type="vec4",offset=0)]}}}
        self.assertTrue(block_row(0,m,q)["literal_relation"])
        q["types"]["_1"]["members"][0]["offset"]=16
        with self.assertRaises(ValueError):block_row(0,m,q)
    def test_fixture(self):
        self.assertEqual(len(set(FIXTURES)),4)
        for i,s in enumerate(FIXTURES):
            self.assertEqual(s.count("HLSLPROGRAM"),1);self.assertEqual(s.count("ENDHLSL"),1)
            self.assertEqual(s.count(".SampleLevel("),2 if i<2 else 4)
            self.assertIn(f'Hidden/GTPackedBatch{i}',s)
    def test_intervention(self):
        self.assertNotEqual(stage_names(0,4),stage_names(1,4))
        self.assertEqual(set(stage_names(2,0).values()),set(LOD))

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--selftest",action="store_true");ap.add_argument("--emit-shaders",type=Path)
    for k in ("private","project","decoder","output"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run");a=ap.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_SAME_TYPE_LOD_CONTROLS_PASS="+str(r.testsRun));return
    if a.emit_shaders:
        for i,s in enumerate(FIXTURES):
            with (a.emit_shaders/f"input-{i}.shader").open("x") as f:f.write(s)
        return
    d=diagnostic(a.private,a.run);print("GT_SAME_TYPE_LOD_EDITOR "+json.dumps(d,sort_keys=True))
    try:q=observe(a)
    except Exception as e:q=dict(status="INCONCLUSIVE_AUTHORED_SAME_TYPE_LOD_DATAFLOW",category=type(e).__name__,reason=str(e)[:120],editor=d,production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_SAME_TYPE_LOD "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()
