"""Same-name, same-layout linked DXC generation change and stale pipeline control.
Two valid shader generations coexist on one device; no Unity cache claims.
"""
import hashlib,json,re,struct,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_register_guest_dxc_link import routes
from compute_register_guest_dxc_order import catalog

def sources(root):
    s=Path("qa/compute_register_guest_dxc_link.hlsl").read_text()
    anchor="3*Source[id.x]+100+id.x"
    update="3*Source[id.x]+300+id.x"
    require(s.count(anchor)==1 and update not in s,"source edit anchor")
    b=s.replace(anchor,update)
    require(b.replace(update,anchor)==s,"exact source inverse")
    (root/"generation-b.hlsl").write_text(b)
    (root/"generation-restored.hlsl").write_text(b.replace(update,anchor))
    print("DXCGEN_SOURCE_PASS one_constant_edit=true inverse_exact=true")

def structure(root):
    expected={"KernelA":(4,1),"KernelB":(8,3)}
    base=(root/"linked.spv").read_bytes()
    new=(root/"generation-b.spv").read_bytes()
    restored=(root/"generation-restored.spv").read_bytes()
    require(base==restored and base!=new,"binary inverse")
    require(catalog(base)==catalog(new)==[("KernelA",1),("KernelB",3)],"same serialized entries")
    require(routes(base,expected)==routes(new,expected),"same resource graph")
    # Compiler output may differ; admit only the exact observed one-constant change.
    ah,ai=decode(base);bh,bi=decode(new)
    require(ah==bh and len(ai)==len(bi),"same instruction shape")
    types={i[1] for i in ai if (i[0]&65535)==21 and i[2:]==[32,0]}
    diff=[(a,b) for a,b in zip(ai,bi) if a!=b]
    require(len(diff)==1,"exact constant difference")
    a,b=diff[0]
    require(len(a)==len(b)==4 and (a[0]&65535)==43 and a[:3]==b[:3] and a[1] in types and a[3]==100 and b[3]==300,"uint32 bias constant only")
    require(encode(bh,[a if i==b else i for i in bi])==base,"binary constant inverse")
    row={"base_sha256":hashlib.sha256(base).hexdigest(),"new_sha256":hashlib.sha256(new).hexdigest(),"restored_sha256":hashlib.sha256(restored).hexdigest(),"constant_id":a[2],"old":100,"new":300,"catalog":catalog(base),"routes":routes(base,expected)}
    (root/"dxc-generation-structure.json").write_text(json.dumps(row,indent=2)+"\n")
    print("DXCGEN_STRUCTURE "+json.dumps(row,sort_keys=True))
    print("DXCGEN_STRUCTURE_PASS one_constant_edit=true exact_inverse=true same_names_layout=true")

