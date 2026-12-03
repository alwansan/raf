"""Counterfactual: decline only ten authenticated shader cache redirects.

Disposable exporter only; normal exporter selection continues. Do not alter
source assets, other cache decisions, or strict pointer admission.
"""
import argparse,contextlib,json,os
from collections import Counter
from pathlib import Path
from tools.gt_terrain_preload_shaders import cache_route as r

a,c,need,seq=r.a,r.c,r.need,r.seq
old=r.old
RECEIPT=seq.a.ROOT/"terrain-preload-shader-cache-route-actual-47035925282.json"
RECEIPT_SHA="a223fca75358dc64fe86f4f4f1433cb5b0a8ba99"
MARKER="GT_TERRAIN_PRIVATE_CACHE_DECLINED"
INSERT=r.INSERT.replace(r.MARKER,MARKER).replace(
    "Diagnostic observation only; keep the original return and redirect.",
    "Scoped diagnostic: decline only the selected original shader cache hit.")
END='\t\t\t}\n'
need(INSERT.endswith(END))
INSERT=INSERT[:-len(END)]+'\t\t\t\tgoto returnFalse;\n'+END
PASS="OBSERVED_TERRAIN_PRELOAD_SHADER_SCOPED_CACHE_DECLINE"

def retained():
    plan=r.retained()
    h=seq.d.c.pinned_json(RECEIPT,RECEIPT_SHA);q=h["observed"]
    need(h["run"]==47035925282 and h["job"]==144011971859 and h["conclusion"]=="success"
         and h["new_controls_passed"]==11 and q["status"]==r.PASS
         and q["all_330_changed_rows_match_observed_cache_tuple"] is True
         and q["cache_join_states"]=={"cache_tuple_exact_changed_path_id":330,"engine_same_path_candidate":33}
         and q["distinct_cache_events"]==q["cache_event_observations"]==10
         and q["protected_export_files"]==66 and q["protected_export_rehash"] is True
         and q["source_unchanged"] is True and q["strict_acceptance_changed"] is False
         and q["export_discrepancy_cause_proven"] is False)
    return plan

def compose(text):
    need(text.count(r.ANCHOR)==1 and MARKER not in text and r.MARKER not in text and r.ENV not in text
         and text.count("returnFalse:")==1)
    out=text.replace(r.ANCHOR,r.ANCHOR+INSERT)
    need(out.replace(INSERT,"")==text and out.count(MARKER)==out.count(r.ENV)==1
         and INSERT.count("goto returnFalse;")==1)
    return out

def patch(root):
    from scripts.w1_stage_zip2_owners import safe
    for rel,pin in ((r.REL,r.BLOB),(r.CACHE_REL,r.CACHE_BLOB),(r.REDIRECT_REL,r.REDIRECT_BLOB)):
        p=root/rel;safe(p);need(p.is_file() and r.blob(p.read_bytes())==pin)
    p=root/r.REL;new=compose(p.read_bytes().decode("utf-8")).encode("utf-8")
    p.write_bytes(new);need(p.read_bytes()==new)

def events(raw,targets):
    need(type(raw) is str and len(raw)<=r.MAX_LOG)
    need(not any(x.startswith(r.MARKER+"|") for x in raw.splitlines()))
    return r.parse_events("\n".join(x.replace(MARKER,r.MARKER,1)
             for x in raw.splitlines() if x.startswith(MARKER+"|")),targets)

def trace_targets(w1,targets):
    need(type(w1) is dict and type(w1.get("objects")) is list)
    selected={};aliases=Counter()
    for row in w1["objects"]:
        need(type(row) is dict)
        try:p=a.ex.yaml_audit.trace_pointer(row["export"])
        except Exception:p=None
        if p is not None:aliases[p[:2]]+=1
        src=row.get("source")
        if not isinstance(src,dict) or src.get("owner")!=seq.PROVIDER or src.get("path_id") not in targets:continue
        ident=src["path_id"]
        need(type(ident) is int and set(src)=={"owner","path_id"} and row.get("class_id")==48
             and ident not in selected and row.get("exportable") is True and p is not None)
        selected[ident]=p
    need(set(selected)==targets and all(aliases[p[:2]]==1 for p in selected.values())
         and len({p[0] for p in selected.values()})==10)
    return selected

