"""Keep the registered AVD mouse connected until all Unity samples are read."""
from contextlib import contextmanager
import select
import subprocess

@contextmanager
def registered_mouse(adb):
    if adb('shell','getprop','ro.kernel.qemu').strip()!='1':
        raise RuntimeError('emulator_required')
    command=['adb','-s','emulator-5554','shell','-T','/data/local/tmp/raft-mouse','hold']
    with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        try:
            if not select.select([proc.stdout],[],[],15)[0] or proc.stdout.readline().strip()!=b'MOUSE_RELEASED':
                raise RuntimeError('missing_mouse_receipt')
            if proc.poll() is not None:
                raise RuntimeError('early_mouse_exit')
            yield
            if proc.poll() is not None:
                raise RuntimeError('early_mouse_detach')
        finally:
            try:
                proc.communicate(b'detach\n',timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
        if proc.returncode:
            raise RuntimeError('mouse_detach_failed')
