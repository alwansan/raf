"""Automatic HLSL register allocation control for one accepted authored module.
Never execute the unannotated/raw module. Accept normalization only if all
non-binding words and the complete restored binary match the pinned baseline.
Not a general resolver, and not Unity's compiler."""
import collections,json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_register_guest_dual import reflect
from compute_register_guest_cb_dynamic import layout

# This independent authored source contract is not inferred from the auto map.
SLOTS={("b",2),("t",7),("t",8),("t",9),("u",11),("s",13),("s",14)}
PATTERN=r"[ \t]*:[ \t]*register[ \t]*\([ \t]*([btus])(\d+)[ \t]*(?:,[ \t]*space0[ \t]*)?\)"

def remove_annotations(source):
    matches=list(re.finditer(PATTERN,source))
    require(collections.Counter((m[1],int(m[2])) for m in matches)==collections.Counter(SLOTS),"seven explicit typed annotations")
    parts=[];restore=[];end=0;pos=0
    for m in matches:
        chunk=source[end:m.start()];parts.append(chunk);pos+=len(chunk)
        restore.append((pos,m.group()));end=m.end()
    parts.append(source[end:]);out="".join(parts)
    require(not re.search(r"\bregister\s*\(",out),"no remaining register annotation")
    inverse=out
    for pos,token in reversed(restore):
        inverse=inverse[:pos]+token+inverse[pos:]
    require(inverse==source,"exact reversible annotation removal")
    return out

def sources(root):
    explicit=(root/"dyn-roundtrip.hlsl").read_text()
    automatic=remove_annotations(explicit)
    (root/"auto-source.hlsl").write_text(automatic)
    print("AUTO_SOURCE_PASS removed=7 inverse_exact=true")

def binding_rows(data):
    h,ins=decode(data);rows={}
    for i in ins:
        if (i[0]&65535)==71 and len(i)>=3 and i[2] in (33,34):
            require(len(i)==4,"slot decoration")
            key=tuple(i[1:3]);require(key not in rows,"duplicate slot decoration")
            rows[key]=i[3]
    require(len(rows)==14 and len({i for i,d in rows})==7,"complete descriptor decorations")
    require(all((i,33) in rows and rows.get((i,34))==0 for i,d in rows),"set zero")
    return h,ins,{i:b for (i,d),b in rows.items() if d==33}

def normalize(raw,baseline,expected):
    h,ins,slots=binding_rows(raw)
    bh,bins,want=binding_rows(baseline)
    require(want==expected and set(slots)==set(expected),"independent typed baseline descriptor identity")
    require(h==bh and len(ins)==len(bins),"header/instruction census")
    corrected=[]
    for i in ins:
        if (i[0]&65535)==71 and len(i)==4 and i[2]==33:
            corrected.append(i[:3]+[expected[i[1]]])
        else:corrected.append(i)
    result=encode(h,corrected)
    require(result==baseline,"non-binding drift or wrong mapping")
    require(layout(result)==layout(baseline),"normalized ABI and pair graph")
    return result,slots,sum(a!=b for a,b in zip(ins,corrected))

def derive(root):
    base=(root/"dyn-roundtrip.spv").read_bytes()
    require(layout(base)["extent"]==80,"baseline extent")
    expected={int(i[1:]):b for i,b in reflect((root/"dyn-roundtrip.spvasm").read_text()).items()}
    require(sorted(expected.values())==[2,7,8,9,11,13,14],"typed baseline slots")
    control=(root/"auto-explicit.spv").read_bytes()
    require(control==base,"explicit annotations changed under automatic compiler option")
    raw=(root/"auto-raw.spv").read_bytes()
    normalized,slots,changes=normalize(raw,base,expected)
    require(changes>0,"automatic allocation differs from pinned explicit layout")
    unique=len(set(slots.values()))==7
    # Even a collision-free automatic layout must not silently use the old host slots.
    try:layout(raw)
    except ValueError as e:raw_status=str(e)
    else:
        require(slots!=expected,"raw accidentally identical")
        raw_status="layout subset accepted; complete pinned slot contract still differs"
    h,ins,_=binding_rows(raw)
    wrong=dict(expected);ids=sorted(wrong)
    wrong[ids[0]],wrong[ids[1]]=wrong[ids[1]],wrong[ids[0]]
    bad=[]
    for i in ins:
        if (i[0]&65535)==16 and len(i)>=6 and i[2]==17:
            bad.append(i[:3]+[8]+i[4:])
        else:bad.append(i)
    require(encode(h,bad)!=raw,"workgroup mutation anchor")
    controls=[("wrong_mapping",raw,wrong),("nonbinding_workgroup_drift",encode(h,bad),expected),("truncated",raw[:-1],expected)]
    rejected={}
    for label,data,mapping in controls:
        try:normalize(data,base,mapping)
        except ValueError as e:
            rejected[label]=str(e)
            print("AUTO_REJECT "+json.dumps({"control":label,"reason":str(e),"dispatch":False},sort_keys=True))
        else:raise ValueError("unexpected normalization "+label)
    (root/"auto-normalized.spv").write_bytes(normalized)
    row={"automatic_slots":slots,"baseline_slots":expected,"unique_automatic_slots":unique,"changed_binding_operands":changes,"exact_baseline_bytes":True,"raw_layout_observation":raw_status,"rejected":rejected,"dispatches":0,"admission":False}
    (root/"auto-register-receipt.json").write_text(json.dumps(row,indent=2)+"\n")
    print("AUTO_NORMALIZED "+json.dumps(row,sort_keys=True))
    print("AUTO_PASS explicit_control_exact=true normalized_exact=true rejected=3 dispatches=0 admission=false")

if __name__=="__main__":
    require(len(sys.argv)==3,"mode/evidence")
    root=Path(sys.argv[2])
    if sys.argv[1]=="sources":sources(root)
    elif sys.argv[1]=="derive":derive(root)
    else:raise ValueError("mode")
