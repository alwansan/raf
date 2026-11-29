#!/usr/bin/env python3
"""Verify exact build-112 APK installation and OBB bytes in a disposable guest.
No app launch, privileged guest access, permission workaround or artifact upload.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import zipfile
import old_obb_audit as audit

PACKAGE = "com.alwansan.raft.androidtest"
APK = "Raft-Android-Test.apk"
APK_SIZE = 675178937
APK_SHA = "bcd1afd47ec5b482edb57c425639225bf3abc8afcda3b06d2b19178eb706e7a8"
CERT_SHA = "79544c628cd363019e282a5b8e11f3c7c6a13bc9f7581f5419d922f5ce7668d4"
GUEST_DIR = "/sdcard/Android/obb/" + PACKAGE
GUEST_FILE = GUEST_DIR + "/" + audit.OBB


def output(*args, timeout=120):
    return subprocess.check_output(args, text=True, timeout=timeout).replace("\r", "").strip()


def adb(*args, timeout=120):
    return output("adb", *args, timeout=timeout)


def admission(obb):
    audit.require(os.environ.get("ANDROID_SERIAL") == "emulator-5554", "Unexpected ADB target")
    audit.require(adb("get-state") == "device", "ADB target unavailable")
    audit.require(adb("shell", "getprop", "sys.boot_completed") == "1", "Guest not booted")
    audit.require(adb("shell", "getprop", "ro.product.cpu.abi") == "x86_64", "Wrong guest ABI")
    audit.require(adb("shell", "getprop", "ro.build.version.sdk") == "35", "Wrong guest API")
    audit.require("arm64-v8a" in adb("shell", "getprop", "ro.product.cpu.abilist").split(","),
                  "Guest lacks advertised ARM64 translation")
    print("GUEST_ENVIRONMENT host=x86_64 guest=x86_64 api=35 native_bridge="
          + adb("shell", "getprop", "ro.dalvik.vm.native.bridge"), flush=True)
    # A clean emulator and standard shell, never use adb root or modify permissions.
    audit.require(PACKAGE not in adb("shell", "pm", "list", "packages", PACKAGE).splitlines()
                  and ("package:" + PACKAGE) not in adb("shell", "pm", "list", "packages", PACKAGE).splitlines(),
                  "Package already present in supposedly clean guest")
    audit.require(shutil.disk_usage(obb.parent).free >= 4 * 1024**3,
                  "Insufficient host disk after OBB assembly")
    df = adb("shell", "df", "-k", "/sdcard")
    print("GUEST_STORAGE_BEFORE\n" + df, flush=True)
    available_kib = int(df.splitlines()[-1].split()[3])
    audit.require(available_kib * 1024 >= audit.TOTAL + 2 * APK_SIZE + 512 * 1024**2,
                  "Insufficient shared guest storage before installation")

    # Download only the same pinned APK, validate exact bytes and certificate again
    # in this job. Earlier independent APK admission is not a substitute.
    apk = obb.parent / APK
    subprocess.run(["gh", "release", "download", audit.TAG, "--repo", audit.REPO,
                    "--dir", str(obb.parent), "--pattern", APK], check=True, timeout=600)
    audit.verify(apk, APK_SIZE, APK_SHA)
    bt = Path(os.environ["ANDROID_SDK_ROOT"]) / "build-tools" / "35.0.0"
    sig = output(str(bt / "apksigner"), "verify", "--verbose", "--print-certs", str(apk))
    audit.require(re.search(r"^Verified using v1 scheme .*: true$", sig, re.M)
                  and re.search(r"^Verified using v2 scheme .*: true$", sig, re.M),
                  "Expected v1/v2 signatures absent")
    certs = re.findall(r"^Signer #\d+ certificate SHA-256 digest: ([a-f0-9]{64})$", sig, re.M)
    audit.require(certs == [CERT_SHA], "APK signer mismatch")
    badging = output(str(bt / "aapt2"), "dump", "badging", str(apk))
    audit.require(re.search(r"^package: name='com\.alwansan\.raft\.androidtest' versionCode='112' ", badging, re.M),
                  "APK package/version mismatch")
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        audit.require(len(names) == len(set(names)), "Duplicate APK ZIP entries")
        libs = [n for n in names if n.startswith("lib/") and n.endswith(".so")]
        audit.require(all(n.startswith("lib/arm64-v8a/") and len(n.split("/")) == 3 for n in libs)
                      and {"lib/arm64-v8a/libunity.so", "lib/arm64-v8a/libil2cpp.so"}.issubset(libs),
                      "APK native inventory mismatch")
        for name in libs:
            with z.open(name) as f:
                h = f.read(20)
            audit.require(h[:6] == b"\x7fELF\x02\x01" and len(h) == 20
                          and int.from_bytes(h[18:20], "little") == 183, "ELF ABI mismatch")
    print(f"APK_REVERIFIED build=112 bytes={APK_SIZE} sha256={APK_SHA} signer_sha256={CERT_SHA} elf_count={len(libs)}", flush=True)
    # Only now, after OBB and APK admission, install the unchanged package.
    install = adb("install", "--abi", "arm64-v8a", str(apk), timeout=600)
    print(install, flush=True)
    audit.require("Success" in install.splitlines(), "Install failed")
    pm_path = adb("shell", "pm", "path", PACKAGE)
    audit.require(pm_path.startswith("package:") and pm_path.endswith("/base.apk")
                  and len(pm_path.splitlines()) == 1, "Installed APK path mismatch")
    dump = adb("shell", "dumpsys", "package", PACKAGE)
    audit.require(re.search(r"\bversionCode=112\b", dump)
                  and re.search(r"\bprimaryCpuAbi=arm64-v8a\b", dump),
                  "Installed package identity or ABI mismatch")
    print("APK_INSTALL_IDENTITY_PASS version_code=112 primaryCpuAbi=arm64-v8a launched=false", flush=True)
    apk.unlink()
    df = adb("shell", "df", "-k", "/sdcard")
    print("GUEST_STORAGE_AFTER_INSTALL\n" + df, flush=True)
    audit.require(int(df.splitlines()[-1].split()[3]) * 1024 >= audit.TOTAL + 128 * 1024**2,
                  "Insufficient guest storage for OBB")
    # Standard Android expansion path. If the normal ADB shell is denied, fail
    # visibly; do not grant extra permissions or use a workaround.
    adb("shell", "mkdir", "-p", GUEST_DIR)
    audit.require(adb("shell", "test", "-e", GUEST_FILE, ";", "echo", "$?") == "1",
                  "Unexpected existing OBB or shell query failure")
    print(adb("push", str(obb), GUEST_FILE, timeout=900), flush=True)
    size = adb("shell", "stat", "-c", "%s", GUEST_FILE)
    audit.require(size == str(audit.TOTAL), "Guest OBB length mismatch")
    digest = adb("shell", "sha256sum", GUEST_FILE, timeout=600).split()
    audit.require(len(digest) == 2 and digest[0] == audit.DIGEST
                  and digest[1] == GUEST_FILE, "Guest OBB digest/path mismatch")
    # The shell's path/hash evidence is not an app-process file-open observation.
    resolved = adb("shell", "readlink", "-f", GUEST_FILE)
    audit.require(resolved.endswith("/Android/obb/" + PACKAGE + "/" + audit.OBB),
                  "Guest canonical path mismatch")
    print(f"GUEST_OBB_SHELL_READ_PASS path={GUEST_FILE} resolved={resolved} bytes={size} sha256={digest[0]}", flush=True)
    print("HISTORICAL_GUEST_OBB_ADMISSION_PASS build=112 installed=true "
          "host_obb_verified=true guest_obb_shell_verified=true "
          "app_obb_open_verified=false unity_loaded=false gameplay_verified=false "
          "launch_requested=false xapk_downloaded=false", flush=True)


if __name__ == "__main__":
    audit.actual(consumer=admission)
