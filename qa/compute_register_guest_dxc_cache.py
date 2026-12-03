"""Export actual baseline VkPipelineCache data, validate header, reload for new generation.
No cache-hit, persistence across process, or Unity behavior inference.
"""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_register_guest_dxc_generation import generate as generation_generate,runtime as generation_runtime
def generate(root,evidence):
    generation_generate(root,evidence)
    original=(root/"dxc-generation.c").read_bytes()
    helper="""static uint32_t cache_word(const uint8_t *p){
    return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static void cache_put(uint8_t *p,uint32_t v){
    for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));
}
static unsigned cache_reason(const uint8_t *p,size_t n,const VkPhysicalDeviceProperties *props){
    if(n<32)return 1u;
    unsigned mask=0;
    if(cache_word(p)<32||cache_word(p)>n)mask|=2u;
    if(cache_word(p+4)!=VK_PIPELINE_CACHE_HEADER_VERSION_ONE)mask|=4u;
    if(cache_word(p+8)!=props->vendorID)mask|=8u;
    if(cache_word(p+12)!=props->deviceID)mask|=16u;
    if(memcmp(p+16,props->pipelineCacheUUID,VK_UUID_SIZE)!=0)mask|=32u;
    return mask;
}
"""
    inject="""        if(g==1){
            size_t n=0;VK(vkGetPipelineCacheData(d,cache,&n,NULL));
            REQUIRE(n>=32&&n<=16u*1024u*1024u);
            uint8_t *data=malloc(n);REQUIRE(data!=NULL);
            size_t actual=n;VK(vkGetPipelineCacheData(d,cache,&actual,data));
            REQUIRE(actual<=n);
            printf("DXCCACHE_EXPECT vendor=%u device=%u uuid=",props.vendorID,props.deviceID);
            for(unsigned i=0;i<VK_UUID_SIZE;i++)printf("%02x",(unsigned)props.pipelineCacheUUID[i]);
            putchar('\\n');
            printf("DXCCACHE_ACTUAL requested=%zu bytes=%zu bits=",n,actual);
            for(size_t i=0;i<actual&&i<32;i++)printf("%02x",(unsigned)data[i]);
            putchar('\\n');
            const unsigned reason=cache_reason(data,actual,&props);
            printf("DXCCACHE_POLICY mismatch_mask=%u compatible=%u\\n",reason,(unsigned)(reason==0));
            // The six independent controls use a host-only canonical header.
            // No synthetic header or incompatible driver export reaches Vulkan.
            uint8_t control[32]={0};cache_put(control,32);cache_put(control+4,1);
            cache_put(control+8,props.vendorID);cache_put(control+12,props.deviceID);
            memcpy(control+16,props.pipelineCacheUUID,VK_UUID_SIZE);
            REQUIRE(cache_reason(control,sizeof(control),&props)==0);
            const unsigned offsets[5]={0,4,8,12,16},masks[5]={2,4,8,16,32};
            for(unsigned i=0;i<5;i++){
                unsigned off=offsets[i];control[off]^=1u;
                REQUIRE(cache_reason(control,sizeof(control),&props)==masks[i]);
                control[off]^=1u;
                printf("DXCCACHE_REJECT control=%u mask=%u submitted=0\\n",i,masks[i]);
            }
            REQUIRE(cache_reason(control,31,&props)==1u);
            printf("DXCCACHE_REJECT control=5 mask=1 submitted=0\\n");
            REQUIRE(cache_reason(control,sizeof(control),&props)==0);
            REQUIRE(cache_reason(data,actual,&props)==reason);
            vkDestroyPipelineCache(d,cache,NULL);
            pci.initialDataSize=reason?0:actual;pci.pInitialData=reason?NULL:data;
            VK(vkCreatePipelineCache(d,&pci,NULL,&cache));
            printf("DXCCACHE_ROUTE mode=%s bytes=%zu mismatch_mask=%u before_generation=1\\n",reason?"cold_fallback":"reload",pci.initialDataSize,reason);
            free(data);pci.initialDataSize=0;pci.pInitialData=NULL;
        }
"""
    edits=[("int main(void){",helper+"int main(void){"),("    for(unsigned g=0;g<3;g++){\n        VkShaderModuleCreateInfo", "    for(unsigned g=0;g<3;g++){\n"+inject+"        VkShaderModuleCreateInfo")]
    val=original.decode()
    for a,b in edits:
        require(val.count(a)==1,"cache edit anchor")
        val=val.replace(a,b)
    back=val
    for a,b in reversed(edits):
        require(back.count(b)==1,"cache reverse anchor")
        back=back.replace(b,a)
    require(back.encode()==original,"cache exact inverse")
    (root/"dxc-cache.c").write_text(val)
    print("DXCCACHE_DERIVATION_PASS edits=2 inverse_exact=true")
