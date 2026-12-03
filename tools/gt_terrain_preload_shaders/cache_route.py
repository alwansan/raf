"""Observe exact cache-hit tuples in one disposable, bounded same-export run.

No exporter decision is changed. A selected private target list is derived
only from authenticated local TerrainData pointers; raw IDs and trace lines
remain in runner-private scratch. The report contains fixed counts only.
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from tools.gt_terrain_preload_shaders import sequence as seq
from tools.gt_terrain_alpha_local_file_census import internal as old

a,c,need=old.a,old.c,old.need
REL=Path("Source/AssetRipper.Export.UnityProjects/EngineAssets/EngineAssetsExporter.cs")
BLOB="74181029996848ae223cc5f8019b6675d1d23170"
CACHE_REL=REL.with_name("PredefinedAssetCache.cs")
CACHE_BLOB="5c3f212eacf0762b82fe10222a08738f386090fd"
REDIRECT_REL=REL.parent.parent/"SingleRedirectExportCollection.cs"
REDIRECT_BLOB="58ecf9e070ec09699e83215af024bf5b11df3664"
RECEIPT=seq.a.ROOT/"terrain-preload-shader-sequence-actual-47034517544.json"
RECEIPT_SHA="c9f63b543d83aedcb3b130598a2d8e3d356d38aa"
MARKER="GT_TERRAIN_PRIVATE_CACHE_HIT"
ENV="RAFT_GT_TERRAIN_CACHE_TARGETS"
ANCHOR='\t\telse if (Cache.Contains(asset, out long exportID, out UnityGuid guid, out _))\n\t\t{\n'
INSERT='''\t\t\t// Diagnostic observation only; keep the original return and redirect.
\t\t\tif (asset is AssetRipper.SourceGenerated.Classes.ClassID_48.IShader &&
\t\t\t\tasset.Collection.Name == "sharedassets1.assets" &&
\t\t\t\tEnvironment.GetEnvironmentVariable("RAFT_GT_TERRAIN_CACHE_TARGETS") is string targets &&
\t\t\t\tSystem.IO.File.ReadAllLines(targets).Contains(asset.PathID.ToString(System.Globalization.CultureInfo.InvariantCulture)))
\t\t\t{
\t\t\t\tConsole.WriteLine("GT_TERRAIN_PRIVATE_CACHE_HIT|" +
\t\t\t\t\tasset.PathID.ToString(System.Globalization.CultureInfo.InvariantCulture) + "|" +
\t\t\t\t\texportID.ToString(System.Globalization.CultureInfo.InvariantCulture) + "|" + guid.ToString());
\t\t\t}
'''
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_CACHE_ROUTE"
ID_RE=re.compile(r"-?(?:0|[1-9][0-9]{0,18})\Z")
GUID_RE=re.compile(r"[0-9a-f]{32}\Z")
MAX_LOG=32*1024*1024

def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def compose(text):
    need(text.count(ANCHOR)==1 and MARKER not in text and ENV not in text)
    out=text.replace(ANCHOR,ANCHOR+INSERT)
    need(out.replace(INSERT,"")==text and out.count(MARKER)==out.count(ENV)==1)
    return out

def patch(root):
    from scripts.w1_stage_zip2_owners import safe
    for rel,pin in ((REL,BLOB),(CACHE_REL,CACHE_BLOB),(REDIRECT_REL,REDIRECT_BLOB)):
        path=root/rel;safe(path);need(path.is_file() and blob(path.read_bytes())==pin)
    path=root/REL
    new=compose(path.read_bytes().decode("utf-8")).encode("utf-8")
    path.write_bytes(new);need(path.read_bytes()==new)

def retained():
    old.retained()
    counts,rows,catalog=seq.retained()
    r=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=r["observed"]
    need(r["run"]==47034517544 and r["job"]==144007250931 and r["conclusion"]=="success"
         and r["new_controls_passed"]==12 and q["status"]==seq.PASS
         and q["terrain_documents"]==33 and q["source_preload_rows"]==363
         and q["ordinal_matches_to_local_anchor"]==q["ordinal_comparisons_to_local_anchor"]==330
         and q["sequence_comparison_counts"]=={"ordered_equal_local_anchor":33}
         and q["route_document_counts"]=={"all_local":2,"all_external":31}
         and q["external_path_spelling_counts"]=={"exact_bare_filename":310}
         and q["external_guid_shape_counts"]=={"zero16":310}
         and q["unanimous_distinct_local_anchor"] is True
         and q["source_unchanged"] is True and q["strict_acceptance_changed"] is False
         and q["external_candidate_provider_identity_proven"] is q["export_discrepancy_cause_proven"] is False)
    x,y,z,prior=a.history()
    need(x==counts and y==rows and z==catalog)
    return counts,rows,catalog,prior

def int_id(value):
    need(type(value) is str and ID_RE.fullmatch(value) is not None)
    n=int(value);need(-(2**63)<=n<2**63 and n!=0);return n

def read_targets(raw):
    need(type(raw) is str and len(raw)<=1024)
    lines=raw.splitlines();ids={int_id(x) for x in lines}
    need(len(lines)==len(ids)==10)
    return ids

def local_anchor(docs):
    need(len(docs)==2 and all(k[0]==seq.PROVIDER for k in docs))
    anchors=[]
    for arr in docs.values():
        need(len(arr)==11 and arr[0][0]=="engine_builtin_extra"
             and all(r[0]=="local_shader_header" and r[1][0]==seq.PROVIDER and r[2]==0 for r in arr[1:]))
        anchors.append(tuple(r[1][1] for r in arr[1:]))
    need(anchors[0]==anchors[1] and len(set(anchors[0]))==10)
    return anchors[0]

def private_targets(args):
    import UnityPy
    counts,rows,catalog,_=retained()
    a.ex.verify_original(args.source,rows);a.ex.verify_staged(args.destination,rows)
    with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
        env=UnityPy.load(str(args.destination/"Raft_Data"/seq.PROVIDER))
        anchor=local_anchor(seq.observe(env,seq.PROVIDER,catalog,counts[seq.PROVIDER]));del env
    a.ex.verify_original(args.source,rows);a.ex.verify_staged(args.destination,rows)
    text="".join(str(n)+"\n" for n in sorted(anchor));need(read_targets(text)==set(anchor))
    need(not args.targets.exists() and args.targets.parent.is_dir() and not args.targets.parent.is_symlink())
    fd=os.open(args.targets,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="ascii") as f:f.write(text)

def parse_events(raw,targets):
    need(type(raw) is str and len(raw)<=MAX_LOG)
    events={};n=0
    for line in raw.splitlines():
        if not line.startswith(MARKER+"|"):continue
        parts=line.split("|")
        need(len(parts)==4)
        src,dst=int_id(parts[1]),int_id(parts[2]);g=parts[3]
        need(src in targets and GUID_RE.fullmatch(g) is not None and g!="0"*32)
        v=(dst,g)
        need(src not in events or events[src]==v)
        events[src]=v;n+=1
        need(n<=10000)
    return events,n

def compare_row(source,exp_id,exp_guid,events,guids):
    st,key,_,src_id,*_=source
    fam=guids.get(exp_guid,"other_internal_guid")
    if st=="engine_builtin_extra":
        need(key is None)
        return "engine_same_path_candidate" if exp_id==src_id and fam=="engine_builtin_extra" else "engine_tuple_differs"
    need(st in ("local_shader_header","other_external") and key==(seq.PROVIDER,src_id))
    if src_id not in events:return "cache_event_missing"
    if events[src_id]!=(exp_id,exp_guid):return "cache_event_tuple_differs"
    if fam!="engine_builtin_extra":return "cache_tuple_nonbuiltin_family"
    if exp_id==src_id:return "cache_tuple_same_source_path_id"
    return "cache_tuple_exact_changed_path_id"

def compare(args,q):
    import UnityPy
    counts,rows,catalog,prior=retained()
    a.ex.verify_original(args.source,rows);a.ex.verify_staged(args.destination,rows)
    protected={}
    try:
        q["phase"]="private_cache_events"
        targets=read_targets(c.bounded(args.targets.parent,args.targets,1024).decode("ascii"))
        events,n=parse_events(c.bounded(args.log.parent,args.log,MAX_LOG).decode("utf-8",errors="replace"),targets)
        guids=old.constants(json.loads(c.bounded(args.public_contract.parent,args.public_contract,65536)))
        q.update(distinct_selected_targets=len(targets),distinct_cache_events=len(events),cache_event_observations=n)
        q["phase"]="same_instance_export_mapping"
        model=a.binding.source_model(args.destination,counts,rows,catalog,prior)
        tr,w1,b02=[a.ex.yaml_audit.read_trace(x) for x in (args.trace,args.w1,args.b02)]
        t,alpha=a.binding.mappings(model,tr,w1,b02);need(len({x[0] for x in t.values()})==33)
        metas=c.index_meta(args.project,{v[0] for v in t.values()},protected)
        exported={}
        for key,linked in sorted(model.items()):
            g,tid,typ=t[key];need(typ==2 and len(metas[g])==1)
            m=metas[g][0];p=Path(str(m)[:-5]);need(p.suffix==".asset")
            got,mid=c.meta_fields(c.protected_read(args.project,m,protected,c.MAX_META));need(got==g and mid==tid)
            order=[]
            for target in linked:
                ag,fid,at=alpha[target];need(ag==g and at==2);order.append(fid)
            raw=c.protected_read(args.project,p,protected)
            docs,counts2,_=c.file_census(raw,tid,order);need(docs=={"selected_terrain":1,"selected_alpha":2})
            hits=old.paths(raw,tid)
            need(len(hits)==11==sum(x.get("unproven",0) for x in counts2.values()))
            by_path={path:(fid,guid) for path,fid,guid in hits}
            need(set(by_path)=={(seq.a.FIELD,i) for i in range(11)})
            exported[key]=[by_path[(seq.a.FIELD,i)] for i in range(11)]
        need(len(exported)==33)
        q["phase"]="source_row_cache_join"
        sources={}
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            for owner in sorted(rows):
                env=UnityPy.load(str(args.destination/"Raft_Data"/owner))
                part=seq.observe(env,owner,catalog,counts[owner]);need(not set(sources)&set(part))
                sources.update(part);del env
        need(set(sources)==set(exported)==set(model))
        anchor=local_anchor({k:v for k,v in sources.items() if k[0]==seq.PROVIDER});need(set(anchor)==targets)
        outcomes=Counter();source_states=Counter();exp_states=Counter();different=0
        for key,arr in sources.items():
            need(tuple(x[1][1] for x in arr[1:])==anchor)
            for src,(eid,eg) in zip(arr,exported[key],strict=True):
                source_states[src[0]]+=1;exp_states[guids.get(eg,"other_internal_guid")]+=1
                different+=int(src[3]!=eid)
                outcomes[compare_row(src,eid,eg,events,guids)]+=1
        need(source_states==seq.a.EXPECTED and exp_states=={"engine_builtin_extra":363}
             and sum(outcomes.values())==363 and different==330)
        q.update(terrain_documents=33,source_preload_rows=363,strict_unproven_export_rows=363,
                 source_state_counts=dict(source_states),export_internal_guid_states=dict(exp_states),
                 different_source_export_path_id_rows=different,cache_join_states=dict(outcomes),
                 same_instance_export_sequence_comparison_performed=True,
                 distinct_cache_redirect_tuples=len(set(events.values())),
                 all_330_changed_rows_match_observed_cache_tuple=outcomes["cache_tuple_exact_changed_path_id"]==330 and len(events)==10,
                 engine_same_path_candidate_rows=outcomes["engine_same_path_candidate"])
        q["phase"]="export_rehash"
        for rel,(h,n) in protected.items():
            raw=c.bounded(args.project,args.project/rel);need(len(raw)==n and c.sha(raw)==h)
        q.update(protected_export_files=len(protected),protected_export_rehash=True)
    finally:
        a.ex.verify_staged(args.destination,rows);a.ex.verify_original(args.source,rows)
        q.update(source_unchanged=True,verified_source_owners=32)
    q.update(status=PASS,phase="complete",diagnostic_complete=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","targets","compare"))
    for k in ("tool-source","source","destination","targets","project","trace","w1","b02","public-contract","log","report"):
        p.add_argument("--"+k,type=Path)
    args=p.parse_args()
    if args.mode=="patch":
        patch(args.tool_source);print("GT_TERRAIN_CACHE_OBSERVER_PATCH_PASS");return 0
    if args.mode=="targets":
        try:private_targets(args)
        except Exception:print("GT_TERRAIN_CACHE_TARGET_SELECTION_INCONCLUSIVE");return 2
        print("GT_TERRAIN_CACHE_PRIVATE_TARGET_COUNT=10");return 0
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_CACHE_ROUTE",phase="retained",diagnostic_complete=False,
           strict_acceptance_changed=False,original_terrain_links_loaded=False,external_candidate_provider_identity_proven=False,
           shader_program_parity_proven=False,export_discrepancy_cause_proven=False,full_dependency_closure_proven=False,
           same_instance_export_sequence_comparison_performed=False,production_integration=False,device=False,unity=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="cache_route_or_same_instance_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_CACHE_ROUTE "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
