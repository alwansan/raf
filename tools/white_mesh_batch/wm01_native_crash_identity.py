"""Allowlisted native crash attribution on the source-free diagnostic APK.
Never emit raw addresses, paths, build IDs, offsets or symbol names.
"""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

LIBS={"libunity.so":"unity","libil2cpp.so":"il2cpp","libmain.so":"unity_bootstrap",
      "libc++_shared.so":"cxx","libvulkan.so":"vulkan_loader",
      "libvulkan_lvp.so":"lavapipe","vulkan.lvp.so":"lavapipe","libvulkan_swiftshader.so":"swiftshader",
      "libVkLayer_GT_fire34_draw.so":"observer","libc.so":"libc","libart.so":"art",
      "libandroid_runtime.so":"android_runtime","libEGL.so":"egl","libGLESv2.so":"gles",
      "libnativewindow.so":"native_window","libgui.so":"android_gui","libLLVM.so":"llvm"}
SYMBOLS={"pthread_mutex_lock":"mutex_lock","pthread_mutex_unlock":"mutex_unlock",
         "pthread_rwlock_wrlock":"rwlock","pthread_rwlock_rdlock":"rwlock",
         "free":"allocator_free","malloc":"allocator_allocate","realloc":"allocator_allocate",
         "memcpy":"memory_copy","memmove":"memory_copy","memset":"memory_set","strlen":"string_read",
         "abort":"abort","close":"file_close","dlclose":"dynamic_unload"}
HEADER=re.compile(r"\bpid:\s*(\d+),\s*tid:\s*\d+,\s*name:\s*(.*?)\s*>>>\s*([^<]+?)\s*<<<")
FRAME=re.compile(r"(?m)#(\d{2})\s+pc\s+[0-9a-fA-F]+\s+(\S+)([^\n]*)")
ID=re.compile(r"\bBuildId:\s*([0-9a-fA-F]{8,128})\b")
OFFSET=re.compile(r"\(offset\s+0x([0-9a-fA-F]{1,16})\)")
STORED_APK=re.compile(r"(?:^|/)base\.apk$")
MAX_LIB=128*1024*1024

