"""Stage the verified mobile-threading OFF setting in the exact authored Vulkan draw canary."""
import hashlib
import sys
from pathlib import Path

ROOT=Path("tools/white_mesh_batch")
PLAYER="Wm01LayerCanary.cs"
BUILDER="Wm01RuntimePlayerBuild.cs"
TRANSPORT="wm01_android_layer_canary_transport.sh"
VERIFIER="wm01_android_layer_canary.py"
EXPECTED={
    PLAYER:"26082c5605e938513851b2bb688e4f8606a7e12f",
    BUILDER:"b328cc395d34df5fa183bf71d40a0f1937ac57c6",
    TRANSPORT:"032b2d272b1778e59aa48dcd6f43c42b5d8ddbb1",
    VERIFIER:"cc6998fc8ee5e29a1ea9eaf83a49228490faba2b",
}
def read(name):
    raw=(ROOT/name).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=EXPECTED[name]:
        raise ValueError("reference_blob_drift")
    return raw.decode()
def replace(s,old,new,count=1):
    if s.count(old)!=count:raise ValueError("threading_off_anchor_drift")
    return s.replace(old,new)
def stage(out):
    p=replace(read(PLAYER),'public bool android_player,linear;','public bool android_player,linear,graphics_multi_threaded;')
    p=replace(p,'linear=QualitySettings.activeColorSpace==ColorSpace.Linear};',
        'linear=QualitySettings.activeColorSpace==ColorSpace.Linear,graphics_multi_threaded=SystemInfo.graphicsMultiThreaded};')
    p=replace(p,'Need(r.android_player&&r.linear&&r.backend=="Vulkan"','Need(!r.graphics_multi_threaded&&r.android_player&&r.linear&&r.backend=="Vulkan"')
    b=replace(read(BUILDER),' static void Need(bool v)',
        ' [Serializable] class ThreadingReceipt {public string run_id;public bool requested,before,after,graphics_jobs;}\n static void Need(bool v)')
    b=replace(b,'     r.phase="scene";',
        '     var threadReceipt=new ThreadingReceipt{run_id=run,requested=false,before=PlayerSettings.GetMobileMTRendering(BuildTargetGroup.Android),graphics_jobs=PlayerSettings.graphicsJobs};\n'
        '     PlayerSettings.SetMobileMTRendering(BuildTargetGroup.Android,false);\n'
        '     threadReceipt.after=PlayerSettings.GetMobileMTRendering(BuildTargetGroup.Android);Need(!threadReceipt.after&&!threadReceipt.graphics_jobs);\n'
        '     File.WriteAllText(Path.Combine(output,"threading-build.json"),JsonUtility.ToJson(threadReceipt));\n'
        '     r.phase="scene";')
    t=replace(read(TRANSPORT),'from tools.white_mesh_batch.wm01_android_layer_canary import','from wm01_android_layer_canary_mt_off import',2)
    v=replace(read(VERIFIER),'r["android_player"] and r["linear"])','r["android_player"] and r["linear"] and r["graphics_multi_threaded"] is False)')
    v=replace(v,'run_id=run,baseline_observed_pixels=','run_id=run,graphics_multi_threaded=False,threading_mode_exact=True,baseline_observed_pixels=')
    v=replace(v,'    def test_unique(self):', '''    def test_threading_receipt(self):
        r=dict(run_id="control",status="OBSERVED",phase="complete",backend="Vulkan",unity_version="2021.3.45f2",guest_api=30,device_family="lavapipe",android_player=True,linear=True,graphics_multi_threaded=False,
               rows=[dict(marker=m,covered=1,correct=1,unexpected=0,sha256=("b" if m=="b0" else "a")*64) for m in MARKERS])
        self.assertEqual(len(receipt({"receipt.json":json.dumps(r).encode()},"control")),3)
        for value in (True,None,0):
            r["graphics_multi_threaded"]=value
            with self.assertRaises(ValueError):receipt({"receipt.json":json.dumps(r).encode()},"control")
        del r["graphics_multi_threaded"]
        with self.assertRaises(KeyError):receipt({"receipt.json":json.dumps(r).encode()},"control")
    def test_unique(self):''')
    out.mkdir(mode=0o700)
    for name,src in ((PLAYER,p),(BUILDER,b),(TRANSPORT,t),("wm01_android_layer_canary_mt_off.py",v)):
        with (out/name).open("x") as f:f.write(src)
    print("WM01_LAYER_MT_OFF_STAGE=PASS exact_reference=true")
if __name__=="__main__":stage(Path(sys.argv[1]))
