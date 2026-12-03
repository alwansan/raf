"""Calibrated cbuffer declaration-name repair on actual generated HLSL.
This authored mismatch is deliberate; it is not evidence that the original
game's particular CBV mismatch is reproduced or Unity's lookup is repaired.
"""
import json,re,struct,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_register_guest_cb_dynamic import layout,verify

EXPECTED="Params"
WRONG="QaBlockAlias"
PATTERN=r"(?m)^([ \t]*cbuffer[ \t]+)([A-Za-z_][A-Za-z_0-9]*)(?=[ \t]*:[ \t]*register[ \t]*\([ \t]*b2[ \t]*(?:,[ \t]*space0[ \t]*)?\))"

def token(source):
    matches=list(re.finditer(PATTERN,source))
    require(len(matches)==1,"unique b2 cbuffer declaration")
    return matches[0]

def rename(source,wanted):
    m=token(source)
    return source[:m.start(2)]+wanted+source[m.end(2):]

def sources(root):
    base=(root/"dyn-roundtrip.hlsl").read_text()
    original=token(base)[2]
    require(WRONG not in base,"calibration identifier absent")
    alias=rename(base,WRONG)
    repaired=rename(alias,EXPECTED)
    require(token(alias)[2]==WRONG and token(repaired)[2]==EXPECTED,"declaration anchors")
    require(rename(alias,original)==base and rename(repaired,WRONG)==alias,"source inverse exact")
    (root/"dyn-alias.hlsl").write_text(alias)
    (root/"dyn-repaired.hlsl").write_text(repaired)
    print("CBNAME_SOURCE "+json.dumps({"generated_name":original,"alias":WRONG,"expected":EXPECTED,"register":2,"changed_declaration_tokens_per_trial":1,"inverse_exact":True},sort_keys=True))

def names(data):
    h,ins=decode(data)
    def op(i):return i[0]&65535
    def decode_name(words):
        raw=struct.pack("<"+"I"*len(words),*words)
        require(b"\0" in raw,"name terminator")
        return raw.split(b"\0",1)[0].decode("utf-8")
    nm={};decs={};vars={};ptrs={}
    for i in ins:
        if op(i)==5:
            require(i[1] not in nm,"unique OpName")
            nm[i[1]]=decode_name(i[2:])
        elif op(i)==71 and len(i)==4 and i[2] in (33,34):
            key=(i[1],i[2]);require(key not in decs,"unique binding");decs[key]=i[3]
        elif op(i)==59:vars[i[2]]=i
        elif op(i)==32:ptrs[i[1]]=i
    chosen=[i for i in vars if decs.get((i,33))==2 and decs.get((i,34))==0]
    require(len(chosen)==1,"CBV identity")
    v=chosen[0];var=vars[v]
    require(var[3]==2 and var[1] in ptrs,"Uniform pointer")
    ptr=ptrs[var[1]]
    require(len(ptr)==4 and ptr[2]==2,"Uniform storage")
    t=ptr[3]
    require(sum(op(i)==30 and i[1]==t for i in ins)==1,"struct identity")
    return {"variable_id":v,"type_id":t,"variable_name":nm.get(v,""),"type_name":nm.get(t,"")}

def reflected(path,data):
    j=json.loads(path.read_text())
    rows=j.get("ubos",[])
    require(len(rows)==1 and rows[0]["set"]==0 and rows[0]["binding"]==2,"one reflected CBV")
    u=rows[0];typ=j["types"][u["type"]]
    require(u["block_size"]==80,"block size")
    require([m["offset"] for m in typ["members"]]==[0,4,8,16],"reflection member offsets")
    require(typ["members"][3]["array"]==[4] and typ["members"][3]["array_stride"]==16,"reflection array ABI")
    actual=names(data)
    require(u["name"] in (actual["variable_name"],actual["type_name"]),"reflected name linked to variable/type")
    return {**actual,"reflected_name":u["name"],"reflected_type_name":typ.get("name","")}

def structure(root):
    modules={name:(root/f"dyn-{name}.spv").read_bytes() for name in ("roundtrip","alias","repaired")}
    baseline=modules["roundtrip"];base_layout=layout(baseline)
    require(base_layout["extent"]==80,"historical layout")
    bh,bi=decode(baseline);base_names=names(baseline)
    results={}
    for name,data in modules.items():
        h,ins=decode(data)
        require(h==bh and layout(data)==base_layout,"unchanged dynamic layout/header")
        # Compare all executable and interface words, including member names;
        # only OpName for the identified CBV struct/variable may differ.
        target={base_names["type_id"],base_names["variable_id"]}
        filtered=lambda rows:[i for i in rows if not ((i[0]&65535)==5 and i[1] in target)]
        require(filtered(ins)==filtered(bi),"non-CBV-name instruction drift")
        observed=reflected(root/f"dyn-{name}-reflect.json",data)
        require(observed["type_id"]==base_names["type_id"] and observed["variable_id"]==base_names["variable_id"],"same CBV identity")
        results[name]=observed
        print("CBNAME_REFLECTION "+json.dumps({"variant":name,**observed},sort_keys=True))
    require(results["alias"]["reflected_name"]==WRONG and results["repaired"]["reflected_name"]==EXPECTED,"actual reflection rename")
    require(results["alias"]["type_name"]==WRONG and results["repaired"]["type_name"]==EXPECTED,"actual block type rename")
    # Name-based host admission is a separate check; native Vulkan dispatch
    # below is intentionally by known numeric bindings.
    def name_gate(row):
        require(row["reflected_name"]==EXPECTED,"wrong reflected CBV name")
    name_gate(results["repaired"])
    try:name_gate(results["alias"])
    except ValueError as e:print("CBNAME_NAME_REJECT "+str(e)+" dispatch_by_name=false")
    else:raise ValueError("alias incorrectly admitted by name")
    (root/"cbname-structure.json").write_text(json.dumps(results,indent=2)+"\n")
    print("CBNAME_STRUCTURE_PASS variants=3 non_cbv_name_words_equal=true layout_equal=true alias_name_rejected=true repaired_name_exact=true")

def runtime(root,backend):
    ref=json.loads(Path("qa/evidence/compute_register_guest_cb_dynamic_47196675375.json").read_text())["actual_direct_rows"]
    all_values=[]
    for variant in ("roundtrip","alias","repaired"):
        path=root/f"nsg-{variant}-runtime.txt"
        vals=verify(path,backend)
        rows=[[int(c),label,bits] for c,label,bits in re.findall(r"^DYN_ROW case=(\d+) buffer=(\w+) bits=([0-9a-f]+)$",path.read_text(),re.M)]
        require(rows==ref,"historical exact raw bytes")
        all_values.append(vals)
    require(all_values[0]==all_values[1]==all_values[2],"numeric binding parity")
    print("CBNAME_RUNTIME_PASS variants=3 dispatches=45 words=5400 historical_equal=5400 name_based_dispatches=0 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"mode/evidence")
    root=Path(sys.argv[2])
    if sys.argv[1]=="sources":sources(root)
    elif sys.argv[1]=="structure":structure(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
