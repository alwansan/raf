"""Bounded second genuine export with exact source-identity joins.

The first export is only rematerialized to recover the exact private edge plan.
Never equate GUIDs across export instances. No source payloads or identifiers
leave the disposable runner. This is not Unity import or game rendering proof.
"""
import argparse,contextlib,json,os,re,shutil,unittest
from collections import Counter,defaultdict
from pathlib import Path
from scripts import gt_zip2_payloads as zip2
from scripts.gt_particle108_local_texture_document import strict_mapping
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_scene_admission_boundary as boundary
from tools.gt_full_b46_native_arrays import flagged_missing_scene_resource_expansion as expansion
from tools.gt_full_b46_native_arrays import flagged_actual_export_graph as baseline
from tools.gt_shader_fanout import audit as native

CAP=4*1024**3
def need(ok,code):gate.need(ok,code)

def exact_scope(plan,old,known):
    need(plan["schema"]==1 and len(plan["targets"])==839 and len(plan["origin_edges"])==34358,"expanded_scope")
    owners=set(plan["owners"]);providers=set(plan["providers"])
    need(len(owners)==len(plan["owners"]) and len(providers)==len(plan["providers"])==8 and not owners&providers,"expanded_scope")
    need(set(old["owners"])<owners and set(old["providers"])<providers,"expanded_scope")
    extra=providers-set(old["providers"]);newowners=owners-set(old["owners"])
    need(len(extra)==len(newowners)==7 and all(x in known for x in owners|providers),"expanded_scope")
    need(all(re.fullmatch(r"Raft_Data/[A-Za-z0-9_.-]+\.(?:resS|resource)",x) for x in extra),"expanded_provider_path")
    need(sum(known[x][1] for x in newowners)==192328272 and sum(known[x][1] for x in extra)==1611402512,"expanded_scope")
    size=sum(known[x][1] for x in owners|providers)
    need(size==3716750868 and size<=CAP,"expanded_budget")
    targets={tuple(x) for x in plan["targets"]}
    need(len(targets)==839 and Counter(x[0] for x in targets)=={43:636,21:203},"expanded_scope")
    edges=set()
    for row in plan["origin_edges"]:
        src=tuple(row["origin"]);target=tuple(row["target"]);ordinal=row["ordinal"];count=row["cardinality"]
        need(src[0] in (23,33) and target in targets and target[0]==(21 if src[0]==23 else 43),"expanded_edge_schema")
        need(type(ordinal) is int and type(count) is int and 0<=ordinal<count<=4096 and (src[0]!=33 or count==1),"expanded_edge_schema")
        need((src,ordinal) not in edges,"expanded_edge_schema");edges.add((src,ordinal))
    need({tuple(x["target"]) for x in plan["origin_edges"]}==targets,"expanded_scope")
    return owners,providers,extra,newowners,size

def read(a):
    p=a.private.resolve();known=zip2.manifest(a.zip2)
    plan=json.loads((p/"missing-scene-expansion-private.json").read_text())
    old=json.loads((p/"actual-export-plan.json").read_text())
    return p,known,plan,old,exact_scope(plan,old,known)

def prepare(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=read(a)
    root=p/"export-input"
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in set(old["owners"])|set(old["providers"])),"expanded_source_hash")
    # Free the first export and private logs before checking actual free space.
    shutil.rmtree(p/"export-project")
    for name in ("w1-private.json","renderer-private.json","texture-private.json","export-private.log"):
        (p/name).unlink()
    # The new checkout holds split provider files plus their reassembled copies.
    required=2*sum(known[x][1] for x in extra)+sum(known[x][1] for x in newowners)+4*1024**3
    free=shutil.disk_usage(p).free
    out.update(phase="disk_check",free_bytes=free,required_free_bytes=required,expanded_input_bytes=size)
    need(free>=required,"expanded_disk_budget")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as f:
        f.write("sparse<<GT_EXPANDED_PROVIDER_END\n/RAFT_FILE_MANIFEST.tsv\n")
        for x in sorted(extra):f.write("/Raft/"+x+"\n")
        f.write("GT_EXPANDED_PROVIDER_END\n")
    out.update(status="PREPARED_EXPANDED_EXPORT_ACQUISITION",phase="complete",new_owners=7,new_providers=7,baseline_export_discarded=True)

