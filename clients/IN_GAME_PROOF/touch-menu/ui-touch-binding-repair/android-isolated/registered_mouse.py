"""Third, independent Android mouse case after the two stock fixture trials."""
from traffic_driver import (adb, pid, focus, PKG, RUN, installed, baseline,
                            parse, classify, scope_proof, publish)
import json, os, time
from pathlib import Path

def main():
    temp = Path(os.environ['RUNNER_TEMP'])
    root = temp/'touch-safe'
    run = os.environ['WM01_LAYOUT_RUN_ID']
    assert RUN.fullmatch(run) and os.environ['ANDROID_SERIAL']=='emulator-5554'
    assert adb('shell','getprop','ro.kernel.qemu').strip()=='1'
    previous = json.loads((root/'binding-comparison.json').read_text())
    assert previous['run_id']==run and previous['touch_case_pass'] and previous['same_installed_bytes'] and previous['distinct_processes']
    assert installed(PKG,Path('proof-native-private/builds/TouchFixture.apk'),
                     temp/'mouse-installed.apk')==previous['apk_sha256']
    adb('shell','am','force-stop',PKG)
    assert adb('shell','pm','clear',PKG).strip()=='Success' and pid() is None
    adb('root')
    try:
        adb('wait-for-device',timeout=35)
        assert adb('shell','id','-u').strip()=='0'
        adb('push',str(temp/'raft-mouse'),'/data/local/tmp/raft-mouse')
        adb('shell','chmod','755','/data/local/tmp/raft-mouse')
        adb('logcat','-c')
        adb('shell','am','start','-W','-a','android.intent.action.MAIN',
            '-c','android.intent.category.LAUNCHER','-p',PKG,timeout=45)
        end=time.monotonic()+110
        live=None
        while time.monotonic()<end:
            time.sleep(1)
            current=pid()
            if not current or not focus():continue
            if live is None:live=current
            assert live==current
            logs=adb('logcat','-d','-v','threadtime')
            q=parse(logs,run,live)
            if baseline(q) and scope_proof(logs,run,live)['scope_admitted']:
                before=q['samples'][-1]
                break
        else:raise RuntimeError('registered_mouse_not_ready')
        assert pid()==live and focus()
        from held_mouse import registered_mouse
        with registered_mouse(adb):
            time.sleep(5)
            assert pid()==live and focus()
            logs=adb('logcat','-d','-v','threadtime')
            report=classify(parse(logs,run,live),before,'mouse')
        report.update(run_id=run,registered_mouse=True,synthetic_source=True,
                      scope_admitted=scope_proof(logs,run,live)['scope_admitted'])
        report['case_pass']=all(report[k] for k in ('scope_admitted','observation_admitted',
            'same_device_positive','other_source_click_absent','ui_effect_observed'))
        publish(report,root/'registered-mouse.json','RAFT_REGISTERED_MOUSE')
        if not report['case_pass']:raise RuntimeError('registered_mouse_not_observed')
    finally:
        adb('unroot')
        adb('wait-for-device',timeout=35)
        assert adb('shell','id','-u').strip()=='2000'

if __name__=='__main__':
    main()
