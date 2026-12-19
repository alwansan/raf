import os,sys,re,time,importlib.util
from pathlib import Path
root=Path(os.environ['GITHUB_WORKSPACE'])
def load(name,path):
    sys.path.insert(0,str(path))
    spec=importlib.util.spec_from_file_location(name,path/'drive.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
touch=load('touch',root/'native/qa/native-touch')
pad=load('pad',Path(__file__).resolve().parents[1]/'pad-menu')
pkg='org.raftqa.pad'
assert not touch.focused() and not pad.focused()
touch.PACKAGE=pad.PKG=pkg
adb=touch.adb
pid=adb('shell','pidof',pkg)
assert pid.isdigit()
def wait(label):
    for _ in range(30):
        log=adb('logcat','-d','--pid='+pid,'-v','raw','SMOKE:I','*:S')
        found=re.search('^'+label+r'(?: (\d+) (\d+))?$',log,re.M)
        if found: return [int(n) for n in found.groups() if n]
        time.sleep(.25)
    raise RuntimeError(label)
x,y=wait('OPEN')
assert touch.focused() and pad.focused()
before=pad.screen(pid)
size,frame,_=touch.screen()
assert pad.difference(before,frame)<100
trial=touch.Trial()
def action(state,seq,edges,x=0,y=0):
    assert touch.focused() and adb('shell','pidof',pkg)==pid
    rows=[touch.Sample(i,state,x,y,*size,edges,edges,0) for i in (seq,seq+1)]
    command=trial.decide(rows,size)
    assert command
    adb('shell','input',*command)
action('OPEN',1,0,x,y)
x,y=wait('NAME')
delta=pad.difference(before,pad.screen(pid))
assert delta>1000
action('NAME',3,1,x,y)
time.sleep(1)
action('TYPE',5,2)
action('FINISH',7,2)
wait('ENTER_PASS')
print('ANDROID_INPUT_SMOKE_PASS',size,'changed_pixels',delta,'focus=true taps=2 text=true enter=true game=false')

# Start a clean activity without the keyboard before attaching the test device.
adb('shell','am','force-stop',pkg)
adb('logcat','-c')
adb('shell','am','start','-W','-n',pkg+'/.Probe')
pid=adb('shell','pidof',pkg)
assert pid.isdigit()
wait('OPEN')
assert touch.focused() and adb('shell','getprop','ro.kernel.qemu')=='1'
from held_mouse import registered_mouse
with registered_mouse(adb):
    down=wait('MOUSE_DOWN')
    up=wait('MOUSE_UP')
    assert down[0]==up[0]>0 and down[1]&1 and not up[1]&1
    time.sleep(5)
    assert adb('shell','pidof',pkg)==pid and touch.focused()
    assert 'Raft QA Mouse' in adb('shell','dumpsys','input')
print('ANDROID_MOUSE_DEVICE_PASS same_device=true primary_down=true primary_up=true held_seconds=5 explicit_detach=true unity=false')
