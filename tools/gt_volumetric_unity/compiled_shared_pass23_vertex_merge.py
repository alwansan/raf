"""Pass2/3 named vertex A/B across two source UBOs and one candidate UBO.

Source and candidate matrix identities must be independently admitted. This
isolated software Vulkan Xfb experiment does not execute linked graphics
pairs or establish runtime matrix uploads. Only reversible Xfb annotations
are applied; no source/candidate shader arithmetic changes.
"""
import argparse,contextlib,io,json,struct,sys,tempfile,copy
from pathlib import Path
from tools.gt_volumetric_unity import compiled_shared_pass23_sample_offsets as offsets
from tools.gt_volumetric_unity import compiled_shared_pass23_audit as boundary
from tools.gt_volumetric_unity import compiled_vertex_xfb_ab as vertex
from tools.gt_volumetric_unity import compiled_matrix_storage_reconciled as storage
from tools.gt_volumetric_unity import compiled_reflection as refl
from tools.gt_volumetric_unity import compiled_serialized_binding_join as binding
from tools.gt_volumetric_unity.authored_name_canary import name_table
from tools.gt_volumetric_unity.original_vertex_xfb.replay import words
from tools.gt_volumetric_unity.original_vertex_xfb.compose import compose as dual_compose
from tools.gt_volumetric_unity.audit import need,read
from scripts.w1_recover_graphics_programs import decoded_platforms,records

xfb=vertex.xfb
PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-shared-pass23-sample-offsets-actual-48993066806.json")
FLAGS=dict(private_names_or_payload_exported=False,runtime_matrix_upload_verified=False,linked_pass_executed=False,
    original_raw_dxbc_numeric_verified=False,general_numeric_equivalence_verified=False,production=False,game=False,device=False,XAPK=False)

def prior():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48993066806 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"merge_prior")
    need(q["observed"]["exact_total"]==344064 and q["observed"]["exact_numeric_ordinals"]==2 and not q["observed"]["original_vertex_numeric_verified"],"merge_prior_scope")
    return q

def module(path):
    # Same interface/resource checks as prior ordinal12 vertex A/B, except
    # admit exactly one or two UBOs. No extra descriptors or input components.
    raw=read(path,1048576);_,rows=words(raw)
    layout=vertex.Layout(rows,refl.reflect(path,0))
    entries=[x for x in layout.entries if x[0]==0]
    need(len(entries)==1 and len(layout.entries)==1,"merge_vertex_entry")
    _,entry,ids=entries[0];inputs=[];ports=[];outs=[]
    for r in ids:
        sc=layout.variables.get(r,(None,None,None))[1]
        if sc==1:
            ident,w=layout.input_port(entry,r,ids);inputs.append((ident[3],ident[4],w))
        elif sc==3:
            t=layout.pointer(r,3);op,ts=layout.types.get(t,(None,()))
            paths=[(i,) for i in range(len(ts))] if op==30 else [()]
            for p in paths:
                ds=layout.member_decorations(t,p[0]) if p else layout.decorations(r)
                builtin=layout.one(ds,11,1,True);loc=layout.one(ds,30,1,True)
                if builtin is not None and builtin!=0:
                    need(loc is None,"merge_builtin_conflict");continue
                coord,w,_=layout.output_port(r,p,ids)
                need((coord[:2]==("builtin",0) and w==4) or (coord[0]=="location" and w==2),"merge_output_type")
                ports.append((r,t,p,0 if coord[0]=="builtin" else 16));outs.append((*coord,w))
    inputs.sort();outs.sort()
    need(len(inputs)==2 and sum(x[2] for x in inputs)==6 and len({x[0] for x in inputs})==2,"merge_inputs")
    need(len(ports)==2 and len({x[0] for x in ports})==2 and len(outs)==2 and sum(x[3] for x in outs)==6,"merge_outputs")
    ubos=[]
    for r,(_,sc,_) in layout.variables.items():
        if sc==2:
            st,c,b,z=layout.descriptor(r);ubos.append((c[0],c[1],z,r,st))
        else:need(sc not in (0,9,12,5349),"merge_other_resources")
    ubos.sort()
    need(1<=len(ubos)==len(layout.ubos)<=2 and len({u[:2] for u in ubos})==len(ubos),"merge_descriptors")
    need(not any(layout.ref.get(k) for k in ("textures","separate_images","separate_samplers","images","ssbos","push_constants","subpass_inputs","acceleration_structures")),"merge_reflected_resources")
    return dict(raw=raw,layout=layout,entry=entry,entry_name=xfb.name(rows,entry),inputs=inputs,ports=ports,outs=outs,ubos=ubos)

