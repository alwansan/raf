"""Exact independent stage recovery for the deferred seven-pass Shader48.
Fragment and vertex orphan populations are retained separately, never assigned
a missing stage. Translation/roundtrip validation is not runtime equivalence.
"""
import hashlib,json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import wm01_direct_multi_payload as payload

PASS_COUNTS=[(80,112,72),(156,0,13),(32,0,0),(80,16,72),(40,56,36),(120,0,10),(16,0,0)]
TOTAL=661
MAX_PROGRAM_BYTES=1024*1024
MAX_TOTAL_BYTES=64*1024**2
def history():
    payload.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47403704458.json").read_text());q=a["observation"];s=q["multi_extra_shader_route_census"]
    direct.need(a["run"]==47403704458 and a["job"]==145288589178 and a["head"]=="c25344bd6754dcaac7df02428642aa5c1c887d6f" and a["conclusion"]=="success" and a["authored_controls"]==37 and a["artifact"]["id"]==15879670686
        and q["status"]==direct.MULTI_PAYLOAD_PASS and q["source_owners_rehashed"] is True and q["multi_metadata_closure_complete"] is True
        and q["multi_extra_mip_chains_decoded"]==5 and q["multi_extra_native_mips_decoded"]==57 and q["multi_extra_texture_bytes_read"]==9786816
        and q["multi_texture_providers_completed"]==q["multi_texture_providers_planned"]==2 and q["multi_texture_provider_bytes_authenticated"]==2324867472 and q["multi_texture_providers_rehashed"] is True
        and q["multi_extra_texture_overlap_with_full_cohort"]==0 and q["multi_extra_saved_numeric_counts"]=={"colors":4,"floats":32,"ints":0}
        and s["source_keyword_table_count"]==37 and s["source_keyword_flag_population"]=={"0":27,"1":10} and s["saved_keyword_counts"]==[2,1]
        and s["saved_keywords_outside_source_table"]==[0,0] and s["explicit_global_local_stage_records"]==0
        and [(p["paired"],p["orphan_vs"],p["orphan_fs"]) for p in s["per_pass"]]==PASS_COUNTS
        and [[x["paired_same_bucket_matches"] for x in p["materials"]] for p in s["per_pass"]]==[[24,16],[39,26],[0,0],[24,16],[12,8],[30,20],[0,0]]
        and s["actual_runtime_keyword_selection_verified"] is False and all(q[k] is False for k in ("multi_additional_shader_translated","multi_renderer_draw_verified","same_export_identity_verified","game_runtime","XAPK")),"multi_program_history")

def partition(v,f):
    direct.need(type(v) is dict and type(f) is dict and bool(v) and bool(f),"multi_program_schema")
    p=v.keys()&f.keys()
    return p,v.keys()-p,f.keys()-p

def gather(parsed,table,out,*,variants,permutation,linker):
    direct.need(len(parsed["m_PropInfo"]["m_Props"])==27 and len(parsed["m_KeywordNames"])==37,"multi_program_topology")
    distinct={};rows=[];per=[];total_bytes=0;param_keys=set()
    for si,sub in enumerate(parsed["m_SubShaders"]):
        for pi,p in enumerate(sub["m_Passes"]):
            direct.need(p["m_Type"]==0,"multi_program_schema")
            stages=[]
            for stage,field in ((1,"progVertex"),(0,"progFragment")):
                program=p[field];mapping={};vs=variants(program)
                direct.need(0<len(vs)<=256,"multi_program_budget")
                for bucket,ordinal,meta in vs:
                    k=(bucket,permutation(meta));direct.need(k not in mapping,"multi_program_schema")
                    code,origin=linker(meta,table,stage)
                    direct.need(type(code) is bytes and 0<len(code)<=MAX_PROGRAM_BYTES,"multi_program_budget")
                    ident=(stage,hashlib.sha256(code).hexdigest())
                    if ident not in distinct:
                        distinct[ident]=code;total_bytes+=len(code)
                        direct.need(len(distinct)<=TOTAL and total_bytes<=MAX_TOTAL_BYTES,"multi_program_budget")
                    # Parameter pointers are observed independently of the code.
                    # No resource/CB layout or equivalence claim here.
                    direct.need(type(bucket) is int and 0<=bucket<len(program["m_ParameterBlobIndices"]) and 0<=ordinal<len(program["m_ParameterBlobIndices"][bucket]),"multi_program_parameter_index")
                    idx=program["m_ParameterBlobIndices"][bucket][ordinal]
                    direct.need(type(idx) is int and 0<=idx<len(table) and type(table[idx][1]) is bytes and bool(table[idx][1]),"multi_program_parameter_index")
                    param_keys.add(idx)
                    mapping[k]=dict(ident=ident,parameter_index=idx)
                stages.append(mapping)
            v,f=stages;paired,ov,of=partition(v,f)
            per.append((len(paired),len(ov),len(of)))
            rows.append((v,f,paired,ov,of))
    direct.need(per==PASS_COUNTS and len(distinct)==TOTAL and len(rows)==7,"multi_program_topology")
    out.update(multi_programs_distinct=len(distinct),multi_program_source_bytes=total_bytes,
        multi_program_distinct_vertex=sum(k[0]==1 for k in distinct),multi_program_distinct_fragment=sum(k[0]==0 for k in distinct),
        multi_program_pairs=524,multi_program_orphan_vs=184,multi_program_orphan_fs=203,
        multi_program_parameter_indices_observed=sum(len(x[0])+len(x[1]) for x in rows),multi_program_distinct_parameter_indices=len(param_keys))
    return distinct,rows

