"""Bounded original-scene camera component/viewport census. Private tuple never exported."""
import argparse,contextlib,csv,hashlib,io,json,math,sys,tempfile
from collections import Counter
from pathlib import Path
from scripts.b21_scene_lightmap_links import PIN as EARLY
from tools.gt_remaining_scene_lighting import audit as scene
from tools.gt_volumetric_fog_scene_state import audit as fog
from scripts.gt_original_postfx_vendor_topology import SHADER_OWNERS,manifest,fingerprint,safe
need=scene.need
FLAGS=dict(runtime_component_identity_verified=False,runtime_dimensions_verified=False,runtime_viewport_verified=False,native_spatial_layout_verified=False,original_resource_contents_verified=False,private_names_ids_or_values_exported=False,production=False,game=False,device=False,XAPK=False)
SCRIPT_BINS=("unknown_header","invalid_pointer","local_unresolved","external_unresolved","resolved_nonmatch","exact_match")
OWNER_BINS=("unresolved_owner","unverified_backlink","zero_camera","multiple_cameras","unverified_camera_backlink","one_exact_local_camera")
RECT_BINS=("unknown","full_normalized","partial_normalized","other_finite")
TARGET_BINS=("unknown","null","nonnull_serialized")
BOOL_BINS=("unknown","disabled","enabled")

def pointer(p):
    if type(p) is not dict:return None
    f,n=p.get("m_FileID"),p.get("m_PathID")
    if type(f) is not int or not 0<=f<2**31 or not scene.int64(n):return None
    if n==0 and f:return None
    return f,n

def read(o):
    try:
        d=o.read_typetree(check_read=False)
        return d if type(d) is dict else None
    except Exception:return None

def script_tuple(d):
    if type(d) is not dict:return None
    a,b,c=(d.get(k) for k in ("m_AssemblyName","m_Namespace","m_ClassName"))
    if not all(type(x) is str and len(x)<=1024 for x in (a,b,c)) or not a or not c:return None
    return a,b,c

def external_name(ext):
    # No basename guessing or case folding: accept only a unique direct file
    # name or exact path matching the already authenticated owner file.
    p=getattr(ext,"path",None)
    if type(p) is not str or p not in SHADER_OWNERS:return None
    return p

def resolve_script(p,local,external,catalog):
    q=pointer(p)
    if q is None or q[1]==0:return 1,None
    f,n=q
    if not f:
        if n not in local:return 2,None
        d=local[n]
        return (4,d) if d is not None else (2,None)
    if not 1<=f<=len(external):return 3,None
    name=external_name(external[f-1])
    if name is None or name not in catalog:return 3,None
    d=catalog[name].get(n)
    return (4,d) if d is not None else (3,None)

def rect_category(d):
    r=d.get("m_NormalizedViewPortRect")
    if type(r) is not dict:return 0
    v=tuple(r.get(k) for k in ("x","y","width","height"))
    if not all(type(x) in (int,float) and math.isfinite(x) for x in v):return 0
    if v==(0,0,1,1):return 1
    x,y,w,h=v
    return 2 if min(x,y)>=0 and min(w,h)>0 and x+w<=1 and y+h<=1 else 3

def target_category(d):
    p=pointer(d.get("m_TargetTexture"))
    return 0 if p is None else 1 if p==(0,0) else 2

def bool_category(x):
    return 1 if type(x) in (bool,int) and x==0 else 2 if type(x) in (bool,int) and x==1 else 0

def component_ids(d):
    if type(d) is not dict or type(d.get("m_Component")) is not list:return None
    rows=d["m_Component"]
    if len(rows)>4096:return None
    out=[]
    for row in rows:
        p=pointer(row.get("component")) if type(row) is dict else None
        if p is None or p[0]!=0 or p[1]==0 or p[1] in out:return None
        out.append(p[1])
    return out

def owner_camera(table,behaviour,d):
    p=pointer(d.get("m_GameObject"))
    if p is None or p[0] or p[1] not in table or scene.kind(table[p[1]])!=("GameObject",1):return 0,None
    go=read(table[p[1]]);ids=component_ids(go)
    if ids is None or behaviour not in ids or any(n not in table for n in ids):return 1,None
    cams=[n for n in ids if scene.kind(table[n])==("Camera",20)]
    if not cams:return 2,None
    if len(cams)!=1:return 3,None
    cam=read(table[cams[0]])
    if cam is None or pointer(cam.get("m_GameObject"))!=p:return 4,None
    return 5,cam

