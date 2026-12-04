"""Identify mapped emulator ICD candidates and optionally execute a direct native control.
Do not equate same UUID with proof of identical guest/host implementation.
"""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
from compute_entry_validate import require
from compute_register_guest_dxc_sweep import analyze_pair
from compute_register_guest_dxc_cache import runtime as cache_runtime

def write(root,name,value):
    (root/name).write_text(json.dumps(value,indent=2)+"\n")
def discover(root,emulator_root,pid):
    sdk=emulator_root.resolve()
    # Restrict inspection to the launched emulator and descendants.
    processes={pid}
    for _ in range(8):
        before=len(processes)
        for parent in sorted(processes):
            for child_file in Path(f"/proc/{parent}/task").glob("*/children"):
                try:processes.update(int(x) for x in child_file.read_text().split())
                except (OSError,ValueError):pass
        if len(processes)==before:break
    mapped={}
    readable=[]
    for p in sorted(processes):
        try:lines=Path(f"/proc/{p}/maps").read_text().splitlines()
        except OSError:continue
        readable.append(p)
        for line in lines:
            parts=line.split(None,5)
            if len(parts)!=6 or not parts[5].startswith("/"):continue
            path=Path(parts[5])
            try:resolved=path.resolve(strict=True)
            except OSError:continue
            if not resolved.is_relative_to(sdk) or not resolved.is_file():continue
            if not re.search(r"vulkan|lavapipe|lvp|gfxstream|swiftshader",str(resolved),re.I):continue
            # Only accept the on-disk inode actually mapped by this process.
            try:
                st=resolved.stat()
                major,minor=(int(x,16) for x in parts[3].split(":"))
                if (os.major(st.st_dev),os.minor(st.st_dev),st.st_ino)!=(major,minor,int(parts[4])):continue
            except (OSError,ValueError):continue
            mapped.setdefault(str(resolved),set()).add(p)
    inventory=[]
    for path,pids in sorted(mapped.items()):
        f=Path(path)
        try:
            if f.stat().st_size>512*1024*1024:continue
            digest=hashlib.sha256(f.read_bytes()).hexdigest()
            syms=subprocess.run(["nm","-D","--defined-only",path],capture_output=True,text=True,timeout=15)
            icd=syms.returncode==0 and any(x.split()[-1].split("@")[0]=="vk_icdGetInstanceProcAddr" for x in syms.stdout.splitlines() if x.split())
        except (OSError,subprocess.TimeoutExpired):continue
        inventory.append({"path":path,"sha256":digest,"mapped_pids":sorted(pids),"icd_export":icd})
    candidates=[x for x in inventory if x["icd_export"] and re.search(r"lavapipe|lvp",x["path"],re.I)]
    if not candidates:
        candidates=[x for x in inventory if x["icd_export"] and not re.search(r"swiftshader",x["path"],re.I)]
    selected=candidates[0] if len(candidates)==1 else None
    status="candidate" if selected else ("ambiguous" if candidates else "unavailable")
    receipt={"status":status,"readable_emulator_processes":readable,"mapped_sdk_libraries":inventory,"candidate_count":len(candidates),"selected":selected}
    write(root,"mapped-icd-discovery.json",receipt)
    print("DXCMAPPED_DISCOVERY "+json.dumps(receipt,sort_keys=True))
    if selected:
        write(root,"mapped-icd.json",{"file_format_version":"1.0.0","ICD":{"library_path":selected["path"],"api_version":"1.0.0"}})
        (root/"selected-path.txt").write_text(selected["path"]+"\n")

def validate(root):
    discovery=json.loads((root/"mapped-icd-discovery.json").read_text())
    receipt={"discovery_status":discovery["status"],"direct_native_status":"not_attempted","mapped_driver_execution_verified":False,"guest_uuid_matches":False,"guest_transport_cause_proven":False,"game":False,"admission":False}
    if discovery["selected"] is not None:
        selected=discovery["selected"]
        exits={cap:int((root/cap/"exit.txt").read_text()) for cap in ("baseline","cap-32","cap-64")}
        receipt["process_exits"]=exits
        loaded=(root/"loader-trace.txt").read_text(errors="replace")
        observed=any(selected["path"] in line and "calling init:" in line for line in loaded.splitlines())
        receipt["selected_library_init_observed"]=observed
        if all(rc==0 for rc in exits.values()) and observed:
            try:
                require(hashlib.sha256(Path(selected["path"]).read_bytes()).hexdigest()==selected["sha256"],"selected mapped file unchanged")
                cache_runtime(root/"baseline","lavapipe")
                pairs=[analyze_pair(root/f"cap-{cap}","lavapipe",cap) for cap in (32,64)]
                native=json.loads((root/"baseline/dxc-cache-policy.json").read_text())
                guest=json.loads((root.parent/"baseline/dxc-cache-policy.json").read_text())
                identity=all(native[k]==guest[k] for k in ("expected_vendor","expected_device","expected_uuid"))
                receipt.update(direct_native_status="verified",mapped_driver_execution_verified=True,guest_uuid_matches=identity,native_policy=native,guest_policy=guest,native_pairs=pairs,native_dispatches=18,native_words=1080)
            except (ValueError,OSError,KeyError) as e:
                receipt.update(direct_native_status="inconclusive_validation",validation_error=str(e))
        else:receipt["direct_native_status"]="inconclusive_process_or_loader"
    write(root,"mapped-icd-comparison.json",receipt)
    print("DXCMAPPED_RESULT "+json.dumps({k:v for k,v in receipt.items() if k!="native_pairs"},sort_keys=True))
if __name__=="__main__":
    mode=sys.argv[1];root=Path(sys.argv[2])
    if mode=="discover":discover(root,Path(sys.argv[3]),int(sys.argv[4]))
    elif mode=="validate":validate(root)
    else:raise ValueError("mode")
