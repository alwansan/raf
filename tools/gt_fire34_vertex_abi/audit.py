"""Fire34 source-only vertex ABI and fixed-function contract after a zero-RGB draw.
No large texture provider, new native export, Unity player or private source outputs.
Never assume a Vulkan location or translated TEXCOORD number equals a DXBC semantic.
"""
import argparse,json,re,struct
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import select_shader,pair_stage_routes,need
from tools.gt_fire34_keyword_candidate.audit import switch_contract
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.gt_particle108_unity_bindings import variant_parameter_layout,bind_stage_parameters
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.w1_depth_shaderlab import render_state
from scripts.t3_dxbc_signature_contract import summarize_signature

STATUS="OBSERVED_FIRE34_SOURCE_VERTEX_ABI_COMPARISON"
FALSE=dict(original_shader_draw_verified=False,original_game_runtime_verified=False,
           original_fragment_alpha_dependency_verified=False,original_runtime_keyword_selection_verified=False,
           original_identifiers_exported=False,original_payload_exported=False,
           black_fire_restored=False,production=False,android_device=False,XAPK=False)
IDENT=re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,127}\Z")
SEMANTIC=re.compile(r"([A-Za-z_][A-Za-z_]*?)([0-9]*)\Z")
FIELD=re.compile(r"\s*(?:(?:nointerpolation|linear|centroid|noperspective|sample)\s+)*"
                 r"((?:float|half|int|uint|bool)[1-4]?)\s+([A-Za-z_]\w*)\s*:\s*([A-Za-z_]\w*)\s*;")
def u32(b,o):
    need(0<=o<=len(b)-4,"signature_bounds")
    return struct.unpack_from("<I",b,o)[0]

def input_signature(dx):
    need(type(dx) is bytes and 36<=len(dx)<=4*1024*1024 and dx[:4]==b"DXBC"
         and u32(dx,24)==len(dx),"container")
    n=u32(dx,28);end=32+4*n
    need(1<=n<=64 and end<=len(dx),"chunk_table")
    spans=[];chunks=[]
    for i in range(n):
        o=u32(dx,32+4*i)
        need(end<=o<=len(dx)-8,"chunk_offset")
        sz=u32(dx,o+4);last=o+8+sz
        need(last<=len(dx) and not any(o<b and a<last for a,b in spans),"chunk_extent")
        spans.append((o,last))
        if dx[o:o+4] in (b"ISGN",b"ISG1"):
            chunks.append((dx[o:o+4],dx[o+8:last]))
    need(len(chunks)==1,"input_signature_count")
    kind,b=chunks[0];count=u32(b,0);start=u32(b,4)
    width=24 if kind==b"ISGN" else 32
    need(1<=count<=128 and start==8 and start+count*width<=len(b),"signature_table")
    rows=[]
    for i in range(count):
        o=start+i*width
        if kind==b"ISG1":
            need(u32(b,o)==0,"input_stream");o+=4
        name,index,system,ctype,reg=struct.unpack_from("<5I",b,o)
        mask=b[o+20];used=b[o+21]
        need(start+count*width<=name<len(b) and 0<=index<=31 and 0<=reg<=4095
             and ctype in (1,2,3) and 1<=mask<=15 and used<=15 and (used&~mask)==0,"signature_record")
        stop=b.find(b"\0",name,min(len(b),name+129))
        need(stop>name,"signature_name")
        semantic=b[name:stop].decode("ascii")
        need(IDENT.fullmatch(semantic) is not None,"signature_name")
        rows.append(dict(semantic=semantic.upper(),index=index,system=system,type=ctype,register=reg,mask=mask,used=used))
    summarize_signature([dict(kind="input",register=x["register"],mask=x["mask"],system_value=bool(x["system"])) for x in rows])
    need(len({(x["semantic"],x["index"]) for x in rows})==len(rows),"signature_semantic_alias")
    return rows