def selftest():
    from types import SimpleNamespace as N
    t=("Assembly-CSharp.dll","Fixture","Owner");name=next(iter(SHADER_OWNERS))
    cat={name:{9:t}};ext=[N(path=name)]
    def ptr(f,p):return {"m_FileID":f,"m_PathID":p}
    assert pointer(ptr(0,9))==(0,9) and pointer(ptr(1,0)) is None
    assert script_tuple(dict(m_AssemblyName=t[0],m_Namespace=t[1],m_ClassName=t[2]))==t
    assert resolve_script(ptr(1,9),{},ext,cat)==(4,t)
    assert resolve_script(ptr(1,9),{},[N(path="untrusted/"+name)],cat)==(3,None)
    assert resolve_script(ptr(2,9),{},ext,cat)==(3,None)
    assert resolve_script(ptr(0,9),{9:t},ext,cat)==(4,t)
    assert resolve_script(ptr(0,10),{9:t},ext,cat)==(2,None)
    def r(x,y,w,h):return {"m_NormalizedViewPortRect":dict(x=x,y=y,width=w,height=h)}
    assert [rect_category(r(*a)) for a in ((0,0,1,1),(0,.25,1,.5),(0,0,2,1),(0,0,float("nan"),1))]==[1,2,3,0]
    assert [target_category({"m_TargetTexture":p}) for p in (ptr(0,0),ptr(1,9),ptr(1,0))]==[1,2,0]
    assert component_ids({"m_Component":[{"component":ptr(0,1)},{"component":ptr(0,1)}]}) is None
    class Obj:
        def __init__(self,n,v,d):self.type=N(name=n,value=v);self.d=d
        def read_typetree(self,**kw):return self.d
    go={"m_Component":[{"component":ptr(0,1)},{"component":ptr(0,2)}]}
    table={1:Obj("MonoBehaviour",114,{}),2:Obj("Camera",20,{"m_GameObject":ptr(0,3)}),3:Obj("GameObject",1,go)}
    d={"m_GameObject":ptr(0,3)}
    assert owner_camera(table,1,d)[0]==5
    table[2].d["m_GameObject"]=ptr(0,4);assert owner_camera(table,1,d)[0]==4
    assert owner_camera(table,7,d)[0]==1
    print("GT_CAMERA_SCENE_JOIN_CONTROLS_PASS=13")

def scripts(objects):
    return {n:script_tuple(read(o)) for n,o in objects.items() if scene.kind(o)==("MonoScript",115)}