def provider(project,paths,pointer,protected):
    guid,fid,typ=pointer
    if len(paths)!=1:return "provider_missing_or_ambiguous"
    m=paths[0];meta=c.protected_read(project,m,protected,c.MAX_META)
    actual,main=c.meta_fields(meta);need(actual==guid)
    p=Path(str(m)[:-5])
    if not p.is_file():return "provider_file_missing"
    if typ==3 and p.suffix==".shader":
        raw=c.protected_read(project,p,protected);need(len(raw)>0)
        return "shader_file_meta_present_imported_id_unproven"
    if typ==2 and p.suffix==".asset":
        raw=c.protected_read(project,p,protected);ds=c.docs(raw)
        return "native_shader48_anchor" if fid in ds and ds[fid][0]==48 else "native_shader48_anchor_unproven"
    return "provider_representation_unproven"

def pointer_nodes(raw,tid):
    import yaml
    ds=c.docs(raw);need(tid in ds and ds[tid][0]==156)
    top=c.mapping(c.tree(ds[tid][1]));need(set(top)=={"TerrainData"})
    arr=c.mapping(top["TerrainData"])[seq.a.FIELD]
    need(isinstance(arr,yaml.SequenceNode) and len(arr.value)==11)
    return [c.mapping(x) for x in arr.value]

def compare_row(src,node,selected,guids):
    if src[0]=="engine_builtin_extra":
        x=old.internal(node)
        if x is not None and x[0]==src[3] and guids.get(x[1])=="engine_builtin_extra":
            return "engine_same_path_candidate"
        return "engine_tuple_differs"
    need(src[0] in ("local_shader_header","other_external") and src[1]==(seq.PROVIDER,src[3]))
    st,fid,g=c.ptr(node)
    if st not in ("external2","external3"):return "strict_external_pointer_unproven"
    return "exact_new_shader_trace_tuple" if (g,fid,int(st[-1]))==selected[src[3]] else "shader_trace_tuple_drift"

