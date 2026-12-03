#!/usr/bin/env python3
"""Classify descriptors by SPIR-V types/access, not resource debug strings."""
import collections
import json
import re
import sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode

EXPECTED={"CBV":2,"SRV_buffer":7,"SRV_texture":8,"UAV":11,"sampler":13}

def parse_declarations(text):
    # Only horizontal whitespace: a zero-operand opcode must not consume
    # the following declaration's newline or numeric ID.
    result={}
    for line in text.splitlines():
        m=re.fullmatch(r"[ \t]*(%\d+)[ \t]*=[ \t]*(Op\w+)\b[ \t]*(.*)",line)
        if m:
            i,op,args=m.groups()
            require(i not in result,"duplicate declaration "+i)
            result[i]=(op,args.split())
    return result

def declaration_regression():
    fixture="  %38 = OpTypeSampler\n  %39 = OpTypePointer UniformConstant %38\n  %40 = OpVariable %39 UniformConstant\n  %41 = OpTypeVoid\n  %42 = OpTypeFunction %41\n"
    expected={"%38":("OpTypeSampler",[]),"%39":("OpTypePointer",["UniformConstant","%38"]),"%40":("OpVariable",["%39","UniformConstant"]),"%41":("OpTypeVoid",[]),"%42":("OpTypeFunction",["%41"])}
    require(parse_declarations(fixture)==expected,"zero-operand declaration regression")
    require(parse_declarations(fixture.replace("\n","\r\n"))==expected,"CRLF declaration regression")
    print("NSR_DECLARATION_REGRESSION_PASS zero_operand=2 following=2 line_endings=2")

def classify(text):
    entries=re.findall(r'OpEntryPoint GLCompute (%\d+) "Kernel"',text)
    require(len(entries)==1 and text.count("OpEntryPoint ")==1,"entry")
    require(re.findall(r"OpExecutionMode "+re.escape(entries[0])+r" LocalSize (\d+) (\d+) (\d+)",text)==[("4","1","1")],"local size")
    declarations=parse_declarations(text)
    decorations=collections.defaultdict(list)
    for i,dec,args in re.findall(r"(?m)^\s*OpDecorate (%\d+) (\w+)([^\n]*)$",text):
        decorations[i].append((dec,args.split()))
    member_nonwrite={i for i in re.findall(r"(?m)^\s*OpMemberDecorate (%\d+) \d+ NonWritable\s*$",text)}
    variables={i:int(args[0]) for i,decs in decorations.items() for dec,args in decs if dec=="Binding"}
    require(len(variables)==5,"five binding variables")
    result={}
    for i,binding in variables.items():
        decs=decorations[i]
        require(sum(k=="Binding" for k,_ in decs)==1 and [v for k,v in decs if k=="DescriptorSet"]==[["0"]],"unique set/binding decoration")
        op,args=declarations[i]
        require(op=="OpVariable" and len(args)>=2,"descriptor variable")
        ptr,storage=args[:2]
        op,args=declarations[ptr]
        require(op=="OpTypePointer" and args[0]==storage,"pointer storage")
        pointee=args[1]
        op,args=declarations[pointee]
        flags={k for k,_ in decorations[pointee]}
        readonly=(i in member_nonwrite or pointee in member_nonwrite or any(k=="NonWritable" for k,_ in decs+decorations[pointee]))
        if storage=="UniformConstant" and op=="OpTypeSampler":
            kind="sampler"
        elif storage=="UniformConstant" and op=="OpTypeImage":
            require(len(args)>=7 and args[1]=="2D" and args[5]=="1","sampled image 2D")
            kind="SRV_texture"
        elif op=="OpTypeStruct" and storage=="Uniform" and "Block" in flags and "BufferBlock" not in flags:
            kind="CBV"
        elif op=="OpTypeStruct" and ((storage=="Uniform" and "BufferBlock" in flags) or (storage=="StorageBuffer" and "Block" in flags)):
            kind="SRV_buffer" if readonly else "UAV"
        else:
            raise ValueError("unrecognized descriptor type "+i)
        require(kind not in result,"duplicate descriptor class "+kind)
        result[kind]={"id":int(i[1:]),"set":0,"binding":binding,"storage":storage}
    require(set(result)==set(EXPECTED),"descriptor classes")
    require(text.count("OpImageSampleExplicitLod ")==1,"live sampled texture and sampler")
    return result

