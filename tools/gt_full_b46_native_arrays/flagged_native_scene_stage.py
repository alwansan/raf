"""Original flagged mesh/material/texture route closure after exact Unity geometry import.
No payload provider acquisition, exported identities, or runtime route admission.
"""
import argparse,contextlib,copy,gc,hashlib,json,math,os,re,tempfile,unittest
from pathlib import Path
from collections import Counter,defaultdict
from tools.gt_full_b46_native_arrays.original_array_expanded_inputs import (
    need,BASE,zip2,direct,abi,keyword_routes,read_renderers,objects,normalize_texenvs,
    material_keywords,resolve_pointer,relation_counts,strict_mesh_record,expanded_record,
    reason,OLD_REASONS,NEW_REASONS,geo,channel_diagnostic,independent_streams,
    texture_record,masked_layout_signature,choose,pin,MAX_PROVIDER,MAX_RAW)
def pair_state(mi,tex):
    if not mi["eligible"]:return "material_or_keyword_route_unproved"
    if not mi["targets"]<=set(tex):return "texture_descriptor_unproved"
    return "exact_descriptor_route_candidate"

def candidate(mesh,material,mi,rec,tex,shader):
    targets=sorted(mi["targets"])
    records=[(mesh,rec)]+[(k,tex[k]) for k in targets]
    return dict(shader=shader,mesh=mesh,material=material,targets=targets,exact_routes=mi["exact_routes"],providers=sorted({r["provider"] for k,r in records if r["provider"]}),raw=[(k,r["bytes"]+r.get("indexBytes",0)) for k,r in records])

def class_representatives(candidates,records,known):
    # Each class is an exact private material identity and raw channel signature.
    # Rank one representative per class under the existing aggregate budgets.
    classes=defaultdict(list)
    for c in candidates:
        key=(c["material"],masked_layout_signature(records[c["mesh"]]))
        classes[key].append(c)
    chosen=[];providers=set();raw_keys=set();raw_bytes=0
    for key in sorted(classes):
        feasible=[]
        for c in classes[key]:
            add=set(c["providers"])-providers
            cost=sum(known[k][1] for k in add)
            extra=sum(n for k,n in c["raw"] if k not in raw_keys)
            if len(providers|add)<=32 and sum(known[k][1] for k in providers)+cost<=MAX_PROVIDER and raw_bytes+extra<=MAX_RAW:
                feasible.append((cost,extra,c["mesh"],c))
        if not feasible:continue
        _,extra,_,c=min(feasible,key=lambda x:x[:3])
        chosen.append(c);providers.update(c["providers"]);raw_keys.update(k for k,n in c["raw"]);raw_bytes+=extra
    return classes,chosen,providers,raw_bytes

from tools.gt_full_b46_native_arrays import original_array_expanded_inputs as expanded
from tools.gt_full_b46_native_arrays import original_array_single_pass_stage as draw
from tools.gt_full_b46_native_arrays.flagged_original_import_stage import config as mesh_config
from tools.gt_full_b46_native_arrays import flagged_renderer_context as ctx
from tools.gt_original_light_hierarchy import audit as h
from tools.gt_remaining_scene_lighting.audit import kind

def remaining_candidates(candidates,chosen):
    prior={c["mesh"] for c in chosen}
    need(len(prior)==len(chosen) and len({c["mesh"] for c in candidates})==len(candidates),"unique_mesh_material_pairs")
    need(prior<={c["mesh"] for c in candidates},"prior_mesh_identity")
    return sorted((c for c in candidates if c["mesh"] not in prior),key=lambda c:(c["mesh"],c["material"]))

