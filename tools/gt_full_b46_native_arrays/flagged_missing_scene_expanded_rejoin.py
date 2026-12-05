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



from tools.gt_full_b46_native_arrays.flagged_scene_dependency_target_census import trace_reverse
from scripts.w1_probe_original_shader_links import resolve_pointer

FIELDS={23:("MeshRenderer","m_Materials",21),33:("MeshFilter","m_Mesh",43)}

def missing_edges(documents,registry,duplicates):
    result=[];c=Counter();seen=set()
    for g,raw in documents.items():
        headers,bodies=boundary.split_documents(raw)
        for fid,(cls,stripped) in headers.items():
            if cls not in FIELDS or stripped:continue
            root,field,wanted_cls=FIELDS[cls];c["selected_documents"]+=1
            try:
                tree=strict_mapping(bodies[fid])
                need(set(tree)=={root} and type(tree[root]) is dict,"missing_source_document")
                value=tree[root][field];rows=value if cls==23 else [value]
                need(type(rows) is list and len(rows)<=4096,"missing_source_field")
            except (KeyError,TypeError,ValueError,OverflowError):
                c["unproved_documents"]+=1;continue
            c["parsed_documents"]+=1
            for ordinal,p in enumerate(rows):
                if type(p) is not dict:continue
                state=boundary.classify(p,headers,set(),{},set())
                if state!="missing_export_guid":continue
                pg=p["guid"].lower()
                if pg in registry or pg in duplicates:continue
                target=(pg,p["fileID"],p["type"])
                k=(g,fid,cls,ordinal)
                need(k not in seen,"missing_source_duplicate");seen.add(k)
                result.append((g,fid,cls,ordinal,len(rows),wanted_cls,target))
                c["missing_material_slots" if cls==23 else "missing_mesh_slots"]+=1
    return result,c

def original_pointer(tree,cls,index,count):
    field=FIELDS[cls][1];v=tree[field]
    rows=v if cls==23 else [v]
    need(type(rows) is list and len(rows)==count and 0<=index<count,"missing_source_slot_shape")
    p=rows[index]
    need(type(p) is dict and set(p)=={"m_FileID","m_PathID"} and type(p["m_FileID"]) is int and type(p["m_PathID"]) is int and p["m_FileID"]>=0,"missing_source_pointer")
    need(p["m_PathID"]!=0 or p["m_FileID"]==0,"missing_source_noncanonical_null")
    return p

def origin_state(g,fid,cls,exact,noncanonical,owners):
    key=(g,fid);rows=exact.get(key,set())
    if key in noncanonical:return "origin_noncanonical",None
    if not rows:return "origin_no_exact_trace",None
    if len(rows)!=1:return "origin_alias",None
    src=next(iter(rows))
    if src[0]!=cls:return "origin_class_drift",None
    if src[1] not in owners:return "origin_outside_bounded_input",None
    return "origin_exact",src

def owner_state(target,owners,known):
    if target is None:return "original_canonical_null"
    owner,pid=target
    if owner in owners:return "original_target_in_bounded_input"
    if "Raft_Data/"+owner in known:return "original_target_manifest_owner_outside_input"
    return "original_target_owner_absent_from_manifest"

def exporter_literal_probe(source,wanted):
    # A literal match is only a source clue, not proof of executed fallback code.
    # Count exact hexadecimal GUID spelling and standard hyphenated form.
    import re
    counts=Counter();matched=set();missing_context=set()
    files=list((source/"Source").rglob("*.cs"))
    need(0<len(files)<=100000,"missing_source_tool_scope")
    for f in files:
        if f.is_symlink() or f.stat().st_size>4*1024*1024:continue
        raw=f.read_text(encoding="utf-8-sig",errors="replace").lower()
        for g in wanted:
            dashed=g[:8]+"-"+g[8:12]+"-"+g[12:16]+"-"+g[16:20]+"-"+g[20:]
            if g not in raw and dashed not in raw:continue
            counts["literal_matching_files"]+=1;matched.add(g)
            if re.search(r"missing.?reference|missing.?asset|unresolved|not.?found",raw):
                counts["literal_matching_files_with_missing_reference_terms"]+=1;missing_context.add(g)
    counts["unique_literal_matched_guids"]=len(matched)
    counts["unique_literal_matched_guids_with_missing_reference_terms"]=len(missing_context)
    counts["unique_requested_guids"]=len(wanted)
    return dict(counts)


