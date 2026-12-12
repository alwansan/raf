"""Pass2/3 bounded linked actual-stage raster comparison.
Supports independently bound 2/3 dynamic UBOs. The translated reference
vertex is relocated only at colliding Binding operands, with inverse byte
identity and exact matrix byte lane identity. Candidate modules unchanged.
No original game inputs, runtime matrix upload or actual pass chain claim.
"""
import argparse,contextlib,io,json,struct,sys,tempfile
from pathlib import Path
from tools.gt_volumetric_unity import compiled_shared_pass23_vertex_merge as merge
from tools.gt_volumetric_unity import compiled_shared_pass23_sample_offsets as offsets
from tools.gt_volumetric_unity import compiled_shared_pass23_fragment_ab as prev
from tools.gt_volumetric_unity import compiled_fragment_execution_abi as frag
from tools.gt_volumetric_unity import compiled_fragment_raster_fill as fill
from tools.gt_volumetric_unity import compiled_linked_raster_ab as base
from tools.gt_volumetric_unity import compiled_linked_stage_abi as linked
from tools.gt_volumetric_unity import compiled_linked_descriptor_relocation as relocation
from tools.gt_volumetric_unity import compiled_linked_half_input as half
from tools.gt_volumetric_unity import compiled_serialized_binding_join as binding
from tools.gt_volumetric_unity import compiled_reflection as refl
from tools.gt_volumetric_unity.authored_name_canary import name_table,common_rows
from tools.gt_volumetric_unity.original_output_struct_return_census import clone
from tools.gt_volumetric_unity.audit import need,read
from scripts.w1_recover_depth_passes import stage_variants

xfb=merge.xfb
PRIOR=Path("clients/GT/sessions/20261212-volumetric-compiled-shared-pass23-vertex-merge-actual-48994074746.json")
ARMS=(("fp32_zero","zero",False,0,0),("fp32_patterned","patterned",False,0,0),
      ("half0","zero",False,1,1),("half1","zero",False,2,2),("half_both","zero",False,3,3),
      ("stress_fp32","zero",True,0,0),("stress_half_both","zero",True,3,3),("stress_promoted_both","zero",True,0,3))
FLAGS=dict(private_names_or_payload_exported=False,runtime_matrix_upload_verified=False,runtime_texture_binding_verified=False,
    original_raw_dxbc_numeric_verified=False,original_resource_contents_verified=False,original_fixed_state_executed=False,
    original_pass_chain_executed=False,general_numeric_equivalence_verified=False,production=False,game=False,device=False,XAPK=False)

def prior():
    q=json.loads(read(PRIOR,256*1024))
    need(q["run"]==48994074746 and q["conclusion"]=="success" and q["artifact_digest_locally_verified"] and q["independent_aggregate_pass"] and q["private_cleanup_pass"],"pass23_link_prior")
    x=q["observed"]
    need(x["y_normalized_exact_total"]==4032 and x["each_y_normalized_orientation_candidates"]==["copy_copy"] and x["each_physical_lanes"]==32 and not x["linked_pass_executed"],"pass23_link_prior_scope")
    return q

def inspect(v,f):
    ok,flags=linked.interface(v,f)
    vc={tuple(x[:2]) for x in v["ubos"]};fc=set(f["roots"])
    union=vc|fc;overlap=vc&fc
    need(len(vc) in (1,2) and len(fc)==5,"pass23_link_slot_counts")
    need(ok and flags==0,"pass23_link_interface")
    need(all(0<=s<8 and 0<=b<4096 for s,b in union),"pass23_link_slot_bounds")
    need(all(0<z<=16384 and z%4==0 for z in [u[2] for u in v["ubos"]]+[f["ubo"][3]]),"pass23_link_block_bounds")
    return dict(vertex_uniform_buffers=len(vc),fragment_uniform_buffers=1,unique_slots=len(union),
                cross_stage_collisions=len(overlap),location_component_width_match=ok,nondefault_interpolation_decorations=flags,
                independent_stage_descriptors=not overlap)

