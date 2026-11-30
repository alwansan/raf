"""Source-only Fire34 VS->FS contract and private fragment-input probe preflight.

No original source names, values, shader text or bytes published. Source semantic
identity is joined independently of register/location or generated HLSL names.
Probes are diagnostic entry replacements, not original runtime equivalence.
"""
import argparse,json,re,struct
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import select_shader,pair_stage_routes,need
from tools.gt_fire34_keyword_candidate.audit import switch_contract,compile_stage
from tools.gt_fire34_vertex_abi.audit import input_signature,fields,FIELD,SEMANTIC,IDENT,u32
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program
from scripts.gt_particle108_unity_bindings import variant_parameter_layout,bind_stage_parameters
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.t3_dxbc_signature_contract import summarize_signature
from scripts.w1_depth_shaderlab import stage_body

STATUS="OBSERVED_FIRE34_SOURCE_INTERSTAGE_AND_PROBE_PREFLIGHT"
FALSE=dict(original_shader_draw_verified=False,original_game_runtime_verified=False,
           original_fragment_alpha_dependency_verified=False,original_runtime_keyword_selection_verified=False,
           original_identifiers_exported=False,original_payload_exported=False,
           original_fragment_input_runtime_equivalence_verified=False,
           black_fire_restored=False,production=False,android_device=False,XAPK=False)

def output_signature(dx):
    need(type(dx) is bytes and 36<=len(dx)<=4*1024*1024 and dx[:4]==b"DXBC" and u32(dx,24)==len(dx),"output_container")
    count=u32(dx,28);end=32+4*count
    need(1<=count<=64 and end<=len(dx),"output_chunk_table")
    chunks=[];spans=[]
    for i in range(count):
        at=u32(dx,32+4*i)
        need(end<=at<=len(dx)-8,"output_chunk_offset")
        last=at+8+u32(dx,at+4)
        need(last<=len(dx) and not any(at<b and a<last for a,b in spans),"output_chunk_extent")
        spans.append((at,last))
        if dx[at:at+4] in (b"OSGN",b"OSG5",b"OSG1"):
            chunks.append((dx[at:at+4],dx[at+8:last]))
    need(len(chunks)==1,"output_signature_count")
    kind,b=chunks[0];n=u32(b,0);start=u32(b,4)
    width={b"OSGN":24,b"OSG5":28,b"OSG1":32}[kind]
    need(1<=n<=128 and start==8 and start+n*width<=len(b),"output_signature_table")
    rows=[]
    for i in range(n):
        o=start+i*width
        if kind!=b"OSGN":
            need(u32(b,o)==0,"output_stream");o+=4
        name,index,system,ctype,reg=struct.unpack_from("<5I",b,o)
        mask=b[o+20]
        # Output byte21 is an inverse written-mask in some DXBC dialects.
        # Only the declared mask is used; do not treat it as actual write proof.
        need(start+n*width<=name<len(b) and 0<=index<=31 and 0<=reg<=4095 and
             ctype in (1,2,3) and 1<=mask<=15,"output_signature_record")
        stop=b.find(b"\0",name,min(len(b),name+129))
        need(stop>name,"output_signature_name")
        semantic=b[name:stop].decode("ascii")
        need(IDENT.fullmatch(semantic) is not None,"output_signature_name")
        rows.append(dict(semantic=semantic.upper(),index=index,system=system,type=ctype,register=reg,mask=mask))
    summarize_signature([dict(kind="output",register=x["register"],mask=x["mask"],system_value=bool(x["system"])) for x in rows])
    need(len({(x["semantic"],x["index"]) for x in rows})==len(rows),"output_semantic_alias")
    return rows

def output_fields(hlsl):
    matches=re.findall(r"\bstruct\s+SPIRV_Cross_Output\s*\{([^{}]*)\}\s*;",hlsl,re.S)
    need(len(matches)==1,"output_struct")
    body=matches[0];result={};pos=0
    for m in FIELD.finditer(body):
        need(not body[pos:m.start()].strip(),"output_field")
        typ,name,sem=m.groups();pos=m.end()
        token=SEMANTIC.fullmatch(sem)
        need(token is not None and name not in result,"output_field")
        stem,index=token.groups()
        result[name]=(typ,stem.upper(),int(index or 0))
    need(result and not body[pos:].strip() and len(result)<=128,"output_field")
    return result

