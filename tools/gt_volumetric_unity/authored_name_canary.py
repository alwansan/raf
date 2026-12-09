"""Source-free Unity name/coordinate calibration. Matching shapes are candidates, never identity."""
import argparse,contextlib,io,json,struct,tempfile,unittest
from pathlib import Path
from tools.gt_volumetric_unity.audit import need,read,sha,module_records
from tools.gt_volumetric_unity.compiled_reflection import reflect,members,resources,paired
from tools.gt_volumetric_unity.byte_provenance import capture
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import stage_variants
from scripts.a12_shader_parameter_decode import parse_parameter_blob

SHADER = """Shader "Hidden/GTAuthoredNameCanary" {
Properties {
_GTCanaryVShift ("Shift", Vector) = (0,0,0,0)
_GTCanaryVScale ("Scale", Vector) = (1,1,1,1)
_GTCanaryTint ("Tint", Vector) = (1,1,1,1)
_GTCanaryTexA ("A", 2D) = "white" {}
_GTCanaryTexB ("B", 2D) = "black" {}
}
SubShader { Pass {
ZWrite Off Cull Off
HLSLPROGRAM
#pragma target 3.5
#pragma vertex vert
#pragma fragment frag
#pragma only_renderers vulkan
cbuffer GTCanaryVertex { float4 _GTCanaryVShift; float4 _GTCanaryVScale; };
cbuffer GTCanaryFragment { float4 _GTCanaryTint; };
Texture2D<float4> _GTCanaryTexA;
Texture2D<float4> _GTCanaryTexB;
SamplerState sampler_GTCanaryTexA;
SamplerState sampler_GTCanaryTexB;
struct V { float4 p : POSITION; float2 uv : TEXCOORD0; };
struct F { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
F vert(V v) {
 F o; o.p=float4(v.p.xy*_GTCanaryVScale.xy+_GTCanaryVShift.xy,v.p.zw);
 o.uv=v.uv; return o;
}
float4 frag(F f) : SV_Target {
 return (_GTCanaryTexA.Sample(sampler_GTCanaryTexA,f.uv)*0.25+
 _GTCanaryTexB.Sample(sampler_GTCanaryTexB,f.uv)*0.75)*_GTCanaryTint;
}
ENDHLSL
} }
}
"""
MEMBERS={0:("_GTCanaryVShift","_GTCanaryVScale"),4:("_GTCanaryTint",)}
IMAGES=("_GTCanaryTexA","_GTCanaryTexB")
SAMPLERS=("sampler_GTCanaryTexA","sampler_GTCanaryTexB")

def name_table(rows):
    need(type(rows) is list and len(rows)<=4096,"name_rows")
    out={}
    for name,index in rows:
        need(type(name) is str and type(index) is int and 0<=index<=65535
             and index not in out and name not in out.values(),"name_index")
        out[index]=name
    return out

def arrays(obj,key):
    value=obj.get(key)
    need(type(value) is list and len(value)<=4096,"array")
    return value

def common_rows(program,names):
    p=program.get("m_CommonParameters")
    need(type(p) is dict,"common")
    m={};t={};blocks={}
    def add(out,n,row):out.setdefault(n,[]).append(row)
    for b in arrays(p,"m_ConstantBufferBindings"):
        add(blocks,names[b["m_NameIndex"]],b["m_Index"])
    for b in arrays(p,"m_ConstantBuffers"):
        name=names[b["m_NameIndex"]]
        for v in arrays(b,"m_VectorParams"):
            add(m,names[v["m_NameIndex"]],(v["m_Index"],v["m_Type"],v["m_Dim"],v["m_ArraySize"],name,tuple(blocks.get(name,[]))))
        # Matrices/structs intentionally not mapped: this canary uses vectors only.
    for v in arrays(p,"m_TextureParams"):
        add(t,names[v["m_NameIndex"]],(v["m_Index"],v["m_SamplerIndex"],v["m_Dim"]))
    return m,t

