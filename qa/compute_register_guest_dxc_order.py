"""Authored linked entry order ABA; order is not a Unity kernel index."""
import hashlib,json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode
from compute_register_guest_dxc_link import routes,name

def catalog(data):
    _,ins=decode(data)
    return [(name(i[3:]),i[2]) for i in ins if (i[0]&65535)==15]
def structure(root):
    expected={"KernelA":(4,1),"KernelB":(8,3)}
    base=(root/"linked.spv").read_bytes()
    reverse=(root/"reversed.spv").read_bytes()
    restored=(root/"restored.spv").read_bytes()
    require(base==restored and base!=reverse,"binary ABA")
    catalogs={}
    for variant,data,names in (("linked",base,["KernelA","KernelB"]),("reversed",reverse,["KernelB","KernelA"]),("restored",restored,["KernelA","KernelB"])):
        entries=catalog(data)
        require([n for n,_ in entries]==names,"actual serialized entry order")
        graph=routes(data,expected)
        row={"sha256":hashlib.sha256(data).hexdigest(),"catalog":entries,"routes":graph}
        catalogs[variant]=row
        print("DXCORDER_CATALOG "+json.dumps({"variant":variant,**row},sort_keys=True))
    def admit(data,expected_name,index,expected_hash):
        require(hashlib.sha256(data).hexdigest()==expected_hash,"stale module identity")
        entries=catalog(data)
        require(type(index) is int and 0<=index<len(entries),"entry ordinal range")
        require(entries[index][0]==expected_name,"stale entry ordinal")
    def reject(label,data,n,i,sha,reason):
        try:admit(data,n,i,sha)
        except ValueError as e:require(str(e)==reason,"specific "+label);print(f"DXCORDER_REJECT control={label} dispatch=false")
        else:raise ValueError("unexpected admission "+label)
    a=catalogs["linked"]["sha256"];b=catalogs["reversed"]["sha256"]
    for i,n in enumerate(("KernelA","KernelB")):
        admit(base,n,i,a);admit(reverse,n,1-i,b);admit(restored,n,i,a)
        reject("old_module_"+n,reverse,n,i,a,"stale module identity")
        reject("old_ordinal_"+n,reverse,n,i,b,"stale entry ordinal")
    reject("out_of_range",reverse,"KernelA",2,b,"entry ordinal range")
    (root/"dxc-order-catalog.json").write_text(json.dumps(catalogs,indent=2)+"\n")
    print("DXCORDER_STRUCTURE_PASS actual_orders=AB,BA,AB exact_inverse=true host_rejects=5")
def runtime(root,backend):
    from compute_entry_validate import verify
    hist=json.loads(Path("qa/evidence/compute_register_guest_dxc_link_47224856448.json").read_text())["actual_rows"]
    for variant in ("linked","reversed","restored"):
        p=root/f"mec-{variant}-runtime.txt"
        verify(backend,p)
        actual=[{"case":int(c),"buffer":label,"bits":bits} for c,label,bits in re.findall(r"^MEC_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",p.read_text(),re.M)]
        require(len(actual)==24 and actual==hist,"historical exact output")
        print(f"DXCORDER_VARIANT_PASS variant={variant} dispatches=8 words=480")
    print("DXCORDER_RUNTIME_PASS dispatches=24 words=1440 historical_equal=1440 admission=false")
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="structure":structure(root)
    elif mode=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
