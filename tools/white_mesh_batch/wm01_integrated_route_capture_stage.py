"""Stage the strictly admitted MT-OFF environment for scoped original-derived raster capture."""
import hashlib
import sys
from pathlib import Path

ROOT=Path("tools/white_mesh_batch")
PLAYER="Wm01IntegratedRaster.cs"
BUILDER="Wm01RuntimePlayerBuild.cs"
TRANSPORT="wm01_integrated_raster_transport.sh"
EXPECTED={PLAYER:"3a807be3f9dbbbef52dc92b8afb887db728ad614",
          BUILDER:"b328cc395d34df5fa183bf71d40a0f1937ac57c6",
          TRANSPORT:"fd88cc527b901efd5faeab94852335e295cae5e6"}
def read(name):
    raw=(ROOT/name).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=EXPECTED[name]:
        raise ValueError("reference_blob_drift")
    return raw.decode()
def replace(s,old,new):
    if s.count(old)!=1:raise ValueError("route_capture_anchor_drift")
    return s.replace(old,new)
def stage(out):
    p=replace(read(PLAYER),'public bool android_player,linear,mesh_bytes_exact,ordered_prefab_exact,restored,targets_released;',
        'public bool android_player,linear,mesh_bytes_exact,ordered_prefab_exact,restored,targets_released,graphics_multi_threaded;')
    p=replace(p,'linear=QualitySettings.activeColorSpace==ColorSpace.Linear};',
        'linear=QualitySettings.activeColorSpace==ColorSpace.Linear,graphics_multi_threaded=SystemInfo.graphicsMultiThreaded};')
    p=replace(p,'Need(r.android_player&&r.linear&&r.backend=="Vulkan"','Need(!r.graphics_multi_threaded&&r.android_player&&r.linear&&r.backend=="Vulkan"')
    p=replace(p,'static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label){\n   cam.Render();var before=RenderTexture.active;\n   try{',
        'static Frame Capture(Camera cam,RenderTexture rt,Texture2D cpu,Stream file,string label,string marker=null){\n'
        '   var before=RenderTexture.active;\n   try{\n     if(marker!=null)Atomic(marker, label=="A"?"a0":label=="B"?"b0":"a1");\n     cam.Render();')
    p=replace(p,'}finally{RenderTexture.active=before;}','}finally{RenderTexture.active=before;if(marker!=null&&File.Exists(marker))File.Delete(marker);}')
    p=replace(p,'r.phase="capture";Need(!File.Exists(path)&&!File.Exists(tmp));',
        'r.phase="capture";Need(!File.Exists(path)&&!File.Exists(tmp));\n'
        '     string trace=Path.Combine(Directory.GetParent(root).FullName,"wm01-layer-capture");Need(!Directory.Exists(trace));Directory.CreateDirectory(trace);\n'
        '     string marker=Path.Combine(trace,"marker");')
    for label in ("A","B","A_rollback"):
        old='Capture(cam,target,cpu,stream,"'+label+'")'
        p=replace(p,old,old[:-1]+',i==1&&v==0?marker:null)')
    p=replace(p,'deadline=Time.realtimeSinceStartup+60;',
        'deadline=Time.realtimeSinceStartup+180;')
    p=replace(p,'if(pack!=null)pack.Unload(true);if(integratedPack!=null)integratedPack.Unload(true);Application.Quit(r.status=="OBSERVED"?0:2);',
        '''if(pack!=null)pack.Unload(true);if(integratedPack!=null)integratedPack.Unload(true);
   using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
   using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity")){
     activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>{
       using(var uiPlayer=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
       using(var uiActivity=uiPlayer.GetStatic<AndroidJavaObject>("currentActivity"))uiActivity.Call("finish");
     }));
   }''')
    b=replace(read(BUILDER),' static void Need(bool v)',
        ' [Serializable] class ThreadingReceipt {public string run_id;public bool requested,before,after,graphics_jobs;}\n static void Need(bool v)')
    b=replace(b,'     r.phase="scene";',
        '     var threadReceipt=new ThreadingReceipt{run_id=run,requested=false,before=PlayerSettings.GetMobileMTRendering(BuildTargetGroup.Android),graphics_jobs=PlayerSettings.graphicsJobs};\n'
        '     PlayerSettings.SetMobileMTRendering(BuildTargetGroup.Android,false);\n'
        '     threadReceipt.after=PlayerSettings.GetMobileMTRendering(BuildTargetGroup.Android);Need(!threadReceipt.after&&!threadReceipt.graphics_jobs);\n'
        '     File.WriteAllText(Path.Combine(output,"threading-build.json"),JsonUtility.ToJson(threadReceipt));\n'
        '     r.phase="scene";')
    t=replace(read(TRANSPORT),'mode="${5:-actual}";[[ "$mode" == actual || "$mode" == control || "$mode" == mesh ]]',
        '''mode=actual;[[ "${5:?mode}" == actual ]]
arm="${6:?arm}";[[ "$arm" == baseline || "$arm" == observed ]]
layer="$(realpath "${7:?layer}")";test -f "$layer"
reset_layer(){
  adb shell settings put global enable_gpu_debug_layers 0 >/dev/null
  adb shell settings delete global gpu_debug_app >/dev/null
  adb shell settings delete global gpu_debug_layers >/dev/null
  adb shell settings delete global gpu_debug_layer_app >/dev/null
}''')
    t=replace(t,'    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true',
        '''    reset_layer || true
    timeout 10 adb uninstall "$pkg" >/dev/null 2>&1 || true
    adb shell rm -f /data/local/tmp/libVkLayer_GT_fire34_draw.so >/dev/null 2>&1 || true''')
    t=replace(t,'phase=launch\nadb logcat -b all -c',
        '''phase=layer_config
reset_layer
[[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\\r')" == 0 ]]
if [[ "$arm" == observed ]];then
  adb push "$layer" /data/local/tmp/libVkLayer_GT_fire34_draw.so >"$priv/layer-push.log" 2>&1
  adb shell chmod 644 /data/local/tmp/libVkLayer_GT_fire34_draw.so
  adb shell run-as "$pkg" cp /data/local/tmp/libVkLayer_GT_fire34_draw.so libVkLayer_GT_fire34_draw.so
  adb exec-out run-as "$pkg" cat libVkLayer_GT_fire34_draw.so >"$priv/layer-readback.so"
  cmp -s "$layer" "$priv/layer-readback.so";rm -f "$priv/layer-readback.so"
  adb shell settings put global enable_gpu_debug_layers 1
  adb shell settings put global gpu_debug_app "$pkg"
  adb shell settings put global gpu_debug_layers VK_LAYER_GT_fire34_draw_observer
  [[ "$(adb shell settings get global enable_gpu_debug_layers | tr -d '\\r')" == 1 ]]
  [[ "$(adb shell settings get global gpu_debug_app | tr -d '\\r')" == "$pkg" ]]
  [[ "$(adb shell settings get global gpu_debug_layers | tr -d '\\r')" == VK_LAYER_GT_fire34_draw_observer ]]
fi
echo "WM01_ROUTE_LAYER_CONFIG arm=$arm exact=true"
phase=launch
adb logcat -b all -c''')
    start=t.index('if [[ "$mode" == control || "$mode" == mesh || -f "$priv/direct-raster-captures.rgba" ]];then')
    if t[start:].count("phase=complete")!=1:raise ValueError("ack_tail_drift")
    t=t[:start]+'''phase=private_trace_pull
test -f "$priv/direct-raster-captures.rgba"
python3 - "$priv/receipt.json" "$run" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert r["run_id"]==sys.argv[2] and r["status"]=="OBSERVED" and r["phase"]=="complete" and r["graphics_multi_threaded"] is False
PY
# Pull only a bounded app-private trace archive into the disposable runner.
# No private shaders, frame bytes or trace JSON are published.
timeout 90 adb shell -T "run-as $pkg tar -C files/wm01-layer-capture -cf - ." 2>"$priv/trace-pull.log" | head -c 67108865 >"$priv/trace.tar"
[[ "$(wc -c <"$priv/trace.tar")" -le 67108864 ]]
phase=ack
pid="$(adb shell pidof "$pkg" | tr -d '\\r')";[[ "$pid" =~ ^[0-9]+$ ]]
adb shell -T "run-as $pkg sh -c 'umask 077; printf ACK > $remote/authored-pull-ack'" >/dev/null
deadline=$((SECONDS+60))
while ((SECONDS<deadline));do
  if ! adb shell pidof "$pkg" >/dev/null 2>&1;then break;fi
  sleep 1
done
if adb shell pidof "$pkg" >/dev/null 2>&1;then echo "WM01_ROUTE_EXIT_PENDING arm=$arm";exit 2;fi
sleep 2
adb logcat -b all -d --pid="$pid" -v threadtime -t 20000 >"$priv/exit-private.log" 2>&1
timeout 15 adb logcat -b crash -d -v threadtime -t 2000 >"$priv/crash-private.log" 2>&1
python3 -B -m tools.white_mesh_batch.wm01_native_crash_identity census "$apk" "$priv/crash-private.log" "$pid" "$pkg" "$arm" "$priv/crash-matched" "$priv/crash-identity-safe.json"
python3 - "$priv" "$arm" <<'PY'
import json,re,sys
from pathlib import Path
p=Path(sys.argv[1]);s=(p/"exit-private.log").read_text(errors="replace")
c=json.loads((p/"crash-identity-safe.json").read_text())
q=dict(arm=sys.argv[2],layer_configuration_exact=True,process_exit_observed=True,
       fatal_signal_count=len(re.findall(r"(?i)fatal signal",s)),
       java_fatal_count=len(re.findall(r"(?i)fatal exception",s)),
       matched_process_records=c["matched_process_records"])
q["clean_exit"]=not any(q[k] for k in ("fatal_signal_count","java_fatal_count","matched_process_records"))
(p/"teardown-safe.json").write_text(json.dumps(q,sort_keys=True)+"\\n")
print("WM01_ROUTE_TEARDOWN "+json.dumps(q,sort_keys=True))
assert q["clean_exit"]
PY
reset_layer
phase=complete
'''
    out.mkdir(mode=0o700)
    for name,src in ((PLAYER,p),(BUILDER,b),(TRANSPORT,t)):
        with (out/name).open("x") as f:f.write(src)
    print("WM01_INTEGRATED_ROUTE_STAGE=PASS exact_reference=true")
if __name__=="__main__":stage(Path(sys.argv[1]))
