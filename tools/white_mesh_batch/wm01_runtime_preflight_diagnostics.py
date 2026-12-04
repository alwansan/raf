"""Bounded safe diagnostics for authored-only Unity player preflight.
Private raw editor logs are deleted; publish only allowlisted categories and
compiler code/line/column for the two authored C# files, never raw text.
"""
import argparse,json,re,hashlib
from pathlib import Path
from collections import Counter
FILES={"Wm01RuntimePlayerBuild.cs","Wm01AndroidNativeRuntime.cs"}
ERROR=re.compile(r"(?P<file>Wm01RuntimePlayerBuild\.cs|Wm01AndroidNativeRuntime\.cs)\((?P<line>\d+),(?P<column>\d+)\):\s*error\s+(?P<code>CS\d{4})\b")
PATTERNS={"scripts_have_compiler_errors":r"scripts have compiler errors|compilation failed|error CS\d{4}",
          "execute_method_missing":r"executeMethod.*(?:could not|not found)|Could not find method|class.*not found",
          "license_failure":r"no valid Unity Editor license|failed to activate|License is not active",
          "android_module_missing":r"AndroidPlayer.*(?:not found|missing)|Android.*module.*not installed",
          "gradle_failure":r"Gradle build failed|GradleInvokationException",
          "gradle_dependency_resolution":r"Could not resolve all (?:files|dependencies|artifacts)|Could not resolve com\\.android",
          "gradle_network_timeout":r"Read timed out|Connect timed out|Connection timed out|Could not GET|Could not HEAD",
          "gradle_daemon_failure":r"Gradle build daemon disappeared|DaemonDisappearedException",
          "gradle_android_sdk":r"SDK location not found|Failed to install the following Android SDK packages|Android SDK.*(?:not found|missing)",
          "gradle_disk_exhausted":r"No space left on device|not enough space",
          "gradle_java_heap":r"Java heap space|OutOfMemoryError",
          "gradle_duplicate_classes":r"Duplicate class .* found",
          "gradle_manifest_merge":r"Manifest merger failed",
          "il2cpp_failure":r"IL2CPP.*(?:failed|error)|il2cpp.*exit code",
          "project_lock":r"another Unity instance|project is already open",
          "batch_abort":r"Aborting batchmode|batchmode quit unsuccessfully"}
def classify(logs):
    rows=set();hits=set();other=set()
    for s in logs:
        for m in ERROR.finditer(s):
            rows.add((m["file"],int(m["line"]),int(m["column"]),m["code"]))
        other.update(re.findall(r"\berror (CS\d{4})\b",s))
        hits.update(k for k,v in PATTERNS.items() if re.search(v,s,re.I))
    return dict(compiler_errors=[dict(file=f,line=l,column=c,code=k) for f,l,c,k in sorted(rows)],compiler_error_codes=sorted(other),categories=sorted(hits))
def readlog(p):
    if not p.is_file() or p.is_symlink():return ""
    # Compilation is normally near the end; first and last 8 MiB only.
    with p.open("rb") as f:
        a=f.read(8*1024**2)
        if p.stat().st_size>len(a):f.seek(max(len(a),p.stat().st_size-8*1024**2));a+=f.read(8*1024**2)
    return a.decode("utf8",errors="replace")
def graphics_api_exact(r,expected):
    return expected in {"Vulkan","OpenGLES3"} and r.get("graphics_api")==expected and r.get("android_vulkan_only") is (expected=="Vulkan") and r.get("android_gles3_only") is (expected=="OpenGLES3")
def verify(project,private,run,expected="Vulkan",probe_mode="boot"):
    root=project/"ProbeResults";guard=private/"editor-output-private";ex=private/"editor-exit-code";report=root/"build-safe.json";apk=root/"diagnostic.apk"
    g=guard.is_file() and not guard.is_symlink() and guard.read_text().strip()==run
    child=ex.read_text().strip() if ex.is_file() and not ex.is_symlink() else ""
    entered=(root/"method-entered").is_file() and (root/"method-entered").read_text().strip()==run
    out=dict(status="INCONCLUSIVE",run_id=run,wrapper_guard_exact=g,child_exit=int(child) if child.isdigit() and int(child)<=255 else None,
             method_entered=entered,expected_graphics_api=expected,expected_probe_mode=probe_mode,build_receipt_present=report.is_file(),apk_present=apk.is_file(),original_assets_loaded=False,XAPK=False)
    out.update(classify([readlog(private/"editor.log"),readlog(private/"editor-stdout.log")]))
    if report.is_file():
        r=json.loads(report.read_text())
        allowed=("status","phase","run_id","unity_version","failure_category","x86_64_enum","android_vulkan_only","android_gles3_only","graphics_api","probe_mode","linear","debuggable_requested","apk_sha256","apk_bytes")
        out["build"]={k:r[k] for k in allowed if k in r}
        if g and child=="0" and entered and r.get("run_id")==run and r.get("status")=="OBSERVED_AUTHORED_PLAYER_BUILD" and r.get("probe_mode")==probe_mode and graphics_api_exact(r,expected) and all(r.get(k) is True for k in ("x86_64_enum","linear")) and apk.is_file() and apk.stat().st_size==r["apk_bytes"] and hashlib.file_digest(apk.open("rb"),"sha256").hexdigest()==r["apk_sha256"]:
            out["status"]="OBSERVED_AUTHORED_PLAYER_BUILD"
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("--project",type=Path,required=True);p.add_argument("--private",type=Path,required=True);p.add_argument("--run-id",required=True);p.add_argument("--graphics-api",choices=("Vulkan","OpenGLES3"),default="Vulkan");p.add_argument("--probe-mode",choices=("boot","bundle"),default="boot");a=p.parse_args()
    out=verify(a.project,a.private,a.run_id,a.graphics_api,a.probe_mode);(a.private/"build-diagnostic-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_AUTHORED_PLAYER_BUILD_DIAGNOSTIC "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="OBSERVED_AUTHORED_PLAYER_BUILD" else 2
if __name__=="__main__":raise SystemExit(main())