def fields(hlsl):
    matches=re.findall(r"\bstruct\s+SPIRV_Cross_Input\s*\{([^{}]*)\}\s*;",hlsl,re.S)
    need(len(matches)==1,"input_struct")
    body=matches[0];result={};pos=0
    for m in FIELD.finditer(body):
        need(not body[pos:m.start()].strip(),"input_field")
        typ,name,sem=m.groups();pos=m.end()
        token=SEMANTIC.fullmatch(sem)
        need(token is not None and name not in result,"input_field")
        stem,index=token.groups()
        result[name]=(typ,stem.upper(),int(index or 0))
    need(result and not body[pos:].strip() and len(result)<=128,"input_field")
    return result

def compare(rows,reflection,raw_fields,named_fields):
    # Strict source-register name join: do NOT assume location alone gives identity.
    # A compiler may rename a variable or pack several semantic lanes in a register.
    f=reflection.get("inputs",[])
    need(type(f) is list and len(f)<=128,"reflection_inputs")
    located=[]
    for item in f:
        if "location" not in item:continue
        need(type(item.get("location")) is int and type(item.get("name")) is str,"reflection_row")
        located.append(item)
    need(len({x["name"] for x in located})==len(located),"reflection_alias")
    out=Counter(original_input_rows=len(rows),original_used_input_rows=sum(bool(x["used"]) for x in rows),
                direct_located_inputs=len(located),generated_input_fields=len(raw_fields),
                named_input_fields=len(named_fields))
    out["input_interface_unchanged_by_named_parameter_bridge"]=int(raw_fields==named_fields)
    for row in rows:
        if row["system"]:out["system_rows"]+=1;continue
        semantic,index=row["semantic"],row["index"]
        out["source_position_rows"]+=int(semantic=="POSITION")
        out["source_color_rows"]+=int(semantic=="COLOR")
        out["source_texcoord_rows"]+=int(semantic=="TEXCOORD")
        out["source_normal_tangent_rows"]+=int(semantic in ("NORMAL","TANGENT"))
        out["source_other_rows"]+=int(semantic not in ("POSITION","COLOR","TEXCOORD","NORMAL","TANGENT"))
        # These are the only attributes authored in the previous quad. A row
        # present in this inventory does not prove the engine populated it.
        has=(semantic in ("POSITION","NORMAL","TANGENT","COLOR") and index==0) or (semantic=="TEXCOORD" and index==0)
        out["prior_quad_missing_semantic_rows"]+=int(not has and bool(row["used"]))
        if not row["used"]:continue
        if sum(x["register"]==row["register"] for x in rows)!=1:
            out["packed_or_unjoined_used_rows"]+=1;continue
        match=[x for x in located if x["name"]=="v"+str(row["register"]) and x["location"]==row["register"]]
        if len(match)!=1:
            out["packed_or_unjoined_used_rows"]+=1;continue
        name=match[0]["name"]
        if name not in raw_fields or name not in named_fields:
            out["packed_or_unjoined_used_rows"]+=1;continue
        typ,actual,actual_index=named_fields[name]
        out["joined_used_rows"]+=1
        same=(semantic,index)==(actual,actual_index)
        out["exact_semantic_rows"]+=int(same)
        out["semantic_drift_rows"]+=int(not same)
        out["position_semantic_drift_rows"]+=int(not same and semantic=="POSITION")
        out["color_semantic_drift_rows"]+=int(not same and semantic=="COLOR")
    return dict(out)

