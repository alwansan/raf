"""Observe the same production stick paths as the full world driver."""
import re,time

def exercise(adb,pid,focus,live,line,size):
    w,h=size
    seen=set()
    def wait(pattern):
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            assert pid()==live and focus()
            rows=[]
            for raw in adb("logcat","-d","-v","threadtime").splitlines():
                m=line.fullmatch(raw)
                if not m or int(m[1])!=live or m[2].strip()!="Unity":continue
                text=m[3].strip()
                if re.fullmatch(r"RAFT_STICKS [A-Z0-9_ -]{1,90}|RAFT_TOUCH_BINDING scene=-?[0-9]+ state=[A-Z_]{1,60}",text) and text not in seen:
                    print(text,flush=True)
                    seen.add(text)
                if text in ("RAFT_STICKS BINDING_FAILED","RAFT_STICKS FAIL","RAFT_STICKS LOST_BINDING","RAFT_STICKS OVERLAY_ERROR"):
                    print(text,flush=True)
                    raise RuntimeError("stick_fixture")
                match=re.fullmatch(pattern,text)
                if match:rows.append(match)
            if len(rows)==1:return rows[0]
            if rows:raise RuntimeError("duplicate_stick_stage")
            time.sleep(.35)
        print("RAFT_STICK_MISSING",pattern,flush=True)
        raise RuntimeError("stick_timeout")
    wait("RAFT_STICKS BUTTON_SEALED")
    wait("RAFT_STICKS NATIVE_READY")
    assert pid()==live and focus()
    adb("shell","input","tap",str(w//2),str(h//2))
    wait("RAFT_STICKS NATIVE_BUTTON")
    toggle=wait(r"RAFT_STICKS TOGGLE (\d+) (\d+)")
    tx,ty=map(int,toggle.groups())
    assert 2<tx<w-2 and 2<ty<h-2 and pid()==live and focus()
    adb("shell","input","swipe",str(tx),str(ty),str(tx),str(ty),"260")
    wait("RAFT_STICKS OVERLAY_VISIBLE")
    print("RAFT_STICK_PANEL_PASS real_toggle=true pointer_active=true",flush=True)
    print("RAFT_STICK_PHASE button_sealed=true overlay_visible=true",flush=True)
    centers=[]
    for stage in range(2):
        m=wait(r"RAFT_STICKS TARGET %d (\d+) (\d+)"%stage)
        x,y=map(int,m.groups())
        assert 2<x<w-2 and 2<y<h-2
        centers.append((x,y))
        tx,ty=(x,max(3,y-h//6)) if stage==0 else (max(3,x-w//7),y)
        print("RAFT_STICK_DRAG",stage,x,y,tx,ty,flush=True)
        adb("shell","input","swipe",str(x),str(y),str(tx),str(ty),"650" if stage==0 else "1400")
        wait("RAFT_STICKS RELEASE %d"%stage)
        print("RAFT_STICK_RELEASE_PASS",stage,flush=True)
    from traffic_driver import HELPER,transport_receipt
    import os
    (x,y),(rx,ry)=centers
    cmd=["shell","am","instrument","-w"]
    for key,value in dict(run=os.environ["WM01_LAYOUT_RUN_ID"],trial="dual",x=x,y=y,rx=rx,ry=ry,dx=w//7,dy=h//6).items():
        cmd.extend(["-e",key,str(value)])
    assert pid()==live and focus()
    receipt=transport_receipt(adb(*cmd,HELPER+"/.SourceInstrumentation",timeout=40))
    assert receipt["verified"]
    print("RAFT_STICK_DUAL_DISPATCH_PASS",flush=True)
    wait("RAFT_STICKS BOTH")
    wait("RAFT_STICKS LEFT_HELD")
    wait("RAFT_STICKS BOTH_RELEASED")
    print("RAFT_STICK_DUAL_PASS independent_release=true",flush=True)
    def toggle_pad():
        assert pid()==live and focus()
        adb("shell","input","swipe",str(toggle[1]),str(toggle[2]),str(toggle[1]),str(toggle[2]),"260")
    toggle_pad()
    wait("RAFT_STICKS DETACHED")
    toggle_pad()
    reopened=wait(r"RAFT_STICKS REOPEN (\d+) (\d+)")
    mx,my=map(int,reopened.groups())
    assert (mx,my)==centers[0] and pid()==live and focus()
    adb("shell","input","swipe",str(mx),str(my),str(mx),str(max(3,my-h//6)),"650")
    wait("RAFT_STICKS REOPEN_RELEASED")
    print("RAFT_STICK_REOPEN_PASS old_removed=true fresh_neutral=true move_released=true",flush=True)
    return 4
