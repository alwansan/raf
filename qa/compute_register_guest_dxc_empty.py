"""Validate empty cache observations without inferring a Vulkan implementation bug."""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require

def parse(path,expected):
    t=path.read_text()
    p=re.findall(r"^DXCEMPTY_DEVICE vendor=(\d+) device=(\d+) uuid=([0-9a-f]{32}) name=(.+)$",t,re.M)
    sizes=re.findall(r"^DXCEMPTY_SIZE requested=(\d+)$",t,re.M)
    require(len(p)==len(sizes)==1,"device and size")
    v,d,u,name=p[0];n=int(sizes[0])
    require(32<=n<=4096,"advertised length")
    require((int(v),int(d),u)==(expected["expected_vendor"],expected["expected_device"],expected["expected_uuid"]),"actual same advertised device identity")
    begin=re.findall(r"^DXCEMPTY_BEGIN fill=([0-9a-f]{2}) capacity=(\d+)$",t,re.M)
    require(begin==[("a5",str(n)),("5a",str(n))],"actual queries")
    rows=re.findall(r"^DXCEMPTY_SAMPLE fill=([0-9a-f]{2}) result=(-?\d+) returned=(\d+) guard=(\d+) after_return=(\d+) bits=([0-9a-f]{64})$",t,re.M)
    require(len(rows)==2,"sample census")
    parsed=[]
    for i,(fill,rc,actual,guard,tail,bits) in enumerate(rows):
        rc,actual,guard,tail=map(int,(rc,actual,guard,tail))
        require(fill==("a5","5a")[i] and rc in (0,5) and 0<=actual<=n and guard==0 and 0<=tail<=n-actual,"sample bounds")
        raw=bytes.fromhex(bits)
        require(sum(b!=int(fill,16) for b in raw[min(actual,32):])<=tail,"visible tail accounting")
        parsed.append({"fill":fill,"result":rc,"returned":actual,"guard_changes":guard,"after_return_changes":tail,"raw_first32":bits})
    a,b=(bytes.fromhex(x["raw_first32"]) for x in parsed)
    prefix=0
    while prefix<32 and a[prefix]==b[prefix]:prefix+=1
    require(t.count("DXCEMPTY_PASS shader_modules=0 pipelines=0 dispatches=0 reloads=0")==1,"no shader work")
    return {"device":name,"uuid":u,"requested":n,"samples":parsed,"stable_first32_prefix":prefix,"compiled_cache_export_bytes":expected["export_bytes"]}
def main(root,backend):
    guest=json.loads((root/"baseline/dxc-cache-policy.json").read_text())
    out={"guest":parse(root/"empty-cache/guest.txt",guest),"shader_modules":0,"pipelines":0,"dispatches":0,"reloads":0,"game":False,"admission":False}
    if backend=="lavapipe":
        native=json.loads((root/"linux-reference/baseline/dxc-cache-policy.json").read_text())
        out["system_linux"]=parse(root/"empty-cache/system-linux.txt",native)
        mapped=json.loads((root/"mapped-reference/mapped-icd-comparison.json").read_text())
        if mapped["mapped_driver_execution_verified"]:
            require(int((root/"empty-cache/mapped-exit.txt").read_text())==0,"direct mapped minimal process")
            discovery=json.loads((root/"mapped-reference/mapped-icd-discovery.json").read_text())
            path=discovery["selected"]["path"]
            trace=(root/"empty-cache/mapped-loader.txt").read_text(errors="replace")
            require(any(path in line and "calling init:" in line for line in trace.splitlines()),"mapped library init")
            out["mapped_linux"]=parse(root/"empty-cache/mapped-linux.txt",mapped["native_policy"])
        else:out["mapped_linux_status"]="inconclusive_prior_mapping"
    (root/"empty-cache/receipt.json").write_text(json.dumps(out,indent=2)+"\n")
    print("DXCEMPTY_RECEIPT "+json.dumps(out,sort_keys=True))
    print("DXCEMPTY_JOB_CONTROL_PASS shader_modules=0 pipelines=0 dispatches=0 reloads=0 admission=false")
if __name__=="__main__":main(Path(sys.argv[1]),sys.argv[2])