def state_contract(state):
    lines=render_state(state,allow_selective_color_mask=True).splitlines()
    masks=[x for x in lines if x.startswith("ColorMask ")]
    blends=[x for x in lines if x.startswith("Blend ")]
    ops=[x for x in lines if x.startswith("BlendOp ")]
    need(masks==["ColorMask RGB"] and len(blends)==len(ops)==1,"pass_state")
    left=blends[0].split(",")[0].split()
    op=ops[0].split(",")[0].split()
    need(len(left)==3 and len(op)==2,"pass_state")
    src,dst=left[1:]
    # Categories are public fixed-function enums, no private names or values.
    known={"Zero","One","DstColor","SrcColor","OneMinusDstColor","SrcAlpha",
           "OneMinusSrcColor","DstAlpha","OneMinusDstAlpha","SrcAlphaSaturate","OneMinusSrcAlpha"}
    additive=op[1]=="Add"
    linear_dest=dst in ("Zero","One","SrcAlpha","OneMinusSrcAlpha")
    return dict(rgb_mask=True,source_and_destination_literal=src in known and dst in known,
                rgb_add_operation=additive,
                source_alpha_factor=src in ("SrcAlpha","OneMinusSrcAlpha","SrcAlphaSaturate"),
                destination_alpha_factor=dst in ("SrcAlpha","OneMinusSrcAlpha"),
                destination_factor_one=dst=="One",destination_factor_zero=dst=="Zero",
                destination_factor_one_minus_src_alpha=dst=="OneMinusSrcAlpha",
                destination_factor_src_alpha=dst=="SrcAlpha",
                source_factor_destination_dependent=src in ("DstColor","OneMinusDstColor","DstAlpha","OneMinusDstAlpha","SrcAlphaSaturate"),
                two_background_can_identify_effective_alpha=additive and linear_dest and dst in ("SrcAlpha","OneMinusSrcAlpha")
                    and src not in ("DstColor","OneMinusDstColor","DstAlpha","OneMinusDstAlpha","SrcAlphaSaturate")
                    and "AlphaToMask Off" in lines)

def run(a,out):
    shader,slot=select_shader(a.original,a.manifest)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    out.update(phase="fixed_function",state=state_contract(p["m_State"]))
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"program_table")
    groups,common,uv,uf=pair_stage_routes(p["progVertex"],p["progFragment"])
    need(len(common)==2 and uv==uf==0,"paired_routes")
    _,routes=switch_contract(parsed,groups,common)
    names=original_name_registry(p["m_NameIndices"])
    total=Counter();route_count=0
    with TemporaryDirectory(prefix="gt-fire34-private-vertex-abi-",dir=a.out.parent) as tmp:
        for enabled,key in routes.items():
            out.update(phase="vertex_signature",completed_routes=route_count)
            bucket,ordinal,meta=groups[0][key]
            dx,_=linked_program(meta,tables[0],1)
            sig=input_signature(dx)
            folder=Path(tmp)/str(route_count);folder.mkdir(mode=0o700)
            out["phase"]="vertex_translation"
            tr=translate(dx,1,folder)
            need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"vertex_translation")
            text=(folder/"private.hlsl").read_text()
            reflection=read_reflection(folder/"original.spv")
            layout=variant_parameter_layout(p["progVertex"],tables[0],bucket,ordinal)
            named,_,_,_=bind_stage_parameters(text,dx,1,p["progVertex"],p["m_NameIndices"],names,layout,folder/"named")
            out["phase"]="vertex_abi"
            total.update(compare(sig,reflection,fields(text),fields(named)))
            route_count+=1
            out.update(completed_routes=route_count,counts=dict(total))
    need(route_count==2,"paired_routes")
    out.update(status=STATUS,phase="complete",source_vertex_routes=2,
               source_only=True,large_texture_provider_acquired=False,
               vertex_input_semantics_repair_admitted=False,
               original_vertex_runtime_binding_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    need(not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and not a.out.resolve().is_relative_to(a.original.resolve()),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="source_join",**FALSE)
    try:run(a,out)
    except Exception as e:
        allowed={"container","chunk_table","chunk_offset","chunk_extent","input_signature_count","signature_table",
                 "signature_record","signature_name","signature_semantic_alias","input_stream","input_struct",
                 "input_field","reflection_inputs","reflection_row","reflection_alias","pass_state","program_table",
                 "paired_routes","vertex_translation"}
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in allowed else "unclassified_"+type(e).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