def reflected(row,rows,reflection,side,struct_fields,prefix):
    reg=row["register"];name=prefix+str(reg)
    if sum(x["register"]==reg for x in rows)!=1:return None
    entries=[x for x in reflection.get(side,[]) if x.get("name")==name and x.get("location")==reg]
    if len(entries)!=1 or name not in struct_fields:return None
    typ,sem,index=struct_fields[name]
    m=re.fullmatch(r"(float|int|uint)([1-4]?)",typ)
    if m is None:return None
    stem,num=m.groups();width=int(num or "1")
    refl_type=stem if width==1 else {"float":"vec","int":"ivec","uint":"uvec"}[stem]+str(width)
    need(entries[0].get("type")==refl_type,"reflection_type_mismatch")
    need(row["mask"]&~((1<<width)-1)==0,"reflection_component_mismatch")
    need(row["type"]=={"uint":1,"int":2,"float":3}[stem],"source_scalar_type_mismatch")
    return dict(field=name,width=width,generated=(sem,index),register=reg,type=stem)

def category(sem):
    return sem if sem in ("COLOR","TEXCOORD","POSITION","NORMAL","TANGENT") else "OTHER"

def compare_link(vs_rows,fs_rows,vs_ref,fs_ref,vs_fields,fs_fields):
    count=Counter()
    probes=[]
    for f in fs_rows:
        if not f["used"]:continue
        if f["system"]:
            count["system_fragment_used_rows"]+=1;continue
        count["fragment_used_rows"]+=1
        count["source_"+category(f["semantic"]).lower()+"_rows"]+=1
        source=[v for v in vs_rows if (v["semantic"],v["index"])==(f["semantic"],f["index"]) and not v["system"]]
        if len(source)!=1:
            count["source_semantic_unmatched_rows"]+=1
            continue
        v=source[0];count["source_semantic_link_rows"]+=1
        if v["type"]!=f["type"] or f["used"]&~v["mask"]:
            count["source_type_or_mask_mismatch_rows"]+=1
            continue
        count["source_type_mask_covered_rows"]+=1
        vr=reflected(v,vs_rows,vs_ref,"outputs",vs_fields,"o")
        fr=reflected(f,fs_rows,fs_ref,"inputs",fs_fields,"v")
        if fr is not None:
            count["fragment_input_exact_join_rows"]+=1
            if fr["type"]=="float":
                probes.append(dict(**fr,category=category(f["semantic"]),used=f["used"]))
        if vr is None or fr is None:
            count["interstage_reflection_unjoined_rows"]+=1;continue
        count["interstage_reflection_joined_rows"]+=1
        count["generated_semantic_match_rows"]+=int(vr["generated"]==fr["generated"])
        count["generated_semantic_drift_rows"]+=int(vr["generated"]!=fr["generated"])
        count["direct_register_match_rows"]+=int(vr["register"]==fr["register"])
        count["direct_register_drift_rows"]+=int(vr["register"]!=fr["register"])
        count["generated_width_match_rows"]+=int(vr["width"]==fr["width"])
    return dict(count),probes

def make_probe(hlsl,probe):
    matches=list(re.finditer(r"\bstruct\s+SPIRV_Cross_Input\s*\{[^{}]*\}\s*;",hlsl,re.S))
    need(len(matches)==1 and probe["field"] in fields(hlsl),"probe_struct")
    need(probe["type"]=="float" and 1<=probe["width"]<=4,"probe_type")
    expr="stage_input."+probe["field"]
    if probe["width"]<4:expr="float4("+expr+",0.0"*(4-probe["width"])+")"
    return matches[0].group()+"\nfloat4 main(SPIRV_Cross_Input stage_input) : SV_Target { return "+expr+"; }\n"

def saved_keywords(mat):
    if "m_ShaderKeywords" in mat:
        need(type(mat["m_ShaderKeywords"]) is str,"saved_keyword_scope")
        words=mat["m_ShaderKeywords"].split()
    else:
        words=mat.get("m_ValidKeywords",[]);invalid=mat.get("m_InvalidKeywords",[])
        need(type(words) is list and type(invalid) is list and not invalid,"saved_keyword_scope")
    need(all(type(x) is str and x for x in words) and len(set(words))==len(words),"saved_keyword_scope")
    return set(words)

