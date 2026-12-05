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
    p=replace(p,' IEnumerator Start(){\n   Application.runInBackground=true;yield return null;',
        ' void Awake(){Debug.Log("WM01_PHASE:component_awake");}\n IEnumerator Start(){\n   Debug.Log("WM01_PHASE:start_enter");Application.runInBackground=true;yield return null;Debug.Log("WM01_PHASE:first_frame");')
    p=replace(p,'   try{\n     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))',
        '   try{\n     Debug.Log("WM01_PHASE:boot_enter");\n     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))')
    p=replace(p,'     Need(!Directory.Exists(root));Directory.CreateDirectory(root);',
        '     Need(!Directory.Exists(root));Directory.CreateDirectory(root);Debug.Log("WM01_PHASE:boot_input");')
    p=replace(p,'     foreach(var camera in FindObjectsOfType<Camera>())camera.enabled=false;',
        '     Debug.Log("WM01_PHASE:boot_compute");foreach(var camera in FindObjectsOfType<Camera>())camera.enabled=false;')
    p=replace(p,'     r.status="OBSERVED";r.phase="complete";',
        '     r.status="OBSERVED";r.phase="complete";Debug.Log("WM01_PHASE:boot_compute_exact");')
    p=replace(p,'   if(root!=null&&Directory.Exists(root)){try{Write(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r));}catch(Exception){}}',
        '   if(root!=null&&Directory.Exists(root)){try{Write(Path.Combine(root,"receipt.json"),JsonUtility.ToJson(r));Debug.Log("WM01_PHASE:boot_receipt_written");}catch(Exception){Debug.Log("WM01_PHASE:boot_receipt_write_failed");}}else Debug.Log("WM01_PHASE:boot_receipt_write_failed");')
    t=replace(verified(TRANSPORT),'android_api=30;','android_api=34;')
    # Snapshot the exact app after a failed receipt poll; never publish raw
    # logcat, process identifiers, file paths or dumpsys output.
    old_poll="""  deadline=$((SECONDS+180))
  while ((SECONDS<deadline));do
    if timeout 8 adb exec-out run-as "$pkg" cat "$remote/receipt.json" >"$priv/$mode-receipt.tmp" 2>/dev/null && python3 -c 'import json,sys;assert isinstance(json.load(open(sys.argv[1])),dict)' "$priv/$mode-receipt.tmp" 2>/dev/null;then break;fi
    sleep 2
  done
  # A nonempty last poll is not necessarily a complete JSON receipt.
  python3 -c 'import json,sys;assert isinstance(json.load(open(sys.argv[1])),dict)' "$priv/$mode-receipt.tmp"
"""
    new_poll="""  deadline=$((SECONDS+180))
  : >"$priv/$mode-pids.private"
  local receipt_ok=0
  while ((SECONDS<deadline));do
    timeout 5 adb shell pidof "$pkg" >>"$priv/$mode-pids.private" 2>/dev/null || true
    printf '\\n' >>"$priv/$mode-pids.private"
    if timeout 8 adb shell -T "run-as $pkg cat $remote/receipt.json" >"$priv/$mode-receipt.tmp" 2>"$priv/$mode-poll-private.log" && python3 -c 'import json,sys;assert isinstance(json.load(open(sys.argv[1])),dict)' "$priv/$mode-receipt.tmp" 2>/dev/null;then receipt_ok=1;break;fi
    sleep 2
  done
  if ((receipt_ok!=1));then
    phase="startup_receipt_$mode"
    timeout 5 adb shell pidof "$pkg" >"$priv/$mode-current-pid.private" 2>&1 || true
    timeout 15 adb logcat -b all -d -v threadtime -t 20000 >"$priv/$mode-startup-private.log" 2>&1 || true
    timeout 10 adb shell dumpsys activity exit-info "$pkg" >"$priv/$mode-exit-info-private.log" 2>&1 || true
    timeout 10 adb shell dumpsys activity activities >"$priv/$mode-activity-private.log" 2>&1 || true
    timeout 10 adb shell dumpsys window windows >"$priv/$mode-window-private.log" 2>&1 || true
    timeout 10 adb shell dumpsys SurfaceFlinger --list >"$priv/$mode-surface-private.log" 2>&1 || true
    timeout 10 adb shell dumpsys power >"$priv/$mode-power-private.log" 2>&1 || true
    remote_state=unknown
    if timeout 8 adb shell -T "run-as $pkg test -f $remote/receipt.json" >/dev/null 2>&1;then remote_state=present
    elif timeout 8 adb shell -T "run-as $pkg test ! -f $remote/receipt.json" >/dev/null 2>&1;then remote_state=absent;fi
    python3 - "$priv" "$mode" "$remote_state" <<'PY'
import json,re,sys
from pathlib import Path
from tools.white_mesh_batch.wm01_guest_exit_diag import classify,classify_lifecycle,guest_vulkan_report
p=Path(sys.argv[1]);m=sys.argv[2]
def read(name):
    f=p/name
    if not f.is_file():return ""
    with f.open("rb") as s:
        s.seek(max(0,f.stat().st_size-8*1024*1024))
        return s.read(8*1024*1024).decode("utf8",errors="replace")
q=classify(read(m+"-startup-private.log"),read(m+"-exit-info-private.log"),read(m+"-pids.private"))
q.update(classify_lifecycle(*[read(m+"-"+n+"-private.log") for n in ("activity","window","surface","power")]))
q.update(guest_vulkan_report(read("features-private.log"),read("vkjson-private.log")))
f=p/(m+"-receipt.tmp")
q.update(mode=m,actual_guest_api=34,receipt_valid=False,receipt_bytes=f.stat().st_size if f.is_file() else 0,
         remote_receipt_state=sys.argv[3],process_alive=bool(re.fullmatch(r"\\s*\\d+(?:\\s+\\d+)*\\s*",read(m+"-current-pid.private"))),
         original_assets_loaded=False,game_runtime=False,XAPK=False)
(p/"startup-safe.json").write_text(json.dumps(q,sort_keys=True)+"\\n")
print("WM01_API34_STARTUP_CENSUS "+json.dumps(q,sort_keys=True))
PY
    return 2
  fi
"""
    t=replace(t,old_poll,new_poll)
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
