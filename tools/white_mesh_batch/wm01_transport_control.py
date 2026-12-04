"""Source-free transport fixture and same-run proof; never original bundle admission."""
import argparse,hashlib,json,re,struct
from pathlib import Path
N=5500000
def sha(data):return hashlib.sha256(data).hexdigest()
def fixture(run,mesh_calibration=False,gpu_mesh=False,loaded_sha=None,draw_probe=False,original_helper=False):
    assert re.fullmatch(r"[0-9]+-[0-9]+",run)
    prefix=("WM01 authored transport "+run+"\n").encode()
    raw=(prefix+bytes(range(256))*((N-len(prefix)+255)//256))[:N]
    assert len(raw)==N and len(set(raw))==256
    spec=dict(run_id=run,bundle_sha256=sha(raw),transport_control=True,transport_bytes=N,items=[],materials=[],calibration=[])
    if mesh_calibration:spec["authored_mesh_calibration"]=True
    if gpu_mesh:spec["authored_gpu_mesh"]=True
    if loaded_sha is not None:
        assert gpu_mesh and re.fullmatch(r"[0-9a-f]{64}",loaded_sha)
        spec["authored_loaded_mesh_sha256"]=loaded_sha
    if draw_probe:
        assert loaded_sha is not None
        spec["authored_loaded_mesh_draw"]=True
    if original_helper:spec["authored_original_helper"]=True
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
GPU_EXCEPTIONS={"InvalidOperationException","ArgumentException","UnityException","NotSupportedException","NullReferenceException","ObjectDisposedException","NotImplementedException","MissingMethodException","EntryPointNotFoundException","TypeLoadException","ArgumentNullException","ArgumentOutOfRangeException","InvalidCastException","IndexOutOfRangeException","AccessViolationException","ExternalException","SystemException"}
def gpu_failure(value):
    assert value is None or type(value) is str
    return value if value in GPU_EXCEPTIONS else ("other" if value else None)
def gpu_mesh_observation(r,loaded_sha=None):
    from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
    q=json.loads(r["authored_loaded_mesh_json" if loaded_sha else "authored_gpu_mesh_json"])
    assert q["status"]==("OBSERVED_AUTHORED_LOADED_GPU_MESH_ATTEMPTS" if loaded_sha else "OBSERVED_AUTHORED_GPU_MESH_ATTEMPTS") and q["phase"]=="complete" and not q.get("failure_category")
    if loaded_sha:
        assert q["bundle_sha256"]==loaded_sha and all(q[k] is True for k in ("loaded_from_bundle","distinct_meshes","bundle_unloaded"))
    assert type(q["rows"]) is list and len(q["rows"])==2
    vertices=struct.pack("<20f",-1,0,0,0,0,1,0,0,1,0,1,1,0,1,1,-1,1,0,0,1)
    indices=struct.pack("<6H",0,1,2,0,2,3)
    rows=[]
    for i,row in enumerate(q["rows"]):
        assert type(row["ordinal"]) is int and row["ordinal"]==i and row["readable"] is (i==0)
        assert all(type(row[k]) is bool for k in ("async_supported","vertex_buffer_read","index_buffer_read","index_attempted","vertex_release_ok","index_release_ok"))
        meta=strict_equal([row["vertex_count"],row["vertex_stride"],row["index_format"]],[4,20,0])
        vertex=row["vertex_buffer_read"] is True and type(row["vertex_bytes"]) is int and row["vertex_bytes"]==len(vertices) and row["vertex_sha256"]==sha(vertices)
        index=row["index_buffer_read"] is True and type(row["index_bytes"]) is int and row["index_bytes"]==len(indices) and row["index_sha256"]==sha(indices)
        phase=row["phase"] if row["phase"] in ("entry","metadata","vertex_gpu_read","index_gpu_read","release","complete") else "unknown"
        failures={k:gpu_failure(row.get(k)) for k in ("failure_category","vertex_failure","index_failure","vertex_release_failure","index_release_failure")}
        exact=meta and vertex and index and row["index_attempted"] and phase=="complete" and row["async_supported"] and not any(failures[k] for k in ("failure_category","vertex_failure","index_failure"))
        released=row["vertex_release_ok"] and row["index_release_ok"] and not any(failures[k] for k in ("vertex_release_failure","index_release_failure"))
        if loaded_sha:exact=exact and row.get("default_buffer_targets") is True
        rows.append(dict(ordinal=i,readable=row["readable"],async_supported=row["async_supported"],metadata_exact=meta,vertex_bytes_exact=vertex,index_bytes_exact=index,phase=phase,
            index_attempted=row["index_attempted"],vertex_release_ok=row["vertex_release_ok"],index_release_ok=row["index_release_ok"],**failures,
            readback_exact=exact,handles_released=released,all_exact=exact and released))
    if loaded_sha:
        return dict(authored_loaded_gpu_mesh_rows=rows,authored_loaded_bundle_sha_exact=True,authored_loaded_bundle_gpu_mesh_exact=all(x["all_exact"] for x in rows),authored_loaded_default_targets_required=True,original_bundle_gpu_mesh_verified=False)
    return dict(authored_gpu_mesh_attempts_observed=True,gpu_mesh_rows=rows,authored_gpu_mesh_readback_exact=all(x["readback_exact"] for x in rows),
        unreadable_gpu_mesh_readback_exact=rows[1]["readback_exact"],gpu_mesh_handles_released=all(x["handles_released"] for x in rows),
        gpu_mesh_control_complete=all(x["all_exact"] for x in rows),original_bundle_gpu_mesh_verified=False,mesh_draw_verified=False)

def authored_strict_geometry():
    vertices=struct.pack("<20f",-1,0,0,0,0,1,0,0,1,0,1,1,0,1,1,-1,1,0,0,1)
    indices=struct.pack("<6H",0,1,2,0,2,3)
    return dict(vertex_count=4,vertex_stride=20,vertex_bytes=80,index_bytes=12,index_format=0,
        vertex_sha256=sha(vertices),index_sha256=sha(indices),
        attributes=[dict(attribute=0,stream=0,offset=0,format=0,dimension=3),
                    dict(attribute=4,stream=0,offset=12,format=0,dimension=2)],
        submeshes=[dict(index_start=0,index_count=6,topology=0,base_vertex=0,first_vertex=0,vertex_count=4)])
def authored_strict_helper_observation(r):
    from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
    loaded=json.loads(r["authored_loaded_mesh_json"])
    q=json.loads(loaded.get("strict_helper_json") or "{}")
    assert type(q) is dict
    allowed={"get_handle","handle_check","extent_invalid","extent_smaller","extent_larger","extent_exact","index_range","request","wait","readback_status","copy","length","hash","complete"}
    stages={k:q.get(k) if q.get(k) in allowed else "unknown" for k in ("vertex_read_stage","index_read_stage")}
    failures={k:gpu_failure(q.get(k)) for k in ("failure_category","vertex_failure_category","index_failure_category")}
    binding=type(q.get("material_ordinal")) is int and q["material_ordinal"]==1 and q.get("readable") is False and all(q.get(k) is True for k in ("single_stream","mesh_material_binding_exact","default_buffer_targets"))
    g=q.get("geometry");e=authored_strict_geometry()
    vertex=type(g) is dict and q.get("vertex_read") is True and all(strict_equal(g.get(k),e[k]) for k in ("vertex_bytes","vertex_sha256"))
    index=type(g) is dict and q.get("index_read") is True and all(strict_equal(g.get(k),e[k]) for k in ("index_bytes","index_sha256"))
    exact=binding and vertex and index and strict_equal(g,e) and q.get("phase")=="complete" and all(x=="complete" for x in stages.values()) and not any(failures.values()) and all(q.get(k) is True for k in ("vertex_released","index_released"))
    return dict(authored_strict_helper_exact=exact,authored_strict_helper_binding=binding,
        authored_strict_helper_vertex_exact=vertex,authored_strict_helper_index_exact=index,
        authored_strict_helper_stages=stages,authored_strict_helper_failures=failures,original_bundle_gpu_mesh_verified=False)
def expected_draw_bytes(label):
    empty=label in ("empty0","empty1")
    raw=bytearray()
    for y in range(64):
        for x in range(64):
            c=(0,0,0,255) if empty or not 16<=y<48 else (255 if x<32 else 0,0 if x<32 else 255,255 if y>=32 else 0,255)
            raw.extend(c)
    return bytes(raw)
def expected_draw_frame(label):
    empty=label in ("empty0","empty1")
    raw=expected_draw_bytes(label)
    return dict(label=label,sha256=sha(raw),pixels=4096,black=4096 if empty else 2048,
        red=0 if empty else 512,green=0 if empty else 512,magenta=0 if empty else 512,cyan=0 if empty else 512,other=0,
        samples=[raw[4*(y*64+x):4*(y*64+x)+4].hex() for x,y in ((16,8),(16,24),(48,24),(16,40),(48,40),(48,56))])
def authored_draw_observation(r):
    from tools.white_mesh_batch.d_android_mesh_runtime import strict_equal
    loaded=json.loads(r["authored_loaded_mesh_json"])
    q=json.loads(loaded.get("draw_receipt_json") or "{}")
    rows=q.get("frames")
    expected=[expected_draw_frame(k) for k in ("empty0","A","B","A2","empty1")]
    safe=[]
    if type(rows) is list and len(rows)<=5:
        for x,e in zip(rows,expected):
            if type(x) is not dict:break
            flags={k:strict_equal(x.get(k),e[k]) for k in ("label","sha256","pixels","black","red","green","magenta","cyan","other","samples")}
            safe.append(dict(label=e["label"],pixels_exact=flags["sha256"],coverage_exact=all(flags[k] for k in ("pixels","black","red","green","magenta","cyan","other")),samples_exact=flags["samples"],all_exact=strict_equal(x,e)))
    complete=q.get("status")=="OBSERVED_AUTHORED_LOADED_MESH_DRAW_ATTEMPTS" and q.get("phase")=="complete" and not q.get("failure_category") and strict_equal([q.get("width"),q.get("height")],[64,64]) and all(q.get(k) is True for k in ("shader_supported","bindings_exact","restored","targets_released"))
    return dict(authored_loaded_draw_exact=complete and len(safe)==5 and all(x["all_exact"] for x in safe),authored_draw_rows=safe,
        authored_draw_receipt_complete=complete,authored_draw_failure_category=gpu_failure(q.get("failure_category")),original_renderer_draw_verified=False,game_runtime=False)

def authored_draw_file_observation(path):
    labels=("empty0","A","B","A2","empty1")
    extent=64*64*4
    exact=False;count=0
    if path.is_file() and not path.is_symlink() and path.stat().st_size==5*extent:
        with path.open("rb") as fp:
            count=sum(fp.read(extent)==expected_draw_bytes(k) for k in labels)
            exact=count==5 and not fp.read(1)
    return dict(authored_raster_private_bytes_exact=exact,authored_raster_frames_exact=count,authored_raster_payload_exported=False)
def check(p,run,mesh_calibration=False,gpu_mesh=False,loaded_sha=None,draw_probe=False,stream_bundle=None,original_helper=False):
    raw,data=fixture(run,mesh_calibration,gpu_mesh,loaded_sha,draw_probe,original_helper)
    assert (p/"bundle").read_bytes()==raw and (p/"input.json").read_bytes()==data
    r=json.loads((p/"receipt.json").read_bytes());g=json.loads((p/"guest-safe.json").read_bytes())
    assert g["mode"]=="control" and g["run_id"]==run and g["android_api"]==30 and g["bundle_guest_sha_exact"] is True and g["input_guest_sha_exact"] is True
    assert r["status"]=="OBSERVED_TRANSPORT_ONLY" and r["phase"]=="complete" and r["run_id"]==run and r["input_sha256"]==sha(data) and r["bundle_sha256"]==sha(raw) and r["transport_control"] is True and r["transport_bytes"]==N
    assert r["android_player"] is True and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["device_family"]=="lavapipe"
    assert r["textures"]==r["materials"]==r["calibration"]==[]
    observed=dict(status="OBSERVED_AUTHORED_INTERNAL_TRANSPORT",guest_api=30,guest_abi="x86_64",payload_bytes=N,distinct_payload_byte_values=256,bundle_guest_bytes_exact=True,input_guest_bytes_exact=True,unity_final_hashes_exact=True,actual_backend=r["backend"],device_family=r["device_family"],original_assets_loaded=False,gpu_readback_verified=False,game_runtime=False,physical_phone=False,XAPK=False)
    if mesh_calibration:observed.update(check_mesh(r))
    else:assert not r.get("authored_mesh_receipt_json")
    if gpu_mesh:observed.update(gpu_mesh_observation(r))
    else:assert not r.get("authored_gpu_mesh_json")
    if loaded_sha:observed.update(gpu_mesh_observation(r,loaded_sha))
    else:assert not r.get("authored_loaded_mesh_json")
    if draw_probe:
        observed.update(authored_strict_helper_observation(r))
        observed.update(authored_draw_observation(r))
        observed.update(authored_draw_file_observation(p/"authored-raster.rgba"))
    if stream_bundle is not None:
        from tools.white_mesh_batch.wm01_authored_stream_control import serialized_bundle,runtime_observation,range_observation,warmup_observation
        assert draw_probe and loaded_sha==sha(stream_bundle.read_bytes())
        serial,descriptor,vertex,index=serialized_bundle(stream_bundle,private=True)
        observed.update(serial);observed.update(runtime_observation(r,descriptor));observed.update(range_observation(r,vertex,index))
        observed.update(warmup_observation(r,p/"authored-stream-raster.rgba"))
        post=range_observation(r,vertex,index,"stream_post_range_json")
        observed.update(authored_large_post_range_measurement_complete=post["authored_large_range_measurement_complete"],authored_large_post_range_rows=post["authored_large_range_rows"])
    if original_helper:
        from tools.white_mesh_batch.wm01_authored_original_helper import observe
        observed.update(observe(r,g,p/"raster-captures.rgba"))
    else:assert not r.get("authored_original_helper_json")
    return observed
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("stage","verify"));a.add_argument("private",type=Path);a.add_argument("run");a.add_argument("--mesh-calibration",action="store_true");a.add_argument("--gpu-mesh",action="store_true");a.add_argument("--loaded-mesh-bundle",type=Path);a.add_argument("--draw-probe",action="store_true");a.add_argument("--stream-probe",action="store_true");a.add_argument("--stream-range-probe",action="store_true");a.add_argument("--original-helper",action="store_true");a=a.parse_args()
    loaded_sha=None
    if a.loaded_mesh_bundle is not None:
        assert a.loaded_mesh_bundle.is_file() and not a.loaded_mesh_bundle.is_symlink() and 0<a.loaded_mesh_bundle.stat().st_size<=1024*1024
        loaded_sha=sha(a.loaded_mesh_bundle.read_bytes())
    assert not (a.stream_probe and a.stream_range_probe)
    if a.stream_probe or a.stream_range_probe:assert a.draw_probe and a.loaded_mesh_bundle is not None
    if a.mode=="stage":
        a.private.mkdir(mode=0o700)
        raw,data=fixture(a.run,a.mesh_calibration,a.gpu_mesh,loaded_sha,a.draw_probe,a.original_helper)
        (a.private/"bundle").write_bytes(raw);(a.private/"input.json").write_bytes(data)
    else:
        out=check(a.private,a.run,a.mesh_calibration,a.gpu_mesh,loaded_sha,a.draw_probe,a.loaded_mesh_bundle if (a.stream_probe or a.stream_range_probe) else None,a.original_helper)
        (a.private/"transport-control-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
        print("WM01_AUTHORED_INTERNAL_TRANSPORT "+json.dumps(out,sort_keys=True))
        if a.original_helper and not out["authored_original_helper_exact"]:raise SystemExit(2)
        if a.gpu_mesh and not out["gpu_mesh_control_complete"]:raise SystemExit(2)
        if loaded_sha and not out["authored_loaded_bundle_gpu_mesh_exact"]:raise SystemExit(2)
        if a.draw_probe and not (out["authored_strict_helper_exact"] and out["authored_loaded_draw_exact"] and out["authored_raster_private_bytes_exact"]):raise SystemExit(2)
        if a.stream_probe and not (out["authored_large_serialized_exact"] and out["authored_large_streamed"] and out["authored_large_gpu_exact"]):raise SystemExit(2)
        # The range-only run is a measurement, not admission. Original strict gates unchanged.
        if a.stream_range_probe and not (out["authored_large_streamed"] and out["authored_large_range_measurement_complete"] and out["authored_large_warmup_capture_exact"] and out["authored_large_post_range_measurement_complete"]):raise SystemExit(2)
if __name__=="__main__":main()
