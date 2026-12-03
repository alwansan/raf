#!/usr/bin/env python3
"""Remap only Binding operands of previously verified nameless modules."""
import hashlib
import sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode,name

MAP={0:7,1:2,3:11}
PINS={"a":"78756fe9c1814d3bd06f0deaf86d14a548f164447549a85dd95a77e2e4c62cf4","b":"32ef7c9651217c77ffd86f143324897e94ec226d1c9bb46184efa78d8c427944"}

def rewrite(data):
    h,ins=decode(data)
    require(not any(name(i) in ("Source","OutputA","OutputB") for i in ins),"resource names absent")
    changes=[];out=[]
    for i in ins:
        j=i[:]
        if j[0]&65535==71 and len(j)==4 and j[2]==33:
            require(j[3] in MAP,"unexpected binding")
            changes.append((j[1],j[3],MAP[j[3]]))
            j[3]=MAP[j[3]]
        out.append(j)
    require(sorted(x[1] for x in changes)==[0,1,3] and len({x[0] for x in changes})==3,"binding census")
    for ident,_,_ in changes:
        require(sum(i[0]&65535==71 and i[1:]==[ident,34,0] for i in ins)==1,"set zero")
    result=encode(h,out)
    h2,actual=decode(result)
    inverse={c:a for _,a,c in changes}
    back=[i[:3]+[inverse[i[3]]] if i[0]&65535==71 and len(i)==4 and i[2]==33 else i for i in actual]
    require(h==h2 and ins==back and len(result)==len(data),"non-binding words changed")
    return result

def main(p):
    for module,digest in PINS.items():
        original=(p/f"module_{module}_stripped.spv").read_bytes()
        require(hashlib.sha256(original).hexdigest()==digest,"historical stripped module")
        result=rewrite(original)
        (p/f"module_{module}_remapped.spv").write_bytes(result)
        print(f"MSG_REMAP_PASS module={module} bindings=0:7,1:2,3:11 changed_operands=3 reversible=true")
    original=(p/"compute_same_name_axis.c").read_text()
    edits=[
        (".binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER",".binding=7,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER"),
        (".binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER",".binding=2,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER"),
        (".binding=3,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER",".binding=11,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER"),
        ("const unsigned slots[3]={0,1,3};","const unsigned slots[3]={7,QA_WRONG?11:2,QA_WRONG?2:11};"),
        ("if(k==(1u^t.swapped))","if(k==(1u^t.swapped^(unsigned)QA_WRONG))"),
        ("unsigned target=t.swapped,count=groups*actual_local;","unsigned target=t.swapped^(unsigned)QA_WRONG,count=groups*actual_local;"),
        ("MSB_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=0,1,3 shared_output_binding=1","MSG_PIPELINES modules=2 entries_per_module=1 entry=Kernel layout=1 local_a=4 local_b=8 bindings=7,2,11 shared_output_binding=2"),
        ("    VkDescriptorBufferInfo infos[3];VkWriteDescriptorSet wr[3];","    printf(\"MSG_HOST_MAP source=7 output=%u counter=%u wrong=%u\\n\",QA_WRONG?11u:2u,QA_WRONG?2u:11u,(unsigned)QA_WRONG);\n    VkDescriptorBufferInfo infos[3];VkWriteDescriptorSet wr[3];")
    ]
    value=original
    for a,b in edits:
        require(value.count(a)==1,"native remap anchor")
        value=value.replace(a,b)
    back=value
    for a,b in reversed(edits):
        require(back.count(b)==1,"native reverse anchor")
        back=back.replace(b,a)
    require(back==original,"native reversible")
    (p/"compute_same_name_remap.c").write_text(value)
    print("MSG_DERIVATION_PASS native_edits=8 reversible=true")
if __name__=="__main__":
    main(Path(sys.argv[1]))