def blob_rows(entries,program,bucket,i):
    if bucket is None:return None
    idx=program["m_ParameterBlobIndices"][bucket][i]
    need(type(idx) is int and 0<=idx<len(entries),"parameter_index")
    layout={};q=parse_parameter_blob(entries[idx][1],private_layout=layout)
    need(q["bytes_consumed"]==len(entries[idx][1]),"parameter_extent")
    m={};t={};s={}
    for b in layout["groups"]:
        for v in b["members"]:
            m.setdefault(v["name"],[]).append((v["index"],v["type"],v["rows"],v["columns"],v["array_size"],v["matrix"],b["name"]))
    for v in layout["resources"]:
        if v["kind"] in (0,4):
            (t if v["kind"]==0 else s).setdefault(v["name"],[]).append((v["index"],v["extra_value"]))
    return m,t,s

def debug_names(raw):
    need(len(raw)>=20 and len(raw)%4==0,"spirv_extent")
    w=struct.unpack("<"+"I"*(len(raw)//4),raw)
    need(w[0]==0x07230203,"spirv_magic")
    n=set();m=set();i=5
    while i<len(w):
        size,op=w[i]>>16,w[i]&65535
        need(size>0 and i+size<=len(w),"instruction")
        if op in (5,6):
            start=i+(2 if op==5 else 3)
            need(start<i+size,"debug_operand")
            b=struct.pack("<"+"I"*(i+size-start),*w[start:i+size])
            need(b"\0" in b,"debug_string")
            (n if op==5 else m).add(b.split(b"\0",1)[0].decode("utf-8"))
        i+=size
    return n,m

def partition(expected,rows):
    return dict(expected=len(expected),exact=sum(len(rows.get(n,[]))==1 for n in expected),
                missing=sum(not rows.get(n) for n in expected),ambiguous=sum(len(rows.get(n,[]))>1 for n in expected))

def candidate_count(rows):
    return "none" if not rows else "unique_candidate" if len(rows)==1 else "ambiguous"

def layout_candidates(expected,serialized,reflected):
    out=[]
    for n in expected:
        r=serialized.get(n,[])
        if len(r)!=1:
            out.append("serialized_missing_or_ambiguous");continue
        offset,typ,dim,array_size,_,_=r[0]
        if typ!=0 or dim!=4 or array_size not in (0,1):
            out.append("unsupported_shape");continue
        # Only offset/shape. Even a unique hit is not an identity or binding proof.
        hits=[v for vs in reflected.values() for v in vs
              if v.get("offset")==offset and v.get("type")=="vec4" and not v.get("array")]
        out.append(candidate_count(hits))
    return out

def coordinate_candidates(expected,serialized,reflected,coord):
    out=[]
    for n in expected:
        r=serialized.get(n,[])
        if len(r)!=1:
            out.append("serialized_missing_or_ambiguous");continue
        slot=r[0][coord]
        if type(slot) is not int or not 0<=slot<65535:
            out.append("unsupported_slot");continue
        # Compare binding number and declared set zero only; Unity remapping may differ.
        hits=[v for vs in reflected.values() for v in vs if v[:2]==(0,slot)]
        out.append(candidate_count(hits))
    return out

def observe(a):
    import UnityPy
    p=a.private
    need(read(p/"editor-output-private",256).decode().strip()==a.run,"run_guard")
    need(read(p/"editor-exit-code",32).decode().strip()=="0","editor_exit")
    q=json.loads(read(p/"diagnostic-private.json",16384))
    need(q["runId"]==a.run and q["arm"]=="authored" and q["unityVersion"]=="2021.3.45f2","editor_identity")
    need(all(q[k] is True for k in ("guardVerified","androidVulkanOnly","assetsRemoved","sourceUnchanged","bundleBuilt","manifestPresent","shaderErrorChecked")),"editor_gate")
    need(q["gamePlayerBuilt"] is False and q["shaderHasError"] is False and q["passCount"]==1 and q["compilerErrors"]==0 and q["phase"]=="complete","shader_gate")
    need(read(p/"input-private.shader",65536)==SHADER.encode() and sha(p/"input-private.shader",65536)==q["sourceSha256"],"source")
    need(all(x["asset_relation"]=="exact" for x in capture(p)["stages"]),"source_snapshots")
    need(not any((a.project/"Assets").rglob("*.shader")) and not any((a.project/"Assets").rglob("*.mat")),"assets_cleanup")
    bundle=p/"bundle/gtprobe"
    need(sha(bundle,128*1024**2)==q["bundleSha256"] and bundle.stat().st_size==q["bundleBytes"],"bundle")
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(bundle)).objects if o.type.name=="Shader"]
    matches=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/GTAuthoredNameCanary"]
    need(len(matches)==1 and list(matches[0]["platforms"])==[18],"shader_identity")
    t=matches[0];subs=t["m_ParsedForm"]["m_SubShaders"]
    need(len(subs)==1 and len(subs[0]["m_Passes"])==1,"pass")
    pass_=subs[0]["m_Passes"][0];names=name_table(pass_["m_NameIndices"])
    tables=list(decoded_platforms(t));need(len(tables)==1 and tables[0][0]==18,"platform")
    entries=records(tables[0][1])
    v=stage_variants(pass_["progVertex"]);f=stage_variants(pass_["progFragment"])
    rows=[];reflections=[];cache={}
    with tempfile.TemporaryDirectory(dir=p) as tmp:
        for model,route_list,prog,scope in ((0,v,pass_["progVertex"],"vertex"),(4,f or v,pass_["progFragment"] if f else pass_["progVertex"],"fragment" if f else "combined_vertex_table")):
            need(0<len(route_list)<=16,"route_population")
            expected=MEMBERS[model];images=IMAGES if model==4 else ();samplers=SAMPLERS if model==4 else ()
            try:cm,ct=common_rows(prog,names);common_status="decoded"
            except (ValueError,KeyError,TypeError,IndexError):cm,ct={},{ };common_status="unadmitted"
            unique={}
            for bucket,i,meta in route_list:
                need(not any(meta.get(k) for k in ("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices")),"unexpected_keywords")
                idx=meta["m_BlobIndex"];need(type(idx) is int and 0<=idx<len(entries),"blob_index")
                if idx not in cache:cache[idx]=module_records(entries[idx][1],a.decoder)
                found=[m for models,m in cache[idx] if model in models];need(len(found)==1,"stage_module")
                raw=found[0]
                if raw not in unique:
                    target=Path(tmp)/("module-"+str(model)+"-"+str(len(unique))+".spv");target.write_bytes(raw)
                    unique[raw]=reflect(target,model)
                r=unique[raw];dn,dm=debug_names(raw);rm,_=members(r)
                ri,rs=resources(r,"separate_images"),resources(r,"separate_samplers")
                try:
                    b=blob_rows(entries,prog,bucket,i);blob_status="decoded" if b is not None else "no_player_index"
                except (ValueError,KeyError,TypeError,IndexError,UnicodeError):b=None;blob_status="unadmitted"
                bm,bt,bs=b or ({},{},{})
                rows.append(dict(model=model,scope=scope,bucket=bucket,index=i,common_status=common_status,blob_status=blob_status,
                    name_table_hits=sum(n in names.values() for n in (*expected,*images,*samplers)),
                    common_members=partition(expected,cm),common_textures=partition(images,ct),
                    blob_members=partition(expected,bm),blob_textures=partition(images,bt),blob_samplers=partition(samplers,bs),
                    raw_debug_member_hits=sum(n in dm for n in expected),raw_debug_resource_hits=sum(n in dn for n in (*images,*samplers)),
                    raw_debug_member_name_count=len(dm),raw_debug_object_name_count=len(dn),
                    reflected_members=partition(expected,rm),reflected_images=partition(images,ri),reflected_samplers=partition(samplers,rs),
                    reflected_member_population=sum(map(len,rm.values())),reflected_image_population=sum(map(len,ri.values())),
                    reflected_sampler_population=sum(map(len,rs.values())),
                    member_layout_candidates=layout_candidates(expected,cm,rm),
                    image_coordinate_candidates=coordinate_candidates(images,ct,ri,0),
                    sampler_coordinate_candidates=coordinate_candidates(images,ct,rs,1)))
            need(len(unique)==1,"unique_stage")
            reflections.append(next(iter(unique.values())))
    pair=paired(*reflections);need(pair["matched"] and pair["fragment_inputs"]>0,"paired_interface")
    return dict(status="OBSERVED_AUTHORED_NAME_CANARY",run=a.run,source_free=True,source_snapshots_exact=6,
                selected_modules_validated=2,stage_rows=rows,paired_interface=pair,
                original_binding_verified=False,runtime_parameter_semantics_verified=False,
                coordinate_candidates_are_not_identity=True,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_names(self):self.assertEqual(name_table([("a",0),("b",1)]),{0:"a",1:"b"})
    def test_duplicate_index(self):
        with self.assertRaises(ValueError):name_table([("a",0),("b",0)])
    def test_duplicate_name(self):
        with self.assertRaises(ValueError):name_table([("a",0),("a",1)])
    def test_partition(self):self.assertEqual(partition(("a","b","c"),{"a":[0],"b":[1,2]}),dict(expected=3,exact=1,missing=1,ambiguous=1))
    def test_layout(self):
        s={"a":[(16,0,4,0,"B",(0,))]};r={"x":[dict(offset=16,type="vec4",array=None)]}
        self.assertEqual(layout_candidates(("a",),s,r),["unique_candidate"])
        r["y"]=r["x"];self.assertEqual(layout_candidates(("a",),s,r),["ambiguous"])
    def test_wrong_offset(self):
        self.assertEqual(layout_candidates(("a",),{"a":[(16,0,4,0,"B",())]},{"x":[dict(offset=0,type="vec4")]}),["none"])
    def test_wrong_shape(self):
        self.assertEqual(layout_candidates(("a",),{"a":[(16,0,4,0,"B",())]},{"x":[dict(offset=16,type="vec2")]}),["none"])
    def test_unadmitted_shape(self):
        self.assertEqual(layout_candidates(("a",),{"a":[(16,1,4,0,"B",())]},{}),["unsupported_shape"])
    def test_coordinate(self):
        self.assertEqual(coordinate_candidates(("a",),{"a":[(3,4,2)]},{"b":[(0,3,"texture2D",None)]},0),["unique_candidate"])
        self.assertEqual(coordinate_candidates(("a",),{"a":[(3,4,2)]},{"b":[(1,3,"texture2D",None)]},0),["none"])
    def test_unassociated(self):self.assertEqual(coordinate_candidates(("a",),{"a":[(3,-1,2)]},{},1),["unsupported_slot"])
    def test_debug(self):
        raw=struct.pack("<9I",0x07230203,0x10000,0,5,0,(4<<16)|6,2,0,97)
        self.assertEqual(debug_names(raw),(set(),{"a"}))
    def test_no_debug(self):
        self.assertEqual(debug_names(struct.pack("<5I",0x07230203,0x10000,0,1,0)),(set(),set()))
    def test_bad_debug(self):
        with self.assertRaises(ValueError):debug_names(struct.pack("<6I",0x07230203,0x10000,0,1,0,(9<<16)|5))

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--selftest",action="store_true");ap.add_argument("--emit-shader",type=Path)
    for k in ("private","project","decoder","output"):ap.add_argument("--"+k,type=Path)
    ap.add_argument("--run");a=ap.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_AUTHORED_NAME_CONTROLS_PASS="+str(r.testsRun));return
    if a.emit_shader:
        with a.emit_shader.open("x") as f:f.write(SHADER)
        return
    try:q=observe(a)
    except Exception as e:
        q=dict(status="INCONCLUSIVE_AUTHORED_NAME_CANARY",category=type(e).__name__,reason=str(e)[:120],
               production=False,device=False,XAPK=False)
    with a.output.open("x") as f:json.dump(q,f,sort_keys=True)
    print("GT_AUTHORED_NAME_CANARY "+json.dumps(q,sort_keys=True))
    raise SystemExit(0 if q["status"].startswith("OBSERVED_") else 2)
if __name__=="__main__":main()
