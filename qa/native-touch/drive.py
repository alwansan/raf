"""Drive an already installed, clean emulator player. No guessed tap positions."""
import io
import os
from pathlib import Path
import re
import secrets
import subprocess
import time
import xml.etree.ElementTree as ET
from collections import namedtuple

from PIL import Image, ImageChops
from world_pixels import check_frames

PACKAGE = 'com.alwansan.raft.androidtest'
Sample = namedtuple('Sample', 'seq state x y w h down up frames')


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def samples(log, token):
    rows = []
    for line in log.splitlines():
        if not line.startswith('RAFT_TRIAL '):
            continue
        fields = line.split()
        require(len(fields) == 11 and fields[1] == token and
                all(re.fullmatch('[0-9]{1,9}', fields[i]) for i in (2,4,5,6,7,8,9,10)), 'bad_record')
        r = Sample(int(fields[2]), fields[3], *map(int, fields[4:]))
        require(r.state not in ('ONLINE','AMBIGUOUS'), 'unsafe_menu')
        require(320 <= r.h <= r.w <= 4096 and 0 <= r.up <= r.down <= r.up+1, 'bad_display_or_edges')
        if rows:
            a = rows[-1]
            require(r.seq == a.seq+1 and r.down >= a.down and r.up >= a.up, 'history')
        rows.append(r)
    return rows


def surface_summary(log, token):
    rows = [line.split() for line in log.splitlines() if line.startswith('RAFT_SURFACE ')]
    if len(rows) != 1 or len(rows[0]) != 14 or rows[0][1] != token:
        return None
    fields = rows[0][2:]
    if not all(re.fullmatch('[0-9]{1,5}', x) for x in fields):
        return None
    fmt, gpu, srgb, w, h, mips, quality, limit, shadows, cascades, soft, probes = map(int,fields)
    if (max(srgb,soft,probes)>1 or not 1<=w<=16384 or not 1<=h<=16384 or
            not 1<=mips<=max(w,h).bit_length() or shadows>2 or cascades not in (0,1,2,4)):
        return None
    return ('NATIVE_SURFACE format=%d graphics_format=%d srgb=%d size=%dx%d mips=%d '
            'quality=%d mip_limit=%d shadows=%d cascades=%d soft_particles=%d probes=%d '
            'source_shape_linear=%d draw_verified=false' %
            (fmt,gpu,srgb,w,h,mips,quality,limit,shadows,cascades,soft,probes,
             (w,h,mips,srgb)==(1024,1024,11,0)))


def material_sample(log, token):
    rows = [line.split() for line in log.splitlines() if line.startswith('RAFT_MATERIALS ')]
    if not rows:
        return None
    require(len(rows) == 1 and len(rows[0]) == 7 and rows[0][1] == token and
            all(re.fullmatch('[0-9]{1,5}', x) for x in rows[0][2:]), 'material_record')
    sky, raft, bad_raft, fire, bad_fire = map(int, rows[0][2:])
    require(sky <= 2 and bad_raft <= raft <= 16384 and bad_fire <= fire <= 16384, 'material_counts')
    return sky, raft, bad_raft, fire, bad_fire