def build_scene_context(root,known,cases,selected):
    import UnityPy
    mesh_ids={tuple(c["mesh"]):i for i,c in enumerate(cases)}
    mat_ids={tuple(c["material"]):i for i,c in enumerate(selected)}
    pairset={(tuple(c["mesh"]),tuple(c["material"])) for c in cases}
    targets=ctx.original_renderers(root,known,pairset);scenes=[];active=0;negative=0
    for owner,rows in sorted(targets.items()):
        rel="Raft_Data/"+owner;rec=known[rel];path=root/"Raft"/rel
        need(zip2.fingerprint(path)==(rec[1],rec[2]),"scene_owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals];g=h.Graph(f.objects.values())
        nodes={};renderer_nodes={}
        for pid,(mesh,mat,k) in sorted(rows.items()):
            need(k=="MeshRenderer" and kind(g.table[pid])==("MeshRenderer",23),"scene_renderer_class")
            t=g.body(pid);go=h.local(t["m_GameObject"],g.table,{("GameObject",1)})
            ids=g.ids(go);need(pid in ids,"scene_renderer_component")
            mfs=[i for i in ids if kind(g.table[i])==("MeshFilter",33)]
            need(len(mfs)==1 and h.local(g.body(mfs[0])["m_GameObject"],g.table,{("GameObject",1)})==go and resolve_pointer(owner,ext,g.body(mfs[0])["m_Mesh"])==mesh,"scene_meshfilter_rejoin")
            need(len(t["m_Materials"])==1 and resolve_pointer(owner,ext,t["m_Materials"][0])==mat,"scene_material_rejoin")
            start=g.transform_for(go);chain=g.chain(start,go);need(start not in renderer_nodes,"one_renderer_per_transform")
            fields=ctx.renderer_fields(t);need(fields["enabled_yes"]==fields["cast_shadows_1"]==fields["receive_shadows_yes"]==fields["baked_lightmap_unassigned"]==fields["dynamic_lightmap_unassigned"]==fields["static_batch_info_zero_submesh_batch"]==fields["static_batch_root_null"]==1,"prior_renderer_fields")
            active+=int(all(x[0] is True for x in chain));negative+=int(ctx.world_context(chain)["odd_negative_scale_parity"])
            renderer_nodes[start]=dict(mesh=mesh_ids[mesh],material=mat_ids[mat],enabled=True,castShadows=1,receiveShadows=True,bakedScaleOffset=list(h.vec(t["m_LightmapTilingOffset"],("x","y","z","w"))),dynamicScaleOffset=list(h.vec(t["m_LightmapTilingOffsetDynamic"],("x","y","z","w"))))
            cur=start
            while cur is not None and cur not in nodes:
                og,a,schema,parent,kids,td=g.node(cur)
                need(a is not None and len(nodes)<20000,"scene_node_budget")
                layer=g.body(og).get("m_Layer");need(type(layer) is int and 0<=layer<=31,"scene_layer")
                pos=list(h.vec(td["m_LocalPosition"],("x","y","z")));rot=list(h.qnorm(h.vec(td["m_LocalRotation"],("x","y","z","w"))));scale=list(h.vec(td["m_LocalScale"],("x","y","z")))
                local,_=ctx.trs(td);nodes[cur]=dict(parent=parent,active=a,layer=layer,position=pos,rotation=rot,scale=scale,local=local)
                cur=parent
        order=[];world={};effective={};todo=set(nodes)
        while todo:
            ready=sorted(i for i in todo if nodes[i]["parent"] is None or nodes[i]["parent"] in world)
            need(bool(ready),"scene_hierarchy_order")
            for i in ready:
                n=nodes[i];parent=n["parent"];world[i]=ctx.matmul(world[parent] if parent is not None else ctx.IDENTITY,n["local"]);effective[i]=n["active"] and (effective[parent] if parent is not None else True)
                need(all(math.isfinite(v) for row in world[i] for v in row),"scene_world_finite")
                order.append(i);todo.remove(i)
        ordinals={i:j for j,i in enumerate(order)};result=[]
        for i in order:
            n=nodes[i];parent=n["parent"]
            result.append(dict(ordinal=ordinals[i],parent=-1 if parent is None else ordinals[parent],activeSelf=n["active"],activeInHierarchy=effective[i],layer=n["layer"],position=n["position"],rotation=n["rotation"],scale=n["scale"],world=[x for row in world[i] for x in row],hasRenderer=i in renderer_nodes,renderer=renderer_nodes.get(i)))
        scenes.append(dict(ordinal=len(scenes),nodes=result));del g,f,env;gc.collect()
    need(len(scenes)==4 and sum(n["hasRenderer"] for scene in scenes for n in scene["nodes"])==630 and active==138 and negative==2,"prior_scene_context")
    return scenes

def inventory(a,out):
    prior=json.loads((BASE/"original-array-flagged-renderer-context-actual-47449854867.json").read_text())
    need(prior["actual_run"]==47449854867 and prior["observed"]["context_counts"]["complete_transform_chain"]==630 and prior["observed"]["context_counts"]["finite_composed_source_trs"]==630 and not prior["observed"]["unproved_context_counts"],"prior_scene_receipt")
    p0=json.loads((BASE/"original-array-flagged-material-draw-actual-47439207743.json").read_text())
    p1=json.loads((BASE/"original-array-flagged-saved-property-metadata-actual-47440312008.json").read_text())
    need(p0["actual_run"]==47439207743 and p0["observed"]["all_draws_complete"] is True and p0["observed"]["case_counts"]["chromatic_contribution"]==16 and p1["actual_run"]==47440312008 and p1["observed"]["metadata_row_classes"]=={"absent_scoped_parameter_and_registry_names":387,"selected_pair_parameter_metadata":1},"prior_draw_and_metadata_receipts")
    receipt=json.loads((BASE/"original-array-flagged-material-route-census-actual-47435771195.json").read_text())
    observed=receipt["observed"]
    need(receipt["actual_run"]==47435771195 and receipt["conclusion"]=="success" and observed["eligible_flagged_meshes"]==130 and observed["budget_selected_classes"]==16 and observed["budget_selected_textures"]==49 and observed["planned_payload_bytes"]==128634882,"prior_route_receipt")
    previous=json.loads((BASE/"original-array-flagged-original-cohort-import-actual-47434083162.json").read_text())
    q0=previous["observed"]
    need(previous["actual_run"]==47434083162 and previous["conclusion"]=="success" and q0["full_cohort_reconstructed_geometry_import_exact"] is True and q0["cumulative_flagged_exact"]==130 and previous["stage"]["source_unchanged"] is True,"prior_unity_cohort")
    pin()
    diagnosis=json.loads((BASE/"original-array-channel-diagnostic-actual-47424312825.json").read_text())
    dq=diagnosis["observed"]
    need(diagnosis["actual_run"]==47424312825 and diagnosis["conclusion"]=="success" and dq["channel_rejection_categories"]=={"dimension_high_bits_valid_low_nibble":130,"only_high_dimension_bits":130} and dq["helper_masked_stream_matches"]==130 and dq["helper_masked_stream_mismatches"]==0,"prior_channel_diagnosis")
    prior=json.loads((BASE/"original-array-texture-effect-actual-47419423989.json").read_text())
    need(prior["actual_run"]==47419423989 and prior["conclusion"]=="success" and prior["observed"]["baseline_and_restoration_verified"] and prior["observed"]["source_pixel_categories"]["chromaticPixels"]==5174,"prior_color")
    p=a.private.resolve();root=p/"source-owners";known=zip2.manifest(a.zip2)
    need(not root.exists(),"private_root")
    out["phase"]="source_owners";z=zip2.stage(a.zip2,root,["Raft_Data/"+n for n in direct.OWNERS],byte_budget=zip2.MAX_BYTES)
    need(z["files_selected"]==82 and z["original_bytes_verified"]==819595355,"owner_scope")
    out["phase"]="source_joins";cohort,codes=abi.load_cohort(root,known)
    index,materials,objects_count,ar=direct.scan_owners(root,known);cnt,edges=direct.partition(index,materials);groups,states=direct.shader_scope(index,edges)
    need(objects_count==1209137 and len(materials)==1556 and ar==9 and len(edges)==28 and not states and set(groups)==set(cohort),"source_scope")
    mat={e[0]:e[3] for e in edges};need(len(mat)==24,"material_scope")
    info={};shader_ord={k:i for i,k in enumerate(sorted(cohort))}
    for k,(parsed,table,rows,pairs,consumers,npass,nsub) in cohort.items():
        pl,orphan,passes=abi.layout_records(parsed,rows,pairs);packet,_=keyword_routes(parsed,pl,orphan,passes);info[k]=(parsed,packet)
    del codes,cohort;gc.collect()
    capture=[];group_evidence=defaultdict(Counter);q=read_renderers(root,known,index,mat,info,capture,group_evidence)
    need(len(capture)==825 and len({m for m,t in capture})==180 and len({t for m,t in capture})==19,"renderer_scope")
    pairs=sorted(set(capture));need(len(pairs)<=825,"mesh_material_pairs")
    out["phase"]="source_descriptors";materials_info={};texture_keys=set();mesh_infos={};counts=Counter();strict_meshes=set();strict_failures=Counter();expanded_failures=Counter();mesh_failure_by_key={};channel_diagnostics=Counter();channel_diagnosed=0;helper_masked_matches=0;helper_masked_mismatches=0;masked_infos={};masked_failures=Counter()
    for key,t,ext in objects(root,known,{v for _,v in pairs},index):
        saved=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);state,k,invalid=material_keywords(t)
        parsed,packet=info[mat[key]];props={v["m_Name"]:v for v in parsed["m_PropInfo"]["m_Props"]}
        targets=set();unsupported=False
        for name,((fid,pid),uv) in saved.items():
            target=resolve_pointer(key[0],ext,{"m_FileID":fid,"m_PathID":pid})
            if uv is None or name not in props or props[name]["m_Type"]!=4:unsupported=True
            if target is None:continue
            if target[0] not in index or index[target[0]].get(target[1]) not in ("Texture2D","Texture2DArray"):unsupported=True;continue
            targets.add(target)
        texture_keys.update(targets)
        routes=relation_counts(k,packet,set(parsed["m_KeywordNames"]))
        # Exact empty saved projection candidates are diagnostic only, not runtime admission.
        route_count=routes["exact_paired_keyword_set"]
        materials_info[key]=dict(targets=targets,eligible=not unsupported and k is not None and route_count>0,exact_routes=route_count)
        counts["materials_descriptor_eligible" if materials_info[key]["eligible"] else "materials_descriptor_unproved"]+=1
    for key,t,ext in objects(root,known,{m for m,_ in pairs},index):
        try:
            mesh_infos[key]=strict_mesh_record(t,known);strict_meshes.add(key);counts["strict_meshes"]+=1;continue
        except (ValueError,KeyError,TypeError) as e:
            why=reason(e,OLD_REASONS);strict_failures[why]+=1
        try:
            mesh_infos[key]=expanded_record(t,known);counts["expanded_meshes"]+=1
        except (ValueError,KeyError,TypeError) as e:
            why=reason(e,NEW_REASONS|OLD_REASONS);expanded_failures[why]+=1;mesh_failure_by_key[key]=why;counts["remaining_meshes"]+=1
            if why=="expanded_channel":
                vd=t["m_VertexData"];ch=[tuple(c[k] for k in geo.CHANNEL_FIELDS) for c in vd["m_Channels"]]
                flags=channel_diagnostic(ch);channel_diagnostics.update(flags);channel_diagnosed+=1
                if "only_high_dimension_bits" in flags:
                    # Pinned MeshHandler masks the low nibble in stride math.
                    # This does NOT authenticate flag semantics or admit a mesh.
                    masked=[(s,o,f,d&15) for s,o,f,d in ch]
                    if independent_streams(ch,vd["m_VertexCount"])==independent_streams(masked,vd["m_VertexCount"]):
                        helper_masked_matches+=1
                        try:masked_infos[key]=expanded_record(t,known,diagnostic_mask=True)
                        except (ValueError,KeyError,TypeError) as exc:
                            masked_failures[reason(exc,NEW_REASONS|OLD_REASONS|{"masked_channel_contract","masked_helper_disagrees"})]+=1
                    else:helper_masked_mismatches+=1
    need(len(strict_meshes)==50 and sum(strict_failures.values())==130 and len(mesh_infos)+sum(expanded_failures.values())==180,"retained_mesh_scope")
    tex={}
    for key,t,ext in objects(root,known,texture_keys,index):
        try:tex[key]=texture_record(t,index[key[0]][key[1]],known);counts["texture_descriptor_eligible"]+=1
        except (ValueError,KeyError,TypeError):counts["texture_descriptor_unproved"]+=1
    need(len(pairs)==181 and len(masked_infos)==130 and not masked_failures and helper_masked_matches==130 and not helper_masked_mismatches and len(strict_meshes)==50,"verified_geometry_scope")
    need(len({masked_layout_signature(v) for v in masked_infos.values()})==3 and len(tex)==58,"retained_texture_and_layout_scope")
    strict_candidates=[];flagged_candidates=[];states=Counter();slot_states=Counter()
    pair_slots=Counter(capture);material_sets=defaultdict(set);layout_sets=defaultdict(set)
    eligible_meshes=set();eligible_materials=set();eligible_targets=set()
    for mesh,material in pairs:
        mi=materials_info[material];state=pair_state(mi,tex)
        if mesh in strict_meshes:
            if state=="exact_descriptor_route_candidate":strict_candidates.append(candidate(mesh,material,mi,mesh_infos[mesh],tex,shader_ord[mat[material]]))
            continue
        need(mesh in masked_infos,"flagged_pair_identity")
        states[state]+=1;slot_states[state]+=pair_slots[(mesh,material)]
        material_sets[material].add(mesh);layout_sets[masked_layout_signature(masked_infos[mesh])].add(mesh)
        if state=="exact_descriptor_route_candidate":
            c=candidate(mesh,material,mi,masked_infos[mesh],tex,shader_ord[mat[material]])
            flagged_candidates.append(c);eligible_meshes.add(mesh);eligible_materials.add(material);eligible_targets.update(c["targets"])
    need(len(strict_candidates)==51 and len(strict_meshes|set(masked_infos))==180 and sum(states.values())+sum(m in strict_meshes for m,t in pairs)==181,"pair_partition")
    need(sum(slot_states.values())+sum(n for (m,t),n in pair_slots.items() if m in strict_meshes)==825,"slot_partition")
    need(set().union(*material_sets.values())==set(masked_infos) and set().union(*layout_sets.values())==set(masked_infos),"flagged_mesh_coverage")
    previous_group,_,_=choose(strict_candidates,known)
    need(len(previous_group)==1,"prior_shader_group")
    need(all(c["shader"]==previous_group[0]["shader"] for c in flagged_candidates),"known_direct_shader_scope")
    classes,chosen,providers,raw_bytes=class_representatives(flagged_candidates,masked_infos,known)
    need(len(classes)==len(chosen)==16 and len(providers)==1 and sum(known[k][1] for k in providers)==1779131136 and raw_bytes==128634882,"prior_selection_rejoin")
    selected_meshes={c["mesh"] for c in chosen};selected_materials={c["material"] for c in chosen};selected_textures={k for c in chosen for k in c["targets"]}
    need(len(selected_meshes)==len(selected_materials)==16 and len(selected_textures)==49 and len({c["shader"] for c in chosen})==1,"representative_population")
    remaining=remaining_candidates(flagged_candidates,chosen)
    rem={c["mesh"] for c in remaining}
    need(len(rem)==len(remaining)==114 and not rem&selected_meshes and rem|selected_meshes==set(masked_infos),"remaining_exact_partition")
    need({c["material"] for c in remaining}<=selected_materials and {t for c in remaining for t in c["targets"]}<=selected_textures and {x for c in remaining for x in c["providers"]}<=providers,"remaining_material_provider_scope")
    need(sum(masked_infos[k]["bytes"] for k in rem)==3971932 and sum(masked_infos[k]["indexBytes"] for k in rem)==778488,"remaining_geometry_totals")
    cases=sorted(flagged_candidates,key=lambda c:(c["mesh"],c["material"]))
    rows={**{k:masked_infos[k] for k in rem|selected_meshes},**{k:tex[k] for k in selected_textures}}
    need(len(cases)==130 and len(rows)==179 and sum(v["bytes"]+v.get("indexBytes",0) for v in rows.values())==133385302,"scene_payload_identity")
    scenes=build_scene_context(root,known,cases,chosen)
    private_plan=dict(schema=4,selected=chosen,cases=cases,scenes=scenes,providers=sorted(providers),records=[dict(key=list(k),**v) for k,v in sorted(rows.items())])
    (p/"flagged-payload-plan.json").write_text(json.dumps(private_plan,sort_keys=True,separators=(",",":")))
    need(all(re.fullmatch(r"Raft_Data/[A-Za-z0-9_.-]+\.(resS|resource)",x) for x in providers),"provider_checkout_scope")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as f:
        f.write("has_providers=true\nsparse<<GT_PROVIDER_END\n/RAFT_FILE_MANIFEST.tsv\n")
        for rel in sorted(providers):f.write("/Raft/"+rel+"\n")
        f.write("GT_PROVIDER_END\n")
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_rehash")
    out.update(status="REJOINED_FLAGGED_NATIVE_SCENE_PLAN",phase="complete",scene_groups=len(scenes),scene_nodes=sum(len(x["nodes"]) for x in scenes),scene_renderer_slots=630,scene_payload_bytes=133385302,source_unchanged=True,source_pairs=181,typed_slots=825,unresolved_direct_slots=41,strict_eligible_pairs=51,flagged_meshes=130,flagged_pairs=sum(states.values()),flagged_slots=sum(slot_states.values()),flagged_pair_states=dict(states),flagged_slot_states=dict(slot_states),flagged_distinct_materials=len(material_sets),flagged_distinct_layouts=len(layout_sets),eligible_flagged_meshes=len(eligible_meshes),eligible_flagged_materials=len(eligible_materials),eligible_flagged_textures=len(eligible_targets),eligible_flagged_arrays=sum(tex[k]["kind"]=="Texture2DArray" for k in eligible_targets),eligible_flagged_pairs=len(flagged_candidates),eligible_flagged_exact_paired_routes=sum(c["exact_routes"] for c in flagged_candidates),eligible_layout_material_classes=len(classes),budget_selected_classes=len(chosen),budget_excluded_classes=len(classes)-len(chosen),budget_selected_meshes=len({c["mesh"] for c in chosen}),budget_selected_materials=len({c["material"] for c in chosen}),budget_selected_textures=len({t for c in chosen for t in c["targets"]}),planned_provider_count=len(providers),planned_provider_bytes=sum(known[x][1] for x in providers),planned_payload_bytes=raw_bytes,provider_acquired=False,original_shader_math_drawn=False,engine_route_verified=False,production=False,device=False,XAPK=False)

