#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
[[ $(uname -m) == x86_64 ]]
mkdir -p evidence
tmp=$(mktemp -d)
phase=setup
cleanup(){ rc=$?; echo "BCTR_HOST_EXIT phase=$phase rc=$rc"; rm -rf "$tmp"; }
trap cleanup EXIT
phase=dependencies
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends libvulkan-dev mesa-vulkan-drivers glslang-tools spirv-tools
dpkg-query -W libvulkan-dev mesa-vulkan-drivers glslang-tools spirv-tools | tee evidence/host-packages.txt
cc --version > evidence/host-compiler.txt
glslangValidator --version > evidence/host-glslang.txt
spirv-val --version > evidence/host-spirv-tools.txt
mapfile -t manifests < <(find /usr/share/vulkan/icd.d -maxdepth 1 -type f -name 'lvp_icd*.json' | sort)
[[ ${#manifests[@]} == 1 ]]
export VK_DRIVER_FILES="${manifests[0]}" VK_ICD_FILENAMES="${manifests[0]}"
sha256sum "$VK_DRIVER_FILES" | tee evidence/host-icd-sha256.txt
cat "$VK_DRIVER_FILES" > evidence/host-icd.json
phase=source-verification
sha256sum -c <<'SUM'
d02d9e0b242404d1dad87c7187a4fb589f8cbddc74d5f2a1ce7a88850cbef046  qa/vulkan_bc_transfer.c
5e0b9ed7ee3d46e7a6b1eda5a3fd4c4ec0ced24672cae3545c3772d40126b71e  qa/vulkan_bc_probe.comp
SUM
phase=compile
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/bc.spv" qa/vulkan_bc_probe.comp
spirv-val --target-env vulkan1.0 "$tmp/bc.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); data=(p/"bc.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
w=struct.unpack("<"+"I"*(len(data)//4),data)
assert w[0]==0x07230203
(p/"vulkan_bc_transfer_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t bc_sample[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum qa/vulkan_bc_probe.comp "$tmp/bc.spv" "$tmp/vulkan_bc_transfer_spirv.h" | tee evidence/bctr-shaders.txt
spv=$(sha256sum "$tmp/bc.spv" | cut -d ' ' -f1)
header=$(sha256sum "$tmp/vulkan_bc_transfer_spirv.h" | cut -d ' ' -f1)
printf 'BCTR_HOST_SPIRV sha256=%s identical_android=%s\n' "$spv" "$([[ "$spv" == df3d1034aa5b744f4a193a4642cd30260aa5173389658d2fd40b64255167bb55 ]] && echo 1 || echo 0)" | tee evidence/host-shader-comparison.txt
printf 'BCTR_HOST_HEADER sha256=%s identical_android=%s\n' "$header" "$([[ "$header" == 92803880361459c43597e552aeae902ff475c71a240b60719c8fe2648fc034c8 ]] && echo 1 || echo 0)" | tee -a evidence/host-shader-comparison.txt
cc -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/vulkan_bc_transfer.c -lvulkan -o "$tmp/bctr-host"
readelf -h "$tmp/bctr-host" | tee evidence/host-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/host-elf.txt
ldd "$tmp/bctr-host" | tee evidence/host-ldd.txt
grep -Fq libvulkan.so evidence/host-ldd.txt
sha256sum "$tmp/bctr-host" | tee evidence/host-executable-sha256.txt
phase=host-runtime
set +e
timeout -k 5s 120s "$tmp/bctr-host" 2>&1 | tee evidence/bctr-runtime.txt
statuses=("${PIPESTATUS[@]}")
set -e
[[ "${statuses[1]}" == 0 ]]
export BCTR_HOST_RC="${statuses[0]}"
phase=diagnostic-validation
python3 - <<'PY'
from pathlib import Path
import re,os
lines=Path("evidence/bctr-runtime.txt").read_text().splitlines()
assert sum(x.startswith("BCTR_BACKEND device=llvmpipe") for x in lines)==1,"Expected Mesa lavapipe software backend"
def exact(s):
    assert lines.count(s)==1,s
def unique(p):
    ms=[m for x in lines if (m:=re.fullmatch(p,x))]
    assert len(ms)==1,p
    return ms[0]
bc=int(unique(r"BCTR_FEATURE textureCompressionBC=([01])")[1])
def expected(f,i):
    x,y=i%4,i//4
    if f=="BC1_ALPHA":return [(0,0,0,255),(255,0,0,255),(0,0,0,0),(255,0,0,255)][x]
    return (0 if x%2 else 255,255 if x%2 else 0,0,255 if f=="BC1_OPAQUE" else (64 if y%2 else 192))
literal={"BC1_ALPHA":bytes([0,0,0,248,116,116,116,116]),"BC1_OPAQUE":bytes([0,248,224,7,68,68,68,68]),"BC3_ALPHA":bytes([192,64,0,144,36,0,144,36,0,248,224,7,68,68,68,68])}
passed=failed=unsupported=byte_rows=pixel_rows=0
for fmt,fs in [("RGBA8",tuple(literal)),("BC1_RGBA",("BC1_ALPHA","BC1_OPAQUE")),("BC3",("BC3_ALPHA",))]:
    for route in ("split","roundtrip"):
        m=unique(rf"BCTR_CAP format={fmt} route={route} feature=([01]) sampled=([01]) dst=([01]) src=([01]) query=(0|-11) extent=([01]) admitted=([01])")
        f,s,d,t,r,e,a=map(int,m.groups())
        assert f==(1 if fmt=="RGBA8" else bc) and (r==0 or e==0)
        assert a==int(f and s and d and e and r==0 and (route=="split" or t))
        if not a:
            assert fmt!="RGBA8"
            exact(f"BCTR_UNSUPPORTED format={fmt} route={route}")
            unsupported+=1
            continue
        for fix in fs:
            bad=zero=0
            for i in range(16):
                got=tuple(map(int,unique(rf"BCTR_PIXEL format={fmt} fixture={fix} route={route} index={i} got=(\d+),(\d+),(\d+),(\d+)").groups()))
                bad+=got!=expected(fix,i);zero+=got==(0,0,0,0);pixel_rows+=1
            m=unique(rf"BCTR_SAMPLE format={fmt} fixture={fix} route={route} pixels=16 bad={bad} zeros={zero} guard_bad=(\d+)")
            g=int(m[1]);assert 0<=g<=4
            mismatch=bool(bad or g)
            if route=="roundtrip":
                data=bytes(n for i in range(16) for n in expected(fix,i)) if fmt=="RGBA8" else literal[fix]
                m=unique(rf"BCTR_BYTES format={fmt} fixture={fix} length={len(data)} bad=(\d+) guard_bad=(\d+) sent=([0-9a-f]+) got=([0-9a-f]+)")
                n,g,sent,got=m.groups();assert bytes.fromhex(sent)==data and len(got)==2*len(data)
                assert int(n)==sum(x!=y for x,y in zip(data,bytes.fromhex(got))) and 0<=int(g)<=16
                mismatch|=bool(int(n) or int(g));byte_rows+=1
            exact(f"BCTR_ROUTE format={fmt} fixture={fix} route={route} result={'MISMATCH' if mismatch else 'PASS'}")
            passed+=not mismatch;failed+=mismatch
assert sum(x.startswith("BCTR_PIXEL ") for x in lines)==pixel_rows
assert sum(x.startswith("BCTR_BYTES ") for x in lines)==byte_rows
assert sum(x.startswith("BCTR_SAMPLE ") for x in lines)==passed+failed
assert sum(x.startswith("BCTR_ROUTE ") for x in lines)==passed+failed
assert sum(x.startswith("BCTR_CAP ") for x in lines)==6
assert sum(x.startswith("BCTR_UNSUPPORTED ") for x in lines)==unsupported
exact(f"BCTR_COMPLETE passed={passed} mismatched={failed} unsupported_format_routes={unsupported}")
assert int(os.environ["BCTR_HOST_RC"])==int(failed!=0)
print(f"BCTR_DIAGNOSTIC_COMPLETE passed={passed} mismatched={failed} unsupported_format_routes={unsupported}")
assert failed==0,"An admitted transfer or sample route mismatched"
print(f"BCTR_HOST_PASS host=x86_64 backend=lavapipe android=false game=false complete_bc={int(unsupported==0)}")
PY
phase=passed
