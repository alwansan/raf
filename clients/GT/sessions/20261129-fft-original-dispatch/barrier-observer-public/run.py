#!/usr/bin/env python3
"""Public fixture for the pinned FFT barrier observer. No project imports or game data."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

SOURCE = {
    'tools/gt_fft_live_module/layer.cpp': '5b32b111a265a976a7e63488382a64681f2cd92e',
    'tools/gt_fft_unity_native_half/audit.py': '3b81acea0295b1d70699e54f0f7f77e8d0f50518',
    'tools/gt_fft_live_module/VkLayer_GT_fft_capture.json': '54417b2570c217b7c4eb873f7411f36dc2f37f05',
}
CHECKS = ('initial_absent','memory_only_absent','undefined_not_admitted','device_proc_positive',
          'other_image_absent','other_command_absent','loader_symbol_latest','nonzero_mip_absent',
          'second_image_positive','first_image_retained','second_command_positive',
          'first_command_retained','rebegin_clears_evidence','rebegin_isolated','clean_teardown')


def blob(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def preflight(icd):
    if not shutil.which('g++'):
        return 'compiler_unavailable'
    r = subprocess.run(['g++','-x','c++','-fsyntax-only','-'],input=b'#include <vulkan/vulkan.h>\n#include <vulkan/vk_layer.h>\n',capture_output=True,timeout=15)
    if r.returncode:
        return 'vulkan_headers_unavailable'
    if not icd or not icd.is_file() or not icd.name.startswith('lvp_icd') or icd.suffix != '.json':
        return 'lavapipe_icd_unavailable'
    return 'ready'


def exact_source(repo):
    raw = {}
    for name, sha in SOURCE.items():
        data = (repo/name).read_bytes()
        need(blob(data)==sha,'historical_source_blob_drift')
        raw[name] = data
    return raw


def generate(raw):
    source = raw['tools/gt_fft_live_module/layer.cpp'].decode('utf-8')
    audit = ast.parse(raw['tools/gt_fft_unity_native_half/audit.py'].decode('utf-8'))
    funcs = [n for n in audit.body if isinstance(n,ast.FunctionDef) and n.name in ('barrier_layer','layer')]
    need([n.name for n in funcs]==['barrier_layer','layer'],'generator_functions')
    ns = {'need':need}
    exec(compile(ast.Module(body=funcs,type_ignores=[]),'pinned_generator','exec'),ns)
    return ns['layer'](source)


def classify(stdout, code):
    rows = stdout.splitlines()
    passed = tuple(x[6:] for x in rows if x.startswith('CHECK '))
    if passed != CHECKS[:len(passed)]:
        return 'FAIL_UNEXPECTED_OBSERVATIONS',0
    if code != 0:
        return ('INCONCLUSIVE_TEARDOWN' if passed == CHECKS[:-1] else 'INCONCLUSIVE_EXECUTION'),len(passed)
    if passed != CHECKS or rows != ['CHECK '+x for x in CHECKS]+['PASS 15']:
        return 'FAIL_INCOMPLETE_OBSERVATIONS',len(passed)
    return 'PASS_AUTHORED_RECORDED_BARRIERS',len(passed)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--icd',type=Path)
    p.add_argument('--preflight-only',action='store_true')
    a = p.parse_args()
    result = dict(status='INCONCLUSIVE',checks=0,unity=False,original_source=False,queue_submission=False,water_repair=False,XAPK=False)
    try:
        readiness = preflight(a.icd)
        result['preflight'] = readiness
        if readiness != 'ready' or a.preflight_only:
            result['status'] = 'PREFLIGHT_READY' if readiness == 'ready' else 'BLOCKED_ENVIRONMENT'
            print(json.dumps(result,sort_keys=True))
            return 0 if readiness=='ready' else 2
        raw = exact_source(a.repo)
        with tempfile.TemporaryDirectory(prefix='gt-authored-fft-barrier-') as td:
            root = Path(td)
            generated = generate(raw)
            layer = root/'libGTfftCapture.so'
            (root/'layer.cpp').write_text(generated,encoding='utf-8')
            manifest = json.loads(raw['tools/gt_fft_live_module/VkLayer_GT_fft_capture.json'])
            manifest['layer']['library_path'] = str(layer)
            (root/'VkLayer_GT_fft_capture.json').write_text(json.dumps(manifest),encoding='utf-8')
            result['historical_blobs_verified'] = len(raw)
            result['generated_layer_git_blob'] = blob(generated.encode('utf-8'))
            for label, cmd in (
                ('layer_compile',['g++','-std=c++17','-O2','-fPIC','-fvisibility=hidden','-shared','-pthread',str(root/'layer.cpp'),'-o',str(layer)]),
                ('probe_compile',['g++','-std=c++17','-O2',str(Path(__file__).with_name('probe.cpp')),'-o',str(root/'probe'),'-lvulkan','-ldl']),
            ):
                proc = subprocess.run(cmd,capture_output=True,timeout=90)
                if proc.returncode:
                    result['status'] = 'BLOCKED_'+label.upper()
                    print(json.dumps(result,sort_keys=True)); return 2
            env = dict(os.environ)
            for key in ('GT_FFT_CAPTURE_DIR','GT_FFT_FEATURE_DIR','VK_INSTANCE_LAYERS','VK_ADD_LAYER_PATH','VK_ADD_DRIVER_FILES','VK_LOADER_LAYERS_ENABLE','VK_LOADER_LAYERS_DISABLE','VK_LOADER_LAYERS_ALLOW'):
                env.pop(key,None)
            env.update(VK_LAYER_PATH=str(root),VK_DRIVER_FILES=str(a.icd.resolve()),VK_ICD_FILENAMES=str(a.icd.resolve()))
            proc = subprocess.run([str(root/'probe'),str(layer)],env=env,capture_output=True,text=True,timeout=60)
            result['status'],result['checks'] = classify(proc.stdout,proc.returncode)
            result['process_exit_zero'] = proc.returncode==0
            result['clean_teardown'] = result['status']=='PASS_AUTHORED_RECORDED_BARRIERS'
            # No raw stdout/stderr, native handles or paths are published.
    except (OSError,ValueError,subprocess.TimeoutExpired,UnicodeError):
        result['status']='BLOCKED_SOURCE_BUILD_OR_EXECUTION'
    print(json.dumps(result,sort_keys=True))
    return 0 if result['status']=='PASS_AUTHORED_RECORDED_BARRIERS' else 2


if __name__=='__main__':
    raise SystemExit(main())
