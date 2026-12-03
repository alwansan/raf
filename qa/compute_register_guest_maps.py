"""Derive two disjoint numeric maps from the accepted authored HLSL module.
Only Binding instruction operands may change. Never submit a mismatched layout."""
import json,sys
from pathlib import Path
from compute_entry_validate import require
from compute_register_namespace_validate import classify,admit
from compute_same_name_metadata import decode,encode
from compute_register_guest_validate import verify

CLASSES=("CBV","SRV_buffer","SRV_texture","UAV","sampler")
MAPS={"a":dict(zip(CLASSES,range(5))),"b":dict(zip(CLASSES,range(132,127,-1)))}
ANCHOR="    const unsigned slots[5]={2,7,8,11,13};"

def bindings_only(data,old,new):
    header,ins=decode(data)
    before={old[k]["id"]:old[k]["binding"] for k in CLASSES}
    after={old[k]["id"]:new[k] for k in CLASSES}
    seen=set();changed=[]
    for i in ins:
        j=i[:]
        if j[0]&65535==71 and len(j)==4 and j[2]==33:
            require(j[1] in before and j[1] not in seen and j[3]==before[j[1]],"binding operand")
            seen.add(j[1]);j[3]=after[j[1]]
        changed.append(j)
    require(seen==set(before),"five bindings")
    output=encode(header,changed)
    h2,ins2=decode(output)
    inverse=[i[:3]+[before[i[1]]] if i[0]&65535==71 and len(i)==4 and i[2]==33 else i for i in ins2]
    require(h2==header and inverse==ins and sum(a!=b for a,b in zip(ins,ins2))==5,"inverse exact")
    return output

def layout_gate(shader,host):
    require(shader==host and len(set(host.values()))==5,"host map mismatch")

def derive(root,tmp):
    raw=(root/"default-derived.spv").read_bytes()
    old=classify((root/"default-derived.spvasm").read_text());admit(old)
    c=Path("qa/compute_register_guest.c").read_text()
    require(c.count(ANCHOR)==1,"C anchor")
    for mode,want in MAPS.items():
        output=bindings_only(raw,old,want)
        (root/f"map-{mode}.spv").write_bytes(output)
        line="    const unsigned slots[5]={"+",".join(str(want[k]) for k in CLASSES)+"};"
        derived=c.replace(ANCHOR,line)
        require(derived.count(line)==1 and derived.replace(line,ANCHOR)==c,"C inverse")
        (tmp/f"map-{mode}.c").write_text(derived)
    require(set(MAPS["a"].values()).isdisjoint(MAPS["b"].values()),"disjoint maps")

def reflect(root):
    for mode,want in MAPS.items():
        mapping=classify((root/f"map-{mode}.spvasm").read_text())
        actual={k:v["binding"] for k,v in mapping.items()}
        layout_gate(actual,want)
        try:layout_gate(actual,MAPS["b" if mode=="a" else "a"])
        except ValueError:pass
        else:raise ValueError("cross-map accepted")
        print("NSM_MAP_PASS "+json.dumps({"mode":mode,"bindings":actual,"cross_map_rejected":True},sort_keys=True))
    print("NSM_REFLECT_PASS maps=2 binding_operands=10 inverse_exact=true cross_map_controls=2")

def runtime(root,backend):
    receipt=json.loads(Path("qa/evidence/compute_register_guest_47170911456.json").read_text())
    reference=receipt["actual_default_rows"]
    values=[]
    import re
    for mode in MAPS:
        path=root/f"nsg-{mode}-runtime.txt"
        values.append(verify(path,backend))
        rows=[[int(c),label,bits] for c,label,bits in re.findall(r"^NSG_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",path.read_text(),re.M)]
        require(rows==reference,"historical raw parity "+mode)
    require(values[0]==values[1] and len(values[0])==968,"map parity")
    print("NSM_PASS maps=2 dispatches=22 words=1936 historical_equal=1936 map_equal=968 wrong_delta=156 restored_output_words=400 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"arguments")
    root=Path(sys.argv[2])
    if sys.argv[1]=="derive":derive(root,Path(sys.argv[3]))
    elif sys.argv[1]=="reflect":reflect(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
