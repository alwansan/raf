"""Restore only the original name on the authenticated two-varying Grass repair."""
import hashlib
import json
import sys
from pathlib import Path
from scripts.gt_surface41 import verify, need
from scripts.restore_builtin_shaders import exported_shader_identity

SOURCE="2618af191bb3cde4220c8e5320bba99ea61cbf925f67215b359ddb7f239beb25"
REQUEST="0d3d3c495486984a446e13deb6e0a94a207bdb09af1512ebcacb437f9039b509"
COUNTS=(16,5,8)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replay(folder):
    raw=(folder/"GTPinned.shader").read_bytes()
    req=(folder/"GTNativeRequests.json").read_bytes()
    need(sha(raw)==SOURCE and sha(req)==REQUEST,"grass_reference_drift")
    old=exported_shader_identity(raw.decode())
    need(old and old!="Grass","grass_control_identity")
    token=('Shader "'+old+'"').encode()
    restored=b'Shader "Grass"'
    need(raw.count(token)==1 and restored not in raw,"grass_name_scope")
    code=raw.replace(token,restored,1)
    need(code.replace(restored,token,1)==raw and exported_shader_identity(code.decode())=="Grass",
         "grass_reverse")
    keys=[[row["keywords"] for row in ps["routes"]] for ps in json.loads(req)["passes"]]
    need(tuple(map(len,keys))==COUNTS,"grass_route_counts")
    return code,keys


if __name__=="__main__":
    cmd,project,other=sys.argv[1:]
    root=Path(project)
    if cmd=="stage":
        raw,keys=replay(Path(other))
        path="Assets/w854.shader"
        (root/path).write_bytes(raw)
        row=dict(id=854,path=path,name="Grass",properties=9,passes=3,keys=keys,sha=sha(raw))
        (root/"request.json").write_text(json.dumps(dict(rows=[row])))
        print("GRASS_RENAMED_HOST",sha(raw),COUNTS)
    elif cmd=="verify":
        verify(root,Path(other),{854:("resources.assets",SOURCE,9,(3,21,8,36),COUNTS)})
    else: raise SystemExit(2)
