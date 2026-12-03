"""Read-only same-instance complete TerrainData file and direct pointer census.

No editor, staging of replacement assets, pointer edits, or original GUID
changes. Direct external provider presence is NOT transitive closure or
proof of original identity. Only fixed aggregate labels are emitted.
"""
import argparse,hashlib,json,re
from collections import Counter,defaultdict
from pathlib import Path

MAX_FILE=128*1024**2
MAX_TOTAL=1024**3
MAX_META=1024**2
MAX_META_TOTAL=128*1024**2
MAX_META_COUNT=100000
MAX_PTR=100000
DOC=re.compile(r"(?m)^--- !u!([0-9]+) &(-?[0-9]+)(?: stripped)?[ \t]*\r?\n")
GUID=re.compile(r"[0-9a-f]{32}")
META_GUID=re.compile(rb"(?m)^guid: ([0-9a-fA-F]{32})[ \t]*\r?$")
META_MAIN=re.compile(rb"(?m)^  mainObjectFileID: (-?[0-9]+)[ \t]*\r?$")
HEADER=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n","%YAML 1.1\r\n%TAG !u! tag:unity3d.com,2011:\r\n")
FAMILIES=("alpha","terrain_layers","detail_prototype","preload","other")
STANDALONE="terrain-alpha-native-text-first-actual-47024317373.json"
FIXTURE="terrain-alpha-local-link-fixture-actual-47027052124.json"
STANDALONE_SHA="ae056a2eb74adebe96cbfc927998174cb90147ac"
FIXTURE_SHA="c156460a36890a0328e5cf1430a53479daf2769e"
class Reject(ValueError):pass
def need(ok):
    if not ok:raise Reject("local_file_census_contract")
def sha(b):return hashlib.sha256(b).hexdigest()
def int64(x):
    need(type(x) is str and re.fullmatch(r"(?:0|-?[1-9][0-9]{0,18})",x))
    n=int(x);need(-(2**63)<=n<2**63);return n
def kind(cid):
    return {156:"terrain",28:"texture",1953259897:"terrain_layer"}.get(cid,"other")
def docs(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_FILE)
    text=raw.decode("utf-8-sig")
    h=list(DOC.finditer(text));need(0<len(h)<=65536 and text[:h[0].start()] in HEADER)
    out={}
    for i,x in enumerate(h):
        cid,fid=int(x[1]),int64(x[2])
        need(0<cid<=2**31-1 and fid!=0 and fid not in out and "stripped" not in x.group())
        out[fid]=(cid,text[x.end():h[i+1].start() if i+1<len(h) else len(text)])
    return out
def mapping(node):
    import yaml
    need(isinstance(node,yaml.MappingNode))
    d={}
    for k,v in node.value:
        need(isinstance(k,yaml.ScalarNode) and k.tag=="tag:yaml.org,2002:str" and k.value not in d)
        d[k.value]=v
    return d
def scalar(node):
    import yaml
    need(isinstance(node,yaml.ScalarNode) and node.tag=="tag:yaml.org,2002:str")
    return node.value
def tree(body):
    import yaml
    need(not any(isinstance(e,yaml.AliasEvent) for e in yaml.parse(body,Loader=yaml.BaseLoader)))
    return yaml.compose(body,Loader=yaml.BaseLoader)
def ptr(d):
    try:
        f=int64(scalar(d["fileID"]))
        if set(d)=={"fileID"}:return ("null",0,None) if f==0 else ("local",f,None)
        need(f!=0 and set(d)=={"fileID","guid","type"})
        g,t=scalar(d["guid"]),scalar(d["type"])
        need(GUID.fullmatch(g) and g!="0"*32 and t in ("2","3"))
        return ("external"+t,f,g)
    except Exception:return ("unproven",0,None)
def family(path):
    if path[:2]==("m_SplatDatabase","m_AlphaTextures"):return "alpha"
    if path[:2]==("m_SplatDatabase","m_TerrainLayers"):return "terrain_layers"
    if path[:2]==("m_DetailDatabase","m_DetailPrototypes"):return "detail_prototype"
    if path[:2]==("m_DetailDatabase","m_PreloadTextureAtlasData"):return "preload"
    return "other"
def references(node,path=(),depth=0):
    import yaml
    need(depth<=128)
    if isinstance(node,yaml.MappingNode):
        d=mapping(node)
        if "fileID" in d or "guid" in d:
            yield family(path),ptr(d);return
        for k,v in d.items():
            yield from references(v,path+(k,),depth+1)
    elif isinstance(node,yaml.SequenceNode):
        for v in node.value:yield from references(v,path,depth+1)
    else:need(isinstance(node,yaml.ScalarNode))