from scripts import gt_verify_original_mesh_export as mesh_geometry
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import original_array_expanded_inputs as expanded
from tools.gt_top_resource_closure import prestage

def provider_extent(name,off,size,known):
    need(type(off) is int and type(size) is int and off>=0 and size>=0,"expansion_stream_shape")
    if not size:
        need(off==0 and name in (None,""),"expansion_stream_null")
        return None
    need(type(name) is str and bool(name),"expansion_stream_shape")
    normalized=prestage.stream_name(name,off,size)
    rel=prestage.exact_rel(normalized)
    need(rel in known and off+size<=known[rel][1],"expansion_stream_extent")
    return rel,off,size

def typed_objects(root,known,requests):
    import UnityPy
    groups=defaultdict(set)
    for owner,pid in requests:groups[owner].add(pid)
    for owner,pids in sorted(groups.items()):
        rel="Raft_Data/"+owner
        if owner not in direct.OWNERS or rel not in known:
            for pid in sorted(pids):yield (owner,pid),None,None,None
            continue
        path=root/"Raft"/rel
        need(zip2.fingerprint(path)==(known[rel][1],known[rel][2]),"expansion_owner_hash")
        env=UnityPy.load(str(path));f=env.file;externals=[x.path for x in f.externals]
        for pid in sorted(pids):
            o=f.objects.get(pid)
            if o is None:yield (owner,pid),None,None,externals;continue
            try:tree=o.read_typetree(check_read=False)
            except (KeyError,TypeError,ValueError,AttributeError,OverflowError):tree=None
            yield (owner,pid),int(o.type),tree,externals
        del f,env
        need(zip2.fingerprint(path)==(known[rel][1],known[rel][2]),"expansion_owner_hash")