def assemble(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=read(a)
    need(zip2.manifest(a.providers)==known,"expanded_manifest")
    root=p/"export-input";src=p/"source-owners"/"Raft"
    out["phase"]="acquire"
    for x in sorted(newowners):
        need(not (root/x).exists() and zip2.fingerprint(src/x)==(known[x][1],known[x][2]),"expanded_source_hash")
        shutil.copyfile(src/x,root/x)
    acquired=zip2.stage(a.providers,p/"expanded-providers",sorted(extra),byte_budget=CAP)
    need(acquired["files_selected"]==7 and acquired["original_bytes_verified"]==1611402512,"expanded_acquisition")
    for x in sorted(extra):
        staged=p/"expanded-providers"/"Raft"/x
        need(not (root/x).exists(),"expanded_source_hash");os.replace(staged,root/x)
    need({x.relative_to(root).as_posix() for x in (root/"Raft_Data").iterdir() if x.is_file()}==owners|providers,"expanded_population")
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"expanded_source_hash")
    # All provider ranges must refer to the actual acquired authenticated files.
    extent_count=0;extent_bytes=0
    for row in plan["stream_extents"]:
        x=row["provider"];off=row["offset"];n=row["size"]
        need(x in providers and type(off) is int and type(n) is int and 0<=off and 0<n and off+n<=known[x][1],"expanded_extent")
        extent_count+=1;extent_bytes+=n
    need(extent_count==760 and extent_bytes==712746004,"expanded_extent")
    out.update(status="AUTHENTICATED_EXPANDED_EXPORT_INPUT",phase="complete",source_unchanged=True,expanded_input_bytes=size,owners=len(owners),providers=len(providers),declared_extents=extent_count,declared_extent_bytes=extent_bytes,all_provider_files_size_sha256_verified=True)

def target_maps(traces,requested):
    maps={};bad=set()
    for trace,classes in traces:
        t,b,_=gate.trace_index(trace,classes,{k for k in requested if k[0] in classes})
        need(not set(maps)&set(t),"expanded_trace_overlap")
        maps.update(t);bad.update(b)
    inverse=defaultdict(set)
    for k,v in maps.items():inverse[v].add(k)
    aliases={k for keys in inverse.values() if len(keys)>1 for k in keys}
    return maps,bad,aliases

def link_state(row,maps,bad,aliases,docs):
    src=tuple(row["origin"]);target=tuple(row["target"])
    if src in bad or target in bad:return "unproved_trace"
    if src in aliases or target in aliases:return "aliased_trace"
    if src not in maps:return "missing_origin_trace"
    if target not in maps:return "missing_target_trace"
    s=maps[src];t=maps[target]
    if s not in docs:return "missing_origin_document"
    if t not in docs:return "missing_target_document"
    if docs[s][0]!=src[0] or docs[t][0]!=target[0]:return "typed_document_drift"
    try:
        body=docs[s][1];field=expansion.FIELDS[src[0]][1]
        values=body[field] if src[0]==23 else [body[field]]
        if type(values) is not list or len(values)!=row["cardinality"]:return "slot_cardinality_drift"
        p=values[row["ordinal"]]
        if gate.doc_pointer(p,s[0])!=t:return "target_pointer_drift"
    except (ValueError,KeyError,TypeError,IndexError):return "pointer_unproved"
    return "exact_native_link"