def move(v,f,rp,d):
    before=inspect(v,f)
    new=relocation.plan(v,f);changes=relocation.validate_plan(v,f,new)
    raw=relocation.rewrite(v["raw"],changes)
    need(relocation.rewrite(raw,{k:(b,a) for k,(a,b) in changes.items()})==v["raw"],"pass23_link_inverse")
    h0,r0=xfb.words(v["raw"]);h1,r1=xfb.words(raw)
    diffs=[(x,y) for x,y in zip(r0,r1,strict=True) if x!=y]
    need(h0==h1 and len(diffs)==len(changes)==before["cross_stage_collisions"] and all(x[0]==y[0]==71 and x[1][:2]==y[1][:2] and x[1][1]==33 and changes.get(x[1][0])==(x[1][2],y[1][2]) for x,y in diffs),"pass23_link_delta")
    path=d/"relocated.spv";path.write_bytes(raw);m=merge.module(path)
    need(m["inputs"]==v["inputs"] and m["outs"]==v["outs"] and m["ports"]==v["ports"] and m["entry"]==v["entry"],"pass23_link_vertex_identity")
    need({u[3]:(u[2],u[4]) for u in m["ubos"]}=={u[3]:(u[2],u[4]) for u in v["ubos"]} and {u[3]:tuple(u[:2]) for u in m["ubos"]}==new,"pass23_link_block_identity")
    idx={u[3]:j for j,u in enumerate(m["ubos"])}
    mp=[(idx[v["ubos"][j][3]],off) for j,off in rp]
    need(len(set(mp))==len(set(rp))==32 and all(v["ubos"][j][3]==m["ubos"][k][3] and off==off2 and 0<=off2<=m["ubos"][k][2]-4 for (j,off),(k,off2) in zip(rp,mp,strict=True)),"pass23_link_lane_identity")
    after=inspect(m,f);need(after["independent_stage_descriptors"],"pass23_link_relocated_ready")
    return m,mp,dict(before=before,after=after,changed_binding_operands=len(changes),changed_descriptor_sets=0,
        inverse_byte_identity=True,independent_instruction_delta=True,exact_matrix_byte_lanes=32)