def classify_material_projection(t,parsed,owner,ext,targets):
    saved=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
    resolved=set()
    for _,((fid,pid),uv) in saved.items():
        k=resolve_pointer(owner,ext,{"m_FileID":fid,"m_PathID":pid})
        need(pid==0 if k is None else pid!=0,"unresolved_saved_texture_pointer")
        if k is not None:resolved.add(k)
    need(resolved==set(targets),"exact_saved_texture_target_set")
    return draw.material_config(t,parsed,owner,ext,{k:i for i,k in enumerate(sorted(targets))})

def texture_projection(t,r):
    try:
        q=draw.texture_config(t,r,0)
        need(q["rawBytes"]==r["bytes"] and q["mips"]==r["mips"] and q["depth"]==r["layers"],"texture_projection_extent")
        return "native_draw_config_supported"
    except (KeyError,TypeError,ValueError):return "native_draw_config_unproved"

def skipped_categories(t,parsed):
    props={p["m_Name"]:p["m_Type"] for p in parsed["m_PropInfo"]["m_Props"]}
    saved=t["m_SavedProperties"];counts=Counter()
    for label,values,types in (("float",draw.census.numeric_map(saved["m_Floats"]),{2,3}),("color_vector",draw.normalize_colors(saved["m_Colors"]),{0,1}),("int",draw.census.numeric_map(saved.get("m_Ints",[]),True),set())):
        for name in values:
            if props.get(name) in types:continue
            counts[label+("_undeclared" if name not in props else "_declared_int_unprojected" if label=="int" else "_declared_type_unproved")]+=1
    return counts

