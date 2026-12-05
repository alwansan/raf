"""Stage a single renderer-family intervention from authenticated Vulkan canary.
No original assets; preserve the shader, actual draw observer, and all exit gates.
"""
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
        raise ValueError("renderer_anchor_drift")
    return s.replace(old,new)
def stage(out):
    p=verified(PLAYER)
    p=replace(p,'dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown"','dev.IndexOf("SwiftShader",StringComparison.OrdinalIgnoreCase)>=0?"swiftshader":"other_or_unknown"')
    p=replace(p,'r.device_family=="lavapipe"','r.device_family=="swiftshader"')
    t=verified(TRANSPORT)
    t=replace(t,'gpu=lavapipe;','gpu=swiftshader;')
    t=replace(t,'from tools.white_mesh_batch.wm01_android_layer_canary import','from wm01_android_layer_canary_swift import',2)
    t=replace(t,'grep -iw "$gpu" "$priv/gpu-help.log" >/dev/null','grep -iw "$gpu" "$priv/gpu-help.log" >/dev/null\necho WM01_SWIFTSHADER_MODE_ADVERTISED=true')
    v=verified(VERIFIER)
    v=replace(v,'r["device_family"]=="lavapipe"','r["device_family"]=="swiftshader"')
    v=replace(v,'run_id=run,baseline_observed_pixels=','run_id=run,backend="Vulkan",device_family="swiftshader",baseline_observed_pixels=')
    out.mkdir(mode=0o700)
    for name,src in ((PLAYER,p),(TRANSPORT,t),("wm01_android_layer_canary_swift.py",v)):
        with (out/name).open("x") as f:
            f.write(src)
    print("WM01_SWIFTSHADER_STAGE=PASS exact_lavapipe_reference=true")
if __name__=="__main__":
    stage(Path(sys.argv[1]))
