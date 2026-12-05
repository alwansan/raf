"""Stage an API34 Vulkan observer comparison; keep API30 reference immutable."""
import hashlib
import sys
from pathlib import Path

ROOT=Path("tools/white_mesh_batch")
PLAYER="Wm01LayerCanary.cs"
TRANSPORT="wm01_android_layer_canary_transport.sh"
VERIFIER="wm01_android_layer_canary.py"
EXPECTED={
    PLAYER:"26082c5605e938513851b2bb688e4f8606a7e12f",
    TRANSPORT:"032b2d272b1778e59aa48dcd6f43c42b5d8ddbb1",
    VERIFIER:"cc6998fc8ee5e29a1ea9eaf83a49228490faba2b",
}
def verified(name):
    raw=(ROOT/name).read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if blob!=EXPECTED[name]:
        raise ValueError("reference_blob_drift")
    return raw.decode()
def replace(s,old,new,count=1):
    if s.count(old)!=count:
        raise ValueError("api_anchor_drift")
    return s.replace(old,new)
def stage(out):
    p=replace(verified(PLAYER),'r.guest_api==30','r.guest_api==34')
    t=replace(verified(TRANSPORT),'android_api=30;','android_api=34;')
    t=replace(t,'from tools.white_mesh_batch.wm01_android_layer_canary import','from wm01_android_layer_canary_api34 import',2)
    t=replace(t,'[[ "$(cat "$priv/observed-android-api")" == "$android_api" ]]','[[ "$(cat "$priv/observed-android-api")" == "$android_api" ]]\necho WM01_API34_GUEST_API=34')
    v=replace(verified(VERIFIER),'r["guest_api"]==30','r["guest_api"]==34')
    v=replace(v,'run_id=run,baseline_observed_pixels=','run_id=run,backend="Vulkan",device_family="lavapipe",guest_api=34,baseline_observed_pixels=')
    out.mkdir(mode=0o700)
    for name,src in ((PLAYER,p),(TRANSPORT,t),("wm01_android_layer_canary_api34.py",v)):
        with (out/name).open("x") as f:
            f.write(src)
    print("WM01_API34_STAGE=PASS exact_api30_reference=true")
if __name__=="__main__":
    stage(Path(sys.argv[1]))
