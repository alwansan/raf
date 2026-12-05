"""Private same-instance source/native geometry join for three priority materials.
No camera, original runtime route or publication of original assets.
"""
import argparse,contextlib,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_expanded_scene_link_audit as link
from tools.gt_full_b46_native_arrays import flagged_expanded_payload_audit as payload
from tools.gt_full_b46_native_arrays import flagged_expanded_shader_audit as shader
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_shader_closure as closure
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import direct_source_array_abi as abi
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays.original_array_draw_input_census import material_keywords
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts.gt_original_921_keyword_routes import keyword_routes
from scripts import gt_zip2_payloads as zip2

BASE=Path("clients/GT/sessions/20261129-top-material-engine-context")
need=gate.need
from tools.gt_full_b46_native_arrays import direct_array_keyword_structure as structure
from tools.gt_full_b46_native_arrays import direct_array_orphan_candidate as orphan

def relation(saved,row):
    u={x["name"] for x in row["keyword_universe"]}
    paired=[frozenset(x["enabled"]) for x in row["routes"]]
    orphan=[frozenset(x) for x in row["unmatched_vertex_keywords"]]
    sets=paired+orphan
    need(len(set(sets))==len(sets) and all(s<=u for s in sets),"route_partition")
    if saved is None:return "saved_keywords_unproved", "compatibility_unproved", 0,0
    key=saved&u
    pe=key in paired;oe=key in orphan
    pc=sum(key<=x for x in paired);oc=sum(key<=x for x in orphan)
    exact="exact_paired" if pe else "exact_unpaired" if oe else "no_exact"
    status=("none" if pc+oc==0 else "unique_paired" if pc==1 and oc==0 else
            "unique_unpaired" if pc==0 and oc==1 else
            "multiple_paired_only" if pc>1 and oc==0 else
            "multiple_unpaired_only" if pc==0 else "multiple_mixed")
    return exact,status,pc,oc

def classify_source_export(src,exp):
    sm,sv,si=material_keywords(src);em,ev,ei=material_keywords(exp)
    if sv is None or ev is None:return "unproved",0,0,0,0
    return ("exact" if (sv,si)==(ev,ei) else "drift",
            len(sv-ev),len(ev-sv),len(si-ei),len(ei-si))

# The bit order is identical to the independently measured authored canary.
FIVE=("DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON")
FIVE_SET=frozenset(FIVE)

def mask(key):
    return sum(1<<i for i,n in enumerate(FIVE) if n in key)

def classify_masks(paired,projected,canary_masks):
    rows=paired+projected
    need(bool(paired) and len(set(rows))==len(rows),"mask_relation_population")
    groups=defaultdict(Counter)
    for tag,keys in (("paired",paired),("projected_candidate",projected)):
        for k in keys:groups[mask(k)][tag]+=1
    counts=Counter()
    for m,g in groups.items():
        p=g["paired"];o=g["projected_candidate"];total=p+o
        counts["distinct_five_bit_masks"]+=1
        counts["singleton_masks" if total==1 else "collision_masks"]+=1
        counts["routes_in_collision_masks"]+=total if total>1 else 0
        counts["mixed_exact_projected_masks"]+=int(p>0 and o>0)
        counts["paired_routes_with_canary_mask" if m in canary_masks else "paired_routes_without_canary_mask"]+=p
        counts["projected_routes_with_canary_mask" if m in canary_masks else "projected_routes_without_canary_mask"]+=o
    need(sum(sum(g.values()) for g in groups.values())==len(rows),"mask_relation_partition")
    return dict(counts),[dict(mask=m,paired=groups[m]["paired"],projected_candidate=groups[m]["projected_candidate"],synthetic_canary_mask_observed=m in canary_masks) for m in sorted(groups)]

def saved_relation(saved,row,canary_masks):
    exact,status,pc,oc=relation(saved,row)
    if saved is None:return exact,status,0,0,0,0
    u={x["name"] for x in row["keyword_universe"]}
    key=saved&u
    paired=[frozenset(x["enabled"]) for x in row["routes"] if key<=frozenset(x["enabled"])]
    projected=[frozenset(x) for x in row["unmatched_vertex_keywords"] if key<=frozenset(x)]
    need(len(paired)==pc and len(projected)==oc,"saved_relation_partition")
    masks={mask(x) for x in paired+projected}
    return exact,status,pc,oc,len(masks),len(masks&canary_masks)

