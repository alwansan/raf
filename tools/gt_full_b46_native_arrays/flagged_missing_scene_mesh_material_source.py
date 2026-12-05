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

def source_census(documents,registry,duplicates,rt,root,plan,known,tool_source):
    import UnityPy
    edges,counts=missing_edges(documents,registry,duplicates)
    need(bool(edges),"missing_source_scope")
    owners={Path(x).name for x in plan["owners"]}
    wanted={g for g,fid,cls,ordinal,count,wanted_cls,target in edges}
    exact,_,noncanonical=trace_reverse((rt,),wanted)
    grouped=defaultdict(list);states=Counter();targets=defaultdict(list)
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
    return dict(counts=dict(counts),original_pointer_states=dict(states),unique_original_typed_targets_by_state=dict(unique_by_state),unique_original_owners_by_state={k:len(v) for k,v in owner_sets.items()},exporter_literal_probe=exporter_literal_probe(tool_source,{row[-1][0] for row in edges}),source_slot_ordinal_join_only=True,actual_unity_import_verified=False,source_target_class_unproved_outside_input=True)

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
    out.update(result,status="OBSERVED_FLAGGED_MISSING_SCENE_MESH_MATERIAL_SOURCE",phase="complete",source_unchanged=True,original_full_scene_dependency_closure_verified=False,original_scene_import_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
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
    out=dict(status="INCONCLUSIVE_FLAGGED_MISSING_SCENE_MESH_MATERIAL_SOURCE",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/"missing-scene-source-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("boundary_scope","boundary_trace","boundary_registry","boundary_prior","boundary_instance","boundary_texture_type","boundary_identity","boundary_container_kind","boundary_budget","boundary_selected_anchor","boundary_source_drift","dependency_trace","missing_source_document","missing_source_field","missing_source_duplicate","missing_source_scope","missing_source_partition","missing_source_parse_incomplete","missing_source_tool_scope"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_MISSING_SCENE_SOURCE "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())
