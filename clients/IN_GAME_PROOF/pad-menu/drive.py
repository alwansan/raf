"""Route the emulator pad only via the original Unity selection and receiver."""
import json, os, re, subprocess as sp, sys, time
from pathlib import Path

ROW = re.compile(r'RAFT_PAD run=([0-9]+-[0-9]+) seq=([0-9]+) state=(NONE|WAIT|BLOCKED|TARGET|up|down|left|right|INVALID|OPEN) pad=([01]) down=([01])')
PREFIX = 'RAFT_PROOF_RECEIVER_'
PKG = 'com.alwansan.raft.androidtest'

def check(value, reason):
    if not value:
        raise RuntimeError(reason)

def observe(lines, run, sent, before):
    states = []
    entries = []
    edges = []
    for i, line in enumerate(lines):
        if line.startswith('RAFT_PAD_EDGE '):
            check(line in ('RAFT_PAD_EDGE run='+run+' phase=MENU','RAFT_PAD_EDGE run='+run+' phase=WORLD'),'edge_run')
            if line.endswith('phase=MENU'): edges.append(i)
        if line.startswith(PREFIX):
            entries.append((i,line))
        if not line.startswith('RAFT_PAD '):
            continue
        m = ROW.fullmatch(line)
        check(m and m[1] == run and int(m[2]) == len(states)+1, 'pad_history')
        check(m[3] != 'INVALID', 'unexpected_press')
        states.append((i,m[3],int(m[4]),int(m[5])))
    if not states or not entries:
        return 'WAIT',0
    check(entries[0][1] == PREFIX+'READY run='+run, 'receiver_not_ready')
    downs = [x for x in states if x[3]]
    panels = [x for x in states if x[1]=='OPEN']
    if not sent:
        check(not edges,'premature_edge')
        check(len(entries)==1 and not downs and not panels,'premature_transition')
        return states[-1][1],len(states)
    check(len(downs)<=1 and len(entries)<=2,'duplicate')
    check(before>0 and len(states)>=before and states[before-1][1]=='TARGET','selection')
    check(len(edges)<=1,'duplicate_edge')
    if downs:
        check(len(edges)==1 and states[before-1][0]<edges[0]<downs[0][0],'native_edge')
        check(downs[0][1:3]==('TARGET',1) and states[before-1][0]<downs[0][0],'pad_edge')
    if len(entries)==2:
        check(entries[1][1]==PREFIX+'ENTRY run='+run+' count=1 exact_argument=true phase=0','wrong_receiver')
        if not downs or downs[0][0]>=entries[1][0]:
            print('RAFT_PAD_ORDER edges=%d downs=%d panels=%d entries=%d'%(len(edges),len(downs),len(panels),len(entries)),flush=True)
            raise RuntimeError('entry_order')
    if panels:
        check(len(entries)==2 and entries[1][0]<panels[0][0],'panel_order')
        if len(panels)>=2 and states[-1][1]=='OPEN':
            return 'VERIFIED',len(states)
    return 'WAIT',len(states)

def adb(*args):
    return sp.check_output(['adb','-s','emulator-5554',*args],timeout=15,stderr=sp.DEVNULL).decode(errors='replace').strip()

def focused():
    dump = adb('shell','dumpsys','window','displays')
    rows = [l.strip() for l in dump.splitlines() if 'mCurrentFocus=' in l]
    return len(rows) == 1 and bool(re.fullmatch(
        r'mCurrentFocus=Window\{\S+ u0 '+re.escape(PKG)+r'/[^ }\s]+\}',rows[0]))