def compose(source,out):
    half.compose(source,out);s=out.read_text()
    def rep(a,b):
        nonlocal s
        need(s.count(a)==1,"pass23_link_runner_anchor");s=s.replace(a,b)
    rep('#include <iostream>','#include <iostream>\n#include <memory>')
    rep('std::array<std::vector<uint8_t>,3> ubs={read(root+"/uniform0.bin",N*UB_SIZE[0]),read(root+"/uniform1.bin",N*UB_SIZE[1]),read(root+"/uniform2.bin",N*UB_SIZE[2])};',
        'std::array<std::vector<uint8_t>,UBO_COUNT> ubs;for(uint32_t j=0;j<UBO_COUNT;j++)ubs[j]=read(root+"/uniform"+std::to_string(j)+".bin",N*UB_SIZE[j]);')
    rep('std::array<Slot,7> slots={UBO[0],UBO[1],UBO[2],IMAGE[0],IMAGE[1],SAMPLER[0],SAMPLER[1]};',
        'static_assert(UBO_COUNT==2||UBO_COUNT==3);std::array<Slot,UBO_COUNT+4> slots{};for(uint32_t j=0;j<UBO_COUNT;j++)slots[j]=UBO[j];for(uint32_t j=0;j<2;j++){slots[UBO_COUNT+j]=IMAGE[j];slots[UBO_COUNT+2+j]=SAMPLER[j];}')
    rep('maxDescriptorSetUniformBuffersDynamic>=3&&prop.limits.maxPerStageDescriptorUniformBuffers>=2&&prop.limits.maxDescriptorSetUniformBuffers>=3',
        'maxDescriptorSetUniformBuffersDynamic>=UBO_COUNT&&prop.limits.maxPerStageDescriptorUniformBuffers>=UBO_COUNT-1&&prop.limits.maxDescriptorSetUniformBuffers>=UBO_COUNT')
    rep('std::array<VkDeviceSize,3> strides{};\n    for(uint32_t j=0;j<3;j++){',
        'std::array<VkDeviceSize,UBO_COUNT> strides{};\n    for(uint32_t j=0;j<UBO_COUNT;j++){')
    rep('if(strides[1]<=strides[0])strides[1]=strides[0]+alignment;\n    if(strides[2]<=strides[1])strides[2]=strides[1]+alignment;',
        'for(uint32_t j=1;j<UBO_COUNT;j++)if(strides[j]<=strides[j-1])strides[j]=strides[j-1]+alignment;')
    rep('std::array<uint32_t,3> order={0,1,2};','std::array<uint32_t,UBO_COUNT> order{};for(uint32_t j=0;j<UBO_COUNT;j++)order[j]=j;')
    rep('Buffer vertex(dev,phys,vb.size(),VK_BUFFER_USAGE_VERTEX_BUFFER_BIT),uniform0(dev,phys,strides[0]*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),uniform1(dev,phys,strides[1]*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),uniform2(dev,phys,strides[2]*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT),output(dev,phys,CAPTURE+2*GUARD,VK_BUFFER_USAGE_TRANSFER_DST_BIT);',
        'Buffer vertex(dev,phys,vb.size(),VK_BUFFER_USAGE_VERTEX_BUFFER_BIT),output(dev,phys,CAPTURE+2*GUARD,VK_BUFFER_USAGE_TRANSFER_DST_BIT);')
    rep('std::array<Buffer*,3> uniforms={&uniform0,&uniform1,&uniform2};\n    for(uint32_t j=0;j<3;j++){',
        'std::array<std::unique_ptr<Buffer>,UBO_COUNT> uniforms;\n    for(uint32_t j=0;j<UBO_COUNT;j++){\n        uniforms[j]=std::make_unique<Buffer>(dev,phys,strides[j]*N,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT);')
    rep('std::array<VkDescriptorType,7> kinds={VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,VK_DESCRIPTOR_TYPE_SAMPLER,VK_DESCRIPTOR_TYPE_SAMPLER};',
        'std::array<VkDescriptorType,UBO_COUNT+4> kinds{};for(uint32_t j=0;j<UBO_COUNT;j++)kinds[j]=VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC;for(uint32_t j=0;j<2;j++){kinds[UBO_COUNT+j]=VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE;kinds[UBO_COUNT+2+j]=VK_DESCRIPTOR_TYPE_SAMPLER;}')
    rep('i<2?VK_SHADER_STAGE_VERTEX_BIT:VK_SHADER_STAGE_FRAGMENT_BIT','i<UBO_COUNT-1?VK_SHADER_STAGE_VERTEX_BIT:VK_SHADER_STAGE_FRAGMENT_BIT')
    rep('{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,3},{VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,2},{VK_DESCRIPTOR_TYPE_SAMPLER,2}}',
        '{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC,UBO_COUNT},{VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE,2},{VK_DESCRIPTOR_TYPE_SAMPLER,2}}')
    rep('VkDescriptorBufferInfo bi[3]{};for(uint32_t i=0;i<3;i++)','VkDescriptorBufferInfo bi[UBO_COUNT]{};for(uint32_t i=0;i<UBO_COUNT;i++)')
    rep('VkWriteDescriptorSet wr[7]{};','VkWriteDescriptorSet wr[UBO_COUNT+4]{};')
    rep('for(uint32_t i=0;i<7;i++){wr[i].sType','for(uint32_t i=0;i<UBO_COUNT+4;i++){wr[i].sType')
    rep('if(i>=3)wr[i].pImageInfo=&ii[i-3];else wr[i].pBufferInfo=&bi[i];','if(i>=UBO_COUNT)wr[i].pImageInfo=&ii[i-UBO_COUNT];else wr[i].pBufferInfo=&bi[i];')
    rep('vkUpdateDescriptorSets(dev,7,wr,0,nullptr);','vkUpdateDescriptorSets(dev,UBO_COUNT+4,wr,0,nullptr);')
    rep('uint32_t dyn[3]{};for(uint32_t j=0;j<3;j++)dyn[j]=static_cast<uint32_t>(i*strides[order[j]]);',
        'uint32_t dyn[UBO_COUNT]{};for(uint32_t j=0;j<UBO_COUNT;j++)dyn[j]=static_cast<uint32_t>(i*strides[order[j]]);')
    rep('setCount,sets.data(),3,dyn);','setCount,sets.data(),UBO_COUNT,dyn);')
    out.write_text(s)