def typed_texture_conflict(t,parsed,owner,ext,targets):
    props={p["m_Name"]:p["m_Type"] for p in parsed["m_PropInfo"]["m_Props"]}
    saved=t["m_SavedProperties"];tex=normalize_texenvs(saved["m_TexEnvs"])
    counts=Counter()
    for name in draw.census.numeric_map(saved["m_Floats"]):
        if props.get(name)!=4:continue
        if name not in tex:counts["same_name_texenv_absent"]+=1;continue
        (fid,pid),uv=tex[name];k=resolve_pointer(owner,ext,{"m_FileID":fid,"m_PathID":pid})
        need(uv is not None and len(uv)==4,"conflict_texture_transform")
        if pid==0:
            need(k is None,"conflict_null_pointer");counts["same_name_typed_texenv_null"]+=1
        else:
            need(k in targets,"conflict_typed_texture_identity");counts["same_name_typed_texenv_resolved"]+=1
    return counts

def verified_remaining_ranges(path,pin,ranges):
    """Capture only the bounded remaining cohort, in one full SHA-checked read.
    The earlier mesh-only 127-range helper is intentionally unchanged.
    Overlapping ranges count independently toward the aggregate budget.
    """
    need(type(pin) is tuple and len(pin)==2 and type(pin[0]) is int and 0<pin[0]<=expanded.pixels.MAX_BYTES and type(pin[1]) is str and re.fullmatch("[0-9a-f]{64}",pin[1]),"batch_provider_pin")
    need(0<len(ranges)<=179 and len({k for k,_,_ in ranges})==len(ranges),"batch_range_count")
    need(all(type(off) is int and type(size) is int and 0<=off and 0<size<=expanded.pixels.MAX_PAYLOAD and off+size<=pin[0] for _,off,size in ranges),"batch_range_extent")
    need(sum(size for _,_,size in ranges)<=MAX_RAW,"batch_range_budget")
    stream,size=expanded.pixels.regular_open(path)
    h=hashlib.sha256();pos=0;chunks={k:bytearray() for k,_,_ in ranges}
    with stream:
        need(size==pin[0],"batch_provider_size")
        while pos<size:
            block=stream.read(min(expanded.pixels.CHUNK,size-pos))
            need(bool(block),"batch_provider_truncated")
            h.update(block);end=pos+len(block)
            for k,off,length in ranges:
                lo,hi=max(pos,off),min(end,off+length)
                if lo<hi:chunks[k].extend(block[lo-pos:hi-pos])
            pos=end
        need(not stream.read(1) and pos==pin[0] and h.hexdigest()==pin[1],"batch_provider_sha")
    need(all(len(chunks[k])==n for k,_,n in ranges),"batch_range_capture")
    return chunks