def translate_one(item,folder,translator):
    ident,code=item;folder.mkdir(mode=0o700)
    r=translator(code,ident[0],folder)
    direct.need(r["dxbc_sha256"]==ident[1] and hashlib.sha256((folder/"source.dxbc").read_bytes()).hexdigest()==ident[1]
        and r["stage"]==ident[0] and r["bytes"]==len(code) and all(type(r[k]) is bool for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"multi_program_translation")
    return ident,tuple(r[k] for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid"))

def probe_programs(root,paths,records,rows,materials,shader,out,*,parameter_probe=False,route_layout=False,pair_compose=False,pinned_varyings=False,unity_sample_run_id=None):
    import UnityPy
    from scripts.gt_zip2_payloads import fingerprint
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from scripts.w1_recover_graphics_programs import decoded_platforms,records as program_records,translate
    from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
    direct.need(out["multi_metadata_closure_complete"] is True and out["multi_triangles_by_ordered_slot"]==[2078,32160,1344],"multi_program_identity")
    row=closure.select_multi(rows,materials);refs=[tuple(x) for x in row["material_refs"]]
    direct.need(len(refs)==3 and row["material_slot"]==0,"multi_program_identity")
    files={}
    def file(n):
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    keys=[];material_keywords=[]
    from tools.gt_top_original_renderer import probe as graph
    for k in refs[1:]:
        mat,why=closure.typed_key(file,paths,k,"Material")
        direct.need(why=="typed","multi_program_identity")
        material_tree=mat.read_typetree()
        keys.append(resolve_pointer(k[0],[e.path for e in file(k[0]).externals],material_tree["m_Shader"]))
        material_keywords.append(sorted(graph.keywords(material_tree)))
    direct.need(keys[0]==keys[1] and keys[0]!=shader and keys[0] is not None,"multi_program_identity")
    key=keys[0];obj,why=closure.typed_key(file,paths,key,"Shader")
    direct.need(why=="typed" and fingerprint(paths[key[0]])==tuple(records["Raft_Data/"+key[0]][1:]),"multi_program_identity")
    tree=obj.read_typetree();parsed=tree["m_ParsedForm"];tables=[program_records(x) for platform,x in decoded_platforms(tree) if platform==4]
    direct.need(len(tables)==1,"multi_program_schema")
    out["phase"]="multi_extra_exact_program_inventory"
    distinct,route_rows=gather(parsed,tables[0],out,variants=stage_variants,permutation=variant_key,linker=linked_program)
    out["phase"]="multi_extra_translate_original_stages"
    temp=root/"additional-shader-programs";temp.mkdir(mode=0o700)
    results={};counts=Counter();by_stage={0:Counter(),1:Counter()}
    def worker(pair):
        i,item=pair
        return translate_one(item,temp/("program-%03d"%i),translate)
    # Bounded workers; tool output is captured by the existing translator.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for ident,flags in pool.map(worker,enumerate(sorted(distinct.items()))):
            results[ident]=flags
            for c in (counts,by_stage[ident[0]]):
                c["attempted"]+=1
                for k,v in zip(("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid"),flags,strict=True):c[k]+=v
            out.update(multi_program_translation_counts=dict(counts),multi_program_translation_by_stage={str(k):dict(v) for k,v in by_stage.items()})
    direct.need(len(results)==TOTAL,"multi_program_translation")
    good=lambda x:all(results[x["ident"]])
    per=[]
    for v,f,p,ov,of in route_rows:
        per.append(dict(paired=len(p),paired_stages_roundtrip_valid=sum(good(v[k]) and good(f[k]) for k in p),
            orphan_vs=len(ov),orphan_vs_roundtrip_valid=sum(good(v[k]) for k in ov),
            orphan_fs=len(of),orphan_fs_roundtrip_valid=sum(good(f[k]) for k in of)))
    out.update(multi_program_translation_per_pass=per,multi_program_paired_stages_roundtrip_valid=sum(p["paired_stages_roundtrip_valid"] for p in per),
        multi_program_orphan_vs_roundtrip_valid=sum(p["orphan_vs_roundtrip_valid"] for p in per),multi_program_orphan_fs_roundtrip_valid=sum(p["orphan_fs_roundtrip_valid"] for p in per),
        multi_program_parameter_bindings_verified=False,multi_program_shaderlab_composed=False,multi_program_orphans_paired=False,
        multi_program_runtime_routes_verified=False,multi_renderer_draw_verified=False)
    direct.need(fingerprint(paths[key[0]])==tuple(records["Raft_Data/"+key[0]][1:]),"multi_program_identity")
    out["multi_program_shader_owner_rehashed"]=True
    direct.need(all(counts[k]==TOTAL for k in ("attempted","vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid"))
        and out["multi_program_paired_stages_roundtrip_valid"]==524 and out["multi_program_orphan_vs_roundtrip_valid"]==184 and out["multi_program_orphan_fs_roundtrip_valid"]==203,"multi_program_translation_incomplete")
    out["multi_additional_shader_translated"]=True
    if parameter_probe:
        from tools.white_mesh_batch.wm01_direct_multi_parameters import observe_parameters
        dirs={ident:temp/("program-%03d"%i) for i,(ident,_) in enumerate(sorted(distinct.items()))}
        observe_parameters(parsed,tables[0],route_rows,dirs,temp,out,route_layout=route_layout,pair_compose=pair_compose,pinned_varyings=pinned_varyings,unity_sample_run_id=unity_sample_run_id,material_keywords=material_keywords)
