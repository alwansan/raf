"""Stage the exact previously successful Android observer/reflection packages privately.

Reuse the signed-index SHA256 and package-identity admission proven by the
authored host Vulkan canary. No global package installs or loader changes.
"""
import argparse
import json
import os
import shlex
import subprocess
from pathlib import Path

from .wm01_specialization_private_vulkan_packages import fetch, need

PACKAGES = {
    "libvulkan-dev": "1.3.275.0-1build1",
    "spirv-tools": "2025.1~rc1-1~ubuntu0.24.04.2",
    "glslang-tools": "15.1.0-2~ubuntu0.24.04.2",
    "libvkd3d-shader1": "1.2-15build1",
    "vkd3d-compiler": "1.2-15build1",
    "spirv-cross": "2021.01.15+1.3.239.0-1build1",
}
TOOLS = ("spirv-val", "spirv-dis", "spirv-as", "spirv-opt",
         "glslangValidator", "vkd3d-compiler", "spirv-cross")


def setup(root, out):
    root = root.resolve()
    need(root.is_dir() and (root / "ubuntu-apt" / "ubuntu.sources").is_file())
    sysroot = root / "sysroot"
    sysroot.mkdir(mode=0o700)
    rows = [fetch(name, version, root, sysroot)
            for name, version in PACKAGES.items()]
    headers = sysroot / "usr/include/vulkan"
    need((headers / "vulkan.h").is_file() and
         (headers / "vulkan_core.h").is_file() and
         (headers / "vk_layer.h").is_file())
    libs = sysroot / "usr/lib/x86_64-linux-gnu"
    bins = sysroot / "usr/bin"
    wrappers = root / "bin"
    wrappers.mkdir(mode=0o700)
    env = dict(os.environ, LD_LIBRARY_PATH=str(libs))
    for name in TOOLS:
        binary = bins / name
        need(binary.is_file() and os.access(binary, os.X_OK) and
             binary.resolve().is_relative_to(sysroot))
        info = subprocess.check_output(["ldd", str(binary)], env=env,
                                       text=True, timeout=20)
        need("not found" not in info)
        if name == "vkd3d-compiler":
            matches = [line for line in info.splitlines()
                       if "libvkd3d-shader.so.1 =>" in line]
            need(len(matches) == 1 and str(libs) + "/" in matches[0])
        # Keep the private library path scoped to this tool, never the guest.
        wrapper = wrappers / name
        wrapper.write_text("#!/bin/sh\nexport LD_LIBRARY_PATH=" +
                           shlex.quote(str(libs)) + "\nexec " +
                           shlex.quote(str(binary)) + ' "$@"\n')
        wrapper.chmod(0o700)
        print("WM01_PRIVATE_REFLECTION_TOOL=PASS name=" + name, flush=True)
    with open(os.environ["GITHUB_ENV"], "a") as f:
        f.write(f"WM01_PRIVATE_REFLECTION_HEADERS={headers}\n")
    with open(os.environ["GITHUB_PATH"], "a") as f:
        f.write(str(wrappers) + "\n")
    receipt = dict(status="PREPARED_WM01_PRIVATE_REFLECTION_TOOLCHAIN",
                   packages=rows, tools=list(TOOLS), headers_verified=True,
                   dependencies_resolved=True, global_install=False,
                   global_loader_override=False, actual_guest=False,
                   original_payload_exported=False)
    out.write_text(json.dumps(receipt, sort_keys=True) + "\n")
    print("WM01_PRIVATE_REFLECTION_SETUP " +
          json.dumps(receipt, sort_keys=True), flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    setup(a.root, a.out)


if __name__ == "__main__":
    main()