def build_expansion(root,known,targets,plan):
    from tools.gt_full_b46_native_arrays import original_array_draw_input_census as census
    need(len(targets)==839 and len({k[1] for k in targets})==7,"expansion_target_scope")
    need(direct.verify_staged(root,known)==819595355,"expansion_source_hash")
    requested=defaultdict(set)
    for cls,owner,pid in targets:requested[(owner,pid)].add(cls)
    c=Counter();typed=set();deps=defaultdict(Counter);providers={};groups=defaultdict(set);material_rows=Counter()
    for key,actual,tree,ext in typed_objects(root,known,requested):
        owner,pid=key
        for cls in requested[key]:
            k=(cls,owner,pid);label="mesh" if cls==43 else "material"
            c[label+"_requested"]+=1
            if actual is None:c[label+"_absent_or_owner_unstaged"]+=1;continue
            if actual!=cls:c[label+"_wrong_class"]+=1;continue
            c[label+"_typed"]+=1;typed.add(k);groups[owner].add(k)
            if tree is None:c[label+"_tree_unproved"]+=1;continue
            if cls==43:
                try:
                    name,off,size=mesh_geometry.source_stream_descriptor(tree["m_StreamData"])
                    vb=mesh_geometry.source_byte_array(tree["m_VertexData"]["m_DataSize"])
                    ib=mesh_geometry.source_byte_array(tree["m_IndexBuffer"])
                    extent=provider_extent(name,off,size,known)
                    if extent:
                        need(not vb or len(vb)==size,"expansion_mesh_inline_extent")
                        providers[k]=extent;c["mesh_streamed"]+=1;c["mesh_declared_stream_bytes"]+=size
                    else:
                        mesh_geometry.geometry(tree,vb,ib)
                        c["mesh_inline_geometry_parsed"]+=1;c["mesh_inline_vertex_bytes"]+=len(vb)
                    c["mesh_index_bytes"]+=len(ib);c["mesh_storage_metadata_exact"]+=1
                except (KeyError,TypeError,ValueError,OverflowError,AttributeError):
                    c["mesh_storage_unproved"]+=1
            else:
                try:
                    shader=resolve_pointer(owner,ext,tree["m_Shader"])
                    slots=normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
                    local=[]
                    for _,((fileid,pathid),uv) in slots.items():
                        need(pathid or fileid==0,"expansion_noncanonical_texture_null")
                        target=resolve_pointer(owner,ext,{"m_FileID":fileid,"m_PathID":pathid})
                        local.append(target)
                    material_rows["material_saved_properties_parsed"]+=1
                    if shader is None:material_rows["shader_null"]+=1
                    else:deps[shader]["shader"]+=1;material_rows["shader_nonnull"]+=1
                    for target in local:
                        if target is None:material_rows["texture_null"]+=1
                        else:deps[target]["texture"]+=1;material_rows["texture_nonnull"]+=1
                except (KeyError,TypeError,ValueError,OverflowError,AttributeError):
                    material_rows["material_saved_properties_unproved"]+=1
    d=Counter();unique=Counter();dependency_owners=set();verified_deps=set()
    # Direct dependencies only; no inference about other serialized objects in these owners.
    for key,cls,tree,ext in typed_objects(root,known,deps):
        owner,pid=key
        for role,n in deps[key].items():
            if owner not in direct.OWNERS:
                state="manifest_owner_unstaged" if "Raft_Data/"+owner in known else "owner_absent_manifest"
            elif cls is None:state="target_absent"
            elif role=="shader" and cls!=48:state="wrong_class"
            elif role=="texture" and cls not in (28,84,89,117,187):state="other_class_unadmitted"
            else:
                state="typed_present";verified_deps.add((role,cls,owner,pid));dependency_owners.add(owner)
            d[role+"_"+state]+=n;unique[role+"_"+state]+=1
            if state=="typed_present" and role=="texture":
                try:
                    need(tree is not None,"expansion_texture_tree")
                    stream=tree.get("m_StreamData")
                    if stream is None:
                        d["texture_no_stream_field_unique"]+=1
                    else:
                        extent=provider_extent(stream.get("path"),stream.get("offset"),stream.get("size"),known)
                        if extent:
                            providers[(cls,owner,pid)]=extent;d["texture_streamed_unique"]+=1
                            d["texture_declared_stream_bytes"]+=extent[2]
                        else:d["texture_zero_stream_unique"]+=1
                except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
                    d["texture_stream_unproved_unique"]+=1
    need(sum(v for k,v in unique.items() if k.startswith("shader_"))==sum("shader" in v for v in deps.values()),"expansion_dependency_partition")
    need(sum(v for k,v in unique.items() if k.startswith("texture_"))==sum("texture" in v for v in deps.values()),"expansion_dependency_partition")
    # Plan exact owner and provider union, not a claim of transitive closure.
    baseline=set(plan["owners"]);baseline_providers=set(plan["providers"])
    owner_union=baseline|{"Raft_Data/"+owner for _,owner,_ in typed}|{"Raft_Data/"+owner for owner in dependency_owners}
    provider_union=baseline_providers|{v[0] for v in providers.values()}
    new_owners=owner_union-baseline;new_providers=provider_union-baseline_providers
    summary=dict(source_target_counts=dict(c),material_pointer_counts=dict(material_rows),dependency_occurrence_states=dict(d),unique_dependency_states=dict(unique),distinct_typed_targets=len(typed),distinct_typed_target_owners=len(groups),distinct_verified_direct_dependency_owners=len(dependency_owners),distinct_direct_dependency_identities=len(deps),new_serialized_owners=len(new_owners),new_serialized_owner_bytes=sum(known[x][1] for x in new_owners),new_stream_providers=len(new_providers),new_stream_provider_bytes=sum(known[x][1] for x in new_providers),total_candidate_owner_bytes=sum(known[x][1] for x in owner_union),total_candidate_provider_bytes=sum(known[x][1] for x in provider_union),stream_payloads_acquired_and_verified=False,typed_source_metadata_only=True,full_transitive_dependency_closure_verified=False)
    summary["candidate_within_prior_3gib_budget"]=summary["total_candidate_owner_bytes"]+summary["total_candidate_provider_bytes"]<=3*1024**3
    need(direct.verify_staged(root,known)==819595355,"expansion_source_hash")
    # Private deterministic source-key/extent plan only, never upload it.
    packet=dict(schema=1,targets=[list(k) for k in sorted(typed)],direct_dependencies=[list(k) for k in sorted(verified_deps)],owners=sorted(owner_union),providers=sorted(provider_union),stream_extents=[dict(key=list(k),provider=v[0],offset=v[1],size=v[2]) for k,v in sorted(providers.items())])
    return summary,packet

