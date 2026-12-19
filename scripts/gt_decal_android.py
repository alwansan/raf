"""Compare the actual Android decal bundle to the 1,156 original source masks."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
import UnityPy
from scripts import gt_decal_source_pairs as decal
from scripts.gt_verify_921_shader_bundle import verify_routes, unity_vulkan_modules

need=decal.need
w=decal.w
PIN="f0dfd22f9476ebc1086d2d2c3c7f8ee5e8a8d049f95a10ef38a02547c74d63b6"
ASSET="Assets/w890.shader"


def stage(data,root):
    private=root/"source"
    private.mkdir()
    code,name,keys=decal.build(data,private)
    raw=code.encode()
    need(len(raw)==5900488 and hashlib.sha256(raw).hexdigest()==PIN,"host_replay")
    need(tuple(map(len,keys))==decal.COUNTS,"pass_counts")
    (root/ASSET).write_bytes(raw)
    row=dict(id=890,properties=19,passes=4,name=name,path=ASSET)
    (root/"request.json").write_text(json.dumps(dict(rows=[row])))


def verify(root,decoder,data):
    need(hashlib.sha256((root/ASSET).read_bytes()).hexdigest()==PIN,"changed_source")
    # Re-read original object, not the router or the serialized build request.
    _,groups,_,_,_,name=decal.plan(data)
    keys=[{frozenset(key) for group in rows for key,_ in group} for rows in groups]
    need(tuple(map(len,keys))==decal.COUNTS,"source_lattice")
    tree,=[o.read_typetree() for o in UnityPy.load(str(root/"private/water890")).objects
           if o.type.name=="Shader"]
    parsed=tree["m_ParsedForm"]
    need(parsed["m_Name"]==name and list(tree["platforms"])==[18] and
         len(parsed["m_PropInfo"]["m_Props"])==19,"bundle_identity")
    table,=[w.records(parts) for platform,parts in w.decoded_platforms(tree) if platform==18]
    sub,=parsed["m_SubShaders"]
    indices=set()
    for index,ps in enumerate(sub["m_Passes"]):
        for role in ("progVertex","progFragment"):
            rows=w.stage_variants(ps[role])
            indices.update(item["m_BlobIndex"] for _,_,item in rows)
            print("DECAL_TABLE",index,role,len(rows))
    verify_routes(parsed,table,engine_routes=keys,smolv_decoder=str(decoder),
                  expected_counts=decal.COUNTS,strict_engine=True)
    modules=set()
    for i in indices:
        for blob in unity_vulkan_modules(table[i][1]):
            if blob[:4]==b"LOMS":
                blob=subprocess.run([str(decoder)],input=blob,check=True,capture_output=True,timeout=20).stdout
            digest=hashlib.sha256(blob).digest()
            if digest in modules: continue
            subprocess.run(["spirv-val","--target-env","vulkan1.1","-"],input=blob,
                           check=True,capture_output=True,timeout=20)
            modules.add(digest)
    need(len(modules)>=2,"missing_programs")
    print("DECAL_ANDROID_VERIFIED",PIN,"routes",sum(decal.COUNTS),"modules",len(modules),"device_pixels=false")


if __name__=="__main__":
    args=list(map(Path,sys.argv[2:]))
    if sys.argv[1]=="stage": stage(*args)
    elif sys.argv[1]=="verify": verify(*args)
    else: raise SystemExit(2)
