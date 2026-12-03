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
static int cache_header(const uint8_t *p,size_t n,const VkPhysicalDeviceProperties *props){
    return n>=32&&cache_word(p)>=32&&cache_word(p)<=n&&
        cache_word(p+4)==VK_PIPELINE_CACHE_HEADER_VERSION_ONE&&
        cache_word(p+8)==props->vendorID&&cache_word(p+12)==props->deviceID&&
        memcmp(p+16,props->pipelineCacheUUID,VK_UUID_SIZE)==0;
}
"""
    inject="""        if(g==1){
            size_t n=0;VK(vkGetPipelineCacheData(d,cache,&n,NULL));
            REQUIRE(n>=32&&n<=16u*1024u*1024u);
            uint8_t *data=malloc(n);REQUIRE(data!=NULL);
            size_t actual=n;VK(vkGetPipelineCacheData(d,cache,&actual,data));
            REQUIRE(actual<=n&&cache_header(data,actual,&props));
            printf("DXCCACHE_EXPORT bytes=%zu header=%u vendor=%u device=%u uuid=",actual,cache_word(data),props.vendorID,props.deviceID);
            for(unsigned i=0;i<VK_UUID_SIZE;i++)printf("%02x",(unsigned)data[16+i]);
            putchar('\\n');
            printf("DXCCACHE_HEADER bits=");
            for(unsigned i=0;i<32;i++)printf("%02x",(unsigned)data[i]);
            putchar('\\n');
            const unsigned offsets[5]={0,4,8,12,16};
            for(unsigned i=0;i<5;i++){
                unsigned off=offsets[i];uint8_t old=data[off];
                if(i==0){uint8_t saved[4];memcpy(saved,data,4);memset(data,0,4);
                    REQUIRE(!cache_header(data,actual,&props));memcpy(data,saved,4);
                }else{data[off]^=1u;REQUIRE(!cache_header(data,actual,&props));data[off]=old;}
                printf("DXCCACHE_REJECT control=%u submitted=0\\n",i);
            }
            REQUIRE(!cache_header(data,31,&props));
            printf("DXCCACHE_REJECT control=5 submitted=0\\n");
            REQUIRE(cache_header(data,actual,&props));
            vkDestroyPipelineCache(d,cache,NULL);
            pci.initialDataSize=actual;pci.pInitialData=data;
            VK(vkCreatePipelineCache(d,&pci,NULL,&cache));
            printf("DXCCACHE_RELOAD bytes=%zu before_generation=1\\n",actual);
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
    m=re.findall(r"^DXCCACHE_EXPORT bytes=(\d+) header=(\d+) vendor=(\d+) device=(\d+) uuid=([0-9a-f]{32})$",text,re.M)
    require(len(m)==1,"actual exported cache")
    n,h,v,d=map(int,m[0][:4]);uuid=m[0][4]
    raw=re.findall(r"^DXCCACHE_HEADER bits=([0-9a-f]{64})$",text,re.M)
    require(len(raw)==1,"raw header")
    b=bytes.fromhex(raw[0])
    require(32<=h<=n<=16*1024*1024 and int.from_bytes(b[:4],"little")==h and int.from_bytes(b[4:8],"little")==1 and int.from_bytes(b[8:12],"little")==v and int.from_bytes(b[12:16],"little")==d and b[16:32].hex()==uuid,"actual Vulkan header")
    require(re.findall(r"^DXCCACHE_REJECT control=(\d+) submitted=0$",text,re.M)==list(map(str,range(6))),"six actual host negatives")
    require(text.count(f"DXCCACHE_RELOAD bytes={n} before_generation=1")==1,"reloaded original cache")
    historical=json.loads(Path("qa/evidence/compute_register_guest_dxc_generation_47229433822.json").read_text())["actual_rows"]
    rows=[{"case":int(c),"buffer":label,"bits":bits} for c,label,bits in re.findall(r"^MEC_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",text,re.M)]
    require(len(rows)==18 and rows==historical,"historical generation parity")
    print(f"DXCCACHE_RUNTIME_PASS bytes={n} payload_bytes={n-h} header_controls=6 dispatches=6 words=360 admission=false")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="generate":generate(root,Path(sys.argv[3]))
    elif mode=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
