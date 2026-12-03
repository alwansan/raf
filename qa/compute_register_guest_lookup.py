"""Authored typed name-to-binding admission gate, separate from Vulkan execution.
This models an explicit host lookup contract; it is not Unity's actual resolver."""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_register_namespace_validate import classify
from compute_register_guest_maps import CLASSES,MAPS,ANCHOR,bindings_only
from compute_register_guest_names import LABELS,target_names,op_name,is_target,canonical
from compute_register_guest_validate import verify

def resolve(reflected,names,requests):
    require(set(reflected)==set(CLASSES),"resource classes")
    require(len(requests)==5 and set(requests)==set(CLASSES),"request classes")
    ids={v["id"]:k for k,v in reflected.items()}
    require(len(ids)==5 and set(names)==set(ids),"missing or extra descriptor name")
    require(all(isinstance(n,str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",n) for n in names.values()),"invalid identifier")
    require(len(set(names.values()))==5 and len(set(requests.values()))==5,"duplicate name")
    by_name={n:ids[i] for i,n in names.items()}
    output={}
    for cls,label in requests.items():
        require(label in by_name,"unresolved name")
        actual=by_name[label]
        require(actual==cls,"name resolves to wrong resource class")
        slot=reflected[actual]
        require(slot["set"]==0 and 0<=slot["binding"]<=65535,"descriptor set/binding")
        output[cls]=slot["binding"]
    require(len(set(output.values()))==5,"colliding bindings")
    return output

REQUESTS=dict(zip(CLASSES,LABELS))

def extract(root,stem):
    reflected=classify((root/f"{stem}.spvasm").read_text())
    ids={v["id"] for v in reflected.values()}
    h,ins=decode((root/f"{stem}.spv").read_bytes())
    return reflected,target_names(ins,ids)

def prepare(root):
    base=classify((root/"map-b.spvasm").read_text())
    raw=(root/"names-restored.spv").read_bytes()
    (root/"lookup-b.spv").write_bytes(raw)
    (root/"lookup-a.spv").write_bytes(bindings_only(raw,base,MAPS["a"]))
    require((root/"lookup-a.spv").read_bytes()!=raw,"map variation")

def gate(root,tmp):
    c=Path("qa/compute_register_guest.c").read_text()
    require(c.count(ANCHOR)==1,"C source anchor")
    accepted={}
    for mode in ("a","b"):
        reflected,names=extract(root,"lookup-"+mode)
        output=resolve(reflected,names,REQUESTS)
        # Expected map is only an independent post-resolution assertion.
        require(output==MAPS[mode],"independent numeric witness")
        line="    const unsigned slots[5]={"+",".join(str(output[k]) for k in CLASSES)+"};"
        result=c.replace(ANCHOR,line)
        require(result.count(line)==1 and result.replace(line,ANCHOR)==c,"C source inverse")
        (tmp/f"lookup-{mode}.c").write_text(result)
        accepted[mode]={"names":names,"resolved":output}
        print("NSL_ACCEPT "+json.dumps({"map":mode,**accepted[mode]},sort_keys=True))
    reflected,names=extract(root,"lookup-b")
    original,raw_names=extract(root,"map-b")
    stripped,strip_names=extract(root,"names-stripped")
    rotated,rot_names=extract(root,"names-rotated")
    require(original==stripped==rotated==reflected,"negative module type drift")
    first=reflected["CBV"]["id"];second=reflected["SRV_buffer"]["id"]
    # Additional metadata corruption controls are host-only, never submitted.
    variants=[("original_empty_cbv",reflected,raw_names,REQUESTS),
              ("stripped",reflected,strip_names,REQUESTS),
              ("rotated",reflected,rot_names,REQUESTS),
              ("case",reflected,{**names,first:"params"},REQUESTS),
              ("duplicate",reflected,{**names,first:names[second]},REQUESTS),
              ("unknown",reflected,{**names,first:"UnknownResource"},REQUESTS),
              ("missing",reflected,{k:v for k,v in names.items() if k!=first},REQUESTS),
              ("wrong_request_class",reflected,names,{**REQUESTS,"CBV":REQUESTS["SRV_buffer"],"SRV_buffer":REQUESTS["CBV"]}),
              ("binding_collision",{**reflected,"CBV":{**reflected["CBV"],"binding":reflected["SRV_buffer"]["binding"]}},names,REQUESTS),
              ("set_drift",{**reflected,"CBV":{**reflected["CBV"],"set":1}},names,REQUESTS)]
    rejected={}
    for label,info,strings,requests in variants:
        try:resolve(info,strings,requests)
        except ValueError as e:
            rejected[label]=str(e)
            print("NSL_REJECT "+json.dumps({"control":label,"reason":str(e),"dispatch":False},sort_keys=True))
        else:raise ValueError("accepted invalid name resolution: "+label)
    require(len(rejected)==10,"negative count")
    (root/"lookup-receipt.json").write_text(json.dumps({"accepted":accepted,"rejected":rejected,"unity_resolver":False,"admission":False},indent=2)+"\n")
    print("NSL_GATE_PASS maps=2 typed_resources=10 rejected=10 rejected_dispatches=0")

def runtime(root,backend):
    reference=json.loads(Path("qa/evidence/compute_register_guest_47170911456.json").read_text())["actual_default_rows"]
    observed=[]
    for mode in ("a","b"):
        path=root/f"nsg-{mode}-runtime.txt"
        values=verify(path,backend)
        rows=[[int(c),label,bits] for c,label,bits in re.findall(r"^NSG_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",path.read_text(),re.M)]
        require(rows==reference,"historical raw parity "+mode)
        observed.append(values)
    require(observed[0]==observed[1] and len(observed[0])==968,"lookup parity")
    print("NSL_PASS maps=2 dispatches=22 words=1936 historical_equal=1936 wrong_delta=156 restored_output_words=400 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"arguments")
    root=Path(sys.argv[2])
    if sys.argv[1]=="prepare":prepare(root)
    elif sys.argv[1]=="gate":gate(root,Path(sys.argv[3]))
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