def runtime(root,backend):
    generation_runtime(root,backend)
    text=(root/"mec-generation-runtime.txt").read_text()
    expected=re.findall(r"^DXCCACHE_EXPECT vendor=(\d+) device=(\d+) uuid=([0-9a-f]{32})$",text,re.M)
    actual=re.findall(r"^DXCCACHE_ACTUAL requested=(\d+) bytes=(\d+) bits=([0-9a-f]*)$",text,re.M)
    require(len(expected)==len(actual)==1,"actual and advertised header")
    v,d=map(int,expected[0][:2]);uuid=expected[0][2]
    requested,n=map(int,actual[0][:2]);b=bytes.fromhex(actual[0][2])
    require(0<=n<=requested<=16*1024*1024 and requested>=32 and len(b)==min(n,32),"actual export bounds")
    word=lambda offset:int.from_bytes(b[offset:offset+4],"little")
    mask=1 if n<32 else ((2 if not 32<=word(0)<=n else 0)|(4 if word(4)!=1 else 0)|(8 if word(8)!=v else 0)|(16 if word(12)!=d else 0)|(32 if b[16:32].hex()!=uuid else 0))
    require(text.count(f"DXCCACHE_POLICY mismatch_mask={mask} compatible={int(mask==0)}")==1,"independent header classification")
    require(re.findall(r"^DXCCACHE_REJECT control=(\d+) mask=(\d+) submitted=0$",text,re.M)==[(str(i),str(m)) for i,m in enumerate((2,4,8,16,32,1))],"six specific host-only negatives")
    mode="cold_fallback" if mask else "reload";loaded=0 if mask else n
    require(text.count(f"DXCCACHE_ROUTE mode={mode} bytes={loaded} mismatch_mask={mask} before_generation=1")==1,"compatible-only reload")
    if backend=="swiftshader":require(mask==0,"previously observed compatible SwiftShader regression")
    historical=json.loads(Path("qa/evidence/compute_register_guest_dxc_generation_47229433822.json").read_text())["actual_rows"]
    rows=[{"case":int(c),"buffer":label,"bits":bits} for c,label,bits in re.findall(r"^MEC_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",text,re.M)]
    require(len(rows)==18 and rows==historical,"historical generation parity")
    payload=n-word(0) if n>=32 and 32<=word(0)<=n else None
    receipt={"backend":backend,"export_bytes":n,"raw_header":b.hex(),"expected_vendor":v,"expected_device":d,"expected_uuid":uuid,"mismatch_mask":mask,"route":mode,"reloaded_bytes":loaded,"payload_bytes":payload,"header_controls":6,"dispatches":6,"words":360,"admission":False}
    (root/"dxc-cache-policy.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("DXCCACHE_POLICY_RECEIPT "+json.dumps(receipt,sort_keys=True))
    print(f"DXCCACHE_RUNTIME_PASS mode={mode} bytes={n} reloaded_bytes={loaded} mismatch_mask={mask} dispatches=6 words=360 admission=false")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="generate":generate(root,Path(sys.argv[3]))
    elif mode=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
