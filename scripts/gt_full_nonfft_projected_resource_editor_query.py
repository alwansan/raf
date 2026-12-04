"""Private query join: exact admitted seven GUID importer rows plus five source keys.

No original names/keys/GUIDs are printed. The remaining two candidates are
imported by asset path only; no synthetic source ResourceManager key.
"""
from pathlib import PurePosixPath
from scripts.gt_full_nonfft_projected_resource_keys import projected_keys
from scripts.gt_compute_resource_layout import portable
import re

def need(ok,code):
    if not ok:raise ValueError(code)

def editor_query(candidates,paths,groups,before,gids,pairs,qrows,project):
    rows,counts=projected_keys(candidates,paths,groups,before)
    need(set(gids)==set(paths) and len(set(gids.values()))==9 and all(re.fullmatch(r"[0-9a-f]{32}",g) for g in gids.values()),"guid_population")
    joined={r["source_path"]:r for r in rows}
    by_path={rel:k for k,rel in paths.items()}
    seen=set();destinations=set();out=[]
    need(len(pairs)==len(qrows)==7,"pair_population")
    for i,((old,new,code,meta),q) in enumerate(zip(pairs,qrows)):
        rel=old.relative_to(project/"Assets").as_posix()
        need(rel in by_path and groups[by_path[rel]]==0 and rel not in seen,"admitted_pair")
        seen.add(rel)
        need(new==old.with_suffix(".compute") and q["target"]==new.name and q["guid"]==gids[by_path[rel]] and q["file"]==str(i)+".compute","pair_identity")
        need(re.fullmatch(r"[A-Za-z0-9_ .()+-]{1,200}\.compute",q["target"]) and isinstance(code,bytes) and isinstance(meta,bytes),"pair_shape")
        if rel in joined:
            key=joined[rel]
            need(key["projected_path"]==new.relative_to(project/"Assets").as_posix()
                 and portable(key["key"]) and portable(key["exported_key"])
                 and PurePosixPath(key["exported_key"]).name+".compute"==q["target"],"key_join")
            dst="Assets/Resources/"+key["exported_key"]+".compute"
            out.append(dict(q,keyJoined=True,sourceKey=key["key"],exportedKey=key["exported_key"]))
        else:
            dst="Assets/Probe/"+str(i)+"/"+q["target"]
            out.append(dict(q,keyJoined=False,sourceKey="",exportedKey=""))
        need(dst.casefold() not in destinations,"editor_collision")
        destinations.add(dst.casefold())
    need(seen=={paths[k] for k in groups if groups[k]==0}
         and sum(r["keyJoined"] for r in out)==5 and len(destinations)==7,"query_partition")
    return out,counts
