"""Actual Vulkan cache capacity and returned-length census, diagnostic only.
No sweep data are ever submitted to Vulkan for reload.
"""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_register_guest_dxc_cache import generate as cache_generate,runtime as cache_runtime

def generate(root,evidence):
    cache_generate(root,evidence)
    original=(root/"dxc-cache.c").read_bytes()
    anchor="            const unsigned reason=cache_reason(data,actual,&props);"
    inject="""            // Fixed oversize allocation allows observation without trusting returned size.
            const size_t capacities[]={0,16,20,31,32,33,40,44,48,64,128};
            for(unsigned c=0;c<sizeof(capacities)/sizeof(capacities[0]);c++){
                for(unsigned t=0;t<2;t++){
                    uint8_t scratch[144];const unsigned fill=t?0x5au:0xa5u;
                    memset(scratch,(int)fill,sizeof(scratch));
                    size_t cap=capacities[c],reported=cap;
                    VkResult rc=vkGetPipelineCacheData(d,cache,&reported,scratch);
                    unsigned guard=0;
                    for(size_t i=cap;i<sizeof(scratch);i++)guard+=(scratch[i]!=fill);
                    printf("DXCSWEEP_SAMPLE capacity=%zu fill=%02x result=%d returned=%zu guard_changes=%u bits=",cap,fill,(int)rc,reported,guard);
                    for(size_t i=0;i<sizeof(scratch);i++)printf("%02x",(unsigned)scratch[i]);
                    putchar('\\n');
                    REQUIRE((rc==VK_SUCCESS||rc==VK_INCOMPLETE)&&reported<=cap&&guard==0);
                }
            }
"""
    val=original.decode()
    require(val.count(anchor)==1,"sweep insertion anchor")
    val=val.replace(anchor,inject+anchor)
    require(val.count(inject+anchor)==1 and val.replace(inject+anchor,anchor).encode()==original,"exact inverse")
    (root/"dxc-sweep.c").write_text(val)
    print("DXCSWEEP_DERIVATION_PASS edits=1 inverse_exact=true")

def runtime(root,backend):
    cache_runtime(root,backend)
    t=(root/"mec-generation-runtime.txt").read_text()
    matches=re.findall(r"^DXCSWEEP_SAMPLE capacity=(\d+) fill=([0-9a-f]{2}) result=(-?\d+) returned=(\d+) guard_changes=(\d+) bits=([0-9a-f]{288})$",t,re.M)
    capacities=(0,16,20,31,32,33,40,44,48,64,128)
    require(len(matches)==len(capacities)*2,"actual sample count")
    pairs=[]
    for c,cap in enumerate(capacities):
        pair=[]
        for j,fill in enumerate((0xa5,0x5a)):
            capacity,f,rc,n,guard,bits=matches[2*c+j]
            raw=bytes.fromhex(bits);rc=int(rc);n=int(n)
            require(int(capacity)==cap and int(f,16)==fill and len(raw)==144,"sample identity")
            require(rc in (0,5) and 0<=n<=cap,"Vulkan result and returned range")
            require(int(guard)==0 and all(x==fill for x in raw[cap:]),"untouched outer guard")
            pair.append({"result":rc,"returned":n,"fill":fill,"raw":bits})
        a,b=[bytes.fromhex(x["raw"]) for x in pair]
        same=[i for i in range(cap) if a[i]==b[i]]
        prefix=0
        while prefix<cap and a[prefix]==b[prefix]:prefix+=1
        equal_return=pair[0]["returned"]==pair[1]["returned"]
        full=equal_return and prefix>=32 and pair[0]["returned"]>=32
        expected=json.loads((root/"dxc-cache-policy.json").read_text())
        header_compatible=False
        if full:
            word=lambda o:int.from_bytes(a[o:o+4],"little")
            header_compatible=(32<=word(0)<=pair[0]["returned"] and word(4)==1 and word(8)==expected["expected_vendor"] and word(12)==expected["expected_device"] and a[16:32].hex()==expected["expected_uuid"])
        row={"capacity":cap,"samples":pair,"stable_prefix":prefix,"stable_offsets":same,"returned_equal":equal_return,"full_compatible_header_observed":header_compatible,"submitted":False}
        pairs.append(row)
        print("DXCSWEEP_PAIR "+json.dumps({k:v for k,v in row.items() if k!="samples"}|{"results":[x["result"] for x in pair],"returned":[x["returned"] for x in pair]},sort_keys=True))
    receipt={"backend":backend,"actual_pairs":pairs,"outer_guard_changes":0,"sweep_reload_count":0,"admission":False}
    (root/"dxc-cache-sweep.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("DXCSWEEP_PASS capacities=11 samples=22 outer_guard_changes=0 sweep_reloads=0 dispatches=6 words=360 admission=false")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="generate":generate(root,Path(sys.argv[3]))
    elif mode=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
