"""Count the whole actual traced scene container reference boundary.
No original content, GUID, fileID, path or arbitrary exception text is published.
A static anchor or planned asset target is not an actual Unity import proof.
"""
import argparse,contextlib,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_scene_admission_boundary as boundary
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts import gt_zip2_payloads as zip2

def need(ok,code):gate.need(ok,code)

def plan_keys(plan):
    normalized=gate.source_scope(plan["rows"])
    render={k for row in normalized for k in row[:2]}
    meshes={row[2] for row in normalized}
    material_shader={k for row in normalized for k in row[3:]}
    textures={tuple(x) for x in plan["texture_targets"]}
    need(len(render)==1260 and len(meshes)==130 and len(material_shader)==17 and len(textures)==49,"boundary_scope")
    return render,meshes,material_shader,textures

def exact_index(trace,classes,keys):
    targets,bad,_=gate.trace_index(trace,classes,keys)
    need(not bad and set(targets)==keys and len(set(targets.values()))==len(keys),"boundary_trace")
    return targets

def known_registry(project):
    paths,_=native.registry.physical_entries(project/"Assets")
    registry={};duplicates=set()
    for p in paths:
        if p.suffix!=".meta":continue
        text=native.snapshot(p,4*1024*1024).decode("utf-8-sig").replace("\r\n","\n")
        g,folder=native.registry.meta_identity(text)
        if folder:continue
        target=p.with_suffix("")
        need(target in paths,"boundary_registry")
        if g in registry:duplicates.add(g)
        else:registry[g]=target
    return registry,duplicates


# Fixed field roles only; arbitrary private field names never become report keys.
ROLES=frozenset(("m_Mesh","m_Materials","m_Script","m_Shader","m_Texture","m_Avatar","m_Controller","m_Animation","m_Sprite","m_Font","m_PrefabInstance","m_SourcePrefab","m_CorrespondingSourceObject"))
UNRESOLVED=frozenset(("missing_export_guid","other_export_guid_unadmitted","builtin_unverified","admitted_identity_type3_unverified","missing_container_anchor","external_container_stripped_anchor"))
MAX_NATIVE_BYTES=512*1024*1024

def field_pointers(tree):
    # Retain the top-level field role of each occurrence, not arbitrary property paths.
    body=next(iter(tree.values()))
    for field,value in body.items():
        role=field if type(field) is str and field in ROLES else "other"
        for ptr in boundary.pointers(value):yield role,ptr

def collect(documents,admitted,registry,duplicates,parse):
    containers={};bodies={}
    for g,raw in documents.items():containers[g],bodies[g]=boundary.split_documents(raw)
    counts=Counter();targets=defaultdict(Counter);role_counts=defaultdict(Counter);selected=Counter();known=set(registry)-duplicates
    for g,rows in bodies.items():
        local=containers[g]
        for fid,body in rows.items():
            counts["documents"]+=1;cls,strip=local[fid]
            try:
                tree=parse(body)
                need(type(tree) is dict and len(tree)==1 and type(next(iter(tree.values()))) is dict,"dependency_tree")
                observations=[(role,p,boundary.classify(p,local,admitted,containers,known)) for role,p in field_pointers(tree)]
            except (KeyError,TypeError,ValueError,OverflowError):
                counts["unparsed_documents"]+=1;continue
            counts["parsed_documents"]+=1
            for role,p,state in observations:
                counts[state]+=1
                if state not in UNRESOLVED:continue
                # These states have already passed the external PPtr schema.
                key=(p["guid"].lower(),p["fileID"],p["type"])
                targets[key][state]+=1
                role_counts[state][role]+=1
                selected[str(cls)]+=1
    return counts,targets,role_counts,selected

def trace_reverse(traces,wanted):
    exact=defaultdict(set);guid_only=set();noncanonical=set()
    for trace in traces:
        need(trace.get("schema_version")==1 and type(trace.get("objects")) is list and len(trace["objects"])<=2000000,"dependency_trace")
        for row in trace["objects"]:
            try:g,fid=gate.trace_target(row["export"])
            except (KeyError,TypeError,ValueError):continue
            if g not in wanted:continue
            guid_only.add(g)
            try:
                cls=row["class_id"];owner,pid=gate.trace_source(row["source"])
                need(type(cls) is int and cls>0,"dependency_trace")
            except (KeyError,TypeError,ValueError):
                noncanonical.add((g,fid));continue
            exact[(g,fid)].add((cls,owner,pid))
    return exact,guid_only,noncanonical