class Trial:
    def __init__(self):
        self.phase = 'OPEN'
        self.edges = self.last = self.frames = 0
        self.typed = self.finished = False
        self.open_target = None

    def missed_open(self, rows):
        if self.phase != 'NAME' or self.edges != 1 or not self.open_target or len(rows)<6:
            return False
        recent=rows[-6:]
        return (recent[0].seq > self.last and
                all(r.state=='OPEN' and r.down==r.up==0 and
                     (r.x,r.y,r.w,r.h)==self.open_target for r in recent))

    def native_editor(self, row, value):
        # Unity may stop reporting when its native Android dialog takes focus.
        # Only the confirmed second press can authorize this short fallback.
        if self.edges != 2 or row.down != 2 or row.up != 2 or self.finished:
            return None
        if row.state not in ('NAME','TYPE','EDITING','FINISH') or row.seq < self.last:
            return None
        if self.phase=='TYPE' and not self.typed and row.seq>self.last and value=='' and row.state in ('NAME','TYPE'):
            self.phase,self.typed,self.last='CREATE',True,row.seq
            return ('text','RaftProof')
        if self.phase=='CREATE' and self.typed and value=='RaftProof':
            self.finished,self.last=True,row.seq
            return ('keyevent','KEYCODE_ENTER')
        return None

    def walk(self, b):
        require(self.phase == b.state == 'TURNED' and self.edges == b.up == b.down == 5 and
                b.seq > self.last and b.frames > self.frames and 2 <= b.x < b.w-2 and
                20 <= b.y < b.h-2, 'walk_order')
        self.phase, self.edges = 'WALKED', 6
        self.last, self.frames = b.seq, b.frames
        return ('swipe', b.x, b.y, b.x, max(3,b.y-b.h//6), 650)

    def decide(self, rows, size):
        if len(rows) < 2:
            return None
        a,b = rows[-2:]
        if a.seq <= self.last or a.state != b.state or (a.w,a.h) != (b.w,b.h):
            return None
        require((b.w,b.h) == size, 'display_mismatch')
        if self.missed_open(rows):
            # One longer hold only if Unity has seen neither edge. Never
            # advance the expected edge count or retry world creation.
            self.open_target=None
            self.last=b.seq
            return ('swipe',b.x,b.y,b.x,b.y,2400)
        if b.up < self.edges or b.down != b.up:
            return None
        require(b.up == self.edges, 'unexpected_touch')
        if b.state == self.phase and b.state in ('OPEN','NAME','CREATE'):
            if (a.x,a.y) != (b.x,b.y):
                return None
            require(2 <= b.x < b.w-2 and 2 <= b.y < b.h-2, 'tap_bounds')
            if b.state=='OPEN':
                self.open_target=(b.x,b.y,b.w,b.h)
            self.phase = dict(OPEN='NAME', NAME='TYPE', CREATE='WORLD')[b.state]
            self.edges += 1
            self.last = b.seq
            return ('swipe',b.x,b.y,b.x,b.y,1000)
        if self.phase == 'TYPE' and b.state == 'TYPE':
            self.typed = True
            self.phase = 'CREATE'
            self.last = b.seq
            return ('text','RaftProof')
        if self.phase == 'CREATE' and b.state == 'FINISH' and not self.finished:
            self.finished = True
            self.last = b.seq
            return ('keyevent','KEYCODE_ENTER')
        if self.phase == 'WALKED' and b.state == 'WALKED':
            require(self.edges == 6 and self.frames < a.frames < b.frames, 'walking_camera')
            return ('walked',)
        if self.phase in ('SHOW','LOOK','TURNED') and b.state == ('PLAYABLE' if self.phase == 'SHOW' else self.phase):
            require(self.frames < a.frames < b.frames, 'camera_stalled')
            if self.phase == 'TURNED':
                require(self.edges == 5, 'turn_edges')
                if (a.x,a.y) != (b.x,b.y) or not (2 <= b.x < b.w-2 and 20 <= b.y < b.h-2):
                    return None
                return ('confirmed',)
            if (a.x,a.y) != (b.x,b.y) or not (2 <= b.x < b.w-2 and 2 <= b.y < b.h-2):
                return None
            self.last,self.frames = b.seq,b.frames
            self.edges += 1
            if self.phase == 'SHOW':
                self.phase = 'LOOK'
                return ('swipe',b.x,b.y,b.x,b.y,260)
            self.phase = 'TURNED'
            return ('swipe',b.x,b.y,max(3,b.x-b.w//7),b.y,1400)
        if self.phase == 'WORLD' and b.state == 'PLAYABLE':
            require(self.typed and self.edges == 3 and self.frames < a.frames < b.frames and
                    a.frames >= 4, 'camera')
            self.frames, self.last = b.frames,b.seq
            return ('capture',)
        return None


def adb(*args, binary=False):
    raw = subprocess.check_output(['adb','-s','emulator-5554',*map(str,args)],timeout=35)
    return raw if binary else raw.decode().strip()


def seal_world(image, stage):
    require(stage in ('world1','world2','world3','look1','look2','walk'), 'capture_phase')
    require(image.mode == 'RGB' and 256 <= image.height <= image.width <= 4096, 'world_extent')
    # Only cropped gameplay pixels, no raw Android frames or metadata on disk.
    picture = image.copy()
    picture.thumbnail((1280,720),Image.Resampling.LANCZOS)
    picture.info.clear()
    buf = io.BytesIO()
    picture.save(buf,format='PNG')
    cert = Path(__file__).with_name('guest-review.pem')
    data = subprocess.check_output(['openssl','cms','-encrypt','-binary','-aes-256-gcm',
                                    '-outform','DER',str(cert)],input=buf.getvalue(),timeout=15)
    require(data.startswith(b'0') and len(data) > len(buf.getvalue()), 'world_seal')
    return data


def preserve(image, stage):
    if os.environ.get('RAFT_WORLD_REVIEW') != '1':
        return
    require(os.environ.get('GITHUB_REPOSITORY') == 'alwansan/raf' and
            os.environ.get('ANDROID_SERIAL') == 'emulator-5554', 'review_environment')
    root = Path(os.environ['RUNNER_TEMP'])/'raft-world-review'
    root.mkdir(mode=0o700,exist_ok=True)
    require(not root.is_symlink(), 'review_directory')
    data = seal_world(image,stage)
    with (root/(stage+'.cms')).open('xb') as out:
        out.write(data)


def focused():
    dump = adb('shell','dumpsys','window','displays')
    rows = [l.strip() for l in dump.splitlines() if 'mCurrentFocus=' in l]
    return len(rows) == 1 and bool(re.fullmatch(
        r'mCurrentFocus=Window\{\S+ u0 '+re.escape(PACKAGE)+r'/[^ }\s]+\}',rows[0]))

def editor_value(xml):
    end=xml.find('</hierarchy>')
    if end<0 or len(xml)>1048576 or '<!' in xml:
        return None
    try:
        root=ET.fromstring(xml[:end+len('</hierarchy>')])
    except ET.ParseError:
        return None
    editors=[n for n in root.iter('node') if n.get('class')=='android.widget.EditText']
    if root.tag!='hierarchy' or len(editors)!=1:
        return None
    node=editors[0]
    if (node.get('package')!=PACKAGE or node.get('focused')!='true' or
            node.get('enabled')!='true' or node.get('password')!='false'):
        return None
    return node.get('text') if node.get('text') in ('','RaftProof') else None


def probe_editor(trial,row,pid):
    try:
        xml=adb('exec-out','uiautomator','dump','/dev/tty')
        value=editor_value(xml)
        owner=focused()
        print('NATIVE_EDITOR owned=%d eligible=%d' % (owner,value is not None),flush=True)
        if not owner or value is None or adb('shell','pidof',PACKAGE)!=pid:
            return None
        return trial.native_editor(row,value)
    except (subprocess.SubprocessError,UnicodeError):
        print('NATIVE_EDITOR unavailable',flush=True)
        return None


def screen():
    png = adb('exec-out','screencap','-p',binary=True)
    require(len(png) < 32000000, 'capture_size')
    with Image.open(io.BytesIO(png)) as image:
        w,h = image.size
        require(320 <= h <= w <= 4096, 'capture_dimensions')
        crop = image.crop((w//10,h//10,w-w//10,h-h//10)).convert('RGB')
        return image.size,crop.resize((160,90)),crop


def stable_open(rows, count, edges, since, target):
    if len(rows) < count:
        return False
    recent = rows[-count:]
    return (recent[0].seq > since and
            all(b.seq == a.seq + 1 for a,b in zip(recent, recent[1:])) and
            all(r.state == 'OPEN' and r.down == r.up == edges and
                (r.x,r.y,r.w,r.h) == target for r in recent))


def menu_ready(trial, rows):
    b = rows[-1]
    if b.state != 'OPEN':
        return True
    if trial.phase == 'OPEN':
        # Avoid dispatch during the first two selectable menu frames.
        return stable_open(rows, 6, 0, 0, (b.x,b.y,b.w,b.h))
    if trial.phase == 'NAME' and trial.edges == 1 and trial.open_target:
        # The device delivered both edges, but the same button still raycasts.
        # Do not inject another click or silently treat this as a name dialog.
        if stable_open(rows, 30, 1, trial.last, trial.open_target):
            raise RuntimeError('open_delivered_no_dialog')
    return True


def run():
    require(adb('shell','getprop','ro.kernel.qemu') == '1', 'emulator_required')
    require(not any(PACKAGE in l for l in adb('shell','ps','-A').splitlines()), 'already_running')
    token = secrets.token_hex(8)
    component = adb('shell','cmd','package','resolve-activity','--brief',PACKAGE).splitlines()[-1]
    require(re.fullmatch(re.escape(PACKAGE)+r'/[.a-zA-Z0-9_]+',component), 'launcher')
    adb('shell','wm','dismiss-keyguard')
    adb('shell','am','start','-W','-n',component,'--es','raftQaTrial',token)
    pid = adb('shell','pidof',PACKAGE)
    require(re.fullmatch('[1-9][0-9]*',pid), 'pid')
    trial = Trial()
    captures = []
    look_samples = []
    inspected = None
    until = time.monotonic()+960
    previous = None
    probes=0
    last_progress=time.monotonic()
    while time.monotonic() < until:
        time.sleep(1)
        require(adb('shell','pidof',PACKAGE) == pid, 'player_restarted')
        log = adb('logcat','-d','--pid='+pid,'-v','raw','Unity:I','*:S')
        rows = samples(log,token)
        if inspected is None:
            inspected = material_sample(log, token)
            if inspected is not None:
                surface = surface_summary(log, token)
                print(surface or 'NATIVE_SURFACE unavailable',flush=True)
                sky, raft, bad_raft, fire, bad_fire = inspected
                print('NATIVE_WORLD_MATERIALS sky=%s foundation=%d bad_foundation=%d fire=%d bad_fire=%d loaded_only=true' %
                      (('absent','azure','other')[sky],raft,bad_raft,fire,bad_fire),flush=True)
        if len(rows)<2:
            continue
        if rows[-1].seq == previous:
            if (trial.phase in ('TYPE','CREATE') and not trial.finished and
                    trial.edges==rows[-1].down==rows[-1].up==2 and probes<4 and
                    time.monotonic()-last_progress>=5):
                probes+=1
                action=probe_editor(trial,rows[-1],pid)
                if action:
                    adb('shell','input',*action)
                last_progress=time.monotonic()
            continue
        last_progress=time.monotonic()
        b = rows[-1]
        previous = b.seq
        print('NATIVE_TOUCH_OBS',b.seq,b.state,b.down,b.up,b.frames,flush=True)
        if not menu_ready(trial,rows):
            continue
        if b.state not in (trial.phase,'FINISH','PLAYABLE') and not trial.missed_open(rows):
            continue
        require(focused(), 'focus')
        size, frame, crop = screen()
        action = trial.decide(rows,size)
        if not action:
            continue
        if action[0]=='swipe' and action[-1]==2400:
            print('NATIVE_TOUCH_OPEN_RETRY stable_samples=6 observed_edges=0',flush=True)
        if action[0] == 'capture':
            captures.append(frame)
            preserve(crop,'world'+str(len(captures)))
            if len(captures) == 3:
                check_frames(captures)
                trial.phase = 'SHOW'
                print('NATIVE_TOUCH_CAMERA_FRAMES samples=3',flush=True)
        elif action[0] == 'confirmed':
            require(bool(look_samples), 'missing_pre_drag_capture')
            preserve(crop,'look'+str(len(look_samples)))
            look_samples.append(frame)
            if len(look_samples) < 3:
                trial.last,trial.frames = b.seq,b.frames
                continue
            check_frames(look_samples)
            # Compare the same world region before and after the drag, with
            # the gamepad open in both images and the stick outside this crop.
            center = (40, 18, 120, 63)
            diff = ImageChops.difference(look_samples[0].crop(center),frame.crop(center)).convert('L')
            require(sum(diff.histogram()[12:]) >= 180, 'no_center_response')
            require(inspected is not None, 'world_material_sample_missing')
            require(not inspected[2] and not inspected[4], 'original_texture_or_program_mismatch')
            print('NATIVE_TOUCH_LOOK_PASS gestures=5 local_camera=true samples=3 yaw_changed=true',flush=True)
            adb('shell','input',*trial.walk(b))
        elif action[0] == 'walked':
            preserve(crop,'walk')
            print('NATIVE_TOUCH_WORLD_PASS gestures=6 local_camera=true samples=3 look_stick=true yaw_changed=true move_stick=true forward_relative_to_raft=true visual_parity=false')
            return
        else:
            if action[0] == 'swipe' and trial.phase == 'TURNED':
                look_samples.append(frame)
            adb('shell','input',*action)
    raise RuntimeError('timeout_'+trial.phase)


if __name__ == '__main__':
    run()
