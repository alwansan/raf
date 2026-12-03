"""Actual stale serialized ordinal wrong-dispatch ABA on a pinned linked module.
Only authored valid entry points and buffers; no original Unity index inference.
"""
import hashlib,json,re,struct,sys
from pathlib import Path
from compute_entry_validate import require
from compute_register_guest_dxc_order import catalog
from compute_register_guest_dxc_link import routes
from compute_same_name_aba_validate import expected

def generate(root,module):
    data=module.read_bytes()
    require(hashlib.sha256(data).hexdigest()=="bca3e11992a547fc65af04f8c6db33c2ddacfa355103b9ed5ec6d0996ad1aedb","exact observed reversed module")
    entries=catalog(data)
    require(entries==[("KernelB",1),("KernelA",3)],"actual reversed catalog")
    routes(data,{"KernelA":(4,1),"KernelB":(8,3)})
    words=struct.unpack("<"+"I"*(len(data)//4),data)
    names=",".join('"'+n+'"' for n,_ in entries)
    (root/"compute_entry_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t entry_spv[]={"+",".join(f"0x{x:08x}u" for x in words)+"};\nstatic const char *const entry_order[2]={"+names+"};\n")
    base=Path("qa/compute_entry_probe.c").read_bytes()
    require(hashlib.sha256(base).hexdigest()=="ba15dca842cb9be9e7a4b35c50aa4a3bcdf61a3dd13cb165aceae3d6593dc4cf","accepted host identity")
    edits=[
      ("enum {WORDS=20, ACTIVE=13, CASES=8};","enum {WORDS=20, ACTIVE=13, CASES=6};"),
      ("static const Trial trials[CASES]={{0,3,0,0},{1,2,0,0},{0,4,0,1},{1,1,0,1},{0,4,1,2},{1,2,1,2},{0,4,0,3},{1,2,0,3}};","static const Trial trials[CASES]={{0,1,0,0},{0,1,0,0},{0,1,0,0},{1,1,1,1},{1,1,1,1},{1,1,1,1}};"),
      ('VkPipeline pipes[2];const char *entry[2]={"KernelA","KernelB"};','VkPipeline pipes[2];const char *const *entry=entry_order;\n    REQUIRE(strcmp(entry[0],"KernelB")==0&&strcmp(entry[1],"KernelA")==0);'),
      ("Trial t=trials[c];",'Trial t=trials[c];\n        const unsigned intended=t.kernel,stale=c%3==1,ordinal=stale?intended:1-intended;\n        t.kernel=(unsigned)(strcmp(entry[ordinal],"KernelB")==0);\n        REQUIRE(t.kernel==(intended^stale));'),
      ("        uint32_t snapshot[WORDS],before[2][WORDS];","        for(unsigned k=0;k<2;k++){\n            for(unsigned i=0;i<WORDS;i++)expected[k][i]=out[k][i]=(k?0xbbb00000u:0xaaa00000u)+i;\n            REQUIRE(sync_host(d,&buffers[k+1],0)==0);\n        }\n        uint32_t snapshot[WORDS],before[2][WORDS];"),
      ("vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[t.kernel]);",'printf("DXCSTALE_ROUTE case=%u intended=%u ordinal=%u actual=%u stale=%u name=%s\\n",c,intended,ordinal,t.kernel,stale,entry[ordinal]);\n        vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipes[ordinal]);'),
      ("c,entry[t.kernel],t.groups","c,entry[ordinal],t.groups"),
      ('REQUIRE(writes==7&&total_changed==98);\n    printf("MEC_PASS cases=8 dispatches=8 descriptor_writes=7 changed=98 measured_words=480 output_guard_words=112 input_unchanged=1\\n");','REQUIRE(writes==5&&total_changed==36);\n    printf("DXCSTALE_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=36 measured_words=360 output_guard_words=84 input_unchanged=1\\n");')
    ]
    val=base.decode()
    for old,new in edits:
        require(val.count(old)==1,"native edit anchor")
        val=val.replace(old,new)
    inverse=val
    for old,new in reversed(edits):
        require(inverse.count(new)==1,"native reverse anchor")
        inverse=inverse.replace(new,old)
    require(inverse.encode()==base,"native exact inverse")
    (root/"dxc-stale.c").write_text(val)
    print("DXCSTALE_DERIVATION_PASS pinned_reversed_catalog=BA native_edits=8 inverse_exact=true")

def runtime(root,backend):
    text=(root/"mec-stale-runtime.txt").read_text()
    marker=re.findall(r"^MEC_BACKEND device=(.+) api=(\d+\.\d+\.\d+)$",text,re.M)
    require(len(marker)==1 and ("SwiftShader Device" if backend=="swiftshader" else "llvmpipe") in marker[0][0],"actual backend")
    require(text.count("MEC_PIPELINES modules=1 entries=2 layout=1 local_a=4 local_b=8 bindings=0,1,3")==1,"pipeline census")
    route=re.findall(r"^DXCSTALE_ROUTE case=(\d+) intended=(\d+) ordinal=(\d+) actual=(\d+) stale=(\d+) name=(Kernel[AB])$",text,re.M)
    summaries=re.findall(r"^MEC_CASE id=(\d+) kernel=(Kernel[AB]) groups=(\d+) swapped=(\d+) epoch=(\d+) target=(\d+) changed=(\d+) writes=(\d+)$",text,re.M)
    rows=re.findall(r"^MEC_ROW case=(\d+) buffer=(input|physical0|physical1) bits=([0-9a-f]{160})$",text,re.M)
    require(len(route)==len(summaries)==6 and len(rows)==18,"actual census")
    observed=[]
    for c in range(6):
        want=c//3;stale=int(c%3==1);ordinal=want if stale else 1-want;actual=want^stale
        label="KernelB" if actual else "KernelA"
        require(route[c]==tuple(map(str,(c,want,ordinal,actual,stale,label))),"actual stale route")
        require(summaries[c]==tuple(map(str,(c,label,1,want,want,actual^want,8 if actual else 4,5 if want else 3))),"actual dispatch summary")
        words=[]
        for j,(name,ref) in enumerate(zip(("input","physical0","physical1"),expected(want,actual,want))):
            idx,buf,bits=rows[c*3+j]
            values=[int(bits[i:i+8],16) for i in range(0,160,8)]
            require((idx,buf)==(str(c),name) and values==ref,"actual raw integer oracle")
            words.extend(values)
        observed.append(words)
    for i in (0,3):
        require(observed[i]==observed[i+2],"restored exact output")
        require(sum(a!=b for a,b in zip(observed[i],observed[i+1]))==12,"actual stale ordinal effect")
    require(text.count("DXCSTALE_GUEST_PASS cases=6 dispatches=6 descriptor_writes=5 changed=36 measured_words=360 output_guard_words=84 input_unchanged=1")==1,"completion")
    print("DXCSTALE_RUNTIME_PASS dispatches=6 words=360 wrong_dispatches=2 wrong_delta_words=24 restored_words=120 guard_words=84 admission=false")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="generate":generate(root,Path(sys.argv[3]))
    elif mode=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
