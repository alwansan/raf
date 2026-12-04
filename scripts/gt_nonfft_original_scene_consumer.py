"""Join scene-local YAML IDs to exact original class114 objects and PPtrs.

No guessed field offsets. If custom typetree is opaque, record that separately.
All owner names, GUIDs, IDs and raw bytes remain private.
"""
from collections import Counter,defaultdict
import re
from pathlib import PurePosixPath
from scripts.gt_full_nonfft_scene_script_lineage import lineage_index
from scripts.gt_nonfft_same_export_importer import strict_yaml
from scripts.gt_zip2_payloads import fingerprint,safe

COLLECTION="AssetRipper.Export.UnityProjects.Project.SceneExportCollection"
JOIN=("absent","ambiguous","wrong_collection_class","invalid_source","exact_source")
SCRIPT=("header_unreadable","header_mismatch","header_exact")
FIELD=("tree_unreadable","script_tree_mismatch","field_absent_or_shape","field_target_mismatch","exact_named_pointer")

def need(ok,code):
    if not ok:raise ValueError(code)

def owner(name,known):
    if not isinstance(name,str) or not 0<len(name)<=1024 or any(c in name for c in "\0\r\n"):return None
    label=PurePosixPath(name.replace("\\","/")).name
    hits=[p for p in known if PurePosixPath(p).name==label]
    return hits[0] if len(hits)==1 else None

def scene_guid(project,before,rel):
    files,_=before
    p=project/(rel+".meta");safe(p)
    need(rel.endswith(".unity") and rel+".meta" in files and files[rel+".meta"][0]<=1024*1024 and fingerprint(p)==files[rel+".meta"],"scene_meta")
    root,q=strict_yaml(p.read_text(encoding="utf-8-sig"))
    d={k.value:v for k,v in root.value};g=getattr(d.get("guid"),"value",None)
    need(type(g) is str and re.fullmatch("[0-9a-f]{32}",g) is not None and int(g,16)!=0
         and q.get("fileFormatVersion")==2 and type(q.get("DefaultImporter")) is dict,"scene_meta")
    return g

def join(rows,trace,project,before,known):
    index=lineage_index(trace);counts=Counter();out=[];gs={}
    for r in rows:
        rel=r["scene_rel"]
        if rel not in gs:gs[rel]=scene_guid(project,before,rel)
        hits=index.get((gs[rel],r["scene_local_id"],2),[])
        if not hits:kind=JOIN[0]
        elif len(hits)!=1:kind=JOIN[1]
        else:
            h=hits[0];s=h.get("source")
            if h.get("class_id")!=114 or h.get("collection_type")!=COLLECTION or h.get("exportable") is not True:kind=JOIN[2]
            elif not isinstance(s,dict) or set(s)!={"owner","path_id"} or type(s["path_id"]) is not int or s["path_id"]!=r["scene_local_id"]:kind=JOIN[3]
            else:
                path=owner(s["owner"],known)
                if path is None or re.fullmatch(r"Raft_Data/level[0-9]+",path) is None:kind=JOIN[3]
                else:kind=JOIN[4];out.append(dict(r,consumer_owner=path,consumer_id=s["path_id"]))
        counts[kind]+=1
    need(len(gs)==3 and len(set(gs.values()))==3 and len(rows)==9 and sum(counts.values())==9,"scene_guid_partition")
    need(len({(r["consumer_owner"],r["consumer_id"],r["field"]) for r in out})==len(out),"consumer_duplicate")
    return out,[counts[k] for k in JOIN]

def ptr(value):
    if type(value) is not dict or set(value)!={"m_FileID","m_PathID"}:return None
    f,p=value["m_FileID"],value["m_PathID"]
    if type(f) is not int or type(p) is not int or f<0 or p==0:return None
    return f,p

def resolve(value,local,externals,known):
    v=ptr(value)
    if v is None:return None
    f,p=v
    if f==0:return local,p
    if f>len(externals):return None
    target=owner(externals[f-1],known)
    if target is None or sum(owner(e,known)==target for e in externals)!=1:return None
    return target,p

def field_kind(tree,field,local,externals,known,script,target):
    if not isinstance(tree,dict):return FIELD[0]
    if resolve(tree.get("m_Script"),local,externals,known)!=script:return FIELD[1]
    if field not in tree or ptr(tree[field]) is None:return FIELD[2]
    return FIELD[4] if resolve(tree[field],local,externals,known)==target else FIELD[3]

def report(rows,trace,project,before,source,records,known,gids):
    import UnityPy,hashlib
    resolved,j=join(rows,trace,project,before,known)
    reverse={v:("Raft_Data/"+k[0],k[1]) for k,v in gids.items()}
    need(len(reverse)==9,"compute_target_identity")
    by_owner=defaultdict(list);sc,fc=Counter(),Counter();missing=0;providers=0
    for r in resolved:by_owner[r["consumer_owner"]].append(r)
    for rel,rs in by_owner.items():
        p=source/rel[len("Raft_Data/"):]
        _,size,sha=records[rel];need(fingerprint(p)==(size,sha),"consumer_provider_digest")
        providers+=1;env=UnityPy.load(str(p));f=env.file
        need(len(f.externals)<=1024 and len(f.objects)<=500000,"consumer_population")
        ext=[getattr(x,"path",None) for x in f.externals]
        for r in rs:
            obj=f.objects.get(r["consumer_id"])
            if obj is None or obj.type.name!="MonoBehaviour" or not 0<obj.byte_size<=8*1024*1024:
                missing+=1;continue
            script=(owner(r["source_owner"],known),r["source_path_id"])
            need(script[0] is not None,"original_script_owner")
            target=reverse[r["target_guid"]]
            try:
                h=obj.parse_monobehaviour_head();v=h.m_Script
                sp=resolve({"m_FileID":v.m_FileID,"m_PathID":v.m_PathID},rel,ext,known)
            except Exception:
                sc[SCRIPT[0]]+=1;continue
            if sp!=script:sc[SCRIPT[1]]+=1;continue
            sc[SCRIPT[2]]+=1
            try:tree=obj.read_typetree(check_read=True)
            except Exception:tree=None
            fc[field_kind(tree,r["field"],rel,ext,known,script,target)]+=1
        del env
        need(fingerprint(p)==(size,sha),"consumer_provider_digest")
    need(missing+sum(sc.values())==len(resolved) and sum(fc.values())==sc[SCRIPT[2]],"consumer_partition")
    return dict(original_scene_trace_rows=sum(r.get("class_id")==114 for r in trace["objects"]),
                original_consumer_join_categories=j,original_consumer_providers_rehashed=providers,
                original_consumer_object_missing_or_invalid=missing,
                original_consumer_script_header_categories=[sc[k] for k in SCRIPT],
                original_consumer_named_field_categories=[fc[k] for k in FIELD],
                original_consumer_exact_named_pointer_rows=fc[FIELD[4]],
                original_consumer_source_scope_only=True,original_resource_bindings_verified=False)
