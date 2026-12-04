"""Observe the deferred WM01 multi-material graph without substituting any slot.
Every original identity remains runner-private. This is dependency metadata,
not shader recovery, texture-byte admission, or a device/game draw.
"""
from collections import Counter
from tools.white_mesh_batch import wm01_direct_source_cohort as direct

def select_multi(rows,materials):
    matched=[r for r in rows if len(r["material_refs"])!=1]
    direct.need(len(rows)==1772 and len(matched)==1 and sum(len(r["material_refs"])==1 for r in rows)==1771,"multi_population")
    row=matched[0];refs=row["material_refs"];slot=row["material_slot"]
    direct.need(type(refs) is list and 2<=len(refs)<=64 and type(slot) is int and 0<=slot<len(refs)
        and refs[slot] is not None and tuple(refs[slot])==tuple(row["material"]) and tuple(row["material"]) in materials
        and sum(x is not None and tuple(x) in materials for x in refs)==1,"multi_ordered_slots")
    return row

def partition(refs,materials):
    return dict(cohort_slots=sum(x is not None and tuple(x) in materials for x in refs),
        additional_slots=sum(x is not None and tuple(x) not in materials for x in refs),
        null_slots=sum(x is None for x in refs),
        distinct_additional_material_keys=len({tuple(x) for x in refs if x is not None and tuple(x) not in materials}))

def typed_key(cache,paths,key,typ=None):
    if key is None:return None,"null"
    if key[0] not in paths:return None,"owner_unavailable"
    obj=cache(key[0]).objects.get(key[1])
    if obj is None:return None,"object_unavailable"
    if typ is not None and obj.type.name!=typ:return None,"wrong_type"
    return obj,"typed"

def shader_summary(obj):
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.t3_original_top_shader_dxbc_feasibility import summarize
    t=obj.read_typetree();p=t["m_ParsedForm"];props=p["m_PropInfo"]["m_Props"]
    direct.need(type(props) is list and len(props)<=256 and len({x["m_Name"] for x in props})==len(props),"multi_shader_schema")
    declared={x["m_Name"] for x in props if x.get("m_Type")==4}
    q=dict(properties=len(props),declared_texture_properties=len(declared),source_program_census_complete=False)
    try:
        tables=[records(data) for platform,data in decoded_platforms(t) if platform==4]
        if len(tables)!=1:
            q["source_program_status"]="no_unique_d3d11_table"
        else:
            s=summarize(p,tables[0]);q.update(source_program_census_complete=True,source_program_status="observed",
                passes=s["original_source_Shader48_pass_count"],pairs=s["matched_vertex_fragment_permutation_pairs"],
                unmatched_vs=s["unmatched_vertex_permutations"],unmatched_fs=s["unmatched_fragment_permutations"],
                distinct_programs=s["distinct_original_linked_D3D11_programs"],non_normal_passes=s["non_normal_passes_not_stage_linked"])
    except Exception:q["source_program_status"]="unproved_program_schema"
    return q,declared