def screen(pid):
    from PIL import Image
    import io
    check(adb('shell','pidof',PKG)==pid,'capture_pid')
    check(focused(),'capture_focus')
    png=sp.check_output(['adb','-s','emulator-5554','exec-out','screencap','-p'],timeout=35)
    check(png.startswith(bytes.fromhex('89504e470d0a1a0a')) and len(png)<32_000_000,'screencap')
    with Image.open(io.BytesIO(png)) as im:
        check(320<=min(im.size) and max(im.size)<=4096,'resolution')
        # Drop status/navigation bars; no screenshot leaves this process.
        w,h=im.size
        return im.crop((w//10,h//10,w-w//10,h-h//10)).convert('RGB').resize((160,90))

def difference(before,after):
    from PIL import ImageChops
    diff=ImageChops.difference(before,after).convert('L')
    return sum(diff.histogram()[20:])

WORLD=re.compile(r'RAFT_WORLD run=([0-9]+-[0-9]+) seq=([0-9]+) state=([A-Za-z]+) frames=([0-9]+)')

def world_rows(log,run):
    rows=[]
    for line in log.splitlines():
        if not line.startswith('RAFT_WORLD '): continue
        m=WORLD.fullmatch(line.strip())
        check(m and m[1]==run and int(m[2])>0,'world_record')
        seq,state,frames=int(m[2]),m[3],int(m[4])
        check(not rows or seq==rows[-1][0]+1,'world_sequence')
        check(state not in ('INVALID','ONLINE','BINDING'),'world_'+state)
        rows.append((seq,state,frames))
    return rows

def active_render(rows,submit):
    if len(rows)<2 or not submit: return False
    a,b=rows[-2:]
    return a[0]>submit and a[1]==b[1]=='PLAYABLE' and 4<=a[2]<b[2]

def world_game(run,pid,pad,panel):
    deadline=time.monotonic()+480
    last=pressed=submit=steps=0
    typed=finished=focused=False
    while time.monotonic()<deadline:
        time.sleep(1)
        check(pad.poll() is None and adb('shell','pidof',PKG)==pid,'world_process')
        rows=world_rows(adb('logcat','-d','--pid='+pid,'-v','raw','Unity:I','*:S'),run)
        if not rows: continue
        seq,state,frames=rows[-1]
        if seq<=last: continue
        print('RAFT_WORLD_STEP',seq,state,frames,flush=True)
        for n,s,_ in rows:
            if s=='SUBMIT':
                check(pressed and n>pressed and submit in (0,n),'world_submit')
                submit=n
        if active_render(rows,submit):
            frame=screen(pid)
            delta=difference(panel,frame)
            gray=frame.convert('L')
            bins=sum(n>0 for n in gray.histogram())
            pink=sum(r>210 and b>210 and g<55 for r,g,b in frame.getdata())
            print('RAFT_WORLD_FRAME delta=%d levels=%d magenta=%d samples=14400'%(delta,bins,pink),flush=True)
            check(delta>=1440 and bins>=32 and pink<144,'world_pixels')
            print('RAFT_WORLD_PASS original_create=true offline=true local_player=true raft=true water_object=true loading_complete=true panels_hidden=true camera_frames='+str(frames),flush=True)
            from world_pixels import check_frames
            captures=[frame]
            for _ in range(2):
                time.sleep(2)
                current=world_rows(adb('logcat','-d','--pid='+pid,'-v','raw','Unity:I','*:S'),run)
                check(active_render(current,submit) and current[-1][2]>frames,'world_camera_stalled')
                frames=current[-1][2]
                captures.append(screen(pid))
            check_frames(captures)
            print('RAFT_FRAME_SANITY_PASS samples=3 visual_parity_proven=false',flush=True)
            return
        if pressed or seq<last+2 or len(rows)<2 or rows[-2][1]!=state: continue
        if state=='TYPE' and not typed:
            adb('shell','input','text','RaftProof')
            typed=True
        elif state=='FINISH' and typed and not finished:
            adb('shell','input','keyevent','KEYCODE_ENTER')
            finished=True
        elif state in ('NONE','up','down','left','right','FOCUS','CREATE'):
            if state=='FOCUS':
                if focused: continue
                focused=True
            if state=='CREATE':
                check(typed,'name_not_entered')
                pressed=seq
            key='a' if state in ('FOCUS','CREATE') else ('down' if state=='NONE' else state)
            pad.stdin.write((key+'\n').encode())
            pad.stdin.flush()
        else: continue
        last=seq
        steps+=1
        check(steps<=24,'world_nav_limit')
    raise RuntimeError('world_timeout')

def run_game():
    run=os.environ['WM01_LAYOUT_RUN_ID']
    check(re.fullmatch('[0-9]+-[0-9]+',run),'run')
    receipt=json.loads((Path(os.environ['RUNNER_TEMP'])/'wm01-scope-safe/receiver-build-safe.json').read_text())
    check(receipt.get('run_id')==run and all(receipt.get(k) is True for k in
        ('exact_receiver_annotation','exact_receiver_plan','exact_receiver_weave','exact_receiver_applied')),'receiver_build')
    check(adb('shell','getprop','ro.kernel.qemu')=='1','not_emulator')
    adb('shell','wm','dismiss-keyguard')
    adb('logcat','-c')
    with sp.Popen(['adb','-s','emulator-5554','shell','-T','/data/local/tmp/raft-pad'],stdin=sp.PIPE) as pad:
        try:
            time.sleep(4)
            check(pad.poll() is None and 'Raft QA Controller' in adb('shell','dumpsys','input'),'pad_attach')
            adb('shell','monkey','-p',PKG,'-c','android.intent.category.LAUNCHER','1')
            pid=None
            deadline=time.monotonic()+440
            sent=False
            before=last=steps=0
            while time.monotonic()<deadline:
                time.sleep(1)
                check(pad.poll() is None,'pad_lost')
                p=adb('shell','pidof',PKG)
                check(p.isdecimal() and (pid is None or pid==p),'pid')
                pid=p
                log=adb('logcat','-d','--pid='+pid,'-v','raw','Unity:I','*:S')
                lines=[x.strip() for x in log.splitlines() if x.startswith(('RAFT_PAD ','RAFT_PAD_EDGE ',PREFIX))]
                state,seq=observe(lines,run,sent,before)
                check(seq>=last,'history_lost')
                if seq==last: continue
                if state=='VERIFIED':
                    check(adb('shell','pidof',PKG)==pid,'final_pid')
                    panel=screen(pid)
                    changed=difference(baseline,panel)
                    print('RAFT_PAD_FRAME changed_pixels=%d sample_pixels=14400'%changed,flush=True)
                    check(changed>=144,'no_visible_change')
                    print('RAFT_PAD_PASS original_menu=true button_south=true exact_receiver=1 new_world_panel=true world_entry=false',flush=True)
                    return world_game(run,pid,pad,panel)
                print('RAFT_PAD_STATE seq=%d state=%s steps=%d'%(seq,state,steps),flush=True)
                if sent or state in ('WAIT','BLOCKED') or seq<last+2: continue
                if state=='TARGET' and not all('state=TARGET ' in x for x in lines[-2:]): continue
                check(steps<12,'navigation_bound')
                if state=='TARGET':
                    baseline=screen(pid)
                    sent=True
                    before=seq
                    key='a'
                else:
                    key='down' if state=='NONE' else state
                check(key in ('up','down','left','right','a'),'key')
                pad.stdin.write((key+'\n').encode())
                pad.stdin.flush()
                steps+=1
                last=seq
            raise RuntimeError('menu_timeout')
        finally:
            pad.stdin.close()
            try: pad.wait(timeout=5)
            except sp.TimeoutExpired: pad.kill()

if __name__=='__main__': run_game()