def source_proofs(root,plan,exact):
    # Rejoin only exact trace source identities to pinned source owners.
    # Generated/unadmitted owners are classified, never guessed or acquired.
    import UnityPy
    owners={Path(x).name for x in plan["owners"]}
    requested=defaultdict(set)
    for values in exact.values():
        for cls,owner,pid in values:
            if owner in owners:requested[owner].add((cls,pid))
    proved=set();unreadable=set()
    for owner,rows in sorted(requested.items()):
        try:
            env=UnityPy.load(str(root/"Raft_Data"/owner))
            for cls,pid in rows:
                o=env.file.objects.get(pid)
                if o is not None and int(o.type)==cls:proved.add((cls,owner,pid))
            del env
        except (OSError,KeyError,TypeError,ValueError,AttributeError,OverflowError):
            unreadable.add(owner)
    return owners,proved,unreadable

def trace_state(g,fid,exact,guid_only,noncanonical,owners,proved,unreadable):
    values=exact.get((g,fid),set())
    if (g,fid) in noncanonical:return "trace_noncanonical_or_mixed"
    if len(values)>1:return "trace_source_alias"
    if not values:return "trace_guid_only" if g in guid_only else "no_exact_trace"
    cls,owner,pid=next(iter(values))
    if owner not in owners:return "trace_source_owner_outside_bounded_input"
    if owner in unreadable:return "trace_source_owner_unreadable"
    return "trace_exact_typed_original_object" if (cls,owner,pid) in proved else "trace_source_object_unproved"

def physical_state(g,fid,registry,duplicates,cache,budget):
    if g in duplicates:return "duplicate_registry_guid"
    if g not in registry:return "no_physical_export_guid"
    if g not in cache:
        path=registry[g]
        try:
            with path.open("rb") as f:prefix=f.read(16)
            if not prefix.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"):
                cache[g]=("importer_or_non_yaml_asset_unverified",None)
            else:
                size=path.stat().st_size
                if size>native.MAX_FILE or budget[0]+size>MAX_NATIVE_BYTES:
                    cache[g]=("native_anchor_budget_unproved",None)
                else:
                    raw=native.snapshot(path,native.MAX_FILE);budget[0]+=len(raw)
                    headers,_=boundary.split_documents(raw)
                    cache[g]=("native",headers)
        except (OSError,ValueError,TypeError,UnicodeError,OverflowError):
            cache[g]=("physical_document_unproved",None)
    status,headers=cache[g]
    if status!="native":return status
    if fid not in headers:return "physical_native_anchor_missing"
    return "physical_native_stripped_anchor" if headers[fid][1] else "physical_native_anchor_present"

def refine(documents,admitted,registry,duplicates,parse,traces,root,plan):
    counts,targets,roles,source_classes=collect(documents,admitted,registry,duplicates,parse)
    wanted={g for g,fid,t in targets if g not in boundary.BUILTINS}
    exact,guid_only,noncanonical=trace_reverse(traces,wanted)
    owners,proved,unreadable=source_proofs(root,plan,exact)
    cache={};budget=[0];summary={};by_state=defaultdict(Counter)
    for (g,fid,t),rows in targets.items():
        for state,n in rows.items():
            k=by_state[state];k["occurrences"]+=n;k["unique_typed_targets"]+=1;k["type_"+str(t)]+=n
            if state=="builtin_unverified":
                ts="builtin_unverified";ps="builtin_unverified"
            else:
                ts=trace_state(g,fid,exact,guid_only,noncanonical,owners,proved,unreadable)
                ps=physical_state(g,fid,registry,duplicates,cache,budget)
            k["trace_"+ts]+=n;k["physical_"+ps]+=n
            k["unique_trace_"+ts]+=1;k["unique_physical_"+ps]+=1
    for state,k in by_state.items():
        need(k["occurrences"]==counts[state],"dependency_partition")
        keys=[(g,fid,t) for (g,fid,t),rows in targets.items() if state in rows]
        k["unique_guids"]=len({g for g,fid,t in keys})
        k["unique_guid_fileid_pairs"]=len({(g,fid) for g,fid,t in keys})
        summary[state]=dict(k)
    return dict(counts=dict(counts),unresolved_targets=summary,unresolved_field_roles={k:dict(v) for k,v in roles.items()},unresolved_source_document_class_occurrences=dict(source_classes),native_target_bytes_inspected=budget[0],static_target_identity_only=True,actual_unity_import_verified=False)