def matrix_shape(r):
    return r["matrix"] is True and r["type"]==0 and r["dim"]==4 and r["array_size"]==0

def plan(r,a,original,serial):
    need(r["inputs"]==a["inputs"] and r["outs"]==a["outs"],"merge_interface")
    need(len(r["ubos"])==2 and len(a["ubos"])==1,"merge_ubo_population")
    expected,_=refl.members(r["layout"].ref,True);actual,_=refl.members(a["layout"].ref)
    need(len(expected)==2 and all(len(v)==1 for v in expected.values()),"merge_source_members")
    raw=storage.raw_storage(a["raw"]);flat=[v for rows in actual.values() for v in rows]
    pairs=[];block_same=offset_same=0;loads=[]
    for name,(ref,) in sorted(expected.items()):
        s0,=original[name];s1,=serial[name]
        need(matrix_shape(s0) and matrix_shape(s1),"merge_square_matrix")
        need(ref["type"]=="mat4" and not ref["array"] and ref["matrix_stride"]==16 and ref["row_major"] and s0["offset"]==ref["offset"],"merge_source_offset")
        need(len(s1["words"])==1,"merge_candidate_word")
        d=binding.decode(s1["words"][0],0,"ubo")
        need(d is not None and d[1],"merge_candidate_domain")
        coord=d[0];off=s1["offset"];rc=tuple(ref["descriptor"])
        u,=[u for u in a["ubos"] if u[:2]==coord]
        need(s1["block_size"]==u[2] and off%16==0 and 0<=off and off+64<=u[2],"merge_block_size")
        matches=[x for x in flat if tuple(x["descriptor"])==coord and x["offset"]==off]
        need(len(matches)==1,"merge_reflected_unique")
        v=matches[0]
        need(v["type"]=="vec4" and v["array"]==[4] and v["array_stride"]==16 and v["matrix_stride"] is None,"merge_reflected_array")
        info=raw.get(coord,{}).get(off)
        need(info is not None and info["vec4_array4"] and info["typed_constant_loads"] and not info["unresolved_member_loads"],"merge_raw_storage")
        loads.append(len(info["typed_constant_loads"]))
        block_same+=int(ref["block"]==s1["block"]);offset_same+=int(ref["offset"]==off)
        pairs.append((rc,ref["offset"],coord,off))
    rp,cp,tp=vertex.mapped_positions(r,a,pairs)
    need(len(set(rp))==len(set(cp))==len(set(tp))==32 and set(cp)==set(tp),"merge_disjoint_lanes")
    need(len({x[0] for x in rp})==2 and len({x[0] for x in cp})==1,"merge_physical_ubo_scope")
    return (rp,cp,tp),dict(named_matrices=2,reference_ubos=2,candidate_ubos=1,
        exact_source_serialized_offsets=2,exact_candidate_coordinate_array_members=2,physical_lanes=32,
        disjoint_physical_lanes=True,serialized_block_name_equal_count=block_same,serialized_offset_equal_count=offset_same,
        candidate_typed_constant_load_path_counts=loads,packed_domain_admitted=2,orientation_preselected=False)

