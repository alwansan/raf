"""Aggregate one build and two independently scoped guest runs.
A comparison is not proof of a driver cause or original-game compatibility.
"""
import hashlib,json,sys
from pathlib import Path
def compare(p):
    build=json.loads((p/"build-diagnostic-safe.json").read_text())
    assert build["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" and build["build"]["graphics_api"]=="Vulkan"
    sha=build["build"]["apk_sha256"]
    rows=[]
    for level in (35,30):
        d=p/f"api{level}";rc=int((d/"host-exit").read_text())
        def load(name):
            f=d/name
            return json.loads(f.read_text()) if f.is_file() else {}
        diag=load("boot-diagnostic-safe.json");r=load("boot-safe.json")
        same=(d/"apk-sha256").is_file() and (d/"apk-sha256").read_text().strip()==sha
        launched=same and diag.get("requested_android_api")==diag.get("observed_android_api")==level and diag.get("launcher_resolved") is True
        passed=rc==0 and launched and r.get("android_api")==level and r.get("apk_sha256")==sha and r.get("backend")=="Vulkan" and all(r.get(k) is True for k in ("before_scene_hash_verified","compute_readback_exact","vulkan_runtime_verified","internal_storage_awake_and_frame_verified")) and r.get("status")=="OBSERVED_AUTHORED_ANDROID_PLAYER_BOOT"
        rows.append(dict(api=level,exit=rc,apk_identity_exact=same,guest_launch_observed=launched,
            before_scene_hash_verified=diag.get("internal_before_scene_hash_verified") is True,awake_hash_verified=diag.get("internal_awake_hash_verified") is True,
            first_frame_hash_verified=diag.get("internal_first_frame_hash_verified") is True,
            guest_reported_vulkan_families=diag.get("vkjson_device_families",[]),
            unity_device_family=r.get("observed_device_family") if passed else None,vulkan_boot_pass=passed))
    out=dict(status="OBSERVED_API_COMPARISON" if all(x["guest_launch_observed"] for x in rows) else "INCONCLUSIVE_API_COMPARISON",cases=rows,passed=sum(x["vulkan_boot_pass"] for x in rows),original_assets_loaded=False,game_runtime=False,physical_phone=False,XAPK=False)
    return out
def main():
    p=Path(sys.argv[1]);out=compare(p)
    (p/"api-comparison-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_VULKAN_API_COMPARISON "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="OBSERVED_API_COMPARISON" and out["passed"]>0 else 2
if __name__=="__main__":raise SystemExit(main())
