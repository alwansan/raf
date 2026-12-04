"""Acquire the five other-slot native texture chains and observe source
keyword route compatibility, not actual runtime keyword selection.
All original program data, material values, paths and identities stay private.
"""
import gc,json,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_closure as closure

def history():
    from tools.white_mesh_batch.wm01_direct_raster import raster_history
    raster_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47401975969.json").read_text());q=a["observation"]
    direct.need(a["run"]==47401975969 and a["job"]==145282481034 and a["head"]=="ebc7b221a8d3899b1f2e927da0ff27c9f6fc4785" and a["conclusion"]=="success" and a["authored_controls"]==33 and a["artifact"]["id"]==15878645477
        and q["status"]==direct.MULTI_PASS and q["source_owners_rehashed"] is True and q["multi_metadata_closure_complete"] is True
        and q["multi_material_slots"]==q["multi_typed_material_slots"]==3 and q["multi_mesh_vertices"]==26310 and q["multi_mesh_triangles"]==35582
        and q["multi_triangles_by_ordered_slot"]==[2078,32160,1344] and q["multi_ordered_slot"]==0 and q["multi_additional_shader_dependencies"]==1
        and q["multi_other_slot_only_native_descriptors"]==5 and q["multi_other_slot_only_native_mips"]==57 and q["multi_other_slot_only_native_payload_bytes"]==9786816
        and q["multi_unresolved_dependency_counts"]=={} and all(q[k] is False for k in ("multi_texture_payload_acquired","multi_additional_shader_translated","multi_renderer_draw_verified","same_export_identity_verified","game_runtime","XAPK")),"multi_payload_history")
    for x in q["multi_slot_observations"][1:]:
        s=x["shader"]
        direct.need(s["passes"]==7 and s["properties"]==27 and s["pairs"]==524 and s["distinct_programs"]==661 and s["unmatched_vs"]==184 and s["unmatched_fs"]==203 and s["source_material_consumers"]==674,"multi_payload_history")

def projection(vs,fs,material_sets):
    """Pure exact set projection of serialized legacy keyword names.
    Each row is (exact source permutation key, bucket, enabled names).
    Projection uses only the union of saved material names, not assumptions
    about global/local engine flags. No projected match is runtime admission.
    """
    universe=set().union(*material_sets)
    def rows(src):
        result={}
        for k,b,n in src:
            direct.need(k not in result,"multi_route_schema")
            result[k]=(b,frozenset(n))
        return result
    v,f=rows(vs),rows(fs);pairs=v.keys()&f.keys()
    def match(x,want):return x[1]&universe==want
    per=[]
    for want in material_sets:
        eligible={k for k in pairs if match(v[k],want) and match(f[k],want)}
        exact={k for k in eligible if v[k][0]==f[k][0]}
        per.append(dict(paired_saved_projection_matches=len(eligible),paired_same_bucket_matches=len(exact),
            orphan_vs_saved_projection_matches=sum(match(v[k],want) for k in v.keys()-f.keys()),
            orphan_fs_saved_projection_matches=sum(match(f[k],want) for k in f.keys()-v.keys())))
    return dict(paired=len(pairs),orphan_vs=len(v.keys()-f.keys()),orphan_fs=len(f.keys()-v.keys()),materials=per)

def route_census(obj,material_keywords):
    from scripts.w1_recover_depth_passes import stage_variants,variant_key
    p=obj.read_typetree()["m_ParsedForm"];names=p["m_KeywordNames"];flags=p["m_KeywordFlags"]
    direct.need(type(names) is list and len(names)==len(flags)==len(set(names)) and all(type(x) is str for x in names)
        and all(type(x) is int and 0<=x<=255 for x in flags),"multi_route_schema")
    known=set(names);kw=[set(x) for x in material_keywords];unknown=[len(x-known) for x in kw];sets=[x&known for x in kw]
    per=[];scoped=0
    for sub in p["m_SubShaders"]:
        for row in sub["m_Passes"]:
            direct.need(row["m_Type"]==0,"multi_route_schema")
            stages=[]
            for field in ("progVertex","progFragment"):
                stage=[]
                for bucket,_,v in stage_variants(row[field]):
                    ids=v.get("m_KeywordIndices",[])
                    direct.need(type(ids) is list and len(ids)==len(set(ids)) and all(type(i) is int and 0<=i<len(names) for i in ids),"multi_route_schema")
                    scoped+=bool(v.get("m_GlobalKeywordIndices") or v.get("m_LocalKeywordIndices"))
                    stage.append((variant_key(v),bucket,{names[i] for i in ids}))
                stages.append(stage)
            per.append(projection(*stages,sets))
    direct.need(len(per)==7 and sum(x["paired"] for x in per)==524 and sum(x["orphan_vs"] for x in per)==184 and sum(x["orphan_fs"] for x in per)==203,"multi_route_counts")
    return dict(source_keyword_table_count=len(names),source_keyword_flag_population=dict(Counter(str(x) for x in flags)),
        saved_keyword_counts=[len(x) for x in kw],saved_keywords_outside_source_table=unknown,
        explicit_global_local_stage_records=scoped,per_pass=per,
        saved_keyword_projection_legacy_only=True,actual_runtime_keyword_selection_verified=False)

def provider_plan(sizes):
    direct.need(1<=len(sizes)<=5 and all(type(n) is int and 0<n<=direct.MAX_STREAM_TOTAL for n in sizes),"multi_payload_provider")
    return dict(multi_texture_providers_planned=len(sizes),multi_texture_provider_bytes_planned=sum(sizes),
        multi_texture_largest_provider=max(sizes),multi_texture_providers_sequential=True)