def compose(source,out):
    dual_compose(source,out);s=out.read_text()
    def rep(a,b):
        nonlocal s
        need(s.count(a)==1,"merge_runner_anchor");s=s.replace(a,b)
    rep('#include <iostream>','#include <iostream>\n#include <memory>')
    rep('std::array<std::vector<uint8_t>,2> ubs={read(root+"/uniform0.bin",N*UBO[0].size),read(root+"/uniform1.bin",N*UBO[1].size)};',
        'std::array<std::vector<uint8_t>,UBO_COUNT> ubs;for(uint32_t j=0;j<UBO_COUNT;j++)ubs[j]=read(root+"/uniform"+std::to_string(j)+".bin",N*UBO[j].size);')
    i=s.index('    need(UBO[0].set<=UBO[1].set');j=s.index('    VkShaderModuleCreateInfo sm',i)
    s=s[:i]+r'''    need(UBO_COUNT==1||UBO_COUNT==2,"merge_descriptor_count");
    for(uint32_t j=0;j<UBO_COUNT;j++){
        need(UBO[j].set<8&&UBO[j].binding<4096,"merge_descriptor_bounds");
        if(j)need(UBO[j-1].set<UBO[j].set||(UBO[j-1].set==UBO[j].set&&UBO[j-1].binding<UBO[j].binding),"descriptor_order");
    }
    uint32_t setCount=UBO[UBO_COUNT-1].set+1;
    need(setCount<=prop.limits.maxBoundDescriptorSets&&prop.limits.maxDescriptorSetUniformBuffersDynamic>=UBO_COUNT&&prop.limits.maxPerStageDescriptorUniformBuffers>=UBO_COUNT&&prop.limits.maxDescriptorSetUniformBuffers>=UBO_COUNT,"descriptor_limits");
    need(prop.limits.maxVertexInputAttributes>std::max(LOC[0],LOC[1])&&prop.limits.maxVertexInputBindingStride>=VB&&prop.limits.maxVertexInputAttributeOffset>=16,"vertex_limits");
    VkDeviceSize alignment=std::max<VkDeviceSize>(1,prop.limits.minUniformBufferOffsetAlignment);
    std::array<VkDeviceSize,UBO_COUNT> strides{};
    {
    Buffer vertex(dev,phys,vb.size(),VK_BUFFER_USAGE_VERTEX_BUFFER_BIT),output(dev,phys,CAPTURE+2*GUARD,VK_BUFFER_USAGE_TRANSFORM_FEEDBACK_BUFFER_BIT_EXT);
    std::array<std::unique_ptr<Buffer>,UBO_COUNT> uniforms;
    std::memcpy(vertex.map,vb.data(),vb.size());
    for(uint32_t j=0;j<UBO_COUNT;j++){
        strides[j]=(UBO[j].size+alignment-1)/alignment*alignment;
        need(UBO[j].size>0&&strides[j]*N<=UINT32_MAX&&UBO[j].size<=prop.limits.maxUniformBufferRange,"uniform_limits");
        uniforms[j]=std::make_unique<Buffer>(dev,phys,strides[j]*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT);
        std::memset(uniforms[j]->map,0x5a,strides[j]*N);
        for(uint32_t i=0;i<N;i++)std::memcpy(static_cast<uint8_t*>(uniforms[j]->map)+strides[j]*i,ubs[j].data()+UBO[j].size*i,UBO[j].size);
    }
    std::memset(output.map,0xa5,CAPTURE+2*GUARD);
    std::vector<VkDescriptorSetLayout> setLayouts(setCount);
    for(uint32_t s=0;s<setCount;s++){
        std::vector<VkDescriptorSetLayoutBinding> bindings;
        for(uint32_t j=0;j<UBO_COUNT;j++)if(UBO[j].set==s)bindings.push_back({UBO[j].binding,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,1,VK_SHADER_STAGE_VERTEX_BIT,nullptr});
        VkDescriptorSetLayoutCreateInfo sl{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};sl.bindingCount=bindings.size();sl.pBindings=bindings.data();
        ck(vkCreateDescriptorSetLayout(dev,&sl,nullptr,&setLayouts[s]),"set_layout");
    }
    VkDescriptorPoolSize ps{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,UBO_COUNT};VkDescriptorPoolCreateInfo dp{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dp.maxSets=setCount;dp.poolSizeCount=1;dp.pPoolSizes=&ps;
    VkDescriptorPool descPool{};ck(vkCreateDescriptorPool(dev,&dp,nullptr,&descPool),"descriptor_pool");
    std::vector<VkDescriptorSet> sets(setCount);
    VkDescriptorSetAllocateInfo da{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};da.descriptorPool=descPool;da.descriptorSetCount=setCount;da.pSetLayouts=setLayouts.data();ck(vkAllocateDescriptorSets(dev,&da,sets.data()),"descriptor_sets");
    for(uint32_t j=0;j<UBO_COUNT;j++){
        VkDescriptorBufferInfo bi{uniforms[j]->b,0,UBO[j].size};VkWriteDescriptorSet wr{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};wr.dstSet=sets[UBO[j].set];wr.dstBinding=UBO[j].binding;wr.descriptorCount=1;wr.descriptorType=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC;wr.pBufferInfo=&bi;vkUpdateDescriptorSets(dev,1,&wr,0,nullptr);
    }
    VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pli.setLayoutCount=setCount;pli.pSetLayouts=setLayouts.data();VkPipelineLayout layout{};ck(vkCreatePipelineLayout(dev,&pli,nullptr,&layout),"pipeline_layout");
'''+s[j:]
    rep('uint32_t dyn[2]={static_cast<uint32_t>(i*stride0),static_cast<uint32_t>(i*stride1)};vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,setCount,sets.data(),2,dyn);',
        'std::array<uint32_t,UBO_COUNT> dyn{};for(uint32_t j=0;j<UBO_COUNT;j++)dyn[j]=static_cast<uint32_t>(i*strides[j]);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,setCount,sets.data(),UBO_COUNT,dyn.data());')
    out.write_text(s)

