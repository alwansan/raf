"""Source-free transport fixture and same-run proof; never original bundle admission."""
import argparse,hashlib,json,re
from pathlib import Path
N=5500000
def sha(data):return hashlib.sha256(data).hexdigest()
def fixture(run):
    assert re.fullmatch(r"[0-9]+-[0-9]+",run)
    prefix=("WM01 authored transport "+run+"\n").encode()
    raw=(prefix+bytes(range(256))*((N-len(prefix)+255)//256))[:N]
    assert len(raw)==N and len(set(raw))==256
    spec=dict(run_id=run,bundle_sha256=sha(raw),transport_control=True,transport_bytes=N,items=[],materials=[],calibration=[])
    return raw,(json.dumps(spec,sort_keys=True,separators=(",",":"))+"\n").encode()
def check(p,run):
    raw,data=fixture(run)
    assert (p/"bundle").read_bytes()==raw and (p/"input.json").read_bytes()==data
    r=json.loads((p/"receipt.json").read_bytes());g=json.loads((p/"guest-safe.json").read_bytes())
    assert g["mode"]=="control" and g["run_id"]==run and g["android_api"]==30 and g["bundle_guest_sha_exact"] is True and g["input_guest_sha_exact"] is True
    assert r["status"]=="OBSERVED_TRANSPORT_ONLY" and r["phase"]=="complete" and r["run_id"]==run and r["input_sha256"]==sha(data) and r["bundle_sha256"]==sha(raw) and r["transport_control"] is True and r["transport_bytes"]==N
    assert r["android_player"] is True and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["device_family"]=="lavapipe"
    assert r["textures"]==r["materials"]==r["calibration"]==[]
    return dict(status="OBSERVED_AUTHORED_INTERNAL_TRANSPORT",guest_api=30,guest_abi="x86_64",payload_bytes=N,distinct_payload_byte_values=256,bundle_guest_bytes_exact=True,input_guest_bytes_exact=True,unity_final_hashes_exact=True,actual_backend=r["backend"],device_family=r["device_family"],original_assets_loaded=False,gpu_readback_verified=False,game_runtime=False,physical_phone=False,XAPK=False)
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("stage","verify"));a.add_argument("private",type=Path);a.add_argument("run");a=a.parse_args()
    if a.mode=="stage":
        a.private.mkdir(mode=0o700)
        raw,data=fixture(a.run)
        (a.private/"bundle").write_bytes(raw);(a.private/"input.json").write_bytes(data)
    else:
        out=check(a.private,a.run)
        (a.private/"transport-control-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
        print("WM01_AUTHORED_INTERNAL_TRANSPORT "+json.dumps(out,sort_keys=True))
if __name__=="__main__":main()
