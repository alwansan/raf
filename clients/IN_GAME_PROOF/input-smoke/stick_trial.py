"""Observe the same production stick paths as the full world driver."""
import re,time

def exercise(adb,pid,focus,live,line,size):
    w,h=size
    def wait(pattern):
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            assert pid()==live and focus()
            rows=[]
            for raw in adb("logcat","-d","-v","threadtime").splitlines():
                m=line.fullmatch(raw)
                if not m or int(m[1])!=live or m[2].strip()!="Unity":continue
                text=m[3].strip()
                if text=="RAFT_STICKS FAIL":raise RuntimeError("stick_fixture")
                match=re.fullmatch(pattern,text)
                if match:rows.append(match)
            if len(rows)==1:return rows[0]
            if rows:raise RuntimeError("duplicate_stick_stage")
            time.sleep(.35)
        raise RuntimeError("stick_timeout")
    for stage in range(2):
        m=wait(r"RAFT_STICKS TARGET %d (\d+) (\d+)"%stage)
        x,y=map(int,m.groups())
        assert 2<x<w-2 and 2<y<h-2
        tx,ty=(x,max(3,y-h//6)) if stage==0 else (max(3,x-w//7),y)
        print("RAFT_STICK_DRAG",stage,x,y,tx,ty,flush=True)
        adb("shell","input","swipe",str(x),str(y),str(tx),str(ty),"650" if stage==0 else "1400")
        wait("RAFT_STICKS RELEASE %d"%stage)
        print("RAFT_STICK_RELEASE_PASS",stage,flush=True)
    return 2
