"""Private exact source CB name/slot/extent join and authored matrix-only raster candidate."""
import argparse,hashlib,json,math,re,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.b09_stage_original_spectrum import _selected_original, _variant_key
from scripts.b09_translate_original_spectrum import validate_packet
from scripts.verify_targeted_lfs_compute_sources import EXPECTED,verify_sources
from scripts.b09_spectrum_topology_contract import OWNER
from scripts.w1_recover_depth_passes import stage_variants
from scripts.w1_recover_graphics_programs import translate
from scripts.b20_foam_cb_descriptor_lineage import reflect
from scripts.t3_particle108_original_dxbc_operand_bindings import _private_stage_layout
from scripts.gt_spectrum_original_sampler_source_bridge import source_bind_stage
from scripts.gt_spectrum_private_stage_buffer_isolation import RESTORE
from scripts.b25_foam_cb_namebridge import original_name_registry
from tools.gt_spectrum_vertex_clip_probe.stage import parse, BUFFER, BANK, fields, ENTRY
from scripts.w1_rebind_depth_resources import signature_inputs
from tools.gt_spectrum_raster_isolation.stage import generate
from tools.gt_spectrum_fragment_member_raster.output_contract import collect as collect_output_contract, selftest as output_contract_selftest
PASSES=(2,5)
BUILTIN_MATRICES={"unity_ObjectToWorld","unity_WorldToObject","unity_MatrixVP","unity_MatrixV",
    "unity_MatrixP","unity_MatrixInvV","unity_MatrixInvP","unity_MatrixInvVP",
    "glstate_matrix_projection","glstate_matrix_modelview0","glstate_matrix_mvp",
    "unity_MatrixMVP","unity_MatrixMV","unity_MatrixITMV","unity_MatrixTMV",
    "unity_CameraProjection","unity_CameraInvProjection","unity_WorldToCamera","unity_CameraToWorld"}
def req(ok,why):
    if not ok:raise ValueError(why)
def numeric_bank_join(banks,dxbc_layout,reflection,serialized_slots):
    """Join only checked explicit coordinates and declared spans. Never parse array aliases.

    DXBC immediate DCL CB slot/count, reflected original SPIR-V set0 binding
    and extent, and the exact retranslated HLSL register/count must agree.
    This is a numeric-coordinate diagnostic, not proof of Unity runtime upload.
    """
    declared={}
    for family,opcode,indices in dxbc_layout:
        req(family=="cbuffer" and opcode==89 and len(indices)==2,"unexpected_vertex_resource")
        slot,count=indices
        req(type(slot) is int and 0<=slot<16 and type(count) is int and 0<count<=64 and slot not in declared,"dcl_geometry")
        declared[slot]=count
    req(declared and set(declared)<=set(serialized_slots),"dcl_serialized_slot")
    ubos={}
    for row in reflection.get("ubos",[]):
        slot,size=row.get("binding"),row.get("block_size")
        req(row.get("set")==0 and type(slot) is int and slot not in ubos and type(size) is int and size>0 and size%16==0,"reflected_ubo")
        ubos[slot]=size//16
    for key in ("textures","separate_images","separate_samplers","images","ssbos","storage_images","push_constants"):
        req(not reflection.get(key),"unexpected_reflected_resource")
    translated={}
    for b in banks:
        slot,count=b["register"],b["count"]
        req(type(slot) is int and slot not in translated and type(count) is int and count>0,"translated_bank")
        translated[slot]=count
    req(declared==ubos==translated,"numeric_slot_extent_mismatch")
    return declared

def selftest():
    b=[{"register":1,"count":4,"members":[{"name":"arbitrary_alias_A"}]},
       {"register":3,"count":4,"members":[{"name":"unrelated_alias_B"}]}]
    dx=(("cbuffer",89,(1,4)),("cbuffer",89,(3,4)))
    r={"ubos":[{"set":0,"binding":3,"block_size":64},{"set":0,"binding":1,"block_size":64}]}
    req(numeric_bank_join(b,dx,r,{1,3})=={1:4,3:4},"positive")
    for bad_b,bad_dx,bad_r,bad_s in (
        (b+[b[0]],dx,r,{1,3}),
        (b,dx+(dx[0],),r,{1,3}),
        (b,dx,{"ubos":[{"set":0,"binding":3,"block_size":80},r["ubos"][1]]},{1,3}),
        (b,dx,r,{1}),
        (b,dx,{"ubos":r["ubos"],"textures":[{}]},{1,3}),
        ([{**b[0],"register":2},b[1]],dx,r,{1,3})):
        try:numeric_bank_join(bad_b,bad_dx,bad_r,bad_s)
        except ValueError:pass
        else:raise ValueError("negative_slot_control")
    print("GT_MATRIX_7_NUMERIC_SLOT_CONTROLS_PASS")

