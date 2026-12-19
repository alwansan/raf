"""Original sparse forward-light masks; no program synthesized for absent masks."""
from pathlib import Path
import sys
from scripts import gt_surface41 as surface

TARGETS={
    719:(1,"452af80910c395ae0646f308b77edda1b712633163b91c7feb6c38d043171c16",8,(2,9,2,19),(6,5)),
    729:(1,"8f6dbcdbd3d0e1821ca21efa0131a8e494bdb2fa6fa118a1ecb26c7d5a7e5eee",6,(3,11,2,22),(6,5,2)),
    695:(34,"568f93f37987f6cfd11d73fd7515919c965fdf6e315c7053ab1531d6cb756fc8",4,(2,9,2,19),(6,5)),
}

if __name__=="__main__":
    cmd,a,b=sys.argv[1:]
    if cmd=="stage": surface.stage(Path(a),Path(b),TARGETS)
    elif cmd=="verify": surface.verify(Path(a),Path(b),TARGETS)
    else: raise SystemExit(2)