def generate(root,evidence):
    data=[(evidence/n).read_bytes() for n in ("linked.spv","generation-b.spv","generation-restored.spv")]
    lines=["#include <stdint.h>"]
    for label,d in zip(("entry_spv","updated_spv","restored_spv"),data):
        w=struct.unpack("<"+"I"*(len(d)//4),d)
        lines.append("static const uint32_t "+label+"[]={"+",".join(f"0x{x:08x}u" for x in w)+"};")
    (root/"compute_entry_spirv.h").write_text("\n".join(lines)+"\n")
    base=Path("qa/compute_entry_probe.c").read_bytes()
    require(hashlib.sha256(base).hexdigest()=="ba15dca842cb9be9e7a4b35c50aa4a3bcdf61a3dd13cb165aceae3d6593dc4cf","accepted host identity")
    edits=[
      ("enum {WORDS=20, ACTIVE=13, CASES=8};","enum {WORDS=20, ACTIVE=13, CASES=6};"),
      ("static const Trial trials[CASES]={{0,3,0,0},{1,2,0,0},{0,4,0,1},{1,1,0,1},{0,4,1,2},{1,2,1,2},{0,4,0,3},{1,2,0,3}};","static const Trial trials[CASES]={{0,1,0,0},{0,1,0,0},{0,1,0,0},{0,1,0,0},{1,1,1,1},{1,1,1,1}};"),
      ("""    VkShaderModule mod;VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(entry_spv),.pCode=entry_spv};
    VK(vkCreateShaderModule(d,&mi,NULL,&mod));
    VkPipeline pipes[2];const char *entry[2]={"KernelA","KernelB"};
    for(unsigned k=0;k<2;k++){
        VkComputePipelineCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=mod,.pName=entry[k]},.layout=layout};
        VK(vkCreateComputePipelines(d,VK_NULL_HANDLE,1,&ci,NULL,&pipes[k]));
    }
    REQUIRE(pipes[0]!=pipes[1]);""","""    const uint32_t *code[3]={entry_spv,updated_spv,restored_spv};
    const size_t bytes[3]={sizeof(entry_spv),sizeof(updated_spv),sizeof(restored_spv)};
    VkShaderModule mods[3];VkPipeline pipes[3][2];const char *entry[2]={"KernelA","KernelB"};
    VkPipelineCacheCreateInfo pci={.sType=VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO};
    VkPipelineCache cache;VK(vkCreatePipelineCache(d,&pci,NULL,&cache));
    for(unsigned g=0;g<3;g++){
        VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=bytes[g],.pCode=code[g]};
        VK(vkCreateShaderModule(d,&mi,NULL,&mods[g]));
        for(unsigned k=0;k<2;k++){
            VkComputePipelineCreateInfo ci={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=mods[g],.pName=entry[k]},.layout=layout};
            VK(vkCreateComputePipelines(d,cache,1,&ci,NULL,&pipes[g][k]));
        }
    }
    printf("DXCGEN_PIPELINES generations=3 entries_per_generation=2 shared_vk_pipeline_cache=1\\n");"""),
      ("Trial t=trials[c];","Trial t=trials[c];\n        const unsigned wanted[CASES]={0,1,1,2,1,2},selected[CASES]={0,0,1,2,1,2};\n        const unsigned gen=selected[c];"),
      ("        uint32_t snapshot[WORDS],before[2][WORDS];","        for(unsigned k=0;k<2;k++){\n            for(unsigned i=0;i<WORDS;i++)expected[k][i]=out[k][i]=(k?0xbbb00000u:0xaaa00000u)+i;\n            REQUIRE(sync_host(d,&buffers[k+1],0)==0);\n        }\n        uint32_t snapshot[WORDS],before[2][WORDS];"),
      ("3*snapshot[i]+100+i","3*snapshot[i]+(gen==1?300u:100u)+i"),
      ("vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[t.kernel]);",'printf("DXCGEN_ROUTE case=%u kernel=%s intended=%u actual=%u stale=%u\\n",c,entry[t.kernel],wanted[c],gen,(unsigned)(wanted[c]!=gen));\n        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[gen][t.kernel]);'),
      ('REQUIRE(writes==7&&total_changed==98);\n    printf("MEC_PASS cases=8 dispatches=8 descriptor_writes=7 changed=98 measured_words=480 output_guard_words=112 input_unchanged=1\\n");','REQUIRE(writes==5&&total_changed==32);\n    printf("DXCGEN_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=32 measured_words=360 output_guard_words=84 input_unchanged=1\\n");'),
      ("    for(unsigned k=0;k<2;k++)vkDestroyPipeline(d,pipes[k],NULL);\n    vkDestroyShaderModule(d,mod,NULL);","    for(unsigned g=0;g<3;g++){\n        for(unsigned k=0;k<2;k++)vkDestroyPipeline(d,pipes[g][k],NULL);\n        vkDestroyShaderModule(d,mods[g],NULL);\n    }\n    vkDestroyPipelineCache(d,cache,NULL);")
    ]
    val=base.decode()
    for a,b in edits:
        require(val.count(a)==1,"native edit anchor")
        val=val.replace(a,b)
    back=val
    for a,b in reversed(edits):
        require(back.count(b)==1,"native inverse anchor")
        back=back.replace(b,a)
    require(back.encode()==base,"native exact inverse")
    (root/"dxc-generation.c").write_text(val)
    print("DXCGEN_DERIVATION_PASS edits=9 inverse_exact=true")

def runtime(root,backend):
    text=(root/"mec-generation-runtime.txt").read_text()
    marker=re.findall(r"^MEC_BACKEND device=(.+) api=(\d+\.\d+\.\d+)$",text,re.M)
    require(len(marker)==1 and ("SwiftShader Device" if backend=="swiftshader" else "llvmpipe") in marker[0][0],"backend")
    require(text.count("DXCGEN_PIPELINES generations=3 entries_per_generation=2 shared_vk_pipeline_cache=1")==1,"actual pipeline creation")
    route=re.findall(r"^DXCGEN_ROUTE case=(\d+) kernel=(Kernel[AB]) intended=(\d+) actual=(\d+) stale=(\d+)$",text,re.M)
    summary=re.findall(r"^MEC_CASE id=(\d+) kernel=(Kernel[AB]) groups=(\d+) swapped=(\d+) epoch=(\d+) target=(\d+) changed=(\d+) writes=(\d+)$",text,re.M)
    rows=re.findall(r"^MEC_ROW case=(\d+) buffer=(input|physical0|physical1) bits=([0-9a-f]{160})$",text,re.M)
    require(len(route)==len(summary)==6 and len(rows)==18,"actual row census")
    old=json.loads(Path("qa/evidence/compute_register_guest_dxc_stale_47228015362.json").read_text())["actual_rows"]
    wanted=[0,1,1,2,1,2];actual=[0,0,1,2,1,2];observed=[]
    for c in range(6):
        k=int(c>=4);label="KernelB" if k else "KernelA";gen=actual[c]
        require(route[c]==tuple(map(str,(c,label,wanted[c],gen,int(wanted[c]!=gen)))),"route")
        require(summary[c]==tuple(map(str,(c,label,1,k,k,0,8 if k else 4,5 if k else 3))),"summary")
        src=[7+3*i+41*k if i<13 else 0xccc00000+i for i in range(20)]
        out=[[0xaaa00000+i for i in range(20)],[0xbbb00000+i for i in range(20)]]
        for i in range(8 if k else 4):out[0][i]=5*src[i]+200+2*i if k else 3*src[i]+(300 if gen==1 else 100)+i
        words=[]
        for j,(name,expected) in enumerate(zip(("input","physical0","physical1"),[src,*out])):
            idx,buf,bits=rows[c*3+j]
            vals=[int(bits[i:i+8],16) for i in range(0,160,8)]
            require((idx,buf)==(str(c),name) and vals==expected,"independent integer oracle")
            if c!=2:require(bits==old[(9 if k else 0)+j]["bits"],"historical unchanged rows")
            words.extend(vals)
        observed.append(words)
    require(observed[0]==observed[1]==observed[3] and observed[4]==observed[5],"baseline stale restored and collateral control")
    delta=[i for i,(a,b) in enumerate(zip(observed[1],observed[2])) if a!=b]
    require(delta==[20,21,22,23] and all(observed[2][i]-observed[1][i]==200 for i in delta),"exact stale numerical delta")
    require(text.count("DXCGEN_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=32 measured_words=360 output_guard_words=84 input_unchanged=1")==1,"completion")
    print("DXCGEN_RUNTIME_PASS dispatches=6 words=360 stale_dispatches=1 stale_delta_words=4 restored_words=60 unchanged_kernel_words=120 guard_words=84 admission=false")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="sources":sources(root)
    elif mode=="structure":structure(root)
    elif mode=="generate":generate(root,Path(sys.argv[3]))
    elif mode=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