def bind(common,registry,banks,dxbc_layout,reflection):
    buffers=common["m_ConstantBuffers"];bindings=common["m_ConstantBufferBindings"]
    req(isinstance(buffers,list) and isinstance(bindings,list) and 0<len(buffers)<=16 and len(buffers)==len(bindings),"source_buffers")
    byname={x["m_NameIndex"]:x for x in buffers}
    slots={x["m_Index"]:x["m_NameIndex"] for x in bindings}
    req(len(byname)==len(buffers)==len(slots) and set(byname)==set(slots.values()),"ambiguous_slot")
    declared=numeric_bank_join(banks,dxbc_layout,reflection,slots)
    result=[]
    for b in banks:
        slot=b["register"]
        req(slot in declared,"numeric_slot_missing")
        idx=slots[slot];req(idx in registry,"source_cb_name")
        source=byname[idx];size=source["m_Size"]
        req(type(size) is int and size>=b["count"]*16 and size<=65536,"source_extent")
        members=[];occupied=set()
        for kind,key,dim_key in (("matrix","m_MatrixParams","m_RowCount"),("vector","m_VectorParams","m_Dim")):
            for m in source[key]:
                name=registry[m["m_NameIndex"]];off=m["m_Index"];dim=m[dim_key];arr=m["m_ArraySize"];typ=m["m_Type"]
                req(type(off) is int and off>=0 and off%4==0 and type(dim) is int and 1<=dim<=4
                    and type(arr) is int and arr>=0 and type(typ) is int,"source_member_geometry")
                # Source numeric index is interpreted as byte offset only for this diagnostic.
                # Unsupported arrays/types are not assigned, and never become a guessed matrix.
                full=kind=="matrix" and dim==4 and arr==0 and typ==0 and off%16==0
                if full:
                    req(off+64<=size,"matrix_outside_source")
                    lane=set(range(off//16,off//16+4));req(not occupied&lane,"matrix_overlap");occupied|=lane
                if full and off+64<=b["count"]*16:
                    covered=any(mb["offset"]<=off//16 and off//16+4<=mb["offset"]+mb["count"] for mb in b["members"])
                    req(covered,"matrix_outside_translated_member")
                    members.append({"offset":off//16,"builtin":name in BUILTIN_MATRICES,"name":name})
        result.append({"name":b["name"],"count":b["count"],"source_slot":slot,"source_size":size,"matrices":members,
            "source_member_count":len(source["m_VectorParams"])+len(source["m_MatrixParams"])})
    req(result and sum(len(b["matrices"]) for b in result)>0,"no_eligible_matrix")
    return result
# Exact public Unity builtin aliases only; no source-private or guessed property.
BUILTIN_EXPRESSIONS={
    "unity_ObjectToWorld":"unity_ObjectToWorld","unity_WorldToObject":"unity_WorldToObject",
    "unity_MatrixVP":"UNITY_MATRIX_VP","unity_MatrixV":"UNITY_MATRIX_V",
    "unity_MatrixP":"UNITY_MATRIX_P","unity_MatrixMVP":"UNITY_MATRIX_MVP",
    "unity_MatrixMV":"UNITY_MATRIX_MV","unity_MatrixITMV":"UNITY_MATRIX_IT_MV",
    "unity_MatrixTMV":"UNITY_MATRIX_T_MV",
    "glstate_matrix_projection":"UNITY_MATRIX_P","glstate_matrix_modelview0":"UNITY_MATRIX_MV",
    "glstate_matrix_mvp":"UNITY_MATRIX_MVP"
}
ARMS=("authored_control","default","semantic_only","builtin_columns","builtin_rows",
      "semantic_builtin_columns","semantic_builtin_rows")
def source_semantics(vs,original):
    match=re.search(r"\bstruct\s+SPIRV_Cross_Input\s*\{([^{}]+)\}\s*;",vs,re.S)
    req(match is not None,"input_struct")
    found=set()
    def replace(m):
        n=int(m.group(1))
        req(n in original and n not in found,"input_register")
        value=original[n].upper()
        req(re.fullmatch(r"(?:POSITION|TEXCOORD|NORMAL|TANGENT|COLOR)\d+",value) is not None,"unsupported_semantic")
        found.add(n);return ": "+value
    body=re.sub(r":\s*TEXCOORD(\d+)\b",replace,match.group(1))
    req(found==set(original) and len(fields(vs,"SPIRV_Cross_Input"))==len(original),"input_signature")
    return vs[:match.start(1)]+body+vs[match.end(1):],len(found)

def matrix_reads(vs,banks,rows,columns):
    req(len(banks)==len(rows),"bank_join")
    # Transform only reads in code outside CB declarations; retain all declarations,
    # other reads and arithmetic. Column/row orientations are separate hypotheses.
    matches=list(BUFFER.finditer(vs))
    req(len(matches)==len(banks),"cb_declaration_count")
    counts=[];replacements={}
    for b,row in zip(banks,rows):
        req(b["name"]==row["name"] and b["count"]==row["count"],"bank_identity")
        for m in row["matrices"]:
            name=m["name"]
            if not m["builtin"]:continue
            req(name in BUILTIN_EXPRESSIONS,"unmapped_public_matrix")
            for member in b["members"]:
                start=member["offset"];offset=m["offset"]-start
                if 0<=offset and offset+4<=member["count"]:
                    arr=member["name"]
                    req(arr not in replacements,"matrix_array_ambiguity")
                    replacements[arr]=(offset,BUILTIN_EXPRESSIONS[name])
    req(len(replacements)==2,"two_matrix_arrays")
    seen={name:0 for name in replacements}
    def segment(text):
        for arr,(off,expr) in replacements.items():
            pattern=re.compile(r"\b"+re.escape(arr)+r"\s*\[\s*(\d+)u?\s*\]")
            def sub(m):
                idx=int(m.group(1))
                if not off<=idx<off+4:return m.group(0)
                seen[arr]+=1
                value="transpose("+expr+")" if columns else expr
                return "("+value+")["+str(idx-off)+"]"
            text=pattern.sub(sub,text)
            # Other registers of the same bank are preserved. Dynamic access
            # is rejected because it may reach the mapped matrix lanes.
            req(not re.search(r"\b"+re.escape(arr)+r"\s*\[\s*(?!\d+u?\s*\])[^\]]+\]",text),"dynamic_matrix_access")
        return text
    chunks=[];at=0
    for m in matches:
        chunks.extend([segment(vs[at:m.start()]),m.group(0)]);at=m.end()
    chunks.append(segment(vs[at:]))
    req(all(n>0 for n in seen.values()),"missing_matrix_reads")
    return '#include "UnityCG.cginc"\n'+"".join(chunks),list(seen.values())

def probe_selftest():
    selftest()
    vs="struct SPIRV_Cross_Input {\n float4 p : TEXCOORD0;\n float2 uv : TEXCOORD1;\n};\n"
    result,n=source_semantics(vs,{0:"POSITION0",1:"TEXCOORD0"})
    req(n==2 and "POSITION0" in result,"semantic_positive")
    for original in ({0:"POSITION0"},{0:"POSITION0",1:"SV_VertexID0"}):
        try:source_semantics(vs,original)
        except ValueError:pass
        else:raise ValueError("semantic_negative")
    b=[{"name":"B0","count":4,"members":[{"name":"x","offset":0,"count":4}]},
       {"name":"B1","count":4,"members":[{"name":"y","offset":0,"count":4}]}]
    r=[{"name":"B0","count":4,"matrices":[{"offset":0,"builtin":True,"name":"unity_ObjectToWorld"}]},
       {"name":"B1","count":4,"matrices":[{"offset":0,"builtin":True,"name":"unity_MatrixVP"}]}]
    v="cbuffer B0 : register(b0) { float4 x[4] : packoffset(c0); };\ncbuffer B1 : register(b1) { float4 y[4] : packoffset(c0); };\nfloat4 z=x[0u]+y[3];"
    c,counts=matrix_reads(v,b,r,True)
    req(counts==[1,1] and "transpose(unity_ObjectToWorld)" in c and "float4 x[4]" in c,"column_positive")
    c,counts=matrix_reads(v,b,r,False)
    req("transpose(" not in c and "(UNITY_MATRIX_VP)[3]" in c,"row_positive")
    try:matrix_reads(v.replace("x[0u]","x[i]"),b,r,True)
    except ValueError:pass
    else:raise ValueError("dynamic_negative")
    print("GT_BUILTIN_6_NEW_CONTROLS_PASS")

# Only runner-private declarations, never printed or uploaded.
def fragment_banks(fs):
    result=[];seen=set()
    for match in BUFFER.finditer(fs):
        name,reg,body=match.groups()
        members=list(BANK.finditer(body))
        req(members and not BANK.sub("",body).strip(),"fragment_bank_shape")
        req(name not in seen,"fragment_bank_duplicate");seen.add(name)
        slots=[];used=set()
        for m in members:
            member,count,offset=m.group(1),int(m.group(2)),int(m.group(3))
            req(0<count<=64 and 0<=offset<64 and count+offset<=64,"fragment_bank_bounds")
            for index in range(count):
                slot=offset+index
                req(slot not in used,"fragment_bank_overlap");used.add(slot)
                slots.append({"offset":slot,"expression":member+"["+str(index)+"]"})
        req(0<len(result)<8 or len(result)==0,"fragment_bank_limit")
        result.append({"name":name,"count":max(used)+1,"declaration":match.group(0),"slots":slots})
    req(len(result)==len(re.findall(r"\bcbuffer\s+",fs)),"fragment_bank_parse")
    return result

def witness_shader(name,fragment):
    return '''Shader "Hidden/GT/FragmentWitness/'''+name+'''" {
SubShader { Pass {
Cull Off
ZWrite Off
ZTest Always
Blend Off
ColorMask RGBA
HLSLPROGRAM
#pragma target 5.0
#pragma vertex vert
#pragma fragment frag
#include "UnityCG.cginc"
float4 vert(float4 p:POSITION):SV_POSITION { return UnityObjectToClipPos(p); }
'''+fragment+'''
ENDHLSL
} }
Fallback Off
}
'''

def prepare_isolation(project,parsed,candidate,variant):
    from scripts.gt_spectrum_private_stage_buffer_isolation import STAGE_BRANCH
    props=[x["m_Name"] for x in parsed["m_PropInfo"]["m_Props"] if x["m_Type"]==4]
    req(len(props)==2 and len(set(props))==2 and all(re.fullmatch(r"[A-Za-z_]\w*",x) for x in props),"source_properties")
    req(hashlib.sha256(candidate.encode()).hexdigest()==(
        "ba799db4f131ab0b9fdc790f85e8671a44768be58a9e34a65ac04fdc1640adbb" if variant==0 else
        "a55a291cd8d860e2f72e852f9c09b2195c864058b9bebb960dc44743f31acdc5"),"prior_candidate_sha")
    for i,name in enumerate(props):
        text=witness_shader("texture-"+str(i),"Texture2D<float4> "+name+";\nfloat4 frag():SV_Target { return "+name+".Load(int3(0,0,0)); }")
        (project/"Assets"/f"FragmentTexture-{i}.shader").write_text(text)
    matches=list(STAGE_BRANCH.finditer(candidate));req(len(matches)==7,"candidate_topology")
    private=[];safe=[]
    for p in PASSES:
        fs=matches[p].group(4)
        vs=matches[p].group(2)
        banks=fragment_banks(fs)
        vertex_names={m.group(1) for m in BUFFER.finditer(vs)}
        registry=original_name_registry(parsed["m_SubShaders"][0]["m_Passes"][p]["m_NameIndices"])
        common=parsed["m_SubShaders"][0]["m_Passes"][p]["progFragment"]["m_CommonParameters"]
        active=[registry[row["m_NameIndex"]] for row in common["m_TextureParams"]]
        req(len(active)==len(set(active)) and set(active)<=set(props),"source_texture_names")
        spec=[];counts=[]
        for b,bank in enumerate(banks):
            witnesses=[]
            for slot in bank["slots"]:
                offset=slot["offset"]
                name=f"{p}-{b}-{offset}"
                text=witness_shader(name,bank["declaration"]+"\nfloat4 frag():SV_Target { return "+slot["expression"]+"; }")
                path=f"Assets/FragmentCB-{name}.shader"
                (project/path).write_text(text)
                witnesses.append({"offset":offset,"shader":path})
            spec.append({"name":bank["name"],"count":bank["count"],"witnesses":witnesses})
            counts.append(len(witnesses))
        req(sum(counts)<=128,"witness_count")
        private.append({"pass":p,"banks":spec})
        safe.append({"pass":p,"bank_counts":[b["count"] for b in spec],"witness_counts":counts,
            "source_texture_property_ordinals":[props.index(n) for n in active],
            "shared_vertex_fragment_block_names":sum(b["name"] in vertex_names for b in banks)})
    (project/"GTFragmentPrivate.json").write_text(json.dumps({"properties":props,"passes":private}))
    return {"passes":safe,"blit_maintex_property_ordinal":props.index("_MainTex") if "_MainTex" in props else -1}

def isolation_selftest():
    probe_selftest()
    source="cbuffer A : register(b3) { float4 x[2] : packoffset(c0); };"
    rows=fragment_banks(source)
    req(len(rows)==1 and rows[0]["count"]==2 and rows[0]["slots"][1]["expression"]=="x[1]","bank_positive")
    req(fragment_banks("float4 frag():SV_Target{return 0;}")==[],"empty_bank")
    for bad in (source+source,source.replace("x[2]","x[65]"),source.replace("float4","float3"),
        source.replace("};","float4 y[2] : packoffset(c1); };")):
        try:fragment_banks(bad)
        except ValueError:pass
        else:raise ValueError("invalid_fragment_bank_control")
    print("GT_FRAGMENT_6_BANK_CONTROLS_PASS")

def member_plan(common,registry,bank,dxbc_layout,reflection,props):
    # Unique original DXBC CB declaration, original serialized binding/name,
    # reflection extent, and explicit HLSL declaration must join. Do not
    # identify a source slot by any translator-generated symbol.
    dcl=[i for family,op,i in dxbc_layout if family=="cbuffer" and op==89]
    req(len(dcl)==1 and len(dcl[0])==2,"source_fragment_cb_cardinality")
    slot,count=dcl[0];req(count==bank["count"] and 0<=slot<16,"source_fragment_cb_extent")
    rb=list(reflection.get("ubos",[]))
    req(len(rb)==1 and rb[0].get("set")==0 and rb[0].get("block_size")==count*16,"reflected_fragment_cb_extent")
    decl=BUFFER.fullmatch(bank["declaration"])
    req(decl is not None and int(decl.group(2))==rb[0].get("binding"),"reflected_hlsl_cb_slot")
    bs=[b for b in common["m_ConstantBufferBindings"] if b["m_Index"]==slot]
    req(len(bs)==1 and bs[0]["m_NameIndex"] in registry,"serialized_fragment_cb_binding")
    src=[b for b in common["m_ConstantBuffers"] if b["m_NameIndex"]==bs[0]["m_NameIndex"]]
    req(len(src)==1,"serialized_fragment_cb")
    src=src[0];size=src["m_Size"]
    req(type(size) is int and count*16<=size<=65536,"source_fragment_allocation")
    rows=[];occupied=set();unsupported=0;outside=0
    for kind,key,dim_key in (("vector","m_VectorParams","m_Dim"),("matrix","m_MatrixParams","m_RowCount")):
        for m in src[key]:
            name=registry[m["m_NameIndex"]]
            off,dim,typ,arr=m["m_Index"],m[dim_key],m["m_Type"],m["m_ArraySize"]
            req(type(off) is int and off>=0 and off%4==0 and type(dim) is int and 1<=dim<=4
                and type(typ) is int and type(arr) is int and arr>=0,"member_geometry")
            if typ!=0 or arr!=0 or (kind=="matrix" and (dim!=4 or off%16)):
                unsupported+=1;continue
            lanes=dim if kind=="vector" else 16
            req(off+lanes*4<=size,"member_allocation")
            if off+lanes*4>count*16:
                outside+=1;continue
            positions=set(range(off//4,off//4+lanes))
            req(not occupied&positions,"member_overlap");occupied|=positions
            # A property default is accepted only for exact source name and
            # compatible serialized type/dimension; not a live Material value.
            prop=props.get(name)
            valid=kind=="vector" and prop is not None and (
                (prop["m_Type"] in (2,3) and dim==1) or (prop["m_Type"] in (0,1) and dim==4))
            values=[prop["m_DefValue[%d]"%i] for i in range(dim)] if valid else []
            req(all(type(x) in (int,float) and math.isfinite(x) for x in values),"nonfinite_property_default")
            rows.append({"offset":off//4,"count":lanes,"has_default":valid,"defaults":values})
    req(len(rows)<=32,"member_count")
    return rows,{"member_count":len(rows),"source_default_members":sum(r["has_default"] for r in rows),
        "unsupported_members":unsupported,"outside_used_span":outside,"allocation_bytes":size,
        "declared_used_vectors":count,"source_and_reflected_slot_equal":slot==rb[0]["binding"]}

def context_witness(fs,expr,expected_targets):
    # Match the independently authenticated source MRT geometry exactly.
    # Only target0 is instrumented and measured by the single-attachment
    # Graphics.Blit diagnostic. Other outputs and the original body stay intact.
    output=fields(fs,"SPIRV_Cross_Output")
    req(expected_targets in ((0,),(0,1),(0,1,2)),"fragment_output_contract")
    targets={}
    for typ,name,sem in output:
        m=re.fullmatch(r"sv_target([0-7]?)",sem.lower())
        req(typ=="float4" and m is not None,"fragment_output_contract")
        index=int(m[1] or "0")
        req(index not in targets,"fragment_output_contract")
        targets[index]=name
    req(tuple(sorted(targets))==expected_targets,"fragment_output_contract")
    renamed,n=ENTRY.subn(r"SPIRV_Cross_Output GTOriginalFragment(SPIRV_Cross_Input \1)",fs)
    req(n==1,"fragment_entry")
    return renamed+"\nSPIRV_Cross_Output main(SPIRV_Cross_Input gt_input) {\n"+(
        "    SPIRV_Cross_Output gt_out=GTOriginalFragment(gt_input);\n    gt_out."+targets[0]+" = "+expr+
        ";\n    return gt_out;\n}\n")

def prepare_member_probe(project,parsed,candidate,variant,proofs,output_report):
    from scripts.gt_spectrum_private_stage_buffer_isolation import STAGE_BRANCH
    from scripts.b49_shaderlab_pass_contract import pass_coverage
    props={x["m_Name"]:x for x in parsed["m_PropInfo"]["m_Props"]}
    textures=[name for name,x in props.items() if x["m_Type"]==4]
    req(len(textures)==2 and textures[0]=="_MainTex","source_texture_properties")
    req(hashlib.sha256(candidate.encode()).hexdigest()==(
        "ba799db4f131ab0b9fdc790f85e8671a44768be58a9e34a65ac04fdc1640adbb" if variant==0 else
        "a55a291cd8d860e2f72e852f9c09b2195c864058b9bebb960dc44743f31acdc5"),"prior_candidate_sha")
    branches=list(STAGE_BRANCH.finditer(candidate));req(len(branches)==7,"candidate_branches")
    # Collect both authenticated passes before any context_witness can fail.
    output_rows=collect_output_contract({p:(branches[p].group(4),proofs[p][2]) for p in PASSES},
        variant,fields,output_report)
    req(all(r["shape_match"] is True for r in output_rows),"fragment_output_signature_shape")
    # Actual 46343693518 observed 3/2 float4 targets in both variants.
    # Verify the exact original and translated shapes again, not by pass count alone.
    expected_targets={2:(0,1,2),5:(0,1)}
    for row in output_rows:
        expected=[{"width":4,"semantic_class":"target","target_index":i} for i in expected_targets[row["pass"]]]
        for key in ("original","translated"):
            req(sorted(row[key],key=lambda r:r["target_index"] if r["target_index"] is not None else -1)==expected,
                "fragment_mrt_signature_contract")
    private=[];safe=[]
    for p in PASSES:
        fs=branches[p].group(4);vs=branches[p].group(2)
        banks=fragment_banks(fs);req(len(banks)==1,"one_fragment_bank")
        b=banks[0];req(b["name"] not in {m.group(1) for m in BUFFER.finditer(vs)},"shared_stage_cb_name")
        source=parsed["m_SubShaders"][0]["m_Passes"][p]
        members,summary=member_plan(source["progFragment"]["m_CommonParameters"],original_name_registry(source["m_NameIndices"]),
            b,proofs[p][0],proofs[p][1],props)
        witnesses=[]
        for slot in b["slots"]:
            k=slot["offset"];name=f"{p}-{k}"
            replacement=context_witness(fs,slot["expression"],expected_targets[p])
            m=branches[p]
            changed=candidate[:m.start(4)]+replacement+candidate[m.end(4):]
            verify=list(STAGE_BRANCH.finditer(changed))
            req(len(verify)==7 and all(x.group(2)==y.group(2) for x,y in zip(branches,verify)) and
                all((x.group(4)!=y.group(4))==(i==p) for i,(x,y) in enumerate(zip(branches,verify))),"witness_scope")
            req(pass_coverage(changed)==pass_coverage(candidate),"witness_topology")
            changed,n=re.subn(r'^Shader "[^"\n]+" \{','Shader "Hidden/GT/FragmentContext/'+name+'" {',changed,count=1)
            req(n==1,"witness_name")
            path=f"Assets/ContextCB-{name}.shader";(project/path).write_text(changed)
            witnesses.append({"offset":k,"shader":path})
        private.append({"pass":p,"banks":[{"name":b["name"],"count":b["count"],"witnesses":witnesses,"members":members}]})
        safe.append({"pass":p,"witness_count":len(witnesses),"authenticated_output_targets":list(expected_targets[p]),**summary})
    (project/"GTFragmentPrivate.json").write_text(json.dumps({"properties":textures,"passes":private}))
    return {"passes":safe,"same_vertex_and_render_state":True,"witness_fragment_output_replaced":True,
        "readback_target_index":0,"color_attachment_count":1,"full_mrt_binding_proven":False,
        "other_fragment_outputs_preserved":True,
        "original_numeric_output_candidate_unchanged":True,"original_live_material_values_used":False}

def member_selftest():
    isolation_selftest()
    output_contract_selftest()
    fs="struct SPIRV_Cross_Output {\n float4 c:SV_Target0;\n};\nSPIRV_Cross_Output main(SPIRV_Cross_Input i) { SPIRV_Cross_Output o; return o; }\n"
    out=context_witness(fs,"x[0]",(0,))
    req("GTOriginalFragment" in out and "gt_out.c = x[0]" in out,"context_positive")
    for bad in (fs.replace("SV_Target0","TEXCOORD0"),fs.replace("float4 c","float2 c"),
                fs.replace("SV_Target0","SV_Target1"),
                fs.replace("float4 c:SV_Target0;","float4 c:SV_Target0;\n float4 d:SV_Target1;")):
        try:context_witness(bad,"x[0]",(0,))
        except ValueError as exc:req(str(exc)=="fragment_output_contract","context_strict_reason")
        else:raise ValueError("context_strict_negative")
    def mrt(n):
        declarations="\n".join(" float4 c%d:SV_Target%d;"%(i,i) for i in reversed(range(n)))
        return "struct SPIRV_Cross_Output {\n"+declarations+"\n};\n"+(
            "SPIRV_Cross_Output main(SPIRV_Cross_Input i) { SPIRV_Cross_Output o; return o; }\n")
    for n in (2,3):
        original=mrt(n)
        transformed=context_witness(original,"x[0]",tuple(range(n)))
        original_renamed=ENTRY.sub(r"SPIRV_Cross_Output GTOriginalFragment(SPIRV_Cross_Input \1)",original)
        req(transformed.startswith(original_renamed) and fields(transformed,"SPIRV_Cross_Output")==fields(original,"SPIRV_Cross_Output")
            and transformed[len(original_renamed):].count("gt_out.c0 = x[0]")==1
            and all("gt_out.c%d ="%i not in transformed[len(original_renamed):] for i in range(1,n)),
            "mrt_target0_positive")
    for bad,targets in (
        (mrt(2),(0,1,2)),(mrt(3),(0,1)),
        (mrt(3).replace("SV_Target2","SV_Target1"),(0,1,2)),
        (mrt(3).replace("SV_Target2","SV_Target3"),(0,1,2)),
        (mrt(3).replace("float4 c2","float2 c2"),(0,1,2)),
        (mrt(3).replace("SV_Target2","SV_Depth"),(0,1,2))):
        try:context_witness(bad,"x[0]",targets)
        except ValueError as exc:req(str(exc)=="fragment_output_contract","mrt_negative_reason")
        else:raise ValueError("mrt_negative_control")
    print("GT_FRAGMENT_CONTEXT_MRT_8_CONTROLS_PASS")
    bank=fragment_banks("cbuffer A : register(b3) { float4 x[2] : packoffset(c0); };")[0]
    common={"m_ConstantBufferBindings":[{"m_Index":2,"m_NameIndex":7}],"m_ConstantBuffers":[{
        "m_NameIndex":7,"m_Size":32,"m_VectorParams":[{"m_NameIndex":8,"m_Index":16,"m_Dim":1,"m_Type":0,"m_ArraySize":0}],"m_MatrixParams":[]}]}
    rows,summary=member_plan(common,{7:"B",8:"_Value"},bank,[("cbuffer",89,(2,2))],{"ubos":[{"set":0,"binding":3,"block_size":32}]},
        {"_Value":{"m_Type":2,"m_DefValue[0]":.25}})
    req(rows==[{"offset":4,"count":1,"has_default":True,"defaults":[.25]}] and summary["source_and_reflected_slot_equal"] is False,"member_positive")
    try:member_plan(common,{7:"B",8:"_Value"},bank,[("cbuffer",89,(2,3))],{"ubos":[{"set":0,"binding":3,"block_size":32}]},{})
    except ValueError:pass
    else:raise ValueError("member_negative")
    print("GT_MEMBER_4_NEW_CONTROLS_PASS")

def main():
    a=argparse.ArgumentParser()
    for n in ("project","states","source","packet","manifest","out"):a.add_argument("--"+n,type=Path,required=True)
    a.add_argument("--variant",type=int,choices=(0,1),required=True);a=a.parse_args()
    verify_sources(a.source,expected={OWNER:EXPECTED[OWNER]})
    _,_,tree,attest=_selected_original(a.source)
    req(attest["authenticated_variant_stage_programs"]==28,"source_auth")
    manifest=json.loads(a.manifest.read_text());validate_packet(a.packet,manifest)
    parsed=tree["m_ParsedForm"];passes=parsed["m_SubShaders"][0]["m_Passes"]
    src=a.project/"Assets/GTPrivateSpectrum.shader";raw=src.read_text()
    from scripts.gt_spectrum_private_stage_buffer_isolation import STAGE_BRANCH
    branches=list(STAGE_BRANCH.finditer(raw));req(len(branches)==7,"seven_passes")
    states={p:(a.states/f"source-pass-{p:02d}.state.txt").read_text() for p in PASSES}
    generate(raw,states) # independent exact source render-state check
    from scripts.b49_shaderlab_pass_contract import pass_coverage
    safe=[];patched={};proofs={}
    for p in PASSES:
        prog=passes[p]["progVertex"];pair=manifest["stages"][p]["variant_pairs"][a.variant]["stages"]["1"]
        variants=[m for bucket,i,m in stage_variants(prog) if bucket==pair["bucket"] and i==pair["variant_index"]]
        req(len(variants)==1 and variants[0]["m_BlobIndex"]==pair["original_blob_index"],"exact_stage_variant")
        packet=a.packet/f"s00-p{p:02d}"/f"pair{a.variant:03d}-stage1.dxbc"
        req(hashlib.sha256(packet.read_bytes()).hexdigest()==pair["sha256"],"exact_dxbc")
        vs=branches[p].group(2)
        _,_,_,banks=parse(vs)
        code=packet.read_bytes()
        layout=_private_stage_layout(code,1)
        with tempfile.TemporaryDirectory(prefix="gt-spectrum-matrix-join-",dir=a.source.parent) as folder:
            tmp=Path(folder)
            tr=translate(code,1,tmp)
            req(tr.get("dxbc_sha256")==pair["sha256"] and all(tr.get(k) is True for k in
                ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"fresh_exact_translation")
            fresh,_=source_bind_stage((tmp/"private.hlsl").read_text(),prog,code,1,passes[p]["m_NameIndices"])
            req(RESTORE.sub(lambda m:m.group(1),vs).strip()==fresh.strip(),"candidate_vertex_source_drift")
            reflection=reflect(tmp/"original.spv")
            rows=bind(prog["m_CommonParameters"],original_name_registry(passes[p]["m_NameIndices"]),banks,layout,reflection)
        signature=signature_inputs(code)
        fixed_sem,semantic_count=source_semantics(vs,signature)
        vertex,counts=matrix_reads(fixed_sem,banks,rows,True)
        req(counts==[4,4] and semantic_count==2,"verified_vertex_transform")
        fs=branches[p].group(4)
        fp=manifest["stages"][p]["variant_pairs"][a.variant]["stages"]["0"]
        fprog=passes[p]["progFragment"]
        fvariants=[m for bucket,index,m in stage_variants(fprog) if bucket==fp["bucket"] and index==fp["variant_index"]]
        req(len(fvariants)==1 and fvariants[0]["m_BlobIndex"]==fp["original_blob_index"],"exact_fragment_variant")
        fpath=a.packet/f"s00-p{p:02d}"/f"pair{a.variant:03d}-stage0.dxbc"
        fcode=fpath.read_bytes()
        req(hashlib.sha256(fcode).hexdigest()==fp["sha256"],"exact_fragment_sha")
        with tempfile.TemporaryDirectory(prefix="gt-spectrum-fragment-join-",dir=a.source.parent) as folder:
            tmp=Path(folder);tr=translate(fcode,0,tmp)
            req(tr.get("dxbc_sha256")==fp["sha256"] and all(tr.get(k) is True for k in
                ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"fresh_fragment_translation")
            fsource,_=source_bind_stage((tmp/"private.hlsl").read_text(),fprog,fcode,0,passes[p]["m_NameIndices"])
            req(RESTORE.sub(lambda m:m.group(1),fs).strip()==fsource.strip(),"fragment_source_drift")
            proofs[p]=(_private_stage_layout(fcode,0),reflect(tmp/"original.spv"),fcode)
        # Preserve the original fragment byte-for-byte, including reversible
        # stage-local aliases and authenticated original texture/sampler names.
        patched[p]=vertex+"\n"
        safe.append({"pass":p,"input_semantics":semantic_count,"matrix_read_counts":counts,
            "source_fragment_retranslation_exact":True,"source_fragment_body_unchanged":True,
            "original_vertex_dxbc_sha256":pair["sha256"],"original_fragment_dxbc_sha256":fp["sha256"]})
    n=0
    def replace_branch(m):
        nonlocal n
        p=n;n+=1
        return m.group(1)+patched.get(p,m.group(2))+m.group(3)+m.group(4)+m.group(5)
    candidate=STAGE_BRANCH.sub(replace_branch,raw)
    req(n==7 and pass_coverage(candidate)==pass_coverage(raw),"candidate_pass_coverage")
    original_matches=list(STAGE_BRANCH.finditer(raw));candidate_matches=list(STAGE_BRANCH.finditer(candidate))
    req(all(a.group(4)==b.group(4) for a,b in zip(original_matches,candidate_matches)),"fragment_mutated")
    req(all((a.group(2)!=b.group(2))==(p in PASSES) for p,(a,b) in enumerate(zip(original_matches,candidate_matches))),"vertex_scope")
    # Replace branches with the originals to prove all outer state/property
    # text and the other five vertex programs are exactly unmodified.
    at=0
    def undo(m):
        nonlocal at
        old=original_matches[at].group(0);at+=1;return old
    req(STAGE_BRANCH.sub(undo,candidate)==raw,"outer_shader_changed")
    candidate,n=re.subn(r'^Shader "[^"\n]+" \{','Shader "Hidden/GT/PrivateBuiltinSourceDraw" {',candidate,count=1)
    req(n==1,"shader_name")
    target=a.project/"Assets/GTBuiltinSourceDraw.shader"
    with target.open("x") as f:f.write(candidate)
    data={"status":"PRIVATE_BUILTIN_SOURCE_DRAW_STAGED","variant":a.variant,"passes":safe,
        "source_dxbc_packet_authenticated":True,"source_slot_name_registry_joined":True,
        "exact_retranslation_after_reversible_aliases":True,"dxbc_dcl_spirv_hlsl_numeric_slot_extent_joined":True,
        "generated_array_name_not_used":True,
        "source_matrix_offsets_diagnostic_interpretation_only":True,"verified_builtin_column_orientation":True,
        "original_render_states_retained":True,"original_fragment_bodies_retained":7,
        "only_vertex_passes_changed":[2,5],"candidate_sha256":hashlib.sha256(candidate.encode()).hexdigest(),
        "original_runtime_cb_binding_proven":False,"original_game_runtime_verified":False}
    isolation=prepare_member_probe(a.project,parsed,candidate,a.variant,proofs,
        a.out.with_name("fragment-output-contract.json"))
    data["status"]="PRIVATE_FRAGMENT_MEMBER_RASTER_STAGED"
    data["fragment_member_raster"]=isolation
    data["candidate_matches_prior_verified_SHA"]=True
    a.out.write_text(json.dumps(data,sort_keys=True)+"\n");print("GT_MEMBER_STAGE_SAFE",json.dumps(data,sort_keys=True))
if __name__=="__main__":
    if sys.argv[1:]==["--selftest"]:member_selftest()
    else:main()