def apk_index(apk):
    offsets={}; ids={}; counts=0
    with zipfile.ZipFile(apk) as z, apk.open("rb") as stream, tempfile.TemporaryDirectory() as tmp:
        for info in z.infolist():
            m=re.fullmatch(r"lib/x86_64/([^/]+\.so)",info.filename)
            if not m or m[1] not in LIBS:continue
            assert 0<info.file_size<=MAX_LIB
            label=LIBS[m[1]];counts+=1
            if info.compress_type==zipfile.ZIP_STORED:
                stream.seek(info.header_offset)
                h=stream.read(30)
                assert len(h)==30 and h[:4]==b"PK\x03\x04"
                n,x=struct.unpack_from("<HH",h,26)
                off=info.header_offset+30+n+x
                assert stream.read(n)==info.filename.encode()
                offsets.setdefault(off,set()).add(label)
            p=Path(tmp)/m[1]
            p.write_bytes(z.read(info))
            r=subprocess.run(["readelf","-n",str(p)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20,check=False)
            if r.returncode==0 and len(r.stdout)<=1024*1024:
                for bid in re.findall(rb"Build ID:\s*([0-9a-fA-F]{8,128})\b",r.stdout):
                    ids.setdefault(bid.decode().lower(),set()).add(label)
            p.unlink()
    return offsets,ids,counts

def module(path,tail,offsets,ids):
    # Explicit APK member names and exact local ZIP data offsets only.
    # Do not guess from an arbitrary offset range or an unknown build ID.
    basename=path.rsplit("/",1)[-1].rsplit("!",1)[-1]
    direct=LIBS.get(basename)
    if not direct and re.fullmatch(r"libLLVM[-.][0-9.]+\.so",basename):direct="llvm"
    embedded=bool(STORED_APK.search(path) or ".apk!" in path)
    if not embedded:
        return direct or "other","direct_name" if direct else "unclassified"
    evidence=[]
    if direct:evidence.append((direct,"apk_member_name"))
    m=OFFSET.search(tail)
    if m:
        labels=offsets.get(int(m[1],16),set())
        if len(labels)==1:evidence.append((next(iter(labels)),"apk_exact_zip_offset"))
    m=ID.search(tail)
    if m:
        labels=ids.get(m[1].lower(),set())
        if len(labels)==1:evidence.append((next(iter(labels)),"apk_build_id"))
    if not evidence:return "other","apk_unresolved"
    if len({v for v,_ in evidence})!=1:return "other","apk_conflicting_identity"
    return evidence[-1]

def census(s,pid,pkg,offsets,ids):
    headers=list(HEADER.finditer(s));records=[]
    for i,h in enumerate(headers):
        if h[1]!=pid or h[3].strip()!=pkg:continue
        block=s[h.end():headers[i+1].start() if i+1<len(headers) else len(s)]
        sm=re.search(r"\bsignal\s+(\d{1,2})\s*\(",block)
        code=re.search(r"\bcode\s+[-+]?\d+\s+\((SEGV_MAPERR|SEGV_ACCERR|SI_USER|SI_TKILL|BUS_ADRALN|BUS_ADRERR)\)",block)
        thread=h[2].strip()
        frames=[]
        for m in FRAME.finditer(block):
            j=int(m[1])
            if j>=16:continue
            label,proof=module(m[2],m[3],offsets,ids)
            # Only a fixed set of common libc operation classes may escape.
            operation="unknown"
            if label=="libc":
                for sym,kind in SYMBOLS.items():
                    if re.search(r"\("+re.escape(sym)+r"(?:\+\d+)?\)",m[3]):operation=kind;break
            row=dict(index=j,module=label,identity_evidence=proof,libc_operation_class=operation)
            if row not in frames:frames.append(row)
        records.append(dict(signal=int(sm[1]) if sm and 1<=int(sm[1])<=64 else None,
                            signal_code_class=code[1] if code else "unknown",
                            thread_class="unity_main" if thread=="UnityMain" else "unity_gfx" if thread.startswith("UnityGfx") else "main" if thread=="main" else "other",
                            frames=sorted(frames,key=lambda f:f["index"])[:16]))
    return records[:4],len(records)

class Controls(unittest.TestCase):
    def test_members(self):
        self.assertEqual(module("/a/base.apk!lib/x86_64/libunity.so","",{},{}),("unity","apk_member_name"))
        self.assertEqual(module("/a/base.apk!libil2cpp.so","",{},{}),("il2cpp","apk_member_name"))
    def test_offset(self):
        self.assertEqual(module("/a/base.apk"," (offset 0x1000)",{4096:{"unity"}},{}),("unity","apk_exact_zip_offset"))
        self.assertEqual(module("/a/base.apk"," (offset 0x1001)",{4096:{"unity"}},{}),("other","apk_unresolved"))
    def test_id(self):
        self.assertEqual(module("/a/base.apk"," (BuildId: aabbccdd)",{},{"aabbccdd":{"il2cpp"}}),("il2cpp","apk_build_id"))
    def test_conflict(self):
        self.assertEqual(module("/a/base.apk"," (offset 0x1000) (BuildId: aabbccdd)",{4096:{"unity"}},{"aabbccdd":{"il2cpp"}}),("other","apk_conflicting_identity"))
    def test_pid_package_and_no_leak(self):
        s="pid: 42, tid: 44, name: UnityMain >>> example.app <<<\nsignal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x123456\n#00 pc abcdef /private/libc.so (pthread_mutex_lock+4)\n#01 pc feed /private/base.apk (offset 0x1000) (BuildId: aabbccdd)\npid: 43, tid: 45, name: main >>> example.app <<<\n#00 pc 123 /private/libart.so\n"
        q,n=census(s,"42","example.app",{4096:{"unity"}},{"aabbccdd":{"unity"}})
        self.assertEqual(n,1)
        self.assertEqual(q[0]["frames"][0]["libc_operation_class"],"mutex_lock")
        self.assertEqual(q[0]["frames"][1]["module"],"unity")
        self.assertEqual(q[0]["signal_code_class"],"SEGV_MAPERR")
        self.assertEqual(census(s,"42","wrong.app",{},{}),([],0))
        for token in ("private","abcdef","aabbccdd","0x123456","0x1000","pthread_mutex_lock"):
            self.assertNotIn(token,json.dumps(q))
    def test_ambiguous(self):
        self.assertEqual(module("/a/base.apk"," (BuildId: aabbccdd)",{},{"aabbccdd":{"unity","il2cpp"}}),("other","apk_unresolved"))

def stage(out):
    p=Path("tools/white_mesh_batch/wm01_android_lifecycle_nodraw_transport.sh")
    raw=p.read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="849f85445f1d51fee76f20ebae80f2116d08bda9"
    s=raw.decode()
    start='    python3 - "$priv/$mode-crash.log" "$pid" "$pkg" "$mode" "$priv/$mode-crash-matched" <<\'PY\'\n'
    i=s.index(start);j=s.index("\nPY\n  else\n",i)
    s=s[:i]+'''    python3 -B -m tools.white_mesh_batch.wm01_native_crash_identity census "$apk" "$priv/$mode-crash.log" "$pid" "$pkg" "$mode" "$priv/$mode-crash-matched" "$priv/crash-identity-safe.json"'''+s[j+len("\nPY"):]
    out.write_text(s)
    print("WM01_CRASH_IDENTITY_STAGE=PASS exact_no_draw_transport=true")

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("stage");a.add_argument("out",type=Path)
    a=sub.add_parser("census")
    a.add_argument("apk",type=Path);a.add_argument("crash",type=Path)
    a.add_argument("pid");a.add_argument("pkg");a.add_argument("mode",choices=("baseline","observed"))
    a.add_argument("matched",type=Path);a.add_argument("out",type=Path)
    q=p.parse_args()
    if q.cmd=="stage":stage(q.out);return
    assert q.pkg=="org.raft.qa.wm01native" and q.pid.isdecimal()
    assert q.crash.stat().st_size<=4*1024*1024
    offsets,ids,libs=apk_index(q.apk)
    records,n=census(q.crash.read_text(errors="replace"),q.pid,q.pkg,offsets,ids)
    if n:q.matched.touch()
    result=dict(mode=q.mode,matched_process_records=n,records=records,apk_native_libraries_indexed=libs,
                unique_apk_build_id_count=sum(len(x)==1 for x in ids.values()),
                unique_apk_data_offset_count=sum(len(x)==1 for x in offsets.values()),
                causal_attribution=False,original_assets_loaded=False,game_runtime=False,XAPK=False)
    q.out.write_text(json.dumps(result,sort_keys=True)+"\n")
    print("WM01_NATIVE_CRASH_IDENTITY "+json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