def source_census(documents,registry,duplicates,rt,root,plan,known,tool_source):
    import UnityPy
    edges,counts=missing_edges(documents,registry,duplicates)
    need(bool(edges),"missing_source_scope")
    owners={Path(x).name for x in plan["owners"]}
    wanted={g for g,fid,cls,ordinal,count,wanted_cls,target in edges}
    exact,_,noncanonical=trace_reverse((rt,),wanted)
    grouped=defaultdict(list);states=Counter();targets=defaultdict(list);origin_edges=[]
    for g,fid,cls,ordinal,count,wanted_cls,export_target in edges:
        state,src=origin_state(g,fid,cls,exact,noncanonical,owners)
        counts[state]+=1
        if src is None:states[state]+=1;continue
        grouped[src[1]].append((src,ordinal,count,wanted_cls,export_target))
    for owner,rows in sorted(grouped.items()):
        env=UnityPy.load(str(root/"Raft_Data"/owner))
        f=env.file;ext=[x.path for x in f.externals];cache={}
        for (cls,_,pid),ordinal,count,wanted_cls,export_target in rows:
            try:
                if pid not in cache:
                    o=f.objects.get(pid)
                    need(o is not None and int(o.type)==cls,"missing_source_origin_type")
                    cache[pid]=o.read_typetree(check_read=False)
                ptr=original_pointer(cache[pid],cls,ordinal,count)
                target=resolve_pointer(owner,ext,ptr)
                state=owner_state(target,owners,known)
                if target is None:states[state]+=1;continue
                targets[(wanted_cls,*target)].append((state,export_target))
                origin_edges.append(dict(origin=[cls,owner,pid],ordinal=ordinal,cardinality=count,target=[wanted_cls,*target]))
            except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
                states["original_pointer_unproved"]+=1
        del cache,f,env
    # Independently validate typed targets that actually exist in the input.
    by_owner=defaultdict(set)
    for key in targets:
        cls,owner,pid=key
        if owner in owners:by_owner[owner].add((cls,pid))
    verified=set();wrong=set()
    for owner,rows in sorted(by_owner.items()):
        env=UnityPy.load(str(root/"Raft_Data"/owner))
        for cls,pid in rows:
            o=env.file.objects.get(pid)
            if o is not None:
                if int(o.type)==cls:verified.add((cls,owner,pid))
                else:wrong.add((cls,owner,pid))
        del env
    unique_by_state=Counter();owner_sets=defaultdict(set);export_to_source=defaultdict(set)
    for key,rows in targets.items():
        cls,owner,pid=key
        state=rows[0][0];need(all(s==state for s,_ in rows),"missing_source_partition")
        if state=="original_target_in_bounded_input":
            state="original_target_typed_present" if key in verified else "original_target_wrong_class" if key in wrong else "original_target_pathid_absent"
        states[state]+=len(rows);unique_by_state[state]+=1;owner_sets[state].add(owner)
        for _,export_target in rows:export_to_source[export_target].add(key)
    need(sum(states.values())==len(edges),"missing_source_partition")
    outside=owner_sets["original_target_manifest_owner_outside_input"]
    counts["missing_selected_occurrences"]=len(edges)
    counts["unique_missing_export_typed_targets"]=len({row[-1] for row in edges})
    counts["unique_missing_export_guids"]=len({row[-1][0] for row in edges})
    counts["distinct_original_typed_target_identities"]=len(targets)
    counts["export_targets_mapping_to_multiple_original_identities"]=sum(len(x)>1 for x in export_to_source.values())
    counts["manifest_outside_owner_bytes"]=sum(known["Raft_Data/"+o][1] for o in outside)
    need(len(edges)==34358 and states["original_target_manifest_owner_outside_input"]==34358 and len(targets)==839 and len(outside)==7 and counts["manifest_outside_owner_bytes"]==192328272,"expansion_rejoin_scope")
    expansion,packet=build_expansion(root.parent/"source-owners",known,targets,plan)
    need(len(origin_edges)==34358 and len({(tuple(x["origin"]),x["ordinal"]) for x in origin_edges})==34358 and expansion["distinct_typed_targets"]==839,"expansion_rejoin_scope")
    packet["origin_edges"]=sorted(origin_edges,key=lambda x:(x["origin"],x["ordinal"]))
    packet["baseline_export_instance"]=rt["export_instance"]
    (root.parent/"missing-scene-expansion-private.json").write_text(json.dumps(packet,separators=(",",":")),encoding="utf-8")
    return dict(counts=dict(counts),original_pointer_states=dict(states),unique_original_typed_targets_by_state=dict(unique_by_state),unique_original_owners_by_state={k:len(v) for k,v in owner_sets.items()},source_slot_ordinal_join_only=True,actual_unity_import_verified=False,expansion=expansion,source_target_class_unproved_outside_input=expansion["distinct_typed_targets"]!=839)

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
    known=zip2.manifest(a.zip2)
    result=source_census(documents,registry,duplicates,rt,root,plan,known,a.tool_source)
    need(result["counts"]["selected_documents"]==result["counts"]["parsed_documents"],"missing_source_parse_incomplete")
    # Rehash the pinned original payload scope after the census.
    known=zip2.manifest(a.zip2);rels=set(plan["owners"])|set(plan["providers"])
    need(all(zip2.fingerprint(root/r)==(known[r][1],known[r][2]) for r in rels),"boundary_source_drift")
    out.update(result,status="OBSERVED_FLAGGED_MISSING_SCENE_RESOURCE_EXPANSION",phase="complete",source_unchanged=True,original_full_scene_dependency_closure_verified=False,original_scene_import_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_provider_bounds(self):
        rel="Raft_Data/sharedassets0.assets.resS"
        known={rel:("plain",10,"a"*64)}
        self.assertEqual(provider_extent("sharedassets0.assets.resS",2,8,known),(rel,2,8))
        self.assertIsNone(provider_extent("",0,0,known))
        for n,o,s in (("",1,0),("sharedassets0.assets.resS",3,8),("sharedassets1.assets.resS",0,1)):
            with self.assertRaises(ValueError):provider_extent(n,o,s,known)
    def test_slot_ordinal(self):
        p={"m_FileID":1,"m_PathID":42};q={"m_FileID":0,"m_PathID":77}
        self.assertEqual(original_pointer({"m_Materials":[q,p]},23,1,2),p)
        self.assertEqual(original_pointer({"m_Mesh":q},33,0,1),q)
        with self.assertRaises(ValueError):original_pointer({"m_Materials":[q,p]},23,1,1)
        with self.assertRaises(ValueError):original_pointer({"m_Mesh":{"m_FileID":1,"m_PathID":0}},33,0,1)
    def test_origin_exact_class(self):
        g="a"*32;k=(23,"x",7);exact={(g,42):{k}}
        self.assertEqual(origin_state(g,42,23,exact,set(),{"x"}),("origin_exact",k))
        self.assertEqual(origin_state(g,42,33,exact,set(),{"x"})[0],"origin_class_drift")
        self.assertEqual(origin_state(g,42,23,exact,{(g,42)},{"x"})[0],"origin_noncanonical")
        self.assertEqual(origin_state(g,42,23,exact,set(),set())[0],"origin_outside_bounded_input")
    def test_owner_partition(self):
        self.assertEqual(owner_state(None,{"a"},{}),"original_canonical_null")
        self.assertEqual(owner_state(("a",1),{"a"},{}),"original_target_in_bounded_input")
        self.assertEqual(owner_state(("b",2),{"a"},{"Raft_Data/b":None}),"original_target_manifest_owner_outside_input")
        self.assertEqual(owner_state(("c",2),{"a"},{}),"original_target_owner_absent_from_manifest")
    def test_missing_edges(self):
        g="a"*32;m="b"*32
        raw=("%YAML 1.1\n--- !u!23 &1\nMeshRenderer:\n  m_Materials:\n  - {fileID: 21, guid: "+m+", type: 2}\n  - {fileID: 0}\n").encode()
        r,c=missing_edges({g:raw},{},set())
        self.assertEqual(r,[(g,1,23,0,2,21,(m,21,2))])
        self.assertEqual(c["missing_material_slots"],1)
        self.assertEqual(missing_edges({g:raw},{m:None},set())[0],[])
    def test_literal_is_not_runtime_proof(self):
        import tempfile
        g="a"*32
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"Source";p.mkdir();(p/"test.cs").write_text("MissingReference = "+g)
            r=exporter_literal_probe(Path(tmp),{g})
            self.assertEqual(r["unique_literal_matched_guids"],1)
            self.assertEqual(r["unique_literal_matched_guids_with_missing_reference_terms"],1)

def main():
    p=argparse.ArgumentParser()
    for k in ("private","receipt","zip2","out","tool-source"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE_FLAGGED_MISSING_SCENE_RESOURCE_EXPANSION",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/"missing-scene-expansion-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("boundary_scope","boundary_trace","boundary_registry","boundary_prior","boundary_instance","boundary_texture_type","boundary_identity","boundary_container_kind","boundary_budget","boundary_selected_anchor","boundary_source_drift","dependency_trace","missing_source_document","missing_source_field","missing_source_duplicate","missing_source_scope","missing_source_partition","missing_source_parse_incomplete","missing_source_tool_scope","expansion_rejoin_scope","expansion_source_hash","expansion_target_scope","expansion_owner_hash","expansion_dependency_partition"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_SCENE_RESOURCE_EXPANSION "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())