def audit(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=read(a)
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"expanded_source_hash")
    if a.child!="success":
        out.update(phase="export_failed",status="INCONCLUSIVE_EXPANDED_EXPORT",source_unchanged=True)
        return
    rt=json.loads((p/"expanded-renderer-private.json").read_text())
    mt=json.loads((p/"expanded-w1-private.json").read_text())
    tt=json.loads((p/"expanded-texture-private.json").read_text())
    instance=rt["export_instance"]
    need(type(instance) is str and gate.GUID.fullmatch(instance) and instance!=gate.ZERO and instance==mt["export_instance"]==tt["export_instance"] and instance!=plan["baseline_export_instance"],"expanded_trace_instance")
    edges=plan["origin_edges"];targets={tuple(x) for x in plan["targets"]}
    requested=targets|{tuple(x["origin"]) for x in edges}
    maps,bad,aliases=target_maps(((rt,{23,33,43}),(mt,{21})),requested)
    from tools.gt_top_original_renderer.probe import actual_docs
    wanted=defaultdict(set)
    for k,(g,fid) in maps.items():
        if k not in aliases:wanted[g].add(fid)
    docs=actual_docs(project,wanted)
    states=Counter();exact_targets=set();by_class=defaultdict(Counter)
    for row in edges:
        s=link_state(row,maps,bad,aliases,docs);states[s]+=1
        by_class[str(row["origin"][0])][s]+=1
        if s=="exact_native_link":exact_targets.add(tuple(row["target"]))
    need(sum(states.values())==34358,"expanded_partition")
    # Also independently verify the original selected 630 links in this new instance.
    selected=gate.audit_project(old["rows"],mt,rt,project)
    # Direct dependency traces are census only; texture importer identity and
    # shader content are not validated by their presence.
    depkeys={tuple(x[1:]) for x in plan["direct_dependencies"]}
    depmaps,depbad,depaliases=target_maps(((mt,{48}),(tt,{28,84,89,117,187})),depkeys)
    dc=Counter()
    for k in depkeys:
        dc["alias" if k in depaliases else "unproved" if k in depbad else "trace_present" if k in depmaps else "trace_missing"]+=1
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"expanded_source_hash")
    out.update(status="OBSERVED_EXPANDED_GENUINE_SCENE_LINKS",phase="complete",source_unchanged=True,expanded_input_bytes=size,source_edges=34358,source_targets=839,unique_requested_trace_keys=len(requested),unique_mapped_trace_keys=len(maps),trace_aliases=len(aliases),trace_bad=len(bad),link_states=dict(states),link_states_by_origin_class={k:dict(v) for k,v in by_class.items()},targets_with_exact_links=len(exact_targets),all_expanded_links_exact=states["exact_native_link"]==34358 and len(exact_targets)==839,prior_selected_630_graph_exact=selected["all_native_graphs_exact"],prior_selected_graph_counts=selected["slot_states"],direct_dependency_trace_counts=dict(dc),source_shader_owner_absent_manifest=1,new_mesh_geometry_verified=False,new_material_saved_values_verified=False,original_full_scene_dependency_closure_verified=False,original_scene_import_verified=False)

class Controls(unittest.TestCase):
    def test_exact_and_cardinality(self):
        a=(23,"a",1);b=(21,"b",2);ga="a"*32;gb="b"*32
        row=dict(origin=list(a),ordinal=0,cardinality=1,target=list(b))
        maps={a:(ga,1),b:(gb,2)}
        docs={(ga,1):(23,{"m_Materials":[{"fileID":"2","guid":gb,"type":"2"}]}),(gb,2):(21,{})}
        self.assertEqual(link_state(row,maps,set(),set(),docs),"exact_native_link")
        self.assertEqual(link_state(row,maps,set(),{b},docs),"aliased_trace")
        self.assertEqual(link_state(row,maps,set(),set(),{(ga,1):docs[(ga,1)]}),"missing_target_document")
        row["cardinality"]=2
        self.assertEqual(link_state(row,maps,set(),set(),docs),"slot_cardinality_drift")
    def test_distinct_sources_cannot_alias(self):
        g="a"*32
        rows=[dict(class_id=43,source=dict(owner="a",path_id=i),export=dict(file_id=43,guid=g,type=2)) for i in (1,2)]
        keys={(43,"a",1),(43,"a",2)}
        m,b,aliases=target_maps(((dict(schema_version=1,objects=rows),{43}),),keys)
        self.assertEqual(aliases,keys)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("prepare","assemble","audit"))
    for k in ("zip2","private","out"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--providers",type=Path);ap.add_argument("--child",default="unknown")
    a=ap.parse_args();out=dict(status="INCONCLUSIVE_EXPANDED_GENUINE_SCENE_LINKS",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/("expanded-link-"+a.mode+".log")).open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            {"prepare":prepare,"assemble":assemble,"audit":audit}[a.mode](a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("expanded_scope","expanded_provider_path","expanded_budget","expanded_edge_schema","expanded_source_hash","expanded_disk_budget","expanded_manifest","expanded_acquisition","expanded_population","expanded_extent","expanded_trace_overlap","expanded_trace_instance","expanded_partition"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_EXPANDED_SCENE_LINKS "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