def collisions(mapping):
    groups=collections.defaultdict(list)
    for kind,x in mapping.items():groups[(x["set"],x["binding"])].append(kind)
    return sorted(sorted(x) for x in groups.values() if len(x)>1)

def admit(mapping):
    require({k:x["binding"] for k,x in mapping.items()}==EXPECTED and not collisions(mapping),"strict class-aware mapping")

def remap(data,mapping):
    header,ins=decode(data)
    ids={x["id"]:(x["binding"],EXPECTED[k]) for k,x in mapping.items()}
    seen=set();result=[]
    for i in ins:
        j=i[:]
        if j[0]&65535==71 and len(j)==4 and j[2]==33:
            require(j[1] in ids and j[1] not in seen,"binding id")
            old,new=ids[j[1]]
            require(j[3]==old,"binding value")
            j[3]=new
            seen.add(j[1])
        result.append(j)
    require(seen==set(ids),"all bindings")
    output=encode(header,result)
    h2,after=decode(output)
    inverse=[i[:3]+[ids[i[1]][0]] if i[0]&65535==71 and len(i)==4 and i[2]==33 else i for i in after]
    require(h2==header and inverse==ins,"non-binding instruction changed")
    return output

def controls(mapping):
    admit(mapping)
    for other in ("SRV_buffer","UAV","sampler"):
        bad={k:v.copy() for k,v in mapping.items()}
        bad[other]["binding"]=bad["CBV"]["binding"]
        try:admit(bad)
        except ValueError:continue
        raise ValueError("collision accepted")
    bad={k:v.copy() for k,v in mapping.items()}
    bad["SRV_buffer"]["binding"],bad["UAV"]["binding"]=bad["UAV"]["binding"],bad["SRV_buffer"]["binding"]
    try:admit(bad)
    except ValueError:print("NSR_CONTROLS_PASS negatives=4");return
    raise ValueError("wrong distinct route accepted")

def main(root):
    receipt={"scope":"authored HLSL class-aware resource mapping","variants":{},"guest":False,"admission":False}
    for profile in ("default","retained"):
        raw=classify((root/f"{profile}-raw.spvasm").read_text())
        explicit=classify((root/f"{profile}-mapped.spvasm").read_text())
        admit(explicit)
        controls(explicit)
        print("NSR_RAW "+json.dumps({"profile":profile,"bindings":raw,"collisions":collisions(raw)},sort_keys=True))
        print("NSR_EXPLICIT_PASS "+json.dumps({"profile":profile,"bindings":explicit},sort_keys=True))
        (root/f"{profile}-derived.spv").write_bytes(remap((root/f"{profile}-raw.spv").read_bytes(),raw))
        receipt["variants"][profile]={"raw":raw,"raw_collisions":collisions(raw),"explicit":explicit,"raw_to_derived_binding_only":True}
    (root/"namespace-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")

def finish(root):
    data=json.loads((root/"namespace-receipt.json").read_text())
    for profile in ("default","retained"):
        derived=classify((root/f"{profile}-derived.spvasm").read_text())
        admit(derived)
        data["variants"][profile]["derived"]=derived
        data["variants"][profile]["explicit_binary_equal_derived"]=(root/f"{profile}-mapped.spv").read_bytes()==(root/f"{profile}-derived.spv").read_bytes()
        print("NSR_DERIVED_PASS "+json.dumps({"profile":profile,"bindings":derived,"explicit_binary_equal":data["variants"][profile]["explicit_binary_equal_derived"]},sort_keys=True))
    (root/"namespace-receipt.json").write_text(json.dumps(data,indent=2)+"\n")
    print("NSR_PASS profiles=2 explicit_maps=2 derived_maps=2 typed_descriptors=20 negative_controls=8 guest=false admission=false")

if __name__=="__main__":
    declaration_regression()
    require(len(sys.argv)==3 and sys.argv[1] in ("derive","finish"),"arguments")
    (main if sys.argv[1]=="derive" else finish)(Path(sys.argv[2]))