def run(a,out):
    p=a.private.resolve();root=p/"export-input";project=p/"export-project"/"ExportedProject"
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["all_native_graphs_exact"] is True and prior["all_actual_export_mesh_geometry_exact"] is True and prior["private_scene_post_repair_context"]["all_selected_relative_scene_chains_exact"] is True,"boundary_prior")
    plan=json.loads((p/"actual-export-plan.json").read_text());rkeys,mkeys,mskeys,tkeys=plan_keys(plan)
    w1=json.loads((p/"w1-private.json").read_text());rt=json.loads((p/"renderer-private.json").read_text());tt=json.loads((p/"texture-private.json").read_text())
    need(w1["export_instance"]==rt["export_instance"]==tt["export_instance"],"boundary_instance")
    render=exact_index(rt,{23,33},rkeys)
    mesh=exact_index(rt,{43},mkeys)
    ms=exact_index(w1,{21,48},mskeys)
    # Source texture classes are independently verified via actual source objects.
    import UnityPy
    groups={}
    for owner,pid in tkeys:groups.setdefault(owner,set()).add(pid)
    typed=set()
    for owner,ids in sorted(groups.items()):
        env=UnityPy.load(str(root/"Raft_Data"/owner))
        for pid in ids:
            o=env.file.objects.get(pid)
            need(o is not None and o.type.name in ("Texture2D","Texture2DArray"),"boundary_texture_type")
            typed.add((28 if o.type.name=="Texture2D" else 187,owner,pid))
        del env
    need(len(typed)==49 and sum(k[0]==28 for k in typed)==48,"boundary_texture_type")
    textures=exact_index(tt,{28,187},typed)
    admitted=set(mesh.values())|set(ms.values())|set(textures.values())
    need(len(admitted)==196 and len({g for g,fid in admitted})==196,"boundary_identity")
    guids={g for g,fid in render.values()}
    registry,duplicates=known_registry(project)
    need(not duplicates&({g for g,fid in admitted}|guids) and ({g for g,fid in admitted}|guids)<=set(registry),"boundary_registry")
    need(not guids&{g for g,fid in admitted},"boundary_identity")
    documents={};kinds=Counter();total=0
    for g in sorted(guids):
        path=registry[g];kind=path.suffix.lower()
        need(kind in (".unity",".prefab",".asset"),"boundary_container_kind")
        data=native.snapshot(path,native.MAX_FILE);total+=len(data)
        need(total<=512*1024*1024,"boundary_budget")
        documents[g]=data;kinds[kind]+=1
    # Each exact renderer/filter source anchor must occur in the actual native
    # document of its matching class, not a stripped placeholder.
    headers={g:boundary.split_documents(raw)[0] for g,raw in documents.items()}
    need(all(headers[g].get(fid)==(key[0],False) for key,(g,fid) in render.items()),"boundary_selected_anchor")
    out.update(phase="census",selected_renderer_filter_anchors=1260,selected_mesh_material_shader_texture_identities=196,container_kind_counts=dict(kinds),container_bytes=total,duplicate_registry_guids=len(duplicates))
    # A duplicate unadmitted GUID cannot be treated as a uniquely known target.
    result=refine(documents,admitted,registry,duplicates,strict_mapping,(w1,rt,tt),root,plan)
    need(result["counts"]["documents"]==result["counts"]["parsed_documents"],"dependency_parse_incomplete")
    # Rehash the pinned original payload scope after the census.
    known=zip2.manifest(a.zip2);rels=set(plan["owners"])|set(plan["providers"])
    need(all(zip2.fingerprint(root/r)==(known[r][1],known[r][2]) for r in rels),"boundary_source_drift")
    out.update(result,status="OBSERVED_FLAGGED_SCENE_DEPENDENCY_TARGET_CENSUS",phase="complete",source_unchanged=True,original_full_scene_dependency_closure_verified=False,original_scene_import_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_trace_states(self):
        g="a"*32;k=(43,"owner",7);exact={(g,43):{k}}
        def s(fid,owners,proved,noncanonical=set(),unreadable=set()):return trace_state(g,fid,exact,{g},noncanonical,owners,proved,unreadable)
        self.assertEqual(s(43,{"owner"},{k}),"trace_exact_typed_original_object")
        self.assertEqual(s(43,set(),set()),"trace_source_owner_outside_bounded_input")
        self.assertEqual(s(43,{"owner"},set()),"trace_source_object_unproved")
        self.assertEqual(s(44,{"owner"},{k}),"trace_guid_only")
        self.assertEqual(s(43,{"owner"},{k},{(g,43)}),"trace_noncanonical_or_mixed")
        self.assertEqual(s(43,{"owner"},set(),unreadable={"owner"}),"trace_source_owner_unreadable")
    def test_trace_alias_and_reverse(self):
        g="a"*32
        rows=[dict(class_id=43,source=dict(owner="owner",path_id=i),export=dict(file_id=43,guid=g,type=2)) for i in (1,2)]
        e,gs,bad=trace_reverse([dict(schema_version=1,objects=rows)],{g})
        self.assertEqual(len(e[(g,43)]),2)
        self.assertEqual(trace_state(g,43,e,gs,bad,{"owner"},set(),set()),"trace_source_alias")
    def test_count_roles_and_occurrences(self):
        g="a"*32;missing="b"*32
        raw=("%YAML 1.1\n--- !u!33 &1\nMeshFilter:\n  m_Mesh: {fileID: 43, guid: "+missing+", type: 2}\n  another: [{fileID: 43, guid: "+missing+", type: 2}]\n").encode()
        c,t,r,s=collect({g:raw},set(),{},set(),strict_mapping)
        self.assertEqual(c["missing_export_guid"],2)
        self.assertEqual(len(t),1)
        self.assertEqual(r["missing_export_guid"],{"m_Mesh":1,"other":1})
    def test_native_anchor_not_guid_only(self):
        import tempfile
        g="a"*32
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"native.asset";p.write_bytes(b"%YAML 1.1\n--- !u!43 &43\nMesh: {}\n")
            cache={};budget=[0]
            self.assertEqual(physical_state(g,43,{g:p},set(),cache,budget),"physical_native_anchor_present")
            self.assertEqual(physical_state(g,44,{g:p},set(),cache,budget),"physical_native_anchor_missing")
            self.assertEqual(physical_state(g,43,{g:p},{g},cache,budget),"duplicate_registry_guid")
    def test_index_rejects_alias(self):
        g="a"*32
        rows=[dict(class_id=43,source=dict(owner="a",path_id=i),export=dict(file_id=43,guid=g,type=2)) for i in (1,2)]
        with self.assertRaises(ValueError):exact_index(dict(schema_version=1,objects=rows),{43},{(43,"a",1),(43,"a",2)})
    def test_index_requires_all(self):
        with self.assertRaises(ValueError):exact_index(dict(schema_version=1,objects=[]),{43},{(43,"a",1)})

def main():
    p=argparse.ArgumentParser()
    for k in ("private","receipt","zip2","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE_FLAGGED_SCENE_DEPENDENCY_TARGET_CENSUS",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/"scene-dependency-target-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("boundary_scope","boundary_trace","boundary_registry","boundary_prior","boundary_instance","boundary_texture_type","boundary_identity","boundary_container_kind","boundary_budget","boundary_selected_anchor","boundary_source_drift","dependency_trace","dependency_partition","dependency_parse_incomplete"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_SCENE_DEPENDENCY_TARGETS "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())
