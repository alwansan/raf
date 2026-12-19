"""Separate projects prevent collisions between identically named terrain shaders."""
import os
import sys
from pathlib import Path
from scripts import gt_surface41 as surface

OWNERS={
    718:(1,"86aa675ee88d6e0fc7c8aca6f1faf5375e507038f55667c4c0458cec4c2a89e3",15),
    724:(1,"98ddaf675f7ac91923922c1a3b0794ba06086887482813badbcb28557ba976ae",14),
    576:(29,"35d424199f71fbb0863101b4ef98577c0dc4d71a13110cbd5e9d91e03ab92bca",14),
    939:(35,"3a81f6d9422120a48a0c04eed0be2c5070c6c82626e0f64cf3c35af07890eacd",15),
}
TARGETS={i:(*row,(4,92,16,136),(32,52,16,8)) for i,row in OWNERS.items()}

if __name__=="__main__":
    cmd,a,b=sys.argv[1:]
    number=int(os.environ["TERRAIN_ID"])
    selected={number:TARGETS[number]}
    if cmd=="stage": surface.stage(Path(a),Path(b),selected)
    elif cmd=="verify": surface.verify(Path(a),Path(b),selected)
    else: raise SystemExit(2)
