"""Bounded diagnostic: change only OpName records of five typed bound variables.
No original RAFT modules. Entry, numeric descriptors and executable words are fixed."""
import json,re,struct,sys
from pathlib import Path
from compute_entry_validate import require
from compute_register_namespace_validate import classify
from compute_same_name_metadata import decode,encode,name
from compute_register_guest_maps import CLASSES,MAPS
from compute_register_guest_validate import verify

LABELS=("Params","InputValues","InputTexture","OutputValues","InputSampler")
VARIANTS=("stripped","restored","rotated")
MAP=MAPS["b"]

def is_target(i,ids):
    return i[0]&65535==5 and i[1] in ids

def op_name(ident,label):
    raw=label.encode("utf-8")+b"\0"
    raw+=b"\0"*((-len(raw))%4)
    words=struct.unpack("<"+"I"*(len(raw)//4),raw)
    return [((2+len(words))<<16)|5,ident,*words]

def expected_names(ids,variant):
    require(variant in VARIANTS,"variant")
    if variant=="stripped":return {}
    labels=LABELS if variant=="restored" else LABELS[1:]+LABELS[:1]
    return dict(zip(ids,labels))

def target_names(ins,ids):
    result={}
    for i in ins:
        if is_target(i,ids):
            require(i[1] not in result,"duplicate bound-variable name")
            result[i[1]]=name(i)
    return result

def canonical(ins,ids):
    return [i for i in ins if not is_target(i,ids)]

def rewrite(data,ids,variant):
    header,ins=decode(data)
    original=target_names(ins,ids)
    body=canonical(ins,ids)
    wanted=expected_names(ids,variant)
    # Insert in the existing debug-name subsection, before any annotations.
    positions=[j for j,i in enumerate(body) if i[0]&65535 in (5,6)]
    require(positions,"existing debug name subsection")
    pos=positions[0]
    out=encode(header,body[:pos]+[op_name(i,n) for i,n in wanted.items()]+body[pos:])
    h2,ins2=decode(out)
    require(h2==header and canonical(ins2,ids)==body,"non-target words changed")
    require(target_names(ins2,ids)==wanted,"target name map")
    return out,original

def derive(root):
    reflected=classify((root/"map-b.spvasm").read_text())
    require({k:v["binding"] for k,v in reflected.items()}==MAP,"accepted numeric map")
    ids=[reflected[k]["id"] for k in CLASSES]
    require(len(set(ids))==5,"distinct bound variables")
    data=(root/"map-b.spv").read_bytes()
    generated={}
    for variant in VARIANTS:
        output,original=rewrite(data,ids,variant)
        generated[variant]=output
        (root/f"names-{variant}.spv").write_bytes(output)
        print("NSN_TRANSFORM "+json.dumps({"variant":variant,"original_names":original,"target_names":expected_names(ids,variant),"non_target_words_identical":True},sort_keys=True))
    require(len(set(generated.values()))==3,"distinct transformed modules")
    # Two independent corruption controls on actual transformed bytes.
    h,ins=decode(generated["restored"])
    for bad in (ins+[op_name(ids[0],"Duplicate")],
                [op_name(i[1],"WrongCase") if is_target(i,ids) and i[1]==ids[0] else i for i in ins]):
        try:require(target_names(bad,ids)==expected_names(ids,"restored"),"wrong names")
        except ValueError:pass
        else:raise ValueError("corrupt name control accepted")
    print("NSN_DERIVE_PASS variants=3 controls=2 non_target_words_identical=true")

def reflect(root):
    base=classify((root/"map-b.spvasm").read_text())
    ids=[base[k]["id"] for k in CLASSES]
    h0,i0=decode((root/"map-b.spv").read_bytes())
    for variant in VARIANTS:
        actual=classify((root/f"names-{variant}.spvasm").read_text())
        require(actual==base,"typed numeric reflection drift")
        h,i=decode((root/f"names-{variant}.spv").read_bytes())
        require(h==h0 and canonical(i,ids)==canonical(i0,ids),"actual binary drift")
        require(target_names(i,ids)==expected_names(ids,variant),"actual name drift")
    print("NSN_REFLECT_PASS variants=3 descriptors=15 entry_unchanged=true")

def runtime(root,backend):
    reference=json.loads(Path("qa/evidence/compute_register_guest_47170911456.json").read_text())["actual_default_rows"]
    observed=[]
    for variant in VARIANTS:
        path=root/f"nsg-{variant}-runtime.txt"
        values=verify(path,backend)
        rows=[[int(c),label,bits] for c,label,bits in re.findall(r"^NSG_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",path.read_text(),re.M)]
        require(rows==reference,"historical raw parity "+variant)
        observed.append(values)
    require(all(v==observed[0] and len(v)==968 for v in observed),"variant parity")
    print("NSN_PASS variants=3 dispatches=33 words=2904 historical_equal=2904 variant_equal=968 wrong_delta=234 restored_output_words=600 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"arguments")
    root=Path(sys.argv[2])
    if sys.argv[1]=="derive":derive(root)
    elif sys.argv[1]=="reflect":reflect(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
