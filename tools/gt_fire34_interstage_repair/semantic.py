"""Exact source semantic-token counterfactual on both interstage interfaces.
No arithmetic, field identity, resource, keyword or fixed-function changes.
"""
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_live_input_replay import audit as live
from tools.gt_fire34_interstage import audit as link
from tools.gt_fire34_vertex_abi.audit import fields,FIELD
from tools.gt_fire34_vertex_repair import audit as repair
from tools.gt_fire34_alpha_numeric import audit as n
from tools.gt_fire34_fragment_inputs import audit as inputs
from tools.gt_fire34_program_routes.audit import need
from scripts.gt_resource_register_contract import mask_noncode

VM="#if defined(SHADER_STAGE_VERTEX)\n"
FM=inputs.FM

def vertex_bodies(text):
    starts=[m.end() for m in re.finditer(re.escape(VM),text)]
    need(len(starts)==2,"interstage_vertex_arms")
    return {enabled:text[start:text.index(FM,start)] for enabled,start in zip((True,False),starts)}

def patch_struct(text,struct,changes,parser):
    before=parser(text);need(set(changes)<=set(before),"interstage_field_identity")
    code=mask_noncode(text)
    ms=list(re.finditer(r"\bstruct\s+"+re.escape(struct)+r"\s*\{([^{}]*)\}\s*;",code,re.S))
    need(len(ms)==1,"interstage_struct_shape")
    m=ms[0];edits=[]
    for f in FIELD.finditer(m[1]):
        name=f[2]
        if name not in changes:continue
        old=before[name];new=changes[name]
        need(type(new) is tuple and len(new)==2 and new[0] in ("COLOR","TEXCOORD") and type(new[1]) is int and 0<=new[1]<=31,
             "interstage_source_semantic")
        if old[1:]==new:continue
        a,b=f.span(3);edits.append((m.start(1)+a,m.start(1)+b,new[0]+str(new[1])))
    patched=text;reverse=[];shift=0
    for a,b,v in edits:
        reverse.append((a+shift,a+shift+len(v),text[a:b]));shift+=len(v)-(b-a)
    for a,b,v in reversed(edits):patched=patched[:a]+v+patched[b:]
    after=parser(patched)
    need(set(after)==set(before) and all(after[name]==(old[0],*changes.get(name,old[1:])) for name,old in before.items()),
         "interstage_token_only")
    need(len({v[1:] for v in after.values()})==len(after),"interstage_semantic_collision")
    restored=patched
    for a,b,v in reversed(reverse):restored=restored[:a]+v+restored[b:]
    need(restored==text,"interstage_token_only")
    return patched,len(edits)

def plan(vsig,fsig,vr,fr,vf,ff):
    """Authenticate used links by source semantic/index + register/name/type/mask."""
    census,probes=link.compare_link(vsig,fsig,vr,fr,vf,ff)
    used=census["fragment_used_rows"]
    need(used in (2,3) and used==census["interstage_reflection_joined_rows"]==census["generated_semantic_match_rows"]==len(probes),
         "interstage_prior_join")
    vm={};fm={}
    # Also cover any declared producer varying, even if the consumer does
    # not use it in this permutation; reject collisions rather than guessing.
    for row in vsig:
        if row["system"]:continue
        field="o"+str(row["register"])
        if field not in vf:continue
        j=link.reflected(row,vsig,vr,"outputs",vf,"o")
        need(j is not None and row["semantic"] in ("COLOR","TEXCOORD"),"interstage_producer_join")
        vm[field]=(row["semantic"],row["index"])
    for row in fsig:
        if not row["used"] or row["system"]:continue
        j=link.reflected(row,fsig,fr,"inputs",ff,"v")
        need(j is not None and row["semantic"] in ("COLOR","TEXCOORD"),"interstage_consumer_join")
        f=j["field"];semantic=(row["semantic"],row["index"])
        producers=[k for k,x in vm.items() if x==semantic]
        need(len(producers)==1 and vf[producers[0]][1:]==ff[f][1:] and vf[producers[0]][0]==ff[f][0],"interstage_link_identity")
        fm[f]=semantic
    need(len(fm)==used and len(set(vm.values()))==len(vm) and len(set(fm.values()))==len(fm),"interstage_link_identity")
    return vm,fm,used

def source_plan(a,shader,ref,vertex,fragment):
    parsed=shader["m_ParsedForm"];sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    tables=[n.records(s) for platform,s in n.decoded_platforms(shader) if platform==4]
    need(len(tables)==1 and len(tables[0])==8,"interstage_program_table")
    groups,common,uv,uf=n.pair_stage_routes(p["progVertex"],p["progFragment"])
    need(len(common)==2 and uv==uf==0,"interstage_routes")
    keyword,routes=n.switch_contract(parsed,groups,common)
    need(keyword==ref["keyword"],"interstage_routes")
    result={};total=0
    with TemporaryDirectory(prefix="gt-fire34-interstage-source-",dir=a.source_private) as temp:
        root=Path(temp)
        for enabled,key in routes.items():
            data={}
            for stage,group,field in ((1,groups[0],"progVertex"),(0,groups[1],"progFragment")):
                b,i,meta=group[key];dx,_=n.linked_program(meta,tables[0],stage)
                d=root/(str(int(enabled))+"-"+str(stage));d.mkdir(mode=0o700)
                tr=n.translate(dx,stage,d)
                need(all(tr.get(k) is True for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"interstage_translation")
                raw=(d/"private.hlsl").read_text();parser=link.output_fields if stage==1 else fields
                actual=vertex[enabled] if stage==1 else fragment[enabled]
                need(parser(raw)==parser(actual),"interstage_generated_interface")
                data[stage]=(dx,n.read_reflection(d/"original.spv"),parser(actual))
            v,f=data[1],data[0]
            vm,fm,count=plan(link.output_signature(v[0]),n.input_signature(f[0]),v[1],f[1],v[2],f[2])
            need(count==(2 if enabled==ref["active"] else 3),"interstage_saved_route")
            result[enabled]=(vm,fm);total+=count
    need(total==5 and set(result)=={True,False},"interstage_route_population")
    return result

def apply(text,keyword,maps):
    vertex=vertex_bodies(text);fragment=live.bodies(text)
    va={};fa={};edits=0
    for enabled in (False,True):
        vm,fm=maps[enabled]
        v,c=patch_struct(vertex[enabled],"SPIRV_Cross_Output",vm,link.output_fields);edits+=c
        f,c=patch_struct(fragment[enabled],"SPIRV_Cross_Input",fm,fields);edits+=c
        va[enabled]=(vertex[enabled],v);fa[enabled]=f
    intermediate,_,_=repair.patch_candidate(text,keyword,va)
    final=inputs.patch_fragments(intermediate,fragment,fa)
    need(edits>0 and final!=text,"interstage_no_token_change")
    return final,edits
