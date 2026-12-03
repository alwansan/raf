"""Capability-only calibration on pinned authored mixed image roundtrip.
Restore Unknown on a shared write-only image type and add exactly
StorageImageWriteWithoutFormat (56). No read, unknown aliases, or original
resource inference. Compare independently validated concrete/formatless data.
"""
import json,sys
from pathlib import Path
from compute_entry_validate import require
from compute_same_name_metadata import decode,encode
from compute_image_format_split import graph,admit,WANTED
from compute_register_guest_image_split import check

WRITE=56
READ=55
CAP=(2<<16)|17

def derive(root):
    raw=(root/"split-raw.spv").read_bytes()
    h,ins,slots=graph(raw)
    require(slots[0]["image"]==slots[1]["image"] and slots[0]["format"]==slots[1]["format"]==1,"pinned shared concrete type")
    tid=slots[0]["image"]
    caps=[i[1] for i in ins if (i[0]&65535)==17]
    require(WRITE not in caps and READ not in caps and caps,"baseline capabilities")
    require(sum((i[0]&65535)==99 for i in ins)==2 and not any((i[0]&65535)==98 for i in ins),"two writes no reads")
    changed=[]
    edits=0
    for i in ins:
        if (i[0]&65535)==25 and i[1]==tid:
            require(len(i)==9 and i[8]==1,"format anchor")
            changed.append(i[:8]+[0]);edits+=1
        else:changed.append(i)
    require(edits==1,"one image format operand")
    missing=encode(h,changed)
    # Capability declarations precede extensions and the memory model.
    first=next(n for n,i in enumerate(changed) if (i[0]&65535)!=17)
    require(first==len(caps),"capability prefix")
    good=changed[:first]+[[CAP,WRITE]]+changed[first:]
    bad=changed[:first]+[[CAP,READ]]+changed[first:]
    candidate=encode(h,good)
    gh,gi=decode(candidate)
    restored=[]
    removed=0;reverted=0
    for i in gi:
        if i==[CAP,WRITE]:
            removed+=1;continue
        if (i[0]&65535)==25 and i[1]==tid:
            require(i[8]==0,"inverse format")
            restored.append(i[:8]+[1]);reverted+=1
        else:restored.append(i)
    require(gh==h and removed==reverted==1 and encode(gh,restored)==raw,"exact inverse")
    require(graph(encode(gh,restored))[2]==slots,"independent original graph")
    require([i[1] for i in gi if (i[0]&65535)==17]==caps+[WRITE],"write capability only")
    for stem,data in (("split-formatless",candidate),("formatless-no-cap",missing),("formatless-read-cap",encode(h,bad))):
        (root/(stem+".spv")).write_bytes(data)
    print("FW_DERIVE_PASS format_operands=1 added_write_capability=1 added_read_capability=0 writes=2 reads=0 inverse_exact=true")

def runtime(root,backend):
    historical=json.loads(Path("qa/evidence/compute_register_guest_image_split_47203848741.json").read_text())["actual_direct_rows"]
    all_rows=[]
    all_features=[]
    for variant in ("direct","candidate","formatless"):
        p=root/f"mix-{variant}-runtime.txt"
        rows,features=check(p,backend)
        require([ [int(slot),fmt,bits] for slot,fmt,bits in rows]==historical,"historical bytes")
        need=int(variant=="formatless")
        require(p.read_text().count(f"FW_ENABLE read_without_format=0 write_without_format={need} required_write={need}")==1,"explicit feature enablement")
        require(features[1]=="1","actual write-without-format support")
        all_rows.append(rows);all_features.append(features)
    require(all_rows[0]==all_rows[1]==all_rows[2] and all_features[0]==all_features[1]==all_features[2],"same backend bytes and features")
    deny=(root/"mix-formatless-denied.txt").read_text()
    require(deny.count("FW_POLICY_REJECT reason=deliberate_feature_denial dispatches=0 device_created=0")==1 and not any(x in deny for x in ("MIX_PASS","MIX_ROW","FW_ENABLE")),"pre-device deny control")
    (root/"formatless-runtime-receipt.json").write_text(json.dumps({"backend":backend,"rows":all_rows[0],"device_features":list(map(int,all_features[0])),"dispatches":3,"scalar_values":384,"guard_bytes":384,"write_enabled_only_for_formatless":True,"denied_dispatches":0,"admission":False},indent=2)+"\n")
    print("FW_VALIDATE_PASS dispatches=3 scalar_values=384 historical_equal=384 guard_bytes=384 denied_dispatches=0 read_capability=false admission=false")

if __name__=="__main__":
    require(len(sys.argv)>=3,"mode/evidence")
    root=Path(sys.argv[2])
    if sys.argv[1]=="derive":derive(root)
    elif sys.argv[1]=="runtime":runtime(root,sys.argv[3])
    else:raise ValueError("mode")