def finalize(a,out):
    out["phase"]="prior_receipt"
    receipt=json.loads((BASE/"original-array-flagged-material-payload-actual-47437357691.json").read_text())
    q0=receipt["observed"]
    need(receipt["actual_run"]==47437357691 and receipt["conclusion"]=="success" and q0["material_draw_candidate_states"]["diagnostic_draw_input_candidate"]==16 and q0["verified_payload_counts"]["texture_mip_extents"]==566 and q0["source_unchanged"],"prior_payload_receipt")
    out["phase"]="private_plan"
    p=a.private.resolve();root=p/"source-owners";proot=p/"source-providers";known=zip2.manifest(a.zip2)
    plan=json.loads((p/"flagged-payload-plan.json").read_text())
    need(plan["schema"]==4 and len(plan["selected"])==16 and len(plan["cases"])==130 and len(plan["providers"])==1 and len(plan["records"])==179 and len(plan["scenes"])==4,"private_plan")
    rows={tuple(r["key"]):{k:v for k,v in r.items() if k!="key"} for r in plan["records"]}
    selected=plan["selected"];remaining=plan["cases"]
    meshes={tuple(c["mesh"]) for c in remaining};mats={tuple(c["material"]):c for c in selected};textures={tuple(t) for c in selected for t in c["targets"]}
    need(len(meshes)==130 and len(mats)==16 and len(textures)==49 and len(meshes|textures)==179 and set(rows)==meshes|textures and {tuple(c["mesh"]) for c in selected}<=meshes,"payload_plan_scope")
    need(sum(v["bytes"]+v.get("indexBytes",0) for v in rows.values())==133385302,"payload_budget")
    out["phase"]="provider_manifest"
    need(zip2.manifest(a.providers)==known,"provider_manifest")
    provider_keys=plan["providers"]
    out["phase"]="provider_stage"
    z=zip2.stage(a.providers,proot,provider_keys,byte_budget=MAX_PROVIDER)
    need(z["files_selected"]==1 and z["original_bytes_verified"]==1779131136,"provider_stage")
    ranges=defaultdict(list)
    for k,v in rows.items():
        if v["provider"]:ranges[v["provider"]].append((k,v["offset"],v["bytes"]))
    need(set(ranges)==set(provider_keys),"exact_provider_scope")
    out["phase"]="provider_range_capture"
    out["provider_range_count"]=sum(map(len,ranges.values()))
    out["legacy_range_limit_would_reject"]=any(len(rs)>127 for rs in ranges.values())
    need(0<out["provider_range_count"]<=179,"remaining_range_scope")
    captures={}
    for rel,rs in ranges.items():
        rec=known[rel];captures.update(verified_remaining_ranges(proot/"Raft"/rel,(rec[1],rec[2]),rs))
    need(len(captures)==out["provider_range_count"],"remaining_range_capture_count")
    out["phase"]="private_payload_rejoin"
    cohort,codes=abi.load_cohort(root,known)
    shader_ids={c["shader"] for c in selected};need(len(shader_ids)==1,"single_source_shader")
    skey=sorted(cohort)[next(iter(shader_ids))]
    parsed,table,srows,pairs,consumers,npass,nsub=cohort[skey]
    pl,orphans,passes=abi.layout_records(parsed,srows,pairs);packet,_=keyword_routes(parsed,pl,orphans,passes)
    idx=defaultdict(dict)
    for k in mats:idx[k[0]][k[1]]="Material"
    for k,v in rows.items():idx[k[0]][k[1]]="Mesh" if k in meshes else v["kind"]
    counts=Counter();tex_states={};mat_states={};seen=set()
    tex_ids={k:i for i,k in enumerate(sorted(textures))}
    mesh_ids={tuple(c["mesh"]):i for i,c in enumerate(remaining)}
    mat_ids={tuple(c["material"]):i for i,c in enumerate(selected)}
    mesh_configs={};mat_configs={};tex_configs={};route_keys=[];skip_kinds=Counter();conflict_kinds=Counter()
    for k,t,ext in objects(root,known,set(rows)|set(mats),idx):
        need(k not in seen,"unique_rejoin");seen.add(k)
        if k in mats:
            c=mats[k];targets={tuple(t) for t in c["targets"]}
            need(resolve_pointer(k[0],ext,t["m_Shader"])==skey,"original_material_shader")
            state,keys,invalid=material_keywords(t)
            need(keys is not None and relation_counts(keys,packet,set(parsed["m_KeywordNames"]))["exact_paired_keyword_set"]==c["exact_routes"]==1,"original_saved_keyword_route")
            route=False;projection=False;skipped=0
            try:
                scope,j,vf=draw.selected_route(parsed,srows,pairs,packet,keys)
                need(keys==frozenset() and state=="serialized_valid","original_empty_saved_keywords")
                route_keys.append((scope,j,tuple(vf)))
                route=True;counts["exact_source_program_pair"]+=1
                counts["empty_saved_keyword_materials"]+=int(not keys)
            except (ValueError,KeyError,TypeError):counts["program_pair_unproved"]+=1
            try:
                q=classify_material_projection(t,parsed,k[0],ext,targets)
                q=draw.material_config(t,parsed,k[0],ext,tex_ids)
                skips=skipped_categories(t,parsed);need(sum(skips.values())==q["skippedSavedRows"],"skipped_row_partition")
                skip_kinds.update(skips);conflict_kinds.update(typed_texture_conflict(t,parsed,k[0],ext,targets));mat_configs[mat_ids[k]]=q
                projection=True;skipped=q["skippedSavedRows"];counts["material_projection_supported"]+=1
                counts["saved_texture_rows"]+=len(q["slots"]);counts["saved_float_rows"]+=len(q["floats"]);counts["saved_color_vector_rows"]+=len(q["colors"]);counts["skipped_saved_rows"]+=skipped
                counts["materials_with_skipped_saved_rows"]+=int(skipped>0)
            except (ValueError,KeyError,TypeError):counts["material_projection_unproved"]+=1
            mat_states[k]=(route,projection,skipped,targets);counts["materials"]+=1
            continue
        r=rows[k];kind=r["kind"]
        now=expanded.expanded_record(t,known,diagnostic_mask=True) if k in meshes else texture_record(t,kind,known)
        need(json.loads(json.dumps(now))==r,"descriptor_rejoin")
        inline=geo.source_byte_array(t["m_VertexData"]["m_DataSize"] if k in meshes else (t.get("m_ImageData",t.get("image data")) or b""))
        raw=captures.pop(k) if r["provider"] else inline
        need((not inline or k in meshes and raw==inline) if r["provider"] else expanded.sha(raw)==r["inlineSha"],"storage_identity")
        need(len(raw)==r["bytes"],"raw_extent")
        if k in meshes:
            ix=geo.source_byte_array(t["m_IndexBuffer"]);g=geo.geometry(t,raw,ix)
            need(g["vertex_channels"]==tuple(tuple(c) for c in r["channels"]),"raw_channel_identity")
            q=mesh_config(r,raw,ix);i=mesh_ids[k];q["firstByte"]=q["indexStart"]*(2 if q["indexFormat"]==0 else 4)
            need(draw.write(p,"mesh-%02d-v.bin"%i,raw)==q["vertexSha"] and draw.write(p,"mesh-%02d-i.bin"%i,ix)==q["indexSha"],"private_geometry_sha")
            mesh_configs[i]=q;counts["meshes"]+=1;counts["mesh_vertex_bytes"]+=len(raw);counts["mesh_index_bytes"]+=len(ix)
        else:
            tex_states[k]=texture_projection(t,r)
            if tex_states[k]=="native_draw_config_supported":
                i=tex_ids[k];q=draw.texture_config(t,r,i);q["rawSha"]=draw.write(p,"texture-%02d.raw"%i,raw);tex_configs[i]=q
            counts["textures"]+=1;counts["texture_bytes"]+=len(raw);counts["texture_mip_extents"]+=r["mips"]*r["layers"];counts["array_textures"]+=int(kind=="Texture2DArray")
            counts["texture_payloads_with_native_draw_config"]+=int(tex_states[k]=="native_draw_config_supported")
    need(seen==set(rows)|set(mats) and not captures and counts["meshes"]==130 and counts["materials"]==16 and counts["textures"]==49 and counts["array_textures"]==1,"complete_rejoin")
    need(counts["mesh_vertex_bytes"]==4415200 and counts["mesh_index_bytes"]==867894 and counts["texture_bytes"]==128102208,"complete_payload_extent")
    need(counts["exact_source_program_pair"]+counts["program_pair_unproved"]==16 and counts["material_projection_supported"]+counts["material_projection_unproved"]==16,"material_classification")
    ready=Counter()
    for route,projection,skipped,targets in mat_states.values():
        why="program_pair_unproved" if not route else "material_projection_unproved" if not projection else "texture_native_config_unproved" if any(tex_states[k]!="native_draw_config_supported" for k in targets) else "diagnostic_draw_input_candidate"
        ready[why]+=1
        if why=="diagnostic_draw_input_candidate" and skipped:ready["candidate_with_skipped_saved_rows"]+=1
    need(sum(v for k,v in ready.items() if k!="candidate_with_skipped_saved_rows")==16,"draw_candidate_partition")
    need(direct.verify_staged(root,known)==819595355 and zip2.manifest(a.zip2)==known,"source_rehash")
    for rel in provider_keys:need(zip2.fingerprint(proot/"Raft"/rel)==(known[rel][1],known[rel][2]),"provider_rehash")
    need(ready["diagnostic_draw_input_candidate"]==16 and len(mesh_configs)==130 and len(mat_configs)==16 and len(tex_configs)==49 and len(route_keys)==16 and len(set(route_keys))==1,"all_materials_same_exact_source_pair")
    need(counts["texture_bytes"]==128102208 and counts["texture_mip_extents"]==566 and counts["saved_texture_rows"]==96 and counts["saved_float_rows"]==384 and counts["saved_color_vector_rows"]==80 and counts["skipped_saved_rows"]==sum(skip_kinds.values())==388,"prior_input_totals")
    out["phase"]="exact_original_program_pair"
    scope,j,vf=route_keys[0];v,f=vf
    with tempfile.TemporaryDirectory(prefix="gt-flagged-original-pair-",dir=p) as tmp:
        root2=Path(tmp);dirs={}
        for i,ident in enumerate(sorted({srows[v][2],srows[f][2]})):
            folder=root2/str(i);folder.mkdir();dirs[ident]=folder
            result=abi.translate(codes[ident],ident[0],folder);need(draw.tr.state_of(result,ident,codes[ident])==draw.tr.STATES[0],"program_translation")
        _,text,original=draw.ab.pair_sources(parsed,table,srows,v,f,dirs,codes,{})
        spans,_=draw.pin.combined_pin_spans(text,original);need(len(spans)==sum(map(len,original)),"original_source_pins")
        text=draw.markers.marked(text,0,0)
        _,vs,_=draw.pin.compile_one(text,1,root2,"expected-vs");_,fs,_=draw.pin.compile_one(text,0,root2,"expected-fs")
        need(set(vs)==original[0] and set(fs)==original[1] and all(vs.get(k)==val for k,val in fs.items()),"original_interface")
    need(scope[0]==0 and nsub==1,"original_pass_scope")
    pp=copy.deepcopy(parsed);pp["m_SubShaders"][0]["m_Passes"]=[pp["m_SubShaders"][0]["m_Passes"][scope[1]]]
    passrow=copy.deepcopy(next(x for x in passes if (x["subshader"],x["pass"])==scope));passrow["pass"]=0
    layout,_=draw.shaderlab_layout(pp,[passrow],expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    wrapper=draw.candidate.wrap(layout,[[text]]).encode("utf8")
    path=a.project/"Assets"/"OriginalPrivateDraw.shader";need(not path.exists(),"shader_destination");path.write_bytes(wrapper)
    need(sum(conflict_kinds.values())==1,"one_typed_conflict")
    cfg=dict(schema=4,shaderSha=draw.sha(wrapper),meshes=[mesh_configs[i] for i in range(130)],materials=[mat_configs[i] for i in range(16)],textures=[tex_configs[i] for i in range(49)],scenes=plan["scenes"])
    draw.write(p,"flagged-draw-plan.json",json.dumps(cfg,separators=(",",":"),allow_nan=False).encode())
    out.update(status="STAGED_FLAGGED_NATIVE_SCENE_ASSEMBLY",phase="complete",scene_groups=4,scene_nodes=sum(len(x["nodes"]) for x in plan["scenes"]),scene_renderer_slots=630,typed_texture_conflict_states=dict(conflict_kinds),shared_exact_source_pair=True,source_interface_locations=len(spans),skipped_saved_categories=dict(skip_kinds),source_unchanged=True,verified_payload_counts=dict(counts),native_texture_config_states=dict(Counter(tex_states.values())),material_draw_candidate_states=dict(ready),provider_count=1,original_shader_math_drawn=False,engine_route_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_pair_state(self):
        self.assertEqual(pair_state(dict(eligible=False,targets=set()),{}),"material_or_keyword_route_unproved")
        self.assertEqual(pair_state(dict(eligible=True,targets={("x",1)}),{}),"texture_descriptor_unproved")
        self.assertEqual(pair_state(dict(eligible=True,targets={("x",1)}),{("x",1):{}}),"exact_descriptor_route_candidate")
    def test_class_partition_and_shared_payload(self):
        m1=("a",1);m2=("a",2);m3=("a",3);t=("a",9);mat=("a",10);other=("a",11)
        r={m1:dict(channels=[[0,0,0,19]],indexFormat=0),m2:dict(channels=[[0,0,0,19]],indexFormat=0),m3:dict(channels=[[0,0,0,35]],indexFormat=0)}
        def c(m,ma,provider):return dict(mesh=m,material=ma,providers=[provider],raw=[(m,5),(t,10)])
        classes,chosen,p,b=class_representatives([c(m1,mat,"big"),c(m2,mat,"small"),c(m3,mat,"small"),c(m2,other,"small")],r,{"big":("plain",100,""),"small":("plain",10,"")})
        self.assertEqual(len(classes),3);self.assertEqual([x["mesh"] for x in chosen],[m2,m3,m2]);self.assertEqual(p,{"small"});self.assertEqual(b,20)
    def test_class_budget_exclusion(self):
        m=("a",1);r={m:dict(channels=[[0,0,0,19]],indexFormat=0)}
        c=dict(mesh=m,material=("a",2),providers=["x"],raw=[(m,5)])
        classes,chosen,p,b=class_representatives([c],r,{"x":("plain",MAX_PROVIDER+1,"")})
        self.assertEqual(len(classes),1);self.assertEqual((chosen,p,b),([],set(),0))

    def test_remaining_range_capacity(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"provider";raw=bytes(range(200));p.write_bytes(raw);pin=(len(raw),expanded.sha(raw))
            for n in (128,179):
                rs=[(str(i),i,2) for i in range(n)]
                with self.assertRaises(ValueError):expanded.verified_mesh_ranges(p,pin,rs)
                with patch.object(expanded.pixels,"CHUNK",7):
                    got=verified_remaining_ranges(p,pin,rs)
                self.assertEqual(got,{str(i):raw[i:i+2] for i in range(n)})
            with self.assertRaises(ValueError):verified_remaining_ranges(p,pin,[(str(i),i,1) for i in range(180)])
    def test_remaining_range_retains_checks(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"provider";raw=b"0123456789";p.write_bytes(raw);pin=(len(raw),expanded.sha(raw))
            for invalid in ([("a",1,2),("a",2,2)],[("a",9,2)],[("a",-1,2)],[("a",0,0)]):
                with self.assertRaises(ValueError):verified_remaining_ranges(p,pin,invalid)
            with self.assertRaises(ValueError):verified_remaining_ranges(p,(len(raw),"0"*64),[("a",0,1)])
            from unittest.mock import patch
            with patch(__name__+".MAX_RAW",3):
                with self.assertRaises(ValueError):verified_remaining_ranges(p,pin,[("a",0,2),("b",1,2)])
    def test_scene_parent_composition(self):
        a=dict(m_LocalPosition=dict(x=1,y=2,z=3),m_LocalRotation=dict(x=0,y=0,z=0,w=1),m_LocalScale=dict(x=2,y=3,z=4))
        b=dict(m_LocalPosition=dict(x=5,y=6,z=7),m_LocalRotation=dict(x=0,y=0,z=0,w=1),m_LocalScale=dict(x=1,y=1,z=1))
        m=ctx.matmul(ctx.trs(a)[0],ctx.trs(b)[0])
        self.assertEqual(tuple(row[3] for row in m),(11.,20.,31.,1.))
    def test_remaining_excludes_exact_keys(self):
        a=dict(mesh=("a",1),material=("b",1));b=dict(mesh=("a",2),material=("b",1));c=dict(mesh=("a",3),material=("b",2))
        self.assertEqual(remaining_candidates([c,a,b],[a]),[b,c])
        with self.assertRaises(ValueError):remaining_candidates([a,a,b],[a])
    def test_typed_conflict_null_and_absent(self):
        from unittest.mock import patch
        t=dict(m_SavedProperties=dict(m_Floats=[("a",1),("b",1)],m_TexEnvs=[]))
        p=dict(m_PropInfo=dict(m_Props=[dict(m_Name="a",m_Type=4),dict(m_Name="b",m_Type=4)]))
        with patch(__name__+".normalize_texenvs",return_value={"a":((0,0),(1,1,0,0))}),patch(__name__+".resolve_pointer",return_value=None):
            self.assertEqual(dict(typed_texture_conflict(t,p,"a",[],set())),{"same_name_typed_texenv_null":1,"same_name_texenv_absent":1})
    def test_skipped_categories(self):
        t=dict(m_SavedProperties=dict(m_Floats=[("a",1),("b",2),("x",3)],m_Colors=[],m_Ints=[("y",4)]))
        parsed=dict(m_PropInfo=dict(m_Props=[dict(m_Name="a",m_Type=2),dict(m_Name="b",m_Type=4),dict(m_Name="y",m_Type=5)]))
        self.assertEqual(dict(skipped_categories(t,parsed)),{"float_undeclared":1,"float_declared_type_unproved":1,"int_declared_int_unprojected":1})
    def test_native_texture_projection_rejects_invalid(self):
        self.assertEqual(texture_projection({},dict(kind="Texture2D",format=10)),"native_draw_config_unproved")
    def test_material_projection_rejects_unresolved(self):
        from unittest.mock import patch
        with patch(__name__+".normalize_texenvs",return_value={"tex":((1,8),(1,1,0,0))}),patch(__name__+".resolve_pointer",return_value=None):
            with self.assertRaises(ValueError):classify_material_projection({"m_SavedProperties":{"m_TexEnvs":[]}},{},"a",[],set())
    def test_material_projection_rejects_target_drift(self):
        from unittest.mock import patch
        with patch(__name__+".normalize_texenvs",return_value={"tex":((0,8),(1,1,0,0))}),patch(__name__+".resolve_pointer",return_value=("a",8)):
            with self.assertRaises(ValueError):classify_material_projection({"m_SavedProperties":{"m_TexEnvs":[]}},{},"a",[],{("a",9)})

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("inventory","finalize"));p.add_argument("--providers",type=Path);p.add_argument("--project",type=Path)
    for k in ("zip2","private","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();out=dict(status="INCONCLUSIVE_FLAGGED_MATERIAL_ROUTE_CENSUS",phase="start",original_payload_exported=False,original_mesh_identifiers_exported=False,original_material_values_exported=False,production=False,device=False,XAPK=False)
    try:
        with (a.private/("payload-"+a.mode+".log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):(inventory if a.mode=="inventory" else finalize)(a,out)
    except Exception as exc:
        allowed={"prior_payload_receipt","private_plan","payload_plan_scope","payload_budget","provider_manifest","provider_stage","exact_provider_scope","remaining_range_scope","remaining_range_capture_count","batch_provider_pin","batch_range_count","batch_range_extent","batch_range_budget","batch_provider_size","batch_provider_truncated","batch_provider_sha","batch_range_capture","unique_rejoin","original_material_shader","original_saved_keyword_route","descriptor_rejoin","storage_identity","raw_extent","raw_channel_identity","private_geometry_sha","complete_rejoin","complete_payload_extent","material_classification","draw_candidate_partition","source_rehash","provider_rehash","all_materials_same_exact_source_pair","prior_input_totals","program_translation","original_source_pins","original_interface","original_pass_scope","shader_destination","one_typed_conflict"}
        out["rejection"]=str(exc) if type(exc) is ValueError and str(exc) in allowed else "private_source_contract"
        out["exception_class"]=type(exc).__name__ if type(exc).__name__ in {"ValueError","KeyError","TypeError","OSError","RuntimeError","FileNotFoundError","MemoryError"} else "other"
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_FLAGGED_NATIVE_SCENE_STAGE "+json.dumps(out,sort_keys=True));return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