def observe(paths,records,rows,materials,shader,groups,out):
    import UnityPy,gc
    from scripts.gt_verify_original_mesh_export import source_byte_array
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    from tools.white_mesh_batch import active_scene_native_mip as native
    out["phase"]="multi_exact_ordered_graph"
    row=select_multi(rows,materials);refs=row["material_refs"];mesh=tuple(row["mesh"])
    out.update(multi_instances_observed=1,multi_material_slots=len(refs),multi_partition=partition(refs,materials),
        multi_ordered_slot=row["material_slot"],multi_original_order_preserved=True)
    files={}
    def cache(n):
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    obj,why=typed_key(cache,paths,mesh,"Mesh");direct.need(why=="typed","multi_source_mesh")
    t=obj.read_typetree();sub=t["m_SubMeshes"];n=t["m_VertexData"]["m_VertexCount"];index=source_byte_array(t["m_IndexBuffer"])
    ranges=[[x[k] for k in ("firstByte","indexCount","topology","baseVertex","firstVertex","vertexCount")] for x in sub]
    q=direct.index_observation(n,t["m_IndexFormat"],index,ranges)
    direct.need(len(refs)==q["submeshes"] and q["repeated_index_triangles"]==q["out_of_vertex_range_indices"]==0,"multi_source_mesh")
    out.update(multi_mesh_vertices=n,multi_mesh_submeshes=q["submeshes"],multi_mesh_triangles=q["triangles"],
        multi_triangles_by_ordered_slot=[s["indexCount"]//3 for s in sub],
        multi_cohort_slot_triangles=sub[row["material_slot"]]["indexCount"]//3,
        multi_mesh_index_extent_exact=True)
    out["phase"]="multi_material_shader_texture_dependencies"
    shader_cache={};texture_cache={};typed_materials=set();known_targets=set();extra_targets=set();unresolved=Counter();observations=[]
    out["multi_slot_observations"]=observations
    def resolve(k,p):
        return resolve_pointer(k[0],[x.path for x in cache(k[0]).externals],p)
    def shader_row(k):
        if k not in shader_cache:
            o,why=typed_key(cache,paths,k,"Shader")
            if why!="typed":shader_cache[k]=(dict(typed=False,reason=why,source_program_census_complete=False),None)
            else:
                try:
                    q,declared=shader_summary(o);q.update(typed=True,cohort_shader=k==shader,source_material_consumers=len(groups.get(k,set())))
                    shader_cache[k]=(q,declared)
                except Exception:shader_cache[k]=(dict(typed=True,cohort_shader=k==shader,source_program_census_complete=False,source_program_status="unproved_shader_schema"),None)
        return shader_cache[k]
    def texture_row(k):
        if k not in texture_cache:
            o,why=typed_key(cache,paths,k)
            if why!="typed":texture_cache[k]=dict(typed=False,reason=why,descriptor_admitted=False)
            else:
                cls=int(o.type.value);v=dict(typed=True,class_id=cls,descriptor_admitted=False)
                if cls==28:
                    try:
                        name,off,size,item=native.descriptor(o.read_typetree(check_read=False));rec=records.get("Raft_Data/"+name)
                        if rec is not None and off>=0 and off+size<=rec[1]:
                            v.update(descriptor_admitted=True,mips=item["mips"],payload_bytes=size)
                        else:v["reason"]="provider_extent_unproved"
                    except Exception:v["reason"]="unsupported_native_descriptor"
                else:v["reason"]="non_texture2d_dependency"
                texture_cache[k]=v
        return texture_cache[k]
    for i,ref in enumerate(refs):
        obs=dict(ordinal=i,cohort=i==row["material_slot"],triangles=sub[i]["indexCount"]//3,material_typed=False)
        observations.append(obs)
        if ref is None:
            obs["material_status"]="null";unresolved["null_material_slot"]+=1;continue
        k=tuple(ref);mat,why=typed_key(cache,paths,k,"Material");obs["material_status"]=why
        if why!="typed":
            unresolved["material_"+why]+=1;continue
        obs["material_typed"]=True;typed_materials.add(k)
        try:
            t=mat.read_typetree();sh=resolve(k,t["m_Shader"])
            s,declared=shader_row(sh);obs["shader"]=s
            if not s["typed"] or not s["source_program_census_complete"]:unresolved["shader_program_unproved"]+=1
            slots=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
            direct.need(len(slots)<=256,"multi_texture_slot_budget")
            counts=Counter();targets=set()
            for name,((fid,pid),uv) in slots.items():
                counts["saved_slots"]+=1
                counts["declared_texture_slots"]+=declared is not None and name in declared
                try:
                    u=direct.uv_observation(uv);counts["uv_finite"]+=1;counts["uv_identity"]+=u["identity"]
                except Exception:unresolved["uv_unproved"]+=1
                if pid==0:
                    counts["null_slots"]+=1
                    if fid!=0:unresolved["null_texture_pointer_schema"]+=1
                    continue
                counts["nonnull_slots"]+=1
                try:
                    tk=resolve(k,{"m_FileID":fid,"m_PathID":pid})
                    v=texture_row(tk);targets.add(tk)
                    if obs["cohort"]:known_targets.add(tk)
                    else:extra_targets.add(tk)
                    counts["typed_nonnull_slots"]+=v["typed"]
                    counts["native_descriptor_slots"]+=v["descriptor_admitted"]
                    if not v["typed"]:unresolved["texture_"+v["reason"]]+=1
                    elif not v["descriptor_admitted"]:unresolved["texture_"+v["reason"]]+=1
                except Exception:unresolved["texture_pointer_unproved"]+=1
            obs["texture_slots"]=dict(counts);obs["distinct_texture_targets"]=len(targets)
        except Exception:unresolved["material_dependency_schema_unproved"]+=1
    extra=extra_targets-known_targets;extra_typed=[texture_cache[k] for k in extra if texture_cache[k]["typed"]]
    out.update(multi_typed_material_keys=len(typed_materials),multi_typed_material_slots=sum(x["material_typed"] for x in observations),
        multi_distinct_shader_dependencies=len(shader_cache),multi_additional_shader_dependencies=sum(k is not None and k!=shader for k in shader_cache),
        multi_distinct_texture_targets=len(texture_cache),multi_texture_target_class_counts=dict(Counter(str(v["class_id"]) for v in texture_cache.values() if v["typed"])),
        multi_other_slot_texture_targets=len(extra_targets),multi_other_slot_texture_overlap_with_cohort_slot=len(extra_targets&known_targets),
        multi_other_slot_only_texture_targets=len(extra),multi_other_slot_only_typed_texture_targets=len(extra_typed),
        multi_other_slot_only_native_descriptors=sum(v["descriptor_admitted"] for v in extra_typed),
        multi_other_slot_only_native_mips=sum(v.get("mips",0) for v in extra_typed),multi_other_slot_only_native_payload_bytes=sum(v.get("payload_bytes",0) for v in extra_typed),
        multi_unresolved_dependency_counts=dict(unresolved),multi_metadata_closure_complete=not unresolved,
        multi_texture_payload_acquired=False,multi_additional_shader_translated=False,multi_renderer_draw_verified=False)
    files.clear();gc.collect()