def camera_partition(camera,source):
    need(camera["synthetic_scope_complete"] is True and camera["settings_restored"] is True and camera["public_keyword_state_unchanged"] is True,"draw_camera_guard")
    need(camera["bit_order"]==source["five_bit_order"] and camera["reference_controls_exact"] is True and camera["valid_observations"]==13,"draw_camera_scope")
    row=source["pass_reports"][0]
    need(row["pass_ordinal"]==0 and row["five_bit_keyword_count"]==5 and row["private_or_unclassified_keyword_count"]==row["other_public_engine_keyword_count"]==0,"draw_pass_scope")
    groups={r["mask"]:(r["paired"],r["projected_candidate"]) for r in row["public_mask_groups"]}
    need(len(groups)==16 and set(groups)==set(range(1,32,2)) and all(p+o==1 for p,o in groups.values()),"draw_mask_scope")
    seen=set();paired=set();projected=set();counts=Counter()
    for r in camera["observations"]:
        need(r["valid_observation"] is True,"draw_camera_scope")
        if r["case"] in ("clear","reference_0_31","reference_31_0"):continue
        for v,f in r["masks"]:
            need(v==f and v in groups,"draw_mask_unmapped")
            seen.add(v);kind="paired" if groups[v]==(1,0) else "projected_candidate"
            (paired if kind=="paired" else projected).add(v)
            counts[kind]+=1
    need(seen=={3,7,11,19} and paired=={3,7,19} and projected=={11},"draw_camera_mask_drift")
    return dict(observed_masks=sorted(seen),exact_paired_mask_overlap=sorted(paired),projected_candidate_mask_overlap=sorted(projected),camera_mask_occurrences=dict(counts),original_runtime_selection_verified=False)

def source_slot_state(tree,owner,ext,row):
    values=tree["m_Materials"]
    if type(values) is not list or len(values)!=row["cardinality"]:return False
    return resolve_pointer(owner,ext,values[row["ordinal"]])==tuple(row["target"][1:])

def eligible_submesh(tree,ordinal,cardinality):
    subs=tree["m_SubMeshes"]
    if type(subs) is not list or len(subs)!=cardinality or not 0<=ordinal<len(subs):return "submesh_count_or_ordinal_unproved"
    s=subs[ordinal]
    if s["topology"]!=0:return "non_triangle_topology"
    if s["indexCount"]<=0 or s["indexCount"]%3 or tree["m_VertexData"]["m_VertexCount"]<=0:return "empty_or_invalid_geometry"
    return "triangle_candidate"