def compare(args,q):
    import UnityPy
    counts,rows,catalog,prior=retained()
    a.ex.verify_original(args.source,rows);a.ex.verify_staged(args.destination,rows)
    protected={}
    try:
        q["phase"]="private_decline_events"
        targets=r.read_targets(c.bounded(args.targets.parent,args.targets,1024).decode("ascii"))
        observed,n=events(c.bounded(args.log.parent,args.log,r.MAX_LOG).decode("utf-8",errors="replace"),targets)
        guids=old.constants(json.loads(c.bounded(args.public_contract.parent,args.public_contract,65536)))
        q.update(distinct_selected_targets=len(targets),distinct_declined_cache_targets=len(observed),decline_event_observations=n)
        need(set(observed)==targets and all(guids.get(g)=="engine_builtin_extra" and ident!=fid
             for ident,(fid,g) in observed.items()))
        q["phase"]="same_instance_trace"
        model=a.binding.source_model(args.destination,counts,rows,catalog,prior)
        tr,w1,b02=[a.ex.yaml_audit.read_trace(p) for p in (args.trace,args.w1,args.b02)]
        terrain,alpha=a.binding.mappings(model,tr,w1,b02)
        selected=trace_targets(w1,targets)
        need(not ({p[0] for p in selected.values()}&{p[0] for p in terrain.values()}))
        q.update(distinct_exportable_shader48_targets=len(selected),distinct_shader_export_guids=len({p[0] for p in selected.values()}))
        metas=c.index_meta(args.project,{v[0] for v in terrain.values()}|{p[0] for p in selected.values()},protected)
        q["phase"]="shader_provider_files"
        providers=Counter(provider(args.project,metas[p[0]],p,protected) for p in selected.values())
        q.update(shader_provider_states=dict(providers))
        q["phase"]="source_to_export_ordinal_join"
        sources={}
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            for owner in sorted(rows):
                env=UnityPy.load(str(args.destination/"Raft_Data"/owner))
                part=seq.observe(env,owner,catalog,counts[owner]);need(not set(sources)&set(part))
                sources.update(part);del env
        need(set(sources)==set(model)==set(terrain) and len(sources)==33)
        anchor=r.local_anchor({k:v for k,v in sources.items() if k[0]==seq.PROVIDER});need(set(anchor)==targets)
        outcomes=Counter();route=Counter()
        for key,linked in sorted(model.items()):
            g,tid,typ=terrain[key];need(typ==2 and len(metas[g])==1)
            m=metas[g][0];p=Path(str(m)[:-5]);need(p.suffix==".asset")
            got,mid=c.meta_fields(c.protected_read(args.project,m,protected,c.MAX_META));need(got==g and mid==tid)
            order=[]
            for target in linked:
                ag,fid,at=alpha[target];need(ag==g and at==2);order.append(fid)
            raw=c.protected_read(args.project,p,protected)
            docs,_,_=c.file_census(raw,tid,order);need(docs=={"selected_terrain":1,"selected_alpha":2})
            src=sources[key];need(tuple(x[1][1] for x in src[1:])==anchor)
            for row,node in zip(src,pointer_nodes(raw,tid),strict=True):
                route[row[0]]+=1;outcomes[compare_row(row,node,selected,guids)]+=1
        need(route==seq.a.EXPECTED and sum(outcomes.values())==363)
        good=providers["shader_file_meta_present_imported_id_unproven"]+providers["native_shader48_anchor"]
        q.update(terrain_documents=33,source_preload_rows=363,source_state_counts=dict(route),
            strict_row_outcomes=dict(outcomes),distinct_direct_shader_providers_present=good,
            scoped_export_pointer_recovery_observed=(outcomes=={"engine_same_path_candidate":33,"exact_new_shader_trace_tuple":330} and good==10),
            all_330_targeted_rows_match_exportable_trace=outcomes["exact_new_shader_trace_tuple"]==330,
            engine_same_path_candidate_rows=outcomes["engine_same_path_candidate"],
            imported_shader_subasset_identity_proven=False)
        q["phase"]="export_rehash"
        for rel,(h,n) in protected.items():
            raw=c.bounded(args.project,args.project/rel);need(len(raw)==n and c.sha(raw)==h)
        q.update(protected_export_files=len(protected),protected_export_rehash=True)
    finally:
        a.ex.verify_staged(args.destination,rows);a.ex.verify_original(args.source,rows)
        q.update(source_unchanged=True,verified_source_owners=32)
    q.update(status=PASS,phase="complete",diagnostic_complete=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","compare"))
    for k in ("tool-source","source","destination","targets","project","trace","w1","b02","public-contract","log","report"):
        p.add_argument("--"+k,type=Path)
    args=p.parse_args()
    if args.mode=="patch":
        patch(args.tool_source);print("GT_TERRAIN_SCOPED_CACHE_DECLINE_PATCH_PASS");return 0
    q=dict(status="INCONCLUSIVE_TERRAIN_PRELOAD_SHADER_SCOPED_CACHE_DECLINE",phase="retained",diagnostic_complete=False,
        strict_acceptance_changed=False,engine_cache_globally_disabled=False,original_terrain_links_loaded=False,
        external_candidate_provider_identity_proven=False,shader_program_parity_proven=False,
        full_dependency_closure_proven=False,production_integration=False,device=False,unity=False,XAPK=False)
    try:compare(args,q)
    except Exception:q["failure_category"]="scoped_cache_decline_or_export_contract_unproven"
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print("GT_TERRAIN_PRELOAD_SHADER_SCOPED_CACHE_DECLINE "+json.dumps(q,sort_keys=True))
    return 0 if q["diagnostic_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
