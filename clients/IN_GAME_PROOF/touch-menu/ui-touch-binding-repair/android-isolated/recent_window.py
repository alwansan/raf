"""Collect InputDispatcher evidence while one instrumentation request runs."""
import time
from concurrent.futures import ThreadPoolExecutor

def capture(adb, match, before, point, source, command):
    start=time.monotonic()
    evidence=None
    count=0
    with ThreadPoolExecutor(max_workers=1) as worker:
        future=worker.submit(adb,*command,timeout=40)
        while True:
            done=future.done()
            snapshot=adb('shell','dumpsys','input',timeout=12)
            count+=1
            current=match(before,snapshot,point,source,int((time.monotonic()-start)*1000))
            if current['android_recent_source_exact']:
                evidence=current
            elif current['fresh_target_rows'] and evidence is not None and current['fresh_target_rows']>=2:
                raise RuntimeError('conflicting_dispatch_evidence')
            if done or count>=25 or time.monotonic()-start>38:break
            time.sleep(.35)
        raw=future.result()
    print('RAFT_OS_WINDOW',source,'samples',count,'exact',bool(evidence),flush=True)
    return raw,evidence or current