def stage_draw_packet(a,selected,geometry,nmap,project,trees,paired_masks):
    """Private-only same-export native Mesh witness packet for a later Unity gate.
    Never emit identities, contents, hashes or paths in an aggregate receipt.
    Requires all three source/native geometry witnesses before writing anything.
    """
    import hashlib
    from scripts import gt_verify_original_mesh_export as mesh
    from scripts.compare_exported_mesh_geometry import load_mesh_yaml
    need(len(selected)==3 and len({g[2] for g in selected})==3 and len({g[3] for g in selected})==3 and all(geometry[g[2]] for g in selected),"draw_packet_scope")
    target=a.private/"priority-native-draw-private"
    need(not target.exists() and not target.is_symlink(),"draw_packet_destination")
    paths=probe.file_index(project,{nmap[g[2]][0] for g in selected})
    rows=[]
    for index,(_,_,xk,mk,ordinal,cardinality) in enumerate(selected):
        mg,fid=nmap[xk];matg,matfid=nmap[mk]
        path,meta=paths[mg]
        need(path.suffix.lower()==".asset" and fid!=0 and matfid!=0 and gate.GUID.fullmatch(mg) and gate.GUID.fullmatch(matg),"draw_packet_identity")
        raw=native.snapshot(path,native.MAX_FILE)
        metaraw=native.snapshot(path.with_name(path.name+".meta"),4*1024**2)
        need(metaraw.decode("utf-8-sig").replace("\r\n","\n")==meta.replace("\r\n","\n"),"draw_packet_meta")
        # Re-parse exactly the native bytes to be staged, not a guessed mesh.
        exp=load_mesh_yaml(mesh.full_mesh_document_body(raw.decode("utf-8-sig"),fid),document_body=True)
        vb=mesh.hex_payload(exp["m_VertexData"]["_typelessdata"]);mesh.require_inline_export_storage(exp,vb)
        ib=mesh.hex_payload(exp["m_IndexBuffer"])
        rec=mesh.geometry(exp,vb,ib,exported=True)
        subs=rec["submesh_ranges"]
        need(len(subs)==cardinality and 0<=ordinal<len(subs),"draw_packet_submesh")
        source=trees[xk]
        need(eligible_submesh(source,ordinal,cardinality)=="triangle_candidate","draw_packet_triangle")
        sha=lambda v:hashlib.sha256(v).hexdigest()
        # Store expected byte digests and full original descriptors privately;
        # imported Mesh buffer/submesh readback must be checked before drawing.
        row=dict(index=index,meshGuid=mg,meshFileId=fid,materialGuid=matg,materialFileId=matfid,assetSha=sha(raw),metaSha=sha(metaraw),vertexSha=sha(vb),indexSha=sha(ib),vertexBytes=len(vb),indexBytes=len(ib),vertexCount=rec["vertex_count"],indexFormat=rec["index_format"],channels=[dict(attribute=i,stream=v[0],offset=v[1],format=v[2],dimension=v[3]) for i,v in enumerate(rec["vertex_channels"])],submeshes=[dict(firstByte=v[0],indexCount=v[1],topology=v[2],baseVertex=v[3],firstVertex=v[4],vertexCount=v[5]) for v in subs],selectedSubmesh=ordinal,submeshCount=cardinality)
        rows.append((row,raw,metaraw))
    target.mkdir(mode=0o700)
    for row,raw,meta in rows:
        name="mesh-%02d.asset"%row["index"]
        (target/name).write_bytes(raw);(target/(name+".meta")).write_bytes(meta)
    (target/"draw-geometry-plan.json").write_text(json.dumps(dict(schema=1,meshes=[r[0] for r in rows],pairedMasks=paired_masks),allow_nan=False,separators=(",",":")),encoding="utf8")
    return len(rows)