def setup(v,mp,fp,d):
    f,coord,off,edges=fp;abi=inspect(v,f)
    need(abi["independent_stage_descriptors"] and f["output_port"]==(0,0,4),"pass23_link_setup")
    need(0<f["public"]["sample_events"]==f["public"]["resolved_sample_events"]<=128 and not f["public"]["unsupported_image_events"],"pass23_link_samples")
    need(len(set(mp))==32 and len(edges)==2,"pass23_link_matrix_edges")
    bp=fill.byte_plan(f,coord,off);d.mkdir()
    slot=lambda c:"{%d,%d}"%tuple(c)
    loc=[u[0] for u in v["inputs"]];sizes=[u[2] for u in v["ubos"]]+[f["ubo"][3]];n=len(sizes)
    h="#pragma once\nstruct Slot {uint32_t set,binding;};\nconstexpr uint32_t UBO_COUNT="+str(n)+";\n"
    h+="constexpr Slot UBO[UBO_COUNT]={"+",".join(slot(c) for c in [u[:2] for u in v["ubos"]]+[coord])+"};\n"
    h+="constexpr uint32_t UB_SIZE[UBO_COUNT]={"+",".join(map(str,sizes))+"};\n"
    h+="constexpr uint32_t LOC[2]={"+",".join(map(str,loc))+"};\n"
    h+="constexpr Slot IMAGE[2]={"+",".join(slot(e[0]) for e in edges)+"};\n"
    h+="constexpr Slot SAMPLER[2]={"+",".join(slot(e[1]) for e in edges)+"};\n"
    h+="constexpr const char* ENTRY="+json.dumps(fill.entry_name(f["raw"]))+";\n"
    h+="constexpr const char* VERTEX_ENTRY="+json.dumps(v["entry_name"])+";\n"
    (d/"layout.hpp").write_text(h)
    vp=[16*i+4*(c+k) for i,(_,c,w) in enumerate(v["inputs"]) for k in range(w)]
    need(len(set(vp))==len(vp)==6,"pass23_link_vertex_lanes")
    data=bytearray();ubs=[bytearray() for _ in sizes[:-1]]
    for vv,mat in base.cases():
        for x in vv:
            b=bytearray(32)
            for offset,value in zip(vp,x,strict=True):struct.pack_into("<f",b,offset,value)
            data.extend(b)
        bufs=[bytearray(z) for z in sizes[:-1]]
        for (j,offset),value in zip(mp,mat,strict=True):struct.pack_into("<f",bufs[j],offset,value)
        for j,b in enumerate(bufs):ubs[j].extend(b)
    (d/"vertex.bin").write_bytes(data)
    for j,b in enumerate(ubs):(d/f"uniform{j}.bin").write_bytes(b)
    (d/"vertex.spv").write_bytes(v["raw"]);(d/"capture.spv").write_bytes(f["raw"])
    xfb.validate(d/"vertex.spv");xfb.validate(d/"capture.spv")
    compose(xfb.RUNNER,d/"runner.cpp")
    xfb.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Wno-missing-field-initializers",d/"runner.cpp","-lvulkan","-o",d/"probe"],"pass23_link_runner_compile")
    return bp

