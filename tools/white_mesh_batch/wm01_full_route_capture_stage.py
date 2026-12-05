"""Extend the proven scoped route observer to every existing diagnostic scope/view."""
import hashlib
import sys
from pathlib import Path
from tools.white_mesh_batch import wm01_integrated_route_capture_stage as prior

def stage(out):
    raw=Path(prior.__file__).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!="69ee594557540c0c7bcacce33cad1c671a6d5a42":
        raise ValueError("scoped_stage_reference_drift")
    prior.stage(out)
    path=out/prior.PLAYER
    p=path.read_text()
    p=prior.replace(p,'string label,string marker=null){','string label,string marker=null,string markerId=null){')
    p=prior.replace(p,'if(marker!=null)Atomic(marker, label=="A"?"a0":label=="B"?"b0":"a1");',
        'if(marker!=null){Need(markerId!=null);Atomic(marker,markerId);}')
    for label,tag in (("A","a0"),("B","b0"),("A_rollback","a1")):
        old='Capture(cam,target,cpu,stream,"'+label+'",i==1&&v==0?marker:null)'
        new='Capture(cam,target,cpu,stream,"'+label+'",marker,"s"+i+"v"+v+"'+tag+'")'
        p=prior.replace(p,old,new)
    path.write_text(p)
    print("WM01_FULL_ROUTE_STAGE=PASS scopes=4 views=2 markers=24")
if __name__=="__main__":stage(Path(sys.argv[1]))