def run(a,out):
    p,known,plan,old,(owners,providers,extra,newowners,size)=link.read(a)
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["source_edges"]==34358 and prior["prior_selected_630_graph_exact"] is True,"prior_graph")
    q=json.loads((BASE/"flagged-priority-shader-unity-modules-actual-47497802312.json").read_text())
    r=json.loads((BASE/"flagged-remaining-shader-unity-modules-actual-47499501767.json").read_text())
    need(q["actual_run"]==47497802312 and q["observed"]["all_33_exact_source_pair_unity_interfaces_verified"] is True and r["actual_run"]==47499501767 and r["observed"]["all_185_exact_source_pair_unity_interfaces_verified"] is True,"prior_compiler")
    expanded=json.loads((BASE/"expanded-projected-shader-unity-modules-actual-47505463815.json").read_text())
    joint=json.loads((BASE/"joint-priority-shader-native-material-actual-47506514615.json").read_text())
    canary=json.loads((BASE/"engine-keyword-routing-canary-actual-47506514665.json").read_text())
    prev=json.loads((BASE/"expanded-material-keyword-route-census-actual-47502902527.json").read_text())
    projected=json.loads((BASE/"expanded-shader-orphan-candidate-census-actual-47503816473.json").read_text())
    need(expanded["actual_run"]==47505463815 and expanded["observed"]["all_eight_complete_candidate_wrappers_verified"] is True and expanded["observed"]["source_scope"]["routes"]==270,"prior_expanded")
    need(joint["actual_run"]==47506514615 and joint["observed"]["joint_import_and_compiler_verified"] is True and joint["observed"]["joint_material_count"]==3 and joint["observed"]["joint_renderer_slot_weight"]==5883,"prior_joint")
    need(canary["actual_run"]==47506514665 and canary["observed"]["source_free"] is True and canary["observed"]["engine_pragma_compile_counts"]["exact_compiler_route"]==10,"prior_canary")
    need(prev["actual_run"]==47502902527 and prev["observed"]["source_material_scope"]["materials"]==53 and prev["observed"]["details"]["saved_valid_keywords"]==0,"prior_saved")
    need(projected["actual_run"]==47503816473 and projected["observed"]["projected_candidate_states"]=={"exact_binary_location_pair_verified":52} and projected["observed"]["original_fragment_identity_proven"] is False,"prior_projection")
    canary_masks={r["requestedMask"] for r in canary["observed"]["authored_compiler_rows"] if r["pass"]==2 and r["markerExact"] and r["compileSuccess"] and r["nonemptyBinary"] and not r["errors"] and not r["exception"]}
    need(canary_masks=={0,1,3,5,7,9,11,17,19,21},"prior_canary_masks")
    root=p/"export-input";project=p/"expanded-export-project"/"ExportedProject"
    rt=json.loads((p/"expanded-renderer-private.json").read_text());mt=json.loads((p/"expanded-w1-private.json").read_text());tt=json.loads((p/"expanded-texture-private.json").read_text())
    inst=rt["export_instance"]
    need(gate.GUID.fullmatch(inst) and inst!=gate.ZERO and inst==mt["export_instance"]==tt["export_instance"] and inst!=plan["baseline_export_instance"],"instance")
    mats={tuple(k) for k in plan["targets"] if k[0]==21}
    keys={tuple(k[1:]) for k in plan["direct_dependencies"] if k[0]=="shader"}
    need(len(mats)==203 and len(keys)==11,"source_scope")
    bindings={};materials={}
    for k,t,ext in payload.source_trees(root,known,mats):
        need(t is not None and k not in materials,"source_material")
        s=resolve_pointer(k[1],ext,t["m_Shader"]);bindings[k]=(48,*s) if s else None
        materials[k]=t
    need(set(materials)==mats,"source_material")
    weights,shader_weights,unresolved=shader.consumer_weights(plan["origin_edges"],mats,bindings,keys)
    maps,bad,aliases=link.target_maps(((mt,{21,48}),),mats|keys)
    smaps={k:v for k,v in maps.items() if k in keys}
    kinds=shader.trace_kind(mt,keys,smaps)
    paths=probe.file_index(project,{v[0] for k,v in maps.items() if k not in aliases and k not in bad})
    out["phase"]="source_shader_routes"
    routes={};shader_names={};scope=Counter();flags=Counter();priority_raw={}
    for k,t,_ in payload.source_trees(root,known,keys):
        need(t is not None,"source_shader")
        if k not in smaps or k in aliases or k in bad:continue
        g,fid=smaps[k];path,meta=paths[g]
        need(shader.importer_state(path,meta,fid,kinds[k]),"shader_importer")
        c=closure.inspect_text(t["m_ParsedForm"],native.snapshot(path,32*1024**2).decode("utf-8-sig"))
        if c["shader_export_classification"]!="DUMMY_SHADERLAB_EXPORT":continue
        _,_,rows,codes,pairs=direct.program_inventory(t)
        parsed=t["m_ParsedForm"]
        pairlist,orphans,passes=abi.layout_records(parsed,rows,pairs)
        packet,_=keyword_routes(parsed,pairlist,orphans,passes)
        exact=candidate.exact_route_pairs(parsed,rows,pairs,packet)
        need(sum(map(len,exact.values()))==len(pairs) and len(orphans)==len(rows)-2*len(pairs),"source_route_scope")
        routes[k]=packet;shader_names[k]=set(parsed["m_KeywordNames"])
        if shader_weights[k]==5883:priority_raw[k]=(parsed,rows,codes,pairs,exact)
        scope.update(shaders=1,passes=len(packet),paired=len(pairs),unpaired=len(orphans),stages=len(rows),renderer_slots=shader_weights[k])
        flags.update(x["serialized_flag"] for row in packet for x in row["keyword_universe"])
    need(scope=={"shaders":8,"passes":29,"paired":218,"unpaired":52,"stages":488,"renderer_slots":9090},"source_route_scope")
    camera=json.loads((BASE/"forwardbase-camera-keyword-canary-actual-47514825768.json").read_text())
    source=json.loads((BASE/"priority-keyword-mask-relation-actual-47512191867.json").read_text())
    meshprior=json.loads((BASE/"flagged-expanded-payload-audit-actual-47484228372.json").read_text())
    linksprior=json.loads((BASE/"flagged-expanded-scene-link-audit-actual-47482434937.json").read_text())
    need(camera["actual_run"]==47514825768 and camera["full_gate_pass"] is True and source["actual_run"]==47512191867,"draw_prior_camera")
    need(meshprior["actual_run"]==47484228372 and meshprior["mesh_geometry_exact"]==636 and meshprior["mesh_geometry_field_drift"]==0 and linksprior["actual_run"]==47482434937 and linksprior["exact_native_links"]==34354,"draw_prior_geometry")
    overlaps=camera_partition(camera["observed"],source["observed"])
    need(len(priority_raw)==1,"draw_priority_identity")
    sk=next(iter(priority_raw));members={k for k in mats if bindings[k]==sk}
    need(len(members)==3 and sum(weights[k] for k in members)==5883,"draw_priority_material_scope")
    out["phase"]="source_renderer_filter_join"
    edges=[e for e in plan["origin_edges"] if tuple(e["target"]) in members]
    filters=[e for e in plan["origin_edges"] if e["origin"][0]==33]
    need(len(edges)==5883 and len(filters)==17090,"draw_source_edges")
    rkeys={tuple(e["origin"]) for e in edges};fkeys={tuple(e["origin"]) for e in filters}
    need(len(fkeys)==len(filters),"draw_filter_partition")
    fedge={tuple(e["origin"]):e for e in filters}
    fbygo=defaultdict(list);rbygo={};rsrc={};fsrc={}
    # Same-owner external pointers are resolved through authenticated file tables.
    for k,t,ext in payload.source_trees(root,known,rkeys|fkeys):
        if t is None:continue
        go=resolve_pointer(k[1],ext,t["m_GameObject"])
        if go is None:continue
        if k[0]==23:
            rbygo[k]=go;rsrc[k]=(t,ext)
        else:
            fbygo[go].append(k);fsrc[k]=(t,ext)
    out["phase"]="same_instance_native_graph"
    requested=rkeys|fkeys|members|{sk}|{tuple(e["target"]) for e in filters}
    nmap,nbad,nalias=link.target_maps(((rt,{23,33,43}),(mt,{21,48})),requested)
    wanted=defaultdict(set)
    for k,(g,fid) in nmap.items():
        if k not in nalias and k not in nbad:wanted[g].add(fid)
    from tools.gt_top_original_renderer.probe import actual_docs
    docs=actual_docs(project,wanted)
    # ShaderLab is not a YAML native document. Validate its exact same-instance
    # trace/importer independently; the native material PPtr must still target it.
    need(sk in nmap and sk not in nbad and sk not in nalias and nmap[sk]==smaps[sk],"draw_shader_trace")
    sg,sfid=nmap[sk];spath,smeta=paths[sg]
    need(shader.importer_state(spath,smeta,sfid,kinds[sk]),"draw_shader_importer")
    def exact(k,cls):
        return k in nmap and k not in nbad and k not in nalias and nmap[k] in docs and docs[nmap[k]][0]==cls
    stats=Counter();by_mat=defaultdict(list);graphs=[]
    for row in edges:
        rk=tuple(row["origin"]);mk=tuple(row["target"])
        if rk not in rsrc:
            stats["source_renderer_unproved"]+=1;continue
        t,ext=rsrc[rk]
        if not source_slot_state(t,rk[1],ext,row):
            stats["source_material_slot_drift"]+=1;continue
        if not t.get("m_Enabled",False):
            stats["source_renderer_disabled"]+=1;continue
        fs=fbygo.get(rbygo[rk],[])
        if len(fs)!=1:
            stats["source_filter_missing_or_ambiguous"]+=1;continue
        fk=fs[0];ft,fe=fsrc[fk];e=fedge[fk];xk=tuple(e["target"])
        if resolve_pointer(fk[1],fe,ft["m_Mesh"])!=xk[1:]:
            stats["source_mesh_pointer_drift"]+=1;continue
        if not all(exact(k,cls) for k,cls in ((rk,23),(fk,33),(xk,43),(mk,21))):
            stats["native_trace_unproved"]+=1;continue
        try:
            rdoc=docs[nmap[rk]][1];fdoc=docs[nmap[fk]][1];mdoc=docs[nmap[mk]][1]
            ok=(link.link_state(row,nmap,nbad,nalias,docs)=="exact_native_link" and link.link_state(e,nmap,nbad,nalias,docs)=="exact_native_link" and gate.doc_pointer(rdoc["m_GameObject"],nmap[rk][0])==gate.doc_pointer(fdoc["m_GameObject"],nmap[fk][0]) and gate.doc_pointer(mdoc["m_Shader"],nmap[mk][0])==nmap[sk])
        except (KeyError,TypeError,ValueError,IndexError):ok=False
        if not ok:
            stats["native_graph_drift"]+=1;continue
        graphs.append((rk,fk,xk,mk,row["ordinal"],row["cardinality"]))
    need(sum(stats.values())+len(graphs)==5883,"draw_graph_partition")
    out["phase"]="source_submesh_candidates"
    meshes={g[2] for g in graphs}
    trees={}
    for k,t,_ in payload.source_trees(root,known,meshes):
        if t is not None:trees[k]=t
    for g in graphs:
        rk,fk,xk,mk,ordinal,cardinality=g
        if xk not in trees:stats["source_mesh_tree_unproved"]+=1;continue
        try:state=eligible_submesh(trees[xk],ordinal,cardinality)
        except (KeyError,TypeError,ValueError,IndexError):state="submesh_metadata_unproved"
        stats[state]+=1
        if state=="triangle_candidate":by_mat[mk].append(g)
    need(sum(stats.values())==5883,"draw_candidate_partition")
    # Select at most one nonempty exact ordinal triangle witness per material.
    # Sorting by source identities ensures deterministic private repeatability.
    selected=[sorted(v)[0] for _,v in sorted(by_mat.items()) if v]
    need(len(selected)<=3,"draw_selected_bound")
    out["phase"]="selected_fresh_geometry_bytes"
    from scripts import gt_verify_original_mesh_export as mesh
    from scripts.compare_exported_mesh_geometry import load_mesh_yaml
    from tools.gt_full_b46_native_arrays import flagged_export_mesh_closure as mc
    selected_meshes={g[2] for g in selected};ranges=defaultdict(list)
    for k in selected_meshes:
        t=trees[k];name,off,n=mesh.source_stream_descriptor(t["m_StreamData"])
        if n:
            rel="Raft_Data/"+name
            need(rel in plan["providers"] and rel in known,"draw_mesh_provider")
            ranges[rel].append((k,off,n))
    need(sum(n for v in ranges.values() for _,_,n in v)<=payload.MAX_RAW,"draw_mesh_budget")
    captures={}
    for rel,rs in sorted(ranges.items()):
        captures.update(payload.capture_ranges(root/rel,(known[rel][1],known[rel][2]),rs))
    paths=probe.file_index(project,{nmap[k][0] for k in selected_meshes})
    geometry={};gcounts=Counter()
    for k in sorted(selected_meshes):
        t=trees[k];vb=mesh.source_byte_array(t["m_VertexData"]["m_DataSize"])
        if k in captures:
            data=bytes(captures[k]);need(not vb or vb==data,"draw_stream_conflict");vb=data
        ib=mesh.source_byte_array(t["m_IndexBuffer"]);before=mesh.geometry(t,vb,ib)
        g,fid=nmap[k]
        exp=load_mesh_yaml(mesh.full_mesh_document_body(native.snapshot(paths[g][0],native.MAX_FILE).decode("utf-8-sig"),fid),document_body=True)
        ev=mesh.hex_payload(exp["m_VertexData"]["_typelessdata"]);mesh.require_inline_export_storage(exp,ev)
        ei=mesh.hex_payload(exp["m_IndexBuffer"]);after=mesh.geometry(exp,ev,ei,exported=True)
        diff,z=mc.compare_record(before,after,mesh.compare_geometry)
        geometry[k]=not diff
        gcounts.update(geometry_exact=int(not diff),geometry_drift=int(bool(diff)),source_vertex_bytes=len(vb),source_index_bytes=len(ib),signed_zero_bind_pose_components=z)
    accepted=[g for g in selected if geometry[g[2]]]
    out["phase"]="source_rehash"
    need(all(zip2.fingerprint(root/x)==(known[x][1],known[x][2]) for x in owners|providers),"source_hash")
    staged=0
    if getattr(a,"prepare_draw_packet",False):
        from tools.gt_full_b46_native_arrays.priority_public_engine_route_probe import public_mask
        parsed,rows,_,_,exact=priority_raw[sk]
        masks=[public_mask(parsed,json.loads(rows[v][0])) for v,f in exact[(0,0)]]
        need(len(masks)==8 and set(masks)=={1,3,5,7,17,19,21,23},"draw_packet_mask_scope")
        staged=stage_draw_packet(a,selected,geometry,nmap,project,trees,masks)
    out.update(status="OBSERVED_PRIORITY_NATIVE_DRAW_GEOMETRY_JOIN",phase="complete",source_unchanged=True,camera_source_mask_overlap=overlaps,priority_renderer_slots=5883,priority_materials=3,source_native_graphs_exact=len(graphs),slot_states=dict(stats),distinct_graph_meshes=len(meshes),materials_with_triangle_candidates=len(by_mat),selected_material_count=len(selected),selected_distinct_mesh_count=len(selected_meshes),fresh_selected_geometry_counts=dict(gcounts),exact_geometry_material_witnesses=len(accepted),all_three_material_geometry_witnesses_exact=len(accepted)==3,private_draw_packet_staged_count=staged,original_scene_transform_verified=False,original_shader_math_drawn=False)

