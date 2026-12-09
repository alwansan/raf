"""Authored fixture only. Separate Android host transport from managed/GPU startup."""
import argparse, json, re, unittest
from pathlib import Path
from clients.IN_GAME_PROOF.guest_receipt import LINE,RUN
from clients.IN_GAME_PROOF.canary_receipt import classify,read,MAX_BYTES

PACKAGE="com.alwansan.raft.proofcanary"
ARM_APIS={"VK":"Vulkan","GLES":"OpenGLES3","VKX64":"Vulkan"}
ARM_ABIS={"VK":"arm64-v8a","GLES":"arm64-v8a","VKX64":"x86_64"}
PATTERNS={
    "native_unity_init":r"Initialize engine version|Unity version|UnityPlayer",
    "vulkan":r"\bVulkan\b",
    "gles":r"\b(?:OpenGL ES|OpenGLES3|GLES3)\b",
    "graphics_init":r"GfxDevice|Graphics device|Renderer:",
    "il2cpp":r"il2cpp|IL2CPP",
    "native_library_error":r"UnsatisfiedLinkError|dlopen failed|cannot locate symbol|could not load library",
    "fatal":r"FATAL EXCEPTION|Fatal signal [0-9]+",
    "native_bridge":r"NativeBridge|native bridge|ndk_translation",
    "graphics_error":r"VK_ERROR_[A-Z_]+|Failed to (?:create|initialize).{0,100}(?:Vulkan|EGL|graphics)|EGL_BAD_[A-Z_]+",
    "anr":r"\bANR\b|Application Not Responding",
}
def inspect(log,activity,surfaces,marker,run,arm,before,after):
    if not RUN.fullmatch(run) or arm not in ARM_APIS:raise ValueError("invalid identity")
    stable=type(before) is int and before>0 and type(after) is int and before==after
    transport=0;transport_end=0;parsed=0;app_lines=0;unity_lines=0
    counts={k:0 for k in PATTERNS}
    for line in log.splitlines():
        m=LINE.fullmatch(line)
        if not m:continue
        parsed+=1
        tag,msg=m[2].strip(),m[3].strip()
        if tag=="RaftProofTransport" and msg=="RAFT_PROOF_TRANSPORT run="+run+" arm="+arm:transport+=1
        if tag=="RaftProofTransport" and msg=="RAFT_PROOF_TRANSPORT_END run="+run+" arm="+arm:transport_end+=1
        if not stable or int(m[1])!=before:continue
        app_lines+=1
        if tag=="Unity":unity_lines+=1
        for k,pattern in PATTERNS.items():
            if re.search(pattern,msg,re.I):counts[k]+=1
    foreground=sum(bool(re.search(r"\b(?:topResumedActivity|mResumedActivity|ResumedActivity)\b",line,re.I) and PACKAGE+"/" in line) for line in activity.splitlines())
    surface_count=sum(PACKAGE in line for line in surfaces.splitlines())
    exact_marker="RAFT_PROOF_CANARY_FILE run="+run+" graphics="+ARM_APIS[arm]+"\n"
    return dict(arm=arm,expected_api=ARM_APIS[arm],pid_stable=stable,transport_marker_count=transport,transport_end_marker_count=transport_end,
        threadtime_parsed_lines=parsed,app_log_lines=app_lines,unity_log_lines=unity_lines,
        app_signals={k:v for k,v in counts.items() if v},resumed_activity_observations=foreground,
        package_surface_count=surface_count,managed_file_exact=bool(stable and marker==exact_marker),
        managed_file_other_api=bool(stable and marker in ["RAFT_PROOF_CANARY_FILE run="+run+" graphics="+v+"\n" for v in ARM_APIS.values()] and marker!=exact_marker),
        lifecycle=classify(log,run,before,after),fixture_only=True,original_game=False,pixel_proof=False)
class Controls(unittest.TestCase):
    def test_transport_not_managed(self):
        q=inspect("12-09 00:00:00.001 999 999 I RaftProofTransport : RAFT_PROOF_TRANSPORT run=1-1 arm=VK","","","","1-1","VK",123,123)
        self.assertEqual(q["transport_marker_count"],1)
        self.assertFalse(q["managed_file_exact"] or q["lifecycle"]["native_lifecycle_admitted"])
    def test_package_pid(self):
        log="12-09 00:00:00.001 123 999 I Unity : Initialize engine version\n12-09 00:00:00.002 124 999 I Unity : VK_ERROR_DEVICE_LOST"
        q=inspect(log,"topResumedActivity: "+PACKAGE+"/.UnityPlayerActivity",PACKAGE,"RAFT_PROOF_CANARY_FILE run=1-1 graphics=Vulkan\n","1-1","VK",123,123)
        self.assertTrue(q["managed_file_exact"])
        self.assertEqual(q["app_signals"],{"native_unity_init":1})
        self.assertEqual(q["resumed_activity_observations"],1)
    def test_other_api(self):
        q=inspect("","","","RAFT_PROOF_CANARY_FILE run=1-1 graphics=OpenGLES3\n","1-1","VK",123,123)
        self.assertTrue(q["managed_file_other_api"])
        self.assertFalse(q["managed_file_exact"])
    def test_unstable_pid(self):
        q=inspect("","","","RAFT_PROOF_CANARY_FILE run=1-1 graphics=Vulkan\n","1-1","VK",123,124)
        self.assertFalse(q["managed_file_exact"])
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--dir",type=Path);p.add_argument("--run");p.add_argument("--arm",choices=tuple(ARM_APIS))
    p.add_argument("--gpu",choices=("swiftshader","lavapipe"));p.add_argument("--api",type=int,choices=(30,35));p.add_argument("--pid-before",type=int);p.add_argument("--pid-after",type=int);p.add_argument("--out",type=Path);a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__],verbosity=2);return
    if not (a.dir and a.run and a.arm and a.out):p.error("missing input")
    def bounded(name,limit):
        raw=read(a.dir/name,limit)
        return raw.decode("utf8","replace") if len(raw)<=limit else ""
    q=inspect(bounded("continuous.log",MAX_BYTES),bounded("activity.log",2*1024*1024),
        bounded("surfaces.log",1024*1024),bounded("managed.txt",1024),a.run,a.arm,a.pid_before,a.pid_after)
    abis=re.findall(r"(?m)^\s*primaryCpuAbi=(arm64-v8a|x86_64)\s*$",bounded("package.log",2*1024*1024))
    q["requested_emulator_gpu"]=a.gpu
    q["observed_android_api"]=a.api
    q["expected_abi"]=ARM_ABIS[a.arm]
    q["primary_abi_exact"]=bool(abis and set(abis)=={ARM_ABIS[a.arm]})
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_CANARY_PLATFORM "+json.dumps(q,sort_keys=True))
if __name__=="__main__":main()
