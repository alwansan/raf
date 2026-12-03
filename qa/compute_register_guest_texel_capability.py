"""Authored capability-only ABA with concrete storage texel formats.
Model the residual capability-mask distinction separately from Unknown
image operations. Never claim original-game equivalence.
"""
import json,re,struct,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_register_guest_formatless_texel import graph,admit,WANTED
from compute_register_guest_texel_fallback import policy,rejection

CAP=[(2<<16)|17,56]

def contract(data,declared):
    h,ins,slots=graph(data)
    require(admit(data,WANTED)==slots,"concrete descriptor contract")
    caps=[i[1] for i in ins if (i[0]&65535)==17]
    require(len(caps)==len(set(caps)) and 55 not in caps and caps.count(56)==int(declared),"exact write capability policy")
    require(all(i[8] in (1,2) for i in ins if (i[0]&65535)==25),"no Unknown image types")
    require(sum((i[0]&65535)==99 for i in ins)==2 and not any((i[0]&65535)==98 for i in ins),"two concrete writes no reads")
    return h,ins,slots,caps

def derive(root):
    baseline=(root/"tex-fallback.spv").read_bytes()
    h,ins,slots,caps=contract(baseline,False)
    at=next(n for n,i in enumerate(ins) if (i[0]&65535)!=17)
    require(at==len(caps) and at>0,"capability prefix")
    candidate=encode(h,ins[:at]+[CAP]+ins[at:])
    ch,ci,cs,cc=contract(candidate,True)
    require(ch==h and cs==slots and cc==caps+[56],"only declared capability differs")
    restored=encode(ch,[i for i in ci if i!=CAP])
    require(restored==baseline,"exact binary inverse")
    contract(restored,False)
    negatives=[("undeclared_policy",candidate,False),("missing_declared_cap",baseline,True),("unknown_image_contract",(root/"tex-flag.spv").read_bytes(),True),("truncated",candidate[:-1],True)]
    for label,data,declared in negatives:
        try:contract(data,declared)
        except ValueError as e:print("CAP_REJECT "+json.dumps({"control":label,"reason":str(e),"dispatch":False},sort_keys=True))
        else:raise ValueError("negative admitted "+label)
    (root/"tex-cap.spv").write_bytes(candidate)
    (root/"tex-restored.spv").write_bytes(restored)
    print("CAP_DERIVE_PASS added_capabilities=1 other_words_identical=true inverse_exact=true concrete_writes=2 unknown_writes=0 rejected=4")

def check_concrete(path,backend,flag):
    t=path.read_text()
    name="llvmpipe" if backend=="lavapipe" else "SwiftShader Device"
    require(len(re.findall(r"^TEX_DEVICE name=.*"+name+r".* api=\d+\.\d+\.\d+ queue=\d+$",t,re.M))==1,"actual backend")
    formats=re.findall(r"^TEX_FORMAT slot=(\d+) storage=([01]) write_without_format=([01])$",t,re.M)
    require(len(formats)==2 and [x[:2] for x in formats]==[("0","1"),("1","1")],"actual storage texel support")
    require(t.count(f"TEX_ENABLE read_without_format=0 write_without_format={int(flag)} required_write={int(flag)}")==1,"feature enablement")
    rows=[[int(i),fmt,bits] for i,fmt,bits in re.findall(r"^TEX_ROW slot=(\d+) format=(\w+) bytes=([0-9a-f]+)$",t,re.M)]
    require(len(rows)==2,"raw row census")
    for i,(slot,fmt,bits) in enumerate(rows):
        require(slot==i and fmt==("rgba32f","rgba16f")[i],"row identity")
        values=[]
        for y in range(4):
            for x in range(4):
                values.extend((x+4*y,2*x-y,3*y+x,1+x-y) if i==0 else (2*x+4*y,x-y,2*y+x,1+2*x-y))
        code="f" if i==0 else "e";n=4 if i==0 else 2
        raw=bytes.fromhex(bits)
        require(len(raw)==64*n and struct.unpack("<"+code*64,raw)==tuple(values),"numeric oracle")
        for j,val in enumerate(values):
            got=raw[j*n:(j+1)*n]
            require(got==struct.pack("<"+code,val) or (val==0 and got==struct.pack("<"+code,-0.0)),"IEEE bits")
    require(t.count("TEX_PASS dispatches=1 texels=32 scalar_values=128 guard_bytes=256")==1,"completion")
    return rows,formats


def runtime(root,backend):
    ref=json.loads(Path("qa/evidence/compute_register_guest_texel_fallback_47209210891.json").read_text())["actual_direct_rows"]
    actual=[]
    observed=[]
    for variant in ("fallback","cap","restored"):
        declared=variant=="cap"
        contract((root/f"tex-{variant}.spv").read_bytes(),declared)
        path=root/f"tex-{variant}-runtime.txt"
        rows,formats=check_concrete(path,backend,declared)
        require(rows==ref,"historical exact bytes")
        features=policy(path,backend)
        require(features["global_write"]==1,"global capability feature supported")
        require(path.read_text().count(f"TEX_CAP_POLICY declared_write={int(declared)} actual_unknown_writes=0 global_write=1")==1,"concrete policy")
        actual.append(rows);observed.append(features)
    require(actual[0]==actual[1]==actual[2] and observed[0]==observed[1]==observed[2],"ABA equality")
    deny=root/"tex-denied.txt"
    require(policy(deny,backend)==observed[0],"same device in denial")
    require(deny.read_text().count("TEX_CAP_POLICY declared_write=1 actual_unknown_writes=0 global_write=1")==1,"denied declared capability")
    rejection(deny,"deliberate_feature_denial")
    row={"backend":backend,"actual_features":observed[0],"declared_write_only_in_cap":True,"unknown_writes":0,"dispatches":3,"scalar_values":384,"guard_bytes":768,"historical_equal":384,"denied_dispatches":0,"admission":False,"rows":actual[0]}
    (root/"tex-cap-runtime-receipt.json").write_text(json.dumps(row,indent=2)+"\n")
    print("CAP_VALIDATE_PASS dispatches=3 scalar_values=384 historical_equal=384 guard_bytes=768 unknown_writes=0 denied_dispatches=0 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"mode/evidence")
    root=Path(sys.argv[2])
    if sys.argv[1]=="derive":derive(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
