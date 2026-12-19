"""Six authenticated surfaces with pass-specific shadow and lighting routes."""
from pathlib import Path
import sys
from scripts import gt_surface41 as surface

TARGETS={
    2406:(0,"695568481273785cfdac6e6628cf8f67bca4f0e1b350850f2301269f09f480ca",28,(4,26,8,48),(16,13,1,4)),
    2412:(0,"caa91977f20663773ae9303dbad93615edb4a3ee02c74ac3f8bca77cd832ce8a",8,(2,17,4,24),(8,13)),
    2427:(0,"c8f7bf8e2018149d9347c36f6c7c568bec85625aa918e76a924349f2968b9f68",4,(4,31,8,54),(16,13,8,2)),
    722:(1,"5eb5fb813493b53ead4806047a414465b3d017c14562bc3180f324f483ad4353",6,(1,8,8,3),(16,)),
    938:(35,"e63ab29aebd23b179f3fc6d29ed39df39360bb802d7d19c2fe00d84e8127762a",12,(4,31,8,55),(16,13,8,2)),
    879:(36,"e7f455dceb9d73c497d2190c946ca33d55e2fe57e5f40bc1ef6e179642038e28",19,(4,31,8,55),(16,13,8,2)),
}

if __name__=="__main__":
    cmd,a,b=sys.argv[1:]
    if cmd=="stage": surface.stage(Path(a),Path(b),TARGETS)
    elif cmd=="verify": surface.verify(Path(a),Path(b),TARGETS)
    else: raise SystemExit(2)
