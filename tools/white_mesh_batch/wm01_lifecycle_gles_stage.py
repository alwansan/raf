"""One-factor GLES3 control staged from the proven Vulkan no-draw experiment.
No original payloads; do not change the Vulkan reference or its workflow.
"""
import hashlib
import sys
from pathlib import Path

ROOT=Path("tools/white_mesh_batch")
PLAYER="Wm01LifecycleNoDraw.cs"
TRANSPORT="wm01_android_lifecycle_nodraw_transport.sh"
EXPECTED={
    PLAYER:"d9cb4a639381d16691776cf6fd41a8d0fa434abd",
    TRANSPORT:"849f85445f1d51fee76f20ebae80f2116d08bda9",
}
def verified(name):
    raw=(ROOT/name).read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if blob!=EXPECTED[name]:
        raise ValueError("reference_blob_drift")
    return raw.decode()
def replace(s,old,new):
    if s.count(old)!=1:
        raise ValueError("backend_anchor_drift")
    return s.replace(old,new)
def stage(out):
    p=verified(PLAYER)
    p=replace(p,'q.expected_backend=="Vulkan"','q.expected_backend=="OpenGLES3"')
    p=replace(p,'r.backend=="Vulkan"','r.backend=="OpenGLES3"')
    p=replace(p,'r.device_family=="lavapipe"','!String.IsNullOrEmpty(dev)')
    p=replace(p,
        'r.device_family=dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";',
        'r.device_family=dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"llvmpipe":dev.IndexOf("ANGLE",StringComparison.OrdinalIgnoreCase)>=0?"angle":dev.IndexOf("emulator",StringComparison.OrdinalIgnoreCase)>=0?"emulator":dev.IndexOf("swiftshader",StringComparison.OrdinalIgnoreCase)>=0?"swiftshader":"other_or_unknown";')
    t=verified(TRANSPORT)
    t=replace(t,'b["graphics_api"]=="Vulkan"','b["graphics_api"]=="OpenGLES3" and b["android_gles3_only"] is True and b["android_vulkan_only"] is False')
    t=replace(t,'r["backend"]=="Vulkan"','r["backend"]=="OpenGLES3"')
    t=replace(t,'r["device_family"]=="lavapipe"','r["device_family"] in {"llvmpipe","angle","emulator","swiftshader","other_or_unknown"}')
    out.mkdir(mode=0o700)
    for name,s in ((PLAYER,p),(TRANSPORT,t)):
        with (out/name).open("x") as f:
            f.write(s)
    print("WM01_GLES_STAGE=PASS exact_vulkan_reference=true")
if __name__=="__main__":
    stage(Path(sys.argv[1]))