def file_census(raw,tid,ordered):
    need(len(ordered)==2 and len(set(ordered))==2 and tid not in ordered)
    ds=docs(raw)
    need(tid in ds and ds[tid][0]==156 and all(x in ds and ds[x][0]==28 for x in ordered))
    roots={fid:mapping(tree(body)) for fid,(cid,body) in ds.items()}
    need(all(len(root)==1 for root in roots.values()))
    terrain=roots[tid];need(set(terrain)=={"TerrainData"})
    db=mapping(mapping(terrain["TerrainData"])["m_SplatDatabase"])
    import yaml
    al=db["m_AlphaTextures"];need(isinstance(al,yaml.SequenceNode))
    need([ptr(mapping(x)) for x in al.value]==[("local",fid,None) for fid in ordered])
    for fid in ordered:need(set(roots[fid])=={"Texture2D"})
    doc_counts=Counter()
    for fid,(cid,_) in ds.items():
        doc_counts["selected_terrain" if fid==tid else "selected_alpha" if fid in ordered else "additional_"+kind(cid)]+=1
    counts=defaultdict(Counter);ext=[];n=0
    for fid,root in roots.items():
        for tag,(state,target,g) in references(next(iter(root.values()))):
            n+=1;need(n<=MAX_PTR)
            f=tag if fid==tid else "other"
            if state=="local":
                status=("local_selected_terrain" if target==tid else "local_selected_alpha" if target in ordered else
                        "local_additional_"+kind(ds[target][0]) if target in ds else "local_missing")
            elif state in ("external2","external3"):
                status=state;ext.append((f,state,target,g))
            else:status=state
            counts[f][status]+=1
    need(counts["alpha"]=={"local_selected_alpha":2})
    return dict(doc_counts),{f:dict(counts[f]) for f in FAMILIES},ext
def meta_fields(raw):
    gs=META_GUID.findall(raw);ms=META_MAIN.findall(raw)
    need(len(gs)==1)
    g=gs[0].decode().lower()
    need(GUID.fullmatch(g) and g!="0"*32)
    main=int64(ms[0].decode()) if len(ms)==1 else None
    return g,main
def safe(root,path):
    need(path.resolve().is_relative_to(root.resolve()))
    rel=path.relative_to(root);p=root
    for part in rel.parts:
        p=p/part;need(not p.is_symlink())
def bounded(root,path,limit=MAX_FILE):
    safe(root,path);need(path.is_file() and 0<path.stat().st_size<=limit)
    b=path.read_bytes();need(0<len(b)<=limit);return b
def protected_read(root,path,protected,limit=MAX_FILE):
    raw=bounded(root,path,limit);rel=path.relative_to(root).as_posix();h=sha(raw)
    need(rel not in protected or protected[rel][0]==h)
    protected[rel]=(h,len(raw));need(sum(v[1] for v in protected.values())<=MAX_TOTAL)
    return raw
def index_meta(project,wanted,protected):
    assets=project/"Assets";safe(project,assets);need(assets.is_dir())
    hits=defaultdict(list);n=total=0
    for p in assets.rglob("*.meta"):
        n+=1;need(n<=MAX_META_COUNT)
        b=bounded(project,p,MAX_META);total+=len(b);need(total<=MAX_META_TOTAL)
        gids={g.decode().lower() for g in META_GUID.findall(b)} & wanted
        for g in gids:
            hits[g].append(p)
            # Keep both conflicting meta files protected rather than pick one.
            protected_read(project,p,protected,MAX_META)
    return hits
def external_status(project,entry,paths,protected,cache):
    f,state,target,g=entry
    if not paths:return "external_provider_missing"
    if len(paths)!=1:return "external_provider_ambiguous"
    try:
        m=paths[0];raw=protected_read(project,m,protected,MAX_META);actual,_=meta_fields(raw)
        need(actual==g);p=Path(str(m)[:-5]);safe(project,p);need(p.is_file())
    except Exception:return "external_provider_unproven"
    if state=="external3":
        # A meta and file alone do not prove importer-generated subasset fileID.
        return "external3_file_meta_present_id_unproven"
    try:
        if p not in cache:cache[p]={k:v[0] for k,v in docs(protected_read(project,p,protected)).items()}
        cls=cache[p].get(target)
        if cls is None:return "external2_anchor_missing"
        return "external2_anchor_"+kind(cls)
    except Exception:return "external2_native_header_unproven"
def retained(a):
    r=a.s.c.pinned_json(a.ROOT/STANDALONE,STANDALONE_SHA);q=r["observed"]
    need(r["run"]==47024317373 and r["job"]==143973353803 and r["conclusion"]=="success" and
         q["status"]=="PASS_NATIVE_ALPHA_STANDALONE_SAVED" and q["public_exact"]==q["complete_saved"]==66 and
         q["independent_saved_matches"]=={k:66 for k in ("raw_bytes","raw_sha256","integers","sampler","extra")} and
         q["source_unchanged"] is q["protected_export_rehash"] is q["cleanup_exact"] is True and
         q["original_terrain_links_loaded"] is q["original_guid_preservation_proven"] is q["runtime_gpu_pixels_proven"] is False)
    r=a.s.c.pinned_json(a.ROOT/FIXTURE,FIXTURE_SHA);q=r["observed"]
    need(r["run"]==47027052124 and r["job"]==143982427797 and r["conclusion"]=="success" and
         r["source_free_controls_passed"]==19 and q["status"]=="OBSERVED_AUTHORED_ALPHA_LOCAL_LINK" and
         q["authored_representation"]=="non_yaml" and q["copy_asset_exact"] is q["copy_meta_guid_only"] is True and
         q["public_ordered_alpha_rows"]==8 and q["public_weight_observations"]==20480 and
         q["binary_ordered_local_alpha_rows"]==q["public_raw_saved_matches"]==4 and q["binary_payload_pair_matches"]==2 and
         q["original_inputs"] is q["original_terrain_links_loaded"] is q["full_dependency_closure_proven"] is False)
