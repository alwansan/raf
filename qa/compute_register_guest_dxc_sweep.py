"""Isolated, bounded cache capacity observations at/above advertised length.
No diagnostic sweep bytes are ever submitted to Vulkan for reload.
"""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_register_guest_dxc_cache import generate as cache_generate,runtime as cache_runtime

CAPACITIES=(32,33,40,44,48,64,128)

def generate(root,evidence):
    cache_generate(root,evidence)
    original=(root/"dxc-cache.c").read_bytes()
    anchor="            const unsigned reason=cache_reason(data,actual,&props);"
    inject="""            const char *selected=getenv("DXCSWEEP_CAPACITY");
            REQUIRE(selected!=NULL);
            if(strcmp(selected,"baseline")!=0){
                const size_t capacities[]={32,33,40,44,48,64,128};
                size_t cap=0;
                for(unsigned c=0;c<sizeof(capacities)/sizeof(capacities[0]);c++){
                    char label[16];snprintf(label,sizeof(label),"%zu",capacities[c]);
                    if(strcmp(selected,label)==0)cap=capacities[c];
                }
                REQUIRE(cap>=n&&cap>=32&&cap<=128);
                for(unsigned t=0;t<2;t++){
                    uint8_t scratch[144];const unsigned fill=t?0x5au:0xa5u;
                    memset(scratch,(int)fill,sizeof(scratch));
                    size_t reported=cap;
                    printf("DXCSWEEP_BEGIN capacity=%zu fill=%02x requested_baseline=%zu\\n",cap,fill,n);
                    alarm(12);
                    VkResult rc=vkGetPipelineCacheData(d,cache,&reported,scratch);
                    alarm(0);
                    unsigned guard=0;
                    for(size_t i=cap;i<sizeof(scratch);i++)guard+=(scratch[i]!=fill);
                    printf("DXCSWEEP_SAMPLE capacity=%zu fill=%02x result=%d returned=%zu guard_changes=%u bits=",cap,fill,(int)rc,reported,guard);
                    for(size_t i=0;i<sizeof(scratch);i++)printf("%02x",(unsigned)scratch[i]);
                    putchar('\\n');
                    REQUIRE((rc==VK_SUCCESS||rc==VK_INCOMPLETE)&&reported<=cap&&guard==0);
                }
            }else{
                printf("DXCSWEEP_BASELINE no_additional_queries=1\\n");
            }
"""
    edits=[("#include <string.h>","#include <string.h>\n#include <unistd.h>"),(anchor,inject+anchor)]
    val=original.decode()
    for a,b in edits:
        require(val.count(a)==1,"sweep insertion anchor")
        val=val.replace(a,b)
    inverse=val
    for a,b in reversed(edits):
        require(inverse.count(b)==1,"sweep reverse anchor")
        inverse=inverse.replace(b,a)
    require(inverse.encode()==original,"exact inverse")
    (root/"dxc-sweep.c").write_text(val)
    print("DXCSWEEP_DERIVATION_PASS edits=2 inverse_exact=true isolated_capacities=7")

def analyze_pair(root,backend,cap):
    cache_runtime(root,backend)
    t=(root/"mec-generation-runtime.txt").read_text()
    begin=re.findall(r"^DXCSWEEP_BEGIN capacity=(\d+) fill=([0-9a-f]{2}) requested_baseline=(\d+)$",t,re.M)
    require(len(begin)==2 and all(int(x[0])==cap and 32<=int(x[2])<=cap for x in begin),"entered capacity queries")
    require([x[1] for x in begin]==["a5","5a"],"entered fill order")
    matches=re.findall(r"^DXCSWEEP_SAMPLE capacity=(\d+) fill=([0-9a-f]{2}) result=(-?\d+) returned=(\d+) guard_changes=(\d+) bits=([0-9a-f]{288})$",t,re.M)
    require(len(matches)==2,"actual sample count")
    pair=[]
    for j,fill in enumerate((0xa5,0x5a)):
        capacity,f,rc,n,guard,bits=matches[j]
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
    print("DXCSWEEP_PAIR "+json.dumps({k:v for k,v in row.items() if k!="samples"}|{"results":[x["result"] for x in pair],"returned":[x["returned"] for x in pair]},sort_keys=True))
    return row

def runtime(root,backend):
    baseline=root/"baseline"
    require(int((baseline/"exit.txt").read_text())==0,"baseline process exit")
    cache_runtime(baseline,backend)
    t=(baseline/"mec-generation-runtime.txt").read_text()
    require(t.count("DXCSWEEP_BASELINE no_additional_queries=1")==1 and "DXCSWEEP_BEGIN" not in t,"no extra baseline calls")
    outcomes=[]
    for cap in CAPACITIES:
        case=root/f"cap-{cap}"
        rc=int((case/"exit.txt").read_text())
        text=(case/"mec-generation-runtime.txt").read_text()
        row={"capacity":cap,"process_exit":rc,"begins":re.findall(r"^DXCSWEEP_BEGIN .+$",text,re.M),"observations":re.findall(r"^DXCSWEEP_SAMPLE .+$",text,re.M),"passed":False}
        if rc==0:
            try:
                row["pair"]=analyze_pair(case,backend,cap)
                row["passed"]=True
            except (ValueError,OSError) as e:
                row["validation_error"]=str(e)
        outcomes.append(row)
        print(f"DXCSWEEP_OUTCOME capacity={cap} exit={rc} begins={len(row['begins'])} samples={len(row['observations'])} passed={int(row['passed'])}")
    completed=sum(x["passed"] for x in outcomes)
    receipt={"backend":backend,"baseline_pass":True,"capacities":list(CAPACITIES),"outcomes":outcomes,"completed_pairs":completed,"subadvertised_requests_executed":0,"sweep_reload_count":0,"admission":False}
    (root/"dxc-cache-sweep.json").write_text(json.dumps(receipt,indent=2)+"\n")
    require(completed==len(CAPACITIES),"one or more isolated capacity probes incomplete; inspect receipt")
    print("DXCSWEEP_PASS capacities=7 samples=14 outer_guard_changes=0 sweep_reloads=0 dispatches=48 words=2880 admission=false")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="generate":generate(root,Path(sys.argv[3]))
    elif mode=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