def setup(m,d):
    d.mkdir();descs=[u[:3] for u in m["ubos"]];loc=[x[0] for x in m["inputs"]]
    need(len(descs) in (1,2) and descs==sorted(descs) and len(set(loc))==2 and all(0<=x<32 for x in loc),"merge_header")
    need(all(0<=s<8 and 0<=b<4096 and 0<z<=16384 and z%4==0 for s,b,z in descs),"merge_header_bounds")
    import re
    need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",m["entry_name"]) is not None,"merge_entry")
    h="#pragma once\nconstexpr uint32_t LOC[2]={"+",".join(map(str,loc))+"};\n"
    h+="struct UboInfo {uint32_t set,binding,size;};\nconstexpr uint32_t UBO_COUNT="+str(len(descs))+";\nconstexpr UboInfo UBO[UBO_COUNT]={"+",".join("{%d,%d,%d}"%x for x in descs)+"};\n"
    h+="constexpr const char* ENTRY="+json.dumps(m["entry_name"])+";\n"
    (d/"layout.hpp").write_text(h)
    compose(xfb.RUNNER,d/"runner.cpp")
    xfb.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",d/"runner.cpp","-lvulkan","-o",d/"probe"],"merge_runner_compile")

def capture(m,d,mp,f,probe):
    d.mkdir();vs=bytearray();sizes=[u[2] for u in m["ubos"]];ubs=[bytearray() for _ in sizes]
    vp=[16*i+4*(c+k) for i,(_,c,w) in enumerate(m["inputs"]) for k in range(w)]
    need(len(vp)==len(set(vp))==6,"merge_input_lanes")
    for values in vertex.vectors():
        vb=bytearray(struct.pack("<8f",*([f]*8)))
        ub=[bytearray(struct.pack("<"+"f"*(z//4),*([f]*(z//4)))) for z in sizes]
        for off,value in zip(vp,values[:6],strict=True):struct.pack_into("<f",vb,off,value)
        for (j,off),value in zip(mp,values[6:],strict=True):struct.pack_into("<f",ub[j],off,value)
        vs.extend(vb*vertex.R)
        for j,b in enumerate(ub):ubs[j].extend(b)
    (d/"vertex.bin").write_bytes(vs)
    for j,b in enumerate(ubs):(d/f"uniform{j}.bin").write_bytes(b)
    (d/"capture.spv").write_bytes(xfb.instrument(m["raw"],m["entry"],m["ports"]))
    return xfb.readback(d,probe)

def y_flip(rows):
    return [tuple(xfb.norm(x^0x80000000) if k==1 else x for k,x in enumerate(row)) for row in rows]

def execute(r,a,positions,parent):
    rp,cp,tp=positions
    results={};caps={};refs={};acts={}
    with tempfile.TemporaryDirectory(prefix="gt-pass23-vertex-merge-",dir=parent) as td:
        d=Path(td);setup(r,d/"r");setup(a,d/"a")
        for f in vertex.FILLS:
            v=0.0 if f=="zero" else 0.125
            refs[f],caps["r_"+f]=capture(r,d/("r_"+f),rp,v,d/"r/probe")
            for arm in vertex.ARMS:
                acts[arm,f],caps[arm+"_"+f]=capture(a,d/(arm+"_"+f),vertex.positions(cp,tp,arm),v,d/"a/probe")
    need(all(c["validation_errors"]==c["validation_warnings"]==0 and c["cpu_vulkan"] and c["transform_feedback"] for c in caps.values()),"merge_validation")
    need(all(vertex.stable(x) for x in list(refs.values())+list(acts.values())),"merge_repeat")
    n=vertex.N*vertex.R*6
    for arm in vertex.ARMS:
        raw={f:vertex.metrics(refs[f],acts[arm,f]) for f in vertex.FILLS}
        flip={f:vertex.metrics(refs[f],y_flip(acts[arm,f])) for f in vertex.FILLS}
        cross=vertex.metrics(acts[arm,"zero"],acts[arm,"dyadic"])
        results[arm]=dict(raw=raw,candidate_y_sign_normalized=flip,fill_cross=cross)
    ref_cross=vertex.metrics(refs["zero"],refs["dyadic"])
    def hits(mode):
        return [k for k,v in results.items() if all(v[mode][f]["matches"]==n and v[mode][f]["nonfinite_pairs"]==0 for f in vertex.FILLS) and v["fill_cross"]["matches"]==n and ref_cross["matches"]==n]
    return dict(cases=56,vertices_per_run=168,output_components=6,comparisons_per_fill=n,fill_arms=list(vertex.FILLS),
        arms=results,reference_fill_cross=ref_cross,raw_orientation_candidates=hits("raw"),y_normalized_orientation_candidates=hits("candidate_y_sign_normalized"),
        repeat_stable=True,validation_errors=0,validation_warnings=0,signed_zero_normalized=True,xfb_inverse_identity=True,
        arithmetic_instructions_modified=False,all_uniform_bytes_initialized=True)

def fixture(mat):
    s=vertex.assembly(mat)
    # The source pair has two named independent blocks. Candidate uses one
    # packed block containing both matrix arrays at independent offsets.
    anchor="OpDecorate %vin Location 2"
    names='OpMemberName %blockA 0 "MatrixA"\n'+('OpMemberName %blockB 0 "MatrixB"\n' if mat else 'OpMemberName %blockA 1 "MatrixB"\n')
    s=s.replace(anchor,names+anchor)
    if not mat:
        s=s.replace("OpDecorate %blockB Block\n","").replace("OpMemberDecorate %blockB 0 Offset 32","OpMemberDecorate %blockA 1 Offset 80")
        s=s.replace("OpDecorate %uboB DescriptorSet 1\n","").replace("OpDecorate %uboB Binding 3\n","").replace("OpDecorate %uboA Binding 2","OpDecorate %uboA Binding 1")
        s=s.replace("%blockA = OpTypeStruct %arr","%blockA = OpTypeStruct %arr %arr")
        s=s.replace("%blockB = OpTypeStruct %arr\n","").replace("%pb = OpTypePointer Uniform %blockB\n","").replace("%uboB = OpVariable %pb Uniform\n","")
        s=s.replace("%uboB %i0","%uboA %i1")
    return s

def calibrate(out):
    prior()
    with tempfile.TemporaryDirectory(prefix="gt-merge-cal-") as td:
        d=Path(td);mods=[]
        for label,mat in (("r",True),("a",False)):
            s=d/(label+".spvasm");p=d/(label+".spv");s.write_text(fixture(mat))
            xfb.run(["spirv-as","--target-env","vulkan1.1",s,"-o",p],"merge_fixture_assemble",30);mods.append(module(p))
        r,a=mods;orig={};serial={}
        ref,_=refl.members(r["layout"].ref,True)
        for n,(row,) in ref.items():orig[n]=[dict(offset=row["offset"],matrix=True,type=0,dim=4,array_size=0)]
        for n,off in (("MatrixA",16),("MatrixB",80)):
            serial[n]=[dict(offset=off,matrix=True,type=0,dim=4,array_size=0,block="FixtureMerged",block_size=a["ubos"][0][2],words=[0x04010001])]
        ps,admit=plan(r,a,orig,serial)
        need(admit["serialized_offset_equal_count"]==1,"merge_fixture_offset")
        rejects=0
        for field,value in (("offset",16),("words",[0x0401000f]),("dim",3),("block_size",4)):
            b=copy.deepcopy(serial);b["MatrixB"][0][field]=value
            try:plan(r,a,orig,b)
            except (ValueError,TypeError,KeyError,IndexError):rejects+=1
        need(rejects==4,"merge_fixture_rejections")
        q=execute(r,a,ps,d)
        need(q["raw_orientation_candidates"]==["transpose_transpose"] and not q["y_normalized_orientation_candidates"],"merge_fixture_orientation")
        need(q["reference_fill_cross"]["matches"]==1008,"merge_fixture_fill")
        result=dict(status="AUTHORED_SHARED_PASS23_VERTEX_MERGE_PASS",negative_controls=rejects,original_read=False,admission=admit,execution=q)
        out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("GT_SHARED_PASS23_VERTEX_MERGE_CONTROLS_PASS",flush=True)

def actual(a):
    old=prior();cal=json.loads(read(a.vertex_calibration,256*1024))
    need(cal["status"]=="AUTHORED_SHARED_PASS23_VERTEX_MERGE_PASS" and cal["negative_controls"]==4 and not cal["original_read"],"merge_calibration")
    offsets.actual(a)
    observed=json.loads(read(a.offset_output,256*1024))
    need(offsets.prev.canonical(observed)==old["canonical_offset_json_digest"],"merge_exact_fragment_replay")
    packet=json.loads(read(a.packet/"source-private.json",8*1024**2))
    need(packet["run"]==a.run and [x["ordinal"] for x in packet["passes"]]==[2,3],"merge_packet")
    previous=json.loads(read(a.output,256*1024))
    import UnityPy
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(a.bundle)).objects if o.type.name=="Shader"]
    t,=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
    need(list(t["platforms"])==[18],"merge_platform")
    sub,=t["m_ParsedForm"]["m_SubShaders"];passes=sub["m_Passes"];need(len(passes)==13,"merge_pass_count")
    table,=list(decoded_platforms(t));need(table[0]==18,"merge_platform_table");entries=records(table[1])
    rows=[]
    with tempfile.TemporaryDirectory(prefix="gt-pass23-vertex-source-",dir=a.packet) as td:
        for original,priorrow in zip(packet["passes"],previous["rows"],strict=True):
            ordinal=original["ordinal"];need(priorrow["ordinal"]==ordinal,"merge_ordinal")
            d=Path(td)/str(ordinal);d.mkdir(mode=0o700)
            p=passes[ordinal];c=boundary.candidate_pass(p,entries,a.decoder,d)
            need(c["public"]==priorrow["candidate"],"merge_candidate_route_replay")
            row=dict(ordinal=ordinal,status="BLOCKED_VERTEX_MERGE_ABI",vertex_numeric_executed=False,admission=None,execution=None)
            try:
                need(c["public"]["stage_rows"][0]["distinct_modules"]==1,"merge_unique_candidate")
                r=module(a.packet/f"pass{ordinal}-named-1.spv");v=module(d/"0-0.spv")
                serial=binding.serialized_members(p["progVertex"],name_table(p["m_NameIndices"]))
                ps,admit=plan(r,v,original["metadata"][0]["members"],serial)
            except (ValueError,KeyError,TypeError,IndexError,StopIteration) as e:
                import re
                x=str(e);row["blocker"]=x if re.fullmatch(r"(?:merge|ab)_[a-z0-9_]{1,100}",x) else type(e).__name__
                rows.append(row);continue
            row["admission"]=admit;row["execution"]=execute(r,v,ps,a.packet)
            row["vertex_numeric_executed"]=True;row["status"]="OBSERVED_BOUNDED_VERTEX_MERGE_AB"
            rows.append(row)
    q=dict(status="OBSERVED_SHARED_PASS23_VERTEX_MERGE_SCOPE",prior_offset_run=48993066806,exact_prior_fragment_replay=True,
        actual_unity_android_vulkan_candidate=True,rows=rows,numeric_ordinals=sum(r["vertex_numeric_executed"] for r in rows),
        raw_exact_ordinals=sum(bool(r["execution"] and r["execution"]["raw_orientation_candidates"]) for r in rows),
        y_normalized_exact_ordinals=sum(bool(r["execution"] and r["execution"]["y_normalized_orientation_candidates"]) for r in rows),**FLAGS)
    with a.vertex_output.open("x") as f:json.dump(q,f,sort_keys=True,indent=2)
    print("GT_SHARED_PASS23_VERTEX_MERGE_SCOPE_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("packet","bundle","decoder","baseline","output","fragment-output","fragment-calibration","offset-calibration","offset-output","vertex-calibration","vertex-output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        if a.calibrate:raise
        print("GT_SHARED_PASS23_VERTEX_MERGE_INCONCLUSIVE "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
