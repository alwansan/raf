"""Stage an explicit off/on mobile render-threading comparison.
No change to shared production or historical diagnostic sources.
"""
import argparse
import hashlib
from pathlib import Path

ROOT=Path("tools/white_mesh_batch")
PLAYER="Wm01LifecycleNoDraw.cs"
BUILDER="Wm01RuntimePlayerBuild.cs"
EXPECTED={PLAYER:"d9cb4a639381d16691776cf6fd41a8d0fa434abd",
          BUILDER:"b328cc395d34df5fa183bf71d40a0f1937ac57c6"}
def read(name):
    raw=(ROOT/name).read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==EXPECTED[name]
    return raw.decode()
def replace(s,old,new):
    if s.count(old)!=1:raise ValueError("render_threading_anchor_drift")
    return s.replace(old,new)
def stage(out,arm):
    assert arm in {"off","on"}
    value="true" if arm=="on" else "false"
    p=replace(read(PLAYER),'public bool android_player,linear,no_draw_control;',
              'public bool android_player,linear,no_draw_control,graphics_multi_threaded,graphics_threading_requested;')
    p=replace(p,'no_draw_control=true};',
              'no_draw_control=true,graphics_multi_threaded=SystemInfo.graphicsMultiThreaded,graphics_threading_requested='+value+'};')
    b=replace(read(BUILDER),' static void Need(bool v)',
              ' [Serializable] class ThreadingReceipt {public string run_id;public bool requested,before,after,graphics_jobs;}\n static void Need(bool v)')
    b=replace(b,'     r.phase="scene";',
              '     var threadReceipt=new ThreadingReceipt{run_id=run,requested='+value+',before=PlayerSettings.GetMobileMTRendering(BuildTargetGroup.Android),graphics_jobs=PlayerSettings.graphicsJobs};\n'
              '     PlayerSettings.SetMobileMTRendering(BuildTargetGroup.Android,threadReceipt.requested);\n'
              '     threadReceipt.after=PlayerSettings.GetMobileMTRendering(BuildTargetGroup.Android);Need(threadReceipt.after==threadReceipt.requested);\n'
              '     File.WriteAllText(Path.Combine(output,"threading-build.json"),JsonUtility.ToJson(threadReceipt));\n'
              '     r.phase="scene";')
    out.mkdir(mode=0o700)
    for name,s in ((PLAYER,p),(BUILDER,b)):
        with (out/name).open("x") as f:f.write(s)
    print("WM01_RENDER_THREADING_STAGE=PASS arm="+arm+" exact_reference=true")
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path);parser.add_argument("arm",choices=("off","on"))
    args=parser.parse_args();stage(args.out,args.arm)
