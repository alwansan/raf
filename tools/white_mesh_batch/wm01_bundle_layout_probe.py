"""Compare pinned UnityPy convenience reader and actual serialized-file tables
on one newly built, source-free Android bundle. No private source asset input.
"""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
import UnityPy
from UnityPy.files.SerializedFile import SerializedFile
from UnityPy.files.BundleFile import BundleFile

def census(env):
    files=[];bundles=[];seen=set()
    def walk(x):
        if id(x) in seen:return
        seen.add(id(x))
        if isinstance(x,SerializedFile):files.append(x);return
        if isinstance(x,BundleFile):bundles.append(x)
        for f in getattr(x,"files",{}).values():walk(f)
    walk(env)
    for f in env.cabs.values():walk(f)
    objects=[o for f in files for o in f.objects.values()]
    direct=Counter(str(int(o.type)) for o in objects)
    convenience=Counter(str(int(o.type)) for o in env.objects)
    out=dict(serialized_files=len(files),bundle_files=len(bundles),direct_class_ids=dict(direct),environment_class_ids=dict(convenience),direct_assetbundle_count=direct.get("142",0),environment_assetbundle_count=convenience.get("142",0))
    return objects,out

def verify(project,private,run):
    p=project/"ProbeResults";b=p/"Private/wm01-layout";r=json.loads((p/"build-safe.json").read_text())
    assert r["run_id"]==run==(private/"editor-output-private").read_text().strip() and (private/"editor-exit-code").read_text().strip()=="0"
    assert r["status"]=="OBSERVED_AUTHORED_ANDROID_BUNDLE" and r["android_vulkan"] and r["names"]==5 and r["manifest_bundles"]==1
    raw=b.read_bytes();assert len(raw)==r["bundle_bytes"] and hashlib.sha256(raw).hexdigest()==r["bundle_sha256"]
    env=UnityPy.load(raw);objects,out=census(env)
    out.update(status="OBSERVED_AUTHORED_BUNDLE_LAYOUT",source_assets_authored=True,original_payload_exported=False,game_runtime=False,unity_version=r["unity_version"],bundle_bytes=len(raw),unityfs_header=raw.startswith(b"UnityFS\0"))
    expected={"wm01_shader":48,"wm01_native0":28,"wm01_native1":28,"wm01_material0":21,"wm01_routes":200}
    matches=[o for o in objects if int(o.type)==142]
    out["container_rows"]=0;out["address_matches"]=0;out["local_typed_addresses"]=0
    if len(matches)==1:
        owner=matches[0];t=owner.read_typetree();rows=t.get("m_Container",[])
        out["container_rows"]=len(rows)
        seen=set()
        for row in rows:
            if isinstance(row,(list,tuple)) and len(row)==2:key,info=row
            elif isinstance(row,dict) and set(row)=={"first","second"}:key,info=row["first"],row["second"]
            elif isinstance(row,dict) and set(row)=={"m_First","m_Second"}:key,info=row["m_First"],row["m_Second"]
            else:continue
            key=key.casefold()
            if key in seen:continue
            seen.add(key)
            if key not in expected:continue
            out["address_matches"]+=1
            pp=info["asset"];x=owner.assets_file.objects.get(pp["m_PathID"]) if pp["m_FileID"]==0 else None
            if x is not None and int(x.type)==expected[key]:out["local_typed_addresses"]+=1
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("project",type=Path);p.add_argument("private",type=Path);p.add_argument("run");a=p.parse_args()
    try:out=verify(a.project,a.private,a.run)
    except Exception as e:out=dict(status="INCONCLUSIVE",failure_type=type(e).__name__,source_assets_authored=True,game_runtime=False)
    (a.private/"layout-safe.json").write_text(json.dumps(out,sort_keys=True)+"\n")
    print("WM01_AUTHORED_ANDROID_BUNDLE_LAYOUT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="OBSERVED_AUTHORED_BUNDLE_LAYOUT" else 2
if __name__=="__main__":raise SystemExit(main())
