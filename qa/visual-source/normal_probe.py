"""Evaluate a DXT5nm AG to ASTC RRRG conversion; no player or project mutation."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image
import texture2ddecoder as dec


def normals(x,y):
    x,y = [np.asarray(v,dtype=np.float64)/127.5-1 for v in (x,y)]
    n = np.stack((x,y,np.sqrt(np.maximum(0,1-x*x-y*y))),axis=-1)
    return n / np.linalg.norm(n,axis=-1,keepdims=True)


def compare(ref,n):
    angle = np.degrees(np.arccos(np.clip((ref*n).sum(-1),-1,1)))
    light = np.array([.6,0,.8])
    err = np.abs(np.maximum(0,ref@light)-np.maximum(0,n@light))
    return np.array([angle.mean(),np.percentile(angle,95),err.mean()])


def probe(raw,w,folder):
    im = Image.frombytes('RGBA',(w,w),raw,'bcn',3)
    r,g,b,a = im.split()
    assert r.getextrema() == (255,255)
    ref = normals(a,g)
    wrong = compare(ref,normals(r,g))
    assert wrong[0] > 30
    # astcenc -normal takes XY from RG and stores RRRG; restore the
    # original AG layout with constant red for Unity's R*A unpack.
    src,dst = folder/'xy.png',folder/'out.astc'
    Image.merge('RGB',(a,g,b)).save(src)
    for block in (4,6):
        subprocess.run(['astcenc','-cl',str(src),str(dst),f'{block}x{block}',
                        '-medium','-normal','-silent','-j','2'],check=True,timeout=120)
        buf = dst.read_bytes()
        assert buf[4:7] == bytes((block,block,1))
        assert len(buf) == 16 + 16*((w+block-1)//block)**2
        out = Image.frombytes('RGBA',(w,w),dec.decode_astc(buf[16:],w,w,block,block),'raw','BGRA')
        x,_,_,y = out.split()
        restored = Image.merge('RGBA',(r,y,b,x))
        score = compare(ref,normals(restored.getchannel('A'),restored.getchannel('G')))
        print('RAFT_NORMAL width',w,'block',block,'mean_deg p95_deg diffuse_mae',
              score.round(5).tolist(),'wrong_RG',wrong.round(5).tolist(),flush=True)
        assert np.isfinite(score).all() and (score < wrong).all()


with Path(sys.argv[1]).open('rb') as f:
    f.seek(1086427072-23*45*1024*1024)
    payload = f.read(1398128)
assert hashlib.sha256(payload).hexdigest() == '39b1b44073231bb2e7208d6efb0fab84414a074a50f3ad6f410f7e607fa61576'
with tempfile.TemporaryDirectory() as folder:
    pos = 0
    for w in (1024,512,256):
        probe(payload[pos:pos+w*w],w,Path(folder))
        pos += w*w
print('RAFT_NORMAL_PASS mips=3 blocks=2 simulated_lighting=true android_rendered=false')