def run(a,out):
    saved={}
    def identity(s,m,t,material,slot,uv):
        saved["keywords"]=saved_keywords(material)
    shader,_=select_shader(a.original,a.manifest,admit_identity=identity)
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    tables=[records(s) for platform,s in decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"program_table")
    groups,common,uv,uf=pair_stage_routes(p["progVertex"],p["progFragment"])
    need(len(common)==2 and uv==uf==0,"route_population")
    keyword,routes=switch_contract(parsed,groups,common)
    need(saved["keywords"]<={keyword},"saved_keyword_scope")
    active=keyword in saved["keywords"]
    names=original_name_registry(p["m_NameIndices"])
    observations=[];total=Counter()
    with TemporaryDirectory(prefix="gt-fire34-private-interstage-",dir=a.out.parent) as tmp:
        root=Path(tmp)
        for ordinal,(enabled,key) in enumerate(routes.items()):
            out.update(phase="source_pair",completed_routes=ordinal)
            data={}
            for stage,field,group in ((1,"progVertex",groups[0]),(0,"progFragment",groups[1])):
                bucket,index,meta=group[key];dx,_=linked_program(meta,tables[0],stage)
                folder=root/("r"+str(ordinal)+"s"+str(stage));folder.mkdir(mode=0o700)
                tr=translate(dx,stage,folder)
                need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"translation")
                raw=(folder/"private.hlsl").read_text()
                layout=variant_parameter_layout(p[field],tables[0],bucket,index)
                named,_,_,_=bind_stage_parameters(raw,dx,stage,p[field],p["m_NameIndices"],names,layout,folder/"named")
                parser=output_fields if stage==1 else fields
                need(parser(raw)==parser(named),"named_interface_drift")
                data[stage]=dict(dx=dx,text=named,reflection=read_reflection(folder/"original.spv"),fields=parser(named))
            v,f=data[1],data[0]
            count,probes=compare_link(output_signature(v["dx"]),input_signature(f["dx"]),
                                     v["reflection"],f["reflection"],v["fields"],f["fields"])
            count["float_probe_candidates"]=len(probes)
            count["probe_compiles"]=0;count["probe_vertex_binary_matches"]=0
            out.update(phase="probe_preflight",current_source_counts=count,completed_routes=ordinal)
            baseline=stage_body(v["text"],f["text"])
            basevs=compile_stage(baseline,1,keyword,enabled,root)
            compile_stage(baseline,0,keyword,enabled,root)
            count["baseline_stage_compiles"]=2
            for probe in probes:
                probe_body=stage_body(v["text"],make_probe(f["text"],probe))
                candidate=compile_stage(probe_body,1,keyword,enabled,root)
                compile_stage(probe_body,0,keyword,enabled,root)
                need(candidate==basevs,"probe_vertex_binary_drift")
                count["probe_compiles"]+=2
                count["probe_vertex_binary_matches"]+=1
            observations.append(dict(saved_material_route=enabled==active,counts=count))
            total.update(count)
            out.update(completed_routes=ordinal+1,route_observations=observations,counts=dict(total))
    need(len(observations)==2,"route_population")
    out.update(status=STATUS,phase="complete",source_only=True,
               large_texture_provider_acquired=False,probe_gpu_execution_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    need(not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and not a.out.resolve().is_relative_to(a.original.resolve()),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="source",**FALSE)
    try:run(a,out)
    except Exception as exc:
        known={"output_container","output_chunk_table","output_chunk_offset","output_chunk_extent","output_signature_count",
               "output_signature_table","output_stream","output_signature_record","output_signature_name","output_semantic_alias",
               "output_struct","output_field","reflection_type_mismatch","reflection_component_mismatch","source_scalar_type_mismatch",
               "probe_struct","probe_type","saved_keyword_scope","program_table","route_population","translation","named_interface_drift",
               "probe_vertex_binary_drift","candidate_stage_compile","candidate_stage_validate","container","chunk_table",
               "chunk_offset","chunk_extent","input_signature_count","signature_table","signature_record","signature_name",
               "signature_semantic_alias","input_stream","input_struct","input_field"}
        out.update(status="INCONCLUSIVE",failure_reason=str(exc) if str(exc) in known else "private_failure_"+type(exc).__name__)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print(json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