def run(args,q):
    from tools.gt_terrain_alpha_native_import import audit as a
    retained(a);counts,rows,catalog,prior=a.history()
    a.ex.verify_original(args.source,rows);a.ex.verify_staged(args.destination,rows)
    protected={}
    try:
        q["phase"]="same_instance"
        model=a.binding.source_model(args.destination,counts,rows,catalog,prior)
        tr,w1,b02=[a.ex.yaml_audit.read_trace(x) for x in (args.trace,args.w1,args.b02)]
        terrain,alpha=a.binding.mappings(model,tr,w1,b02)
        need(len({x[0] for x in terrain.values()})==33)
        wanted={x[0] for x in terrain.values()}
        metas=index_meta(args.project,wanted,protected)
        documents=Counter();families={f:Counter() for f in FAMILIES};externals=[];main=Counter();files=Counter()
        q["phase"]="whole_file_census"
        for key,targets in sorted(model.items()):
            g,tid,typ=terrain[key];need(typ==2 and len(metas[g])==1)
            p=Path(str(metas[g][0])[:-5]);need(p.suffix==".asset")
            got,mid=meta_fields(protected_read(args.project,metas[g][0],protected,MAX_META))
            need(got==g)
            ordered=[]
            for t in targets:
                ag,fid,at=alpha[t];need(ag==g and at==2);ordered.append(fid)
            raw=protected_read(args.project,p,protected)
            d,c,e=file_census(raw,tid,ordered);documents.update(d)
            main["terrain_main_id" if mid==tid else "main_id_absent_or_ambiguous" if mid is None else "different_main_id"]+=1
            files["terrain_and_two_alpha_only" if sum(d.values())==3 else "additional_documents_present"]+=1
            for f in FAMILIES:families[f].update(c[f])
            externals.extend(e);need(len(externals)<=MAX_PTR)
        need(documents["selected_terrain"]==33 and documents["selected_alpha"]==66 and families["alpha"]=={"local_selected_alpha":66})
        q["phase"]="direct_provider_census"
        gids={e[3] for e in externals};need(len(gids)<=4096)
        all_hits=index_meta(args.project,gids,protected);cache={}
        outcomes={f:Counter() for f in FAMILIES}
        for e in externals:outcomes[e[0]][external_status(args.project,e,all_hits.get(e[3],[]),protected,cache)]+=1
        need(sum(sum(x.values()) for x in outcomes.values())==len(externals))
        q.update(terrain_files=33,ordered_alpha_local_links=66,document_counts=dict(documents),
                 whole_file_shape_counts=dict(files),terrain_main_id_states=dict(main),
                 pointer_counts_by_family={f:dict(v) for f,v in families.items()},
                 direct_external_outcomes_by_family={f:dict(v) for f,v in outcomes.items()},
                 distinct_direct_external_guids=len(gids),direct_external_pointer_rows=len(externals))
        q["phase"]="export_rehash"
        for rel,(digest,n) in protected.items():
            raw=bounded(args.project,args.project/rel);need(len(raw)==n and sha(raw)==digest)
        q.update(protected_export_files=len(protected),protected_export_rehash=True)
    finally:
        a.ex.verify_staged(args.destination,rows);a.ex.verify_original(args.source,rows)
        q.update(source_unchanged=True,serialized_export_inputs_verified_unchanged=32)
    q.update(status="OBSERVED_TERRAIN_ALPHA_WHOLE_FILE_DIRECT_POINTER_CENSUS",phase="complete",diagnostic_complete=True)
def main():
    z=argparse.ArgumentParser()
    for k in ("source","destination","project","trace","w1","b02","report"):z.add_argument("--"+k,type=Path,required=True)
    args=z.parse_args()
    q=dict(status="INCONCLUSIVE_TERRAIN_ALPHA_WHOLE_FILE_CENSUS",phase="retained",diagnostic_complete=False,
           editor_started=False,original_assets_staged_for_editor=False,original_terrain_links_loaded=False,
           full_dependency_closure_proven=False,production_integration=False,device=False,XAPK=False)
    try:run(args,q)
    except Exception:q["failure_category"]="whole_file_or_direct_pointer_census_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_ALPHA_WHOLE_FILE_CENSUS "+json.dumps(q,sort_keys=True));return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