def execute(rv,av,vpos,plans,parent,authored=False):
    rf,af=plans[0][0],plans[1][0];rp,cp,tp=vpos
    enc=half.encoding_controls()
    with tempfile.TemporaryDirectory(prefix="gt-pass23-linked-",dir=parent) as td:
        d=Path(td);r,rp,reloc=move(rv,rf,rp,d)
        candidate=inspect(av,af);need(candidate["independent_stage_descriptors"],"pass23_link_candidate_ready")
        mp=tp if authored else cp;bounds={};images={};repeats={};errors=warnings=0
        for label,v,m,fp,sign in (("reference",r,rp,plans[0],"positive"),("candidate",av,mp,plans[1],"positive" if authored else "negative")):
            path=d/label;bounds[label]=setup(v,m,fp,path)
            def draw(key,f,stress,hm,rm,arm):
                nonlocal errors,warnings
                fill.bind_fill(path,fp[0]["ubo"][3],fp[2],f)
                (path/"uniform.bin").replace(path/f"uniform{len(v['ubos'])}.bin")
                half.bind_images(path,stress,hm,rm)
                a,c=fill.draw(path,arm);b,e=fill.draw(path,arm)
                images[key]=a;repeats[key]=a==b and c==e
                errors+=c["validation_errors"]+e["validation_errors"];warnings+=c["validation_warnings"]+e["validation_warnings"]
            for key,f,stress,hm,rm in ARMS:draw(label+"_"+key,f,stress,hm,rm,sign+"_normal")
            if label=="candidate":
                draw("wrong_viewport","zero",False,0,0,("negative" if authored else "positive")+"_normal")
                draw("swapped_images","zero",False,0,0,sign+"_swapped")
            need(read(path/"vertex.spv",1048576)==v["raw"] and read(path/"capture.spv",16*1024**2)==fp[0]["raw"],"pass23_link_unchanged")
        need(all(repeats.values()) and errors==warnings==0,"pass23_link_validation")
        cov={k:fill.coverage(v) for k,v in images.items()};tiles={}
        for k,v in images.items():
            count=[0]*56
            for i,row in enumerate(v):
                if fill.written(row):count[(i//fill.W//16)*8+(i%fill.W//16)]+=1
            tiles[k]=sum(x>0 for x in count)
        need(all(c["written_pixels"]==c["finite_pixels"]>0 and c["distinct_finite_pixels"]>16 and tiles[k]==56 for k,c in cov.items()),"pass23_link_nonvacuous")
        cross={key:fill.metric(images["reference_"+key],images["candidate_"+key]) for key,*_ in ARMS}
        dy={l:{k:fill.metric(images[l+"_fp32_zero"],images[l+"_"+k]) for k in ("half0","half1","half_both")} for l in ("reference","candidate")}
        storage={l:fill.metric(images[l+"_stress_half_both"],images[l+"_stress_promoted_both"]) for l in ("reference","candidate")}
        rounding={l:fill.metric(images[l+"_stress_fp32"],images[l+"_stress_promoted_both"]) for l in ("reference","candidate")}
        fills={l:fill.metric(images[l+"_fp32_zero"],images[l+"_fp32_patterned"]) for l in ("reference","candidate")}
        neg=fill.metric(images["reference_fp32_zero"],images["wrong_viewport"]);swap=fill.metric(images["candidate_fp32_zero"],images["swapped_images"])
        return dict(cases=56,width=fill.W,height=fill.H,pixels_per_image=fill.P,arm_columns=[x[0] for x in ARMS],
            reference_candidate=cross,dyadic_storage_cross=dy,stress_storage_cross=storage,stress_rounding_sensitivity=rounding,
            fragment_fill_cross=fills,wrong_viewport_negative=neg,swapped_image_negative=swap,coverage=cov,nonempty_tiles=tiles,repeat_bit_exact=repeats,
            bounded_uniform_loads=bounds,validation_errors=errors,validation_warnings=warnings,encoding=enc,relocation=reloc,candidate_descriptor_scope=candidate,
            opposite_viewport_signs=not authored,orientation="transpose_transpose" if authored else "copy_copy",reference_fragment_unchanged=True,candidate_pair_unchanged=True,
            output_attachment_format="VK_FORMAT_R32G32B32A32_SFLOAT",half_sampled_format="VK_FORMAT_R16G16B16A16_SFLOAT",
            synthetic_texture_dimensions=[8,8],single_mip=True,all_uniform_bytes_initialized=True,stage_specific_descriptor_visibility=True,
            dynamic_offsets_sorted_by_set_binding=True,linked_pipeline_executed=True,culling_disabled=True,depth_test_disabled=True,blend_disabled=True)

def calibrate(out):
    prior()
    with tempfile.TemporaryDirectory(prefix="gt-pass23-linked-cal-") as td:
        d=Path(td);vs=[];fs=[]
        for label,ref in (("reference",True),("candidate",False)):
            src=d/(label+".spvasm");path=d/(label+".vert.spv");src.write_text(merge.fixture(ref))
            xfb.run(["spirv-as","--target-env","vulkan1.1",src,"-o",path],"pass23_link_fixture",30);vs.append(merge.module(path))
            s=frag.fixture(ref).replace("texture(sampler2D(imageA,samplerA),uv)","textureOffset(sampler2D(imageA,samplerA),uv,ivec2(1,-2))").replace("textureLod(sampler2D(imageB,samplerB),uv,1.0)","textureLodOffset(sampler2D(imageB,samplerB),uv,1.0,ivec2(-2,1))")
            if ref:s=s.replace("set=2,binding=4","set=0,binding=3").replace("set=2,binding=7","set=2,binding=1")
            else:s=s.replace("offset=16","offset=32")
            path=d/(label+".frag.spv");frag.compile_source(path,s);m,q=offsets.classify(frag.census(path));need(q["all_sample_events_admitted"],"pass23_link_fixture_samples");fs.append(m)
        r,a=vs;rf,af=fs;orig={};serial={}
        ref,_=refl.members(r["layout"].ref,True)
        for n,(row,) in ref.items():orig[n]=[dict(offset=row["offset"],matrix=True,type=0,dim=4,array_size=0)]
        for n,off in (("MatrixA",16),("MatrixB",80)):
            serial[n]=[dict(offset=off,matrix=True,type=0,dim=4,array_size=0,block="FixtureMerged",block_size=a["ubos"][0][2],words=[0x04010001])]
        pos,_=merge.plan(r,a,orig,serial)
        u,=refl.members(rf["q"],True)[0]["Tint"]
        fo={"Tint":[dict(offset=16,type=0,dim=4,array_size=0,matrix=False,block=u["block"],block_size=rf["ubo"][3],words=[0])]}
        fa={"Tint":[dict(offset=32,type=0,dim=4,array_size=0,matrix=False,block=u["block"],block_size=af["ubo"][3],words=[0x08010000])]}
        tex={"imageA":[(0x08000002,0x08000000,2)],"imageB":[(0x08000003,0x08000001,2)]}
        plans,_=prev.plan(rf,af,fo,fa,tex)
        q=execute(r,a,pos,plans,d,True)
        need(q["relocation"]["changed_binding_operands"]==2 and q["candidate_descriptor_scope"]["unique_slots"]==6,"pass23_link_fixture_relocation")
        need(all(x["write_coverage_mismatch_pixels"]==x["nonfinite_pairs"]==0 and x["finite_abs_1e5_components"]==x["compared_components"]>0 for x in q["reference_candidate"].values()),"pass23_link_fixture_parity")
        need(q["wrong_viewport_negative"]["write_coverage_mismatch_pixels"]>0 and q["swapped_image_negative"]["max_finite_abs_difference"]>0.01,"pass23_link_fixture_negatives")
        need(all(x["max_finite_abs_difference"]>0 for x in q["stress_rounding_sensitivity"].values()),"pass23_link_fixture_rounding")
        q.update(status="AUTHORED_SHARED_PASS23_LINKED_RASTER_PASS",original_read=False)
        out.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_SHARED_PASS23_LINKED_RASTER_CONTROLS_PASS",flush=True)

def actual(a):
    old=prior();cal=json.loads(read(a.linked23_calibration,256*1024))
    need(cal["status"]=="AUTHORED_SHARED_PASS23_LINKED_RASTER_PASS" and not cal["original_read"],"pass23_link_calibration")
    vertex_plans=[]
    def capture(r,c,pos,parent):
        vertex_plans.append((r,c,pos))
        return merge.execute(r,c,pos,parent)
    clone(merge.actual,{"execute":capture})(a)
    observed=json.loads(read(a.vertex_output,256*1024))
    need(prev.canonical(observed)==old["canonical_vertex_json_digest"] and len(vertex_plans)==2,"pass23_link_exact_vertex_replay")
    import UnityPy
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        trees=[o.read_typetree(check_read=True) for o in UnityPy.load(str(a.bundle)).objects if o.type.name=="Shader"]
    t,=[t for t in trees if t["m_ParsedForm"]["m_Name"]=="Hidden/BilateralBlur"]
    need(list(t["platforms"])==[18],"pass23_link_platform")
    sub,=t["m_ParsedForm"]["m_SubShaders"];passes=sub["m_Passes"];need(len(passes)==13,"pass23_link_topology")
    rows=[]
    for row,(r,c,pos) in zip(observed["rows"],vertex_plans,strict=True):
        ordinal=row["ordinal"]
        need(row["execution"]["y_normalized_orientation_candidates"]==["copy_copy"],"pass23_link_orientation")
        p=passes[ordinal];v=p["progVertex"];f=p["progFragment"]
        if not stage_variants(f):f=v
        names=name_table(p["m_NameIndices"])
        meta=json.loads(read(a.packet/f"pass{ordinal}-named-private.json",256*1024))
        rr,report=offsets.classify(frag.census(a.packet/f"pass{ordinal}-named-0.spv"))
        cc,other=offsets.classify(frag.census(a.packet/f"pass{ordinal}-candidate-frag.spv"))
        need(report["all_sample_events_admitted"] and other["all_sample_events_admitted"],"pass23_link_frag_admission")
        plans,admit=prev.plan(rr,cc,meta["original_fragment_serialized"],binding.serialized_members(f,names),common_rows(f,names)[1])
        q=execute(r,c,pos,plans,a.packet)
        exact=all(x["write_coverage_mismatch_pixels"]==x["nonfinite_pairs"]==0 and x["finite_exact_components"]==x["compared_components"]>0 for x in q["reference_candidate"].values())
        rows.append(dict(ordinal=ordinal,fragment_admission=admit,raster=q,all_tested_components_exact=exact))
    q=dict(status="OBSERVED_SHARED_PASS23_LINKED_RASTER_AB",prior_vertex_run=48994074746,exact_prior_vertex_replay=True,
        actual_unity_android_vulkan_candidate=True,rows=rows,linked_ordinals=len(rows),exact_linked_ordinals=sum(x["all_tested_components_exact"] for x in rows),**FLAGS)
    with a.linked23_output.open("x") as f:json.dump(q,f,sort_keys=True,indent=2)
    print("GT_SHARED_PASS23_LINKED_RASTER_OBSERVED",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--calibrate",action="store_true")
    for k in ("packet","bundle","decoder","baseline","output","fragment-output","fragment-calibration","offset-calibration","offset-output","vertex-calibration","vertex-output","linked23-calibration","linked23-output"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    try:
        if a.calibrate:calibrate(a.output)
        else:actual(a)
    except Exception as e:
        if a.calibrate:raise
        print("GT_SHARED_PASS23_LINKED_RASTER_INCONCLUSIVE "+type(e).__name__,file=sys.stderr,flush=True)
        raise SystemExit(2) from None
