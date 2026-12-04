"""Source-free transport fixture and same-run proof; never original bundle admission."""
import argparse,hashlib,json,re,struct
from pathlib import Path
N=5500000
def sha(data):return hashlib.sha256(data).hexdigest()
def fixture(run,mesh_calibration=False):
    assert re.fullmatch(r"[0-9]+-[0-9]+",run)
    prefix=("WM01 authored transport "+run+"\n").encode()
    raw=(prefix+bytes(range(256))*((N-len(prefix)+255)//256))[:N]
    assert len(raw)==N and len(set(raw))==256
    spec=dict(run_id=run,bundle_sha256=sha(raw),transport_control=True,transport_bytes=N,items=[],materials=[],calibration=[])
    if mesh_calibration:spec["authored_mesh_calibration"]=True
    return raw,(json.dumps(spec,sort_keys=True,separators=(",",":"))+"\n").encode()
def mesh_rows():
    pos=(-1,0,0,1,0,0,1,1,0,-1,1,0);uv=(0,0,1,0,1,1,0,1)
    rows=[]
    for n in (3,4):
        a=struct.pack("<"+"f"*(n*3),*pos[:n*3]);b=struct.pack("<"+"f"*(n*2),*uv[:n*2])
        idx=struct.pack("<3H",0,1,2) if n==3 else struct.pack("<6H",0,1,2,0,2,3)
        rows.append(dict(vertex_count=n,index_bytes=len(idx),index_format=0,index_sha256=sha(idx),
            streams=[dict(ordinal=i,stride=stride,bytes=len(raw),sha256=sha(raw)) for i,(stride,raw) in enumerate(((12,a),(8,b)))],
            attributes=[dict(attribute=0,stream=0,offset=0,format=0,dimension=3),dict(attribute=4,stream=1,offset=0,format=0,dimension=2)],
            submeshes=[dict(index_start=0,index_count=len(idx)//2,topology=0,base_vertex=0,first_vertex=0,vertex_count=n)]))
    return rows

def check_mesh(r):
    from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
    q=json.loads(r["authored_mesh_receipt_json"])
    expected=mesh_rows()
    assert q["status"]=="OBSERVED_AUTHORED_MESH_DATA" and q["phase"]=="complete" and not q.get("failure_category")
    assert strict_equal(q["rows"],expected)
    return dict(authored_mesh_data_exact=True,mesh_cases_exact=2,mesh_streams_exact=4,
        mesh_vertex_bytes_exact=sum(s["bytes"] for x in expected for s in x["streams"]),mesh_index_bytes_exact=sum(x["index_bytes"] for x in expected),mesh_draw_verified=False,serialized_to_runtime_verified=False)
def check(p,run,mesh_calibration=False):
    raw,data=fixture(run,mesh_calibration)
    assert (p/"bundle").read_bytes()==raw and (p/"input.json").read_bytes()==data
    r=json.loads((p/"receipt.json").read_bytes());g=json.loads((p/"guest-safe.json").read_bytes())
    assert g["mode"]=="control" and g["run_id"]==run and g["android_api"]==30 and g["bundle_guest_sha_exact"] is True and g["input_guest_sha_exact"] is True
    assert r["status"]=="OBSERVED_TRANSPORT_ONLY" and r["phase"]=="complete" and r["run_id"]==run and r["input_sha256"]==sha(data) and r["bundle_sha256"]==sha(raw) and r["transport_control"] is True and r["transport_bytes"]==N
    assert r["android_player"] is True and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["device_family"]=="lavapipe"
    assert r["textures"]==r["materials"]==r["calibration"]==[]
    observed=dict(status="OBSERVED_AUTHORED_INTERNAL_TRANSPORT",guest_api=30,guest_abi="x86_64",payload_bytes=N,distinct_payload_byte_values=256,bundle_guest_bytes_exact=True,input_guest_bytes_exact=True,unity_final_hashes_exact=True,actual_backend=r["backend"],device_family=r["device_family"],original_assets_loaded=False,gpu_readback_verified=False,game_runtime=False,physical_phone=False,XAPK=False)
    if mesh_calibration:observed.update(check_mesh(r))
    else:assert not r.get("authored_mesh_receipt_json")
    return observed
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("stage","verify"));a.add_argument("private",type=Path);a.add_argument("run");a.add_argument("--mesh-calibration",action="store_true");a=a.parse_args()
    if a.mode=="stage":
        a.private.mkdir(mode=0o700)
        raw,data=fixture(a.run,a.mesh_calibration)
        (a.private/"bundle").write_bytes(raw);(a.private/"input.json").write_bytes(data)
    else:
        out=check(a.private,a.run,a.mesh_calibration)
        (a.private/"transport-control-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
        print("WM01_AUTHORED_INTERNAL_TRANSPORT "+json.dumps(out,sort_keys=True))
if __name__=="__main__":main()