def probe(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.gt_zip2_payloads import fingerprint
    from tools.gt_top_original_renderer import probe as graph
    from tools.gt_top_engine_cohort_payload import mip_census as mip
    from tools.white_mesh_batch import active_scene_native_mip as native
    from tools.white_mesh_batch.wm01_direct_material_bundle import numeric,state
    direct.need(out["multi_metadata_closure_complete"] is True and out["multi_material_slots"]==3 and out["multi_triangles_by_ordered_slot"]==[2078,32160,1344],"multi_payload_population")
    row=closure.select_multi(rows,materials);refs=[tuple(x) for x in row["material_refs"]]
    direct.need(row["material_slot"]==0 and len(refs)==len(set(refs))==3,"multi_payload_population")
    files={}
    def file(n):
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    def obj(k,typ):
        o,reason=closure.typed_key(file,paths,k,typ);direct.need(reason=="typed","multi_payload_population");return o
    def saved(k):
        f=file(k[0]);t=obj(k,"Material").read_typetree();ext=[x.path for x in f.externals]
        sh=resolve_pointer(k[0],ext,t["m_Shader"]);targets=set()
        for name,((fid,pid),uv) in normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]).items():
            direct.uv_observation(uv)
            if pid:targets.add(resolve_pointer(k[0],ext,{"m_FileID":fid,"m_PathID":pid}))
            else:direct.need(fid==0,"multi_payload_population")
        direct.need(None not in targets,"multi_payload_population")
        return t,sh,targets
    out["phase"]="multi_extra_saved_values"
    cohort=set()
    for k in sorted(materials):
        _,sh,targets=saved(k);direct.need(sh==shader,"multi_payload_population");cohort.update(targets)
    extra=set();shaders=set();keywords=[];values=Counter()
    for k in refs[1:]:
        t,sh,targets=saved(k);direct.need(sh is not None and sh!=shader,"multi_payload_population")
        shaders.add(sh);extra.update(targets);keywords.append(sorted(graph.keywords(t)))
        values.update({n:len(v) for n,v in numeric(t).items()});state(t)
    direct.need(len(cohort)==12 and len(extra)==5 and len(shaders)==1,"multi_payload_population")
    out.update(multi_extra_saved_numeric_counts=dict(values),multi_extra_selected_scalar_state_observed=2,multi_extra_texture_overlap_with_full_cohort=len(extra&cohort))
    out["phase"]="multi_extra_original_keyword_projection"
    out["multi_extra_shader_route_census"]=route_census(obj(next(iter(shaders)),"Shader"),keywords)
    out["phase"]="multi_extra_native_descriptor"
    req=defaultdict(list);items={};formats=Counter();routes=Counter()
    for i,k in enumerate(sorted(extra)):
        name,off,size,x=native.descriptor(obj(k,"Texture2D").read_typetree(check_read=False));rec=records.get("Raft_Data/"+name)
        direct.need(rec is not None and 0<=off and off+size<=rec[1],"multi_payload_extent")
        req[name].append((i,off,size));items[i]=x;formats[str(x["format"])]+=1;routes[x["source_route"]]+=1
    direct.need(sum(x["mips"] for x in items.values())==57 and sum(n for rs in req.values() for _,_,n in rs)==9786816,"multi_payload_extent")
    files.clear();gc.collect()
    out.update(provider_plan([records["Raft_Data/"+name][1] for name in sorted(req)]),multi_extra_native_formats=dict(formats),multi_extra_native_routes=dict(routes))
    observed=[];total=completed=provider_bytes=0
    out.update(multi_texture_providers_completed=0,multi_extra_mip_chains_decoded=0)
    for name,ranges in sorted(req.items()):
        out["phase"]="multi_extra_authenticate_provider"
        with tempfile.TemporaryDirectory(prefix="multi-native-provider-",dir=root) as d:
            progress={};stream_root=direct.acquire_streams(a,Path(d),records,{name},progress);pin=tuple(records["Raft_Data/"+name][1:])
            direct.need(progress["stream_providers_authenticated"]==1 and progress["stream_provider_bytes_authenticated"]==pin[0],"multi_payload_provider")
            out["phase"]="multi_extra_decode_native_chains"
            data=mip.capture(stream_root/name,pin,ranges)
            for i,_,size in ranges:
                raw=bytes(data[i]);x=items[i];levels=mip.layout(x["width"],x["height"],x["mips"],x["format"])
                direct.need(len(raw)==size,"multi_payload_extent")
                observed.append(direct.texture_chain_observation(raw,levels,x["format"]));total+=len(raw)
            direct.need(fingerprint(stream_root/name)==pin,"multi_payload_provider")
            completed+=1;provider_bytes+=pin[0]
            out.update(multi_texture_providers_completed=completed,multi_texture_provider_bytes_authenticated=provider_bytes,multi_extra_mip_chains_decoded=len(observed))
            del raw,data
    direct.need(completed==len(req) and total==9786816 and len(observed)==5 and sum(x["mips"] for x in observed)==sum(x["decoded_mips"] for x in observed)==57,"multi_payload_extent")
    out.update(multi_texture_payload_acquired=True,multi_texture_providers_rehashed=True,multi_extra_texture_bytes_read=total,
        multi_extra_native_mips_decoded=57,multi_extra_nonconstant_mips=sum(x["nonconstant_mips"] for x in observed),
        multi_extra_nonconstant_top_mips=sum(x["top_nonconstant"] for x in observed),multi_additional_shader_translated=False,multi_renderer_draw_verified=False)
