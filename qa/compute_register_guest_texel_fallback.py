"""Explicit-format texel fallback and feature-selected compiler route.
Use the previous exact binary/graph checks; never execute raw collapsed types.
Only this pinned, two-write authored fixture is supported.
"""
import json,re,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_register_guest_formatless_texel import graph,admit,WANTED,check,structure as prior_structure

def split(raw):
    h,ins,slots=graph(raw)
    require(slots[0]["format"]==slots[1]["format"]==1,"expected real roundtrip format collapse")
    require(slots[0]["image"]==slots[1]["image"] and slots[0]["ptr"]==slots[1]["ptr"],"expected shared image and pointer type")
    oldtype=slots[0]["image"];oldptr=slots[0]["ptr"]
    v=slots[1]["var"];load=slots[1]["load"]
    newtype=h[3];newptr=h[3]+1
    nh=h[:];nh[3]+=2
    im=next(i for i in ins if (i[0]&65535)==25 and i[1]==oldtype)
    ptr=next(i for i in ins if (i[0]&65535)==32 and i[1]==oldptr)
    newim=im[:];newim[1]=newtype;newim[8]=2
    newpointer=ptr[:];newpointer[1]=newptr;newpointer[3]=newtype
    out=[];inserted=False;edits=0
    for i in ins:
        j=i[:];op=i[0]&65535
        if op==59 and i[2]==v:
            require(j[1]==oldptr and not inserted,"target variable anchor")
            out.extend((newim,newpointer));inserted=True;j[1]=newptr;edits+=1
        if op==61 and i[2]==load:
            require(j[1]==oldtype and j[3]==v,"target load anchor")
            j[1]=newtype;edits+=1
        out.append(j)
    require(inserted and edits==2,"exact split edits")
    candidate=encode(nh,out)
    restored=admit(candidate,WANTED)
    require(restored[0]==slots[0] and restored[1]=={**slots[1],"image":newtype,"ptr":newptr,"format":2},"only target descriptor type split")
    # Independently undo the two insertions and two operand changes.
    rh,ri=decode(candidate);rh[3]-=2;back=[];removed=0;reverted=0
    for i in ri:
        j=i[:];op=i[0]&65535
        if op in (25,32) and i[1] in (newtype,newptr):
            removed+=1;continue
        if op==59 and i[2]==v:
            require(i[1]==newptr,"inverse variable");j[1]=oldptr;reverted+=1
        if op==61 and i[2]==load:
            require(i[1]==newtype,"inverse load");j[1]=oldtype;reverted+=1
        back.append(j)
    require(removed==2 and reverted==2 and encode(rh,back)==raw,"exact binary inverse")
    return candidate,slots,restored


def structure(root):
    prior_structure(root)
    raw=(root/"tex-raw.spv").read_bytes()
    candidate,old,new=split(raw)
    require(admit(candidate,WANTED)==new,"explicit fallback formats")
    h,ins,_=graph(candidate)
    caps=[i[1] for i in ins if (i[0]&65535)==17]
    require(55 not in caps and 56 not in caps,"no formatless capability on fallback")
    (root/"tex-fallback.spv").write_bytes(candidate)
    # Wrong shared-type edit must still reject without running it.
    h,ins,_=graph(raw)
    naive=encode(h,[i[:8]+[2] if (i[0]&65535)==25 and i[1]==old[0]["image"] else i for i in ins])
    require({k:v["format"] for k,v in graph(naive)[2].items()}=={0:2,1:2},"naive shared-type edit")
    try:admit(naive,WANTED)
    except ValueError as e:require(str(e)=="format contract mismatch","wrong format rejection")
    else:raise ValueError("naive edit admitted")
    (root/"tex-naive.spv").write_bytes(naive)
    print("TEX_FALLBACK_STRUCTURE "+json.dumps({"raw":old,"fallback":new,"new_types":2,"changed_operands":2,"inverse_exact":True,"formatless_caps":0,"negative_dispatches":0},sort_keys=True))

def policy(path,backend):
    t=path.read_text()
    name="llvmpipe" if backend=="lavapipe" else "SwiftShader Device"
    require(len(re.findall(r"^TEX_DEVICE name=.*"+name+r".* api=\d+\.\d+\.\d+ queue=\d+$",t,re.M))==1,"actual backend")
    formats=re.findall(r"^TEX_FORMAT slot=(\d+) storage=([01]) write_without_format=([01])$",t,re.M)
    require(len(formats)==2 and [f[:2] for f in formats]==[("0","1"),("1","1")],"complete actual format support")
    global_rows=re.findall(r"^TEX_FEATURES read_without_format=([01]) write_without_format=([01]) extended_formats=([01])$",t,re.M)
    require(len(global_rows)==1,"device feature census")
    read,write,extended=map(int,global_rows[0])
    fmt=[int(f[2]) for f in formats]
    eligible=int(write==1 and all(fmt))
    require(t.count(f"TEX_ELIGIBLE global_write={write} all_format_write={int(all(fmt))} eligible={eligible}")==1,"policy result consistent")
    return {"global_read":read,"global_write":write,"extended":extended,"format_write":fmt,"eligible":eligible}

def rejection(path,reason):
    t=path.read_text()
    require(t.count(f"TEX_POLICY_REJECT reason={reason} dispatches=0 device_created=0")==1,"exact denial reason")
    require(not any(s in t for s in ("TEX_ENABLE","TEX_ROW","TEX_PASS")),"denied no device or dispatch")

def runtime(root,backend):
    ref=json.loads(Path("qa/evidence/compute_register_guest_formatless_texel_47207532264.json").read_text())["actual_direct_rows"]
    p=root/"tex-direct-runtime.txt";q=root/"tex-fallback-runtime.txt"
    f=root/"tex-flag-runtime.txt";deny=root/"tex-denied.txt"
    a,fa=check(p,backend,False);b,fb=check(q,backend,False)
    require(a==b==ref and fa==fb,"exact historical and explicit fallback bytes")
    observed=policy(p,backend)
    require(all(policy(z,backend)==observed for z in (q,f,deny)),"same actual device and format support")
    rejection(deny,"deliberate_feature_denial")
    rc=int((root/"tex-flag-exit.txt").read_text().strip())
    if observed["eligible"]:
        require(rc==0,"eligible compiler route must execute")
        actual,ff=check(f,backend,True)
        require(actual==a and ff==fa,"exact formatless parity")
        route="compiler_formatless";dispatches=3
    else:
        require(rc==3,"unsupported path must reject with rc3")
        reason="unsupported_buffer_view_format" if not all(observed["format_write"]) else "unsupported_write_without_format"
        rejection(f,reason)
        route="explicit_fallback";dispatches=2
    # This is a laboratory selection receipt, not a production dispatcher.
    row={"backend":backend,"observed":observed,"selected_route":route,"flag_exit":rc,"flag_executed":bool(observed["eligible"]),"fallback_executed":True,"dispatches":dispatches,"scalar_values":128*dispatches,"guard_bytes":256*dispatches,"historical_equal":True,"denied_dispatches":0,"rows":a,"admission":False}
    (root/"tex-fallback-runtime-receipt.json").write_text(json.dumps(row,indent=2)+"\n")
    print("TEX_ROUTE "+json.dumps(row,sort_keys=True))
    print(f"TEX_FALLBACK_PASS selected={route} flag_executed={str(bool(observed['eligible'])).lower()} dispatches={dispatches} scalar_values={128*dispatches} guard_bytes={256*dispatches} denied_dispatches=0 admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"mode/evidence")
    root=Path(sys.argv[2])
    if sys.argv[1]=="structure":structure(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