def run(a):
    import UnityPy
    p=json.loads(a.private_owner.read_text());need(set(p)=={"assembly","ns","name"} and p["assembly"]=="Assembly-CSharp.dll" and all(type(v) is str and len(v)<=1024 for v in p.values()) and p["name"],"camera_scene_tuple")
    target=(p["assembly"],p["ns"],p["name"])
    prov=json.loads(a.provider.read_text())["component_receiver"]
    need(prov["private_type_tuple_staged"] is True,"camera_scene_private")
    catalog={};mt=manifest(a.asset_checkout)
    for name,pin in SHADER_OWNERS.items():
        path=a.assets/name;safe(path);need(mt.get("Raft_Data/"+name,())[1:]==pin and fingerprint(path)==pin,"camera_asset_pin")
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            env=UnityPy.load(str(path));objs=env.file.objects;need(len(objs)<=scene.MAX_OBJECTS,"camera_asset_objects");catalog[name]=scripts(objs);del objs,env
        need(fingerprint(path)==pin,"camera_asset_rehash")
    root=a.scenes;need(fog.git(root,"rev-parse","HEAD")==scene.PIN,"camera_scene_commit")
    later=scene.load_pins(fog.PINS,root)
    early=[dict(level=i,kind="plain",bytes=EARLY["level"+str(i)][0],sha256=EARLY["level"+str(i)][1],git_object=fog.OIDS[i]) for i in range(6)]
    with (root/"RAFT_FILE_MANIFEST.tsv").open(newline="") as f:mt={r["relative_path_under_Raft"]:r for r in csv.DictReader(f,delimiter="\t")}
    for row in early:
        r=mt["Raft_Data/level"+str(row["level"])];need((r["kind"],int(r["bytes"]),r["sha256"])==(row["kind"],row["bytes"],row["sha256"]),"camera_scene_early_manifest")
    rows=early+later;need([r["level"] for r in rows]==list(range(40)) and sum(r["bytes"] for r in rows)==233237972,"camera_scene_population")
    need({x.name for x in (root/"Raft/Raft_Data").iterdir()}=={"level"+str(i) for i in range(40)},"camera_scene_checkout")
    sc=Counter();owners=Counter();rect=Counter();targettex=Counter();enabled=Counter();matches=0;match_scenes=0;camera_scenes=0;unchanged=0;headers=0;local_script_matches=0
    with tempfile.TemporaryDirectory(prefix="gt-camera-scenes-") as td:
        for row in rows:
            rel="Raft/Raft_Data/level"+str(row["level"])
            fog.tree_entry(root,rel,row["git_object"],"blob" if row["kind"]=="plain" else "tree")
            for part in row.get("parts",[]):fog.tree_entry(root,rel+"/"+part["name"],part["blob"],"blob")
            with scene.verified_scene(root,row,Path(td)) as path:
                sm=cm=0
                with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                    env=UnityPy.load(str(path));objs=env.file.objects;need(len(objs)<=scene.MAX_OBJECTS,"camera_scene_objects")
                    local=scripts(objs);local_script_matches+=sum(v==target for v in local.values())
                    for n,o in objs.items():
                        if scene.kind(o)!=("MonoBehaviour",114):continue
                        headers+=1;d=read(o)
                        if d is None or "m_Script" not in d:sc[0]+=1;continue
                        k,s=resolve_script(d["m_Script"],local,env.file.externals,catalog)
                        if s==target:k=5
                        sc[k]+=1
                        if k!=5:continue
                        matches+=1;sm+=1
                        k,cam=owner_camera(objs,n,d);owners[k]+=1
                        if cam is not None:cm+=1;rect[rect_category(cam)]+=1;targettex[target_category(cam)]+=1;enabled[bool_category(cam.get("m_Enabled"))]+=1
                    del local,objs,env
                need(scene.hash_file(path,row["bytes"])==row["sha256"],"camera_scene_postread")
                unchanged+=1;match_scenes+=int(sm>0);camera_scenes+=int(cm>0)
    q=dict(status="OBSERVED_BOUNDED_SOURCE_CAMERA_SCENE_JOIN",source_commit=scene.PIN,manifest_blob=scene.MANIFEST_BLOB,authenticated_scenes=40,source_unchanged_scenes=unchanged,verified_scene_bytes=233237972,authenticated_asset_owners=len(catalog),catalog_script_headers=sum(len(x) for x in catalog.values()),catalog_script_tuple_matches=sum(v==target for x in catalog.values() for v in x.values()),local_script_tuple_matches=local_script_matches,mono_behaviour_headers=headers,script_columns=list(SCRIPT_BINS),script_counts=[sc[i] for i in range(len(SCRIPT_BINS))],exact_matching_behaviours=matches,scenes_with_matching_behaviours=match_scenes,owner_columns=list(OWNER_BINS),owner_counts=[owners[i] for i in range(len(OWNER_BINS))],scenes_with_exact_local_camera=camera_scenes,rect_columns=list(RECT_BINS),rect_counts=[rect[i] for i in range(len(RECT_BINS))],target_columns=list(TARGET_BINS),target_counts=[targettex[i] for i in range(len(TARGET_BINS))],enabled_columns=list(BOOL_BINS),enabled_counts=[enabled[i] for i in range(len(BOOL_BINS))],exact_this_getcomponent_stores=prov["exact_this_getcomponent_stores"],external_provider_scope_complete=False,**FLAGS)
    a.output.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_CAMERA_SCENE_JOIN_OBSERVED")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("private-owner","provider","scenes","assets","asset-checkout","output"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    try:
        if a.selftest:selftest()
        else:run(a)
    except Exception as e:
        if a.selftest:raise
        print("GT_CAMERA_SCENE_JOIN_INCONCLUSIVE "+type(e).__name__,file=sys.stderr);raise SystemExit(2) from None