class Controls(unittest.TestCase):
    def test_triangle(self):
        t=dict(m_SubMeshes=[dict(topology=0,indexCount=3)],m_VertexData=dict(m_VertexCount=3))
        self.assertEqual(eligible_submesh(t,0,1),"triangle_candidate")
        self.assertEqual(eligible_submesh(t,0,2),"submesh_count_or_ordinal_unproved")
        t["m_SubMeshes"][0]["topology"]=1
        self.assertEqual(eligible_submesh(t,0,1),"non_triangle_topology")
    def test_empty(self):
        t=dict(m_SubMeshes=[dict(topology=0,indexCount=0)],m_VertexData=dict(m_VertexCount=3))
        self.assertEqual(eligible_submesh(t,0,1),"empty_or_invalid_geometry")
    def test_slot(self):
        t=dict(m_Materials=[dict(m_FileID=0,m_PathID=7)])
        e=dict(cardinality=1,ordinal=0,target=[21,"level1",7])
        self.assertTrue(source_slot_state(t,"level1",[],e))
        e["target"][-1]=8
        self.assertFalse(source_slot_state(t,"level1",[],e))

def main():
    ap=argparse.ArgumentParser()
    for k in ("zip2","private","receipt","out"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--prepare-draw-packet",action="store_true",help="Stage exact native witnesses in private runner directory only")
    a=ap.parse_args()
    out=dict(status="INCONCLUSIVE_PRIORITY_NATIVE_DRAW_GEOMETRY_JOIN",phase="start",original_identifiers_exported=False,original_payload_exported=False,original_runtime_keyword_route_verified=False,original_fragment_identity_proven=False,unity=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/"priority-draw-geometry-private.log").open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproved"
        if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and ex.args[0].startswith("draw_"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print("GT_PRIORITY_DRAW_GEOMETRY "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
