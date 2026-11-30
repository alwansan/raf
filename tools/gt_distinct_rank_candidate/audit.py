"""Private original rank-two Shader48 assembly and reversible export transaction.

Use a strict typed Material YAML read separately from BaseLoader link evidence.
Only already authenticated providers, no extra acquisition. Candidate compiled
offline for exactly the source keyword sets: no private selector, no fallback
to another route, no Unity runtime keyword semantics or installation claim.
"""
from __future__ import annotations
import argparse,contextlib,hashlib,json,os,re,tempfile
from collections import Counter
from pathlib import Path
from tools.gt_distinct_active_rank_recovery import audit as prior
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_shader_fanout import audit as fanout
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from scripts import gt_original_921_all_variants as variants
from scripts import gt_original_921_keyword_routes as routes
from scripts import gt_original_921_shaderlab as shaderlab
from scripts import gt_particle108_local_texture_document as native
from scripts.b44_verify_material_colors import normalize_colors
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.restore_builtin_shaders import exported_shader_identity
from scripts.b49_shaderlab_pass_contract import pass_coverage
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
from scripts.gt_zip2_payloads import fingerprint

STATUS="OBSERVED_DISTINCT_RANK_OFFLINE_CANDIDATE_AND_REVERSIBLE_GUID_TRANSACTION"
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46537584461.json")
COUNTS=(8,13,8,4)
TOPOLOGY=(4,33,8,58)
need=active.need
FALSE=dict(prior.FALSE,original_shader_program_installed=False,production_install_allowed=False,
           unity_shader_import_verified=False,unity_engine_keyword_semantics_verified=False,
           offline_candidate_transaction_is_not_production=True)
def history():
    d=json.loads(HISTORY.read_text());r=d["actual_report"]
    need(d["run"]==46537584461 and d["head"]=="1db0abd5f48420ec979d0cf15b2dc5565594b18a"
         and r["status"]==prior.STATUS and r["source_program_recovery_verified"] is True
         and r["source_mesh_geometry_bytes_verified"] is True and r["exact_mesh_geometry_graphs"]==2
         and r["source_keyword_route_coverage"]["source_exact_keyword_routes_by_pass"]==list(COUNTS)
         and r["source_variant_parameter_records"]["original_variant_stages_with_parameter_records"]==74
         and r["remaining_active_source_graph_rejections"]=={"mesh_owner_not_in_authenticated_stage":90}
         and r["distinct_meshes"]==r["distinct_materials"]==1,"prior_recovery_receipt")
    return r

def typed_material(body):
    d=native.strict_mapping(body)
    need(set(d)=={"Material"} and type(d["Material"]) is dict,"typed_material_root")
    return d["Material"]

def value_observations(src,exp):
    a,b=src.get("m_SavedProperties"),exp.get("m_SavedProperties")
    need(type(a) is dict and type(b) is dict,"material_saved_properties")
    out={}
    for field,label in (("m_Colors","color"),("m_Floats","float"),("m_Ints","int")):
        if field not in a or field not in b:
            out[label]=dict(status="container_unobserved",source_present=field in a,export_present=field in b)
            continue
        try:
            if label=="color":
                x={k:tuple(prior.f32(v) for v in vs) for k,vs in normalize_colors(a[field]).items()}
                y={k:tuple(prior.f32(v) for v in vs) for k,vs in normalize_colors(b[field],exported=True).items()}
            else:
                x=prior.scalar_map(a[field],False,label=="int");y=prior.scalar_map(b[field],True,label=="int")
            r=prior.compare_map(x,y);r["status"]="MATCH" if not(r["missing"] or r["unexpected"] or r["changed"]) else "MISMATCH"
            out[label]=r
        except (ValueError,KeyError,TypeError,OverflowError):
            out[label]=dict(status="value_schema_unresolved")
    return out

class Frozen(resources.Source):
    def stream(self,name):
        rel="Raft_Data/"+name
        need(type(name) is str and re.fullmatch(r"[A-Za-z0-9_.-]+\.(?:resS|resource)",name)
             and rel in self.records and (self.a.original/rel).is_file(),"stream_not_prepared")
        return self.a.original/"Raft_Data"

def texture_observations(a,src,exp,matkey,mg,tx):
    source=Frozen(a)
    before=normalize_texenvs(src["m_SavedProperties"]["m_TexEnvs"])
    after=normalize_texenvs(exp["m_SavedProperties"]["m_TexEnvs"],exported=True)
    counts=Counter(missing_slot=len(before.keys()-after.keys()),unexpected_slot=len(after.keys()-before.keys()))
    linked={}
    for name in sorted(before.keys()&after.keys()):
        try:
            target=resources.check_texture_slot(before[name],after[name],matkey[0],mg,source.resolve,tx)
            if target is None:counts["null_exact"]+=1
            else:
                key,pointer,kind=target
                source.obj(key,"Texture2D")
                need(linked.setdefault(key,(pointer,kind))==(pointer,kind),"texture_target_alias")
                counts["texture2d_pointer_and_uv_exact"]+=1
        except Exception as e:
            code=str(e)
            safe={"texture_UV_transform_drift","null_texture_pointer_drift","texture_source_trace_unavailable",
                  "local_texture_pointer_drift","texture_pointer_drift","original_serialized_owner_outside_staging",
                  "wrong_original_object_class","texture_target_alias"}
            counts[code if code in safe else "slot_unresolved_"+type(e).__name__]+=1
    targets=resources.file_index(a.project,{ptr[0] for ptr,_ in linked.values()})
    obs=[]
    for key,(ptr,kind) in sorted(linked.items()):
        try:
            need(ptr[0] in targets,"export_texture_missing")
            path,meta=targets[ptr[0]]
            r=resources.texture_check(source,key,path,meta,ptr[1],kind,semantic_observation=True)
            semantic=r.get("source_declared_export_semantics",{})
            obs.append({k:r[k] for k in ("status","source_storage","export_storage","source_payload_bytes","pixel_coordinates_compared",
                      "alpha_mismatch_pixels","rgb_mismatch_pixels","dimensions_match")}|{
                      "declared_transform_tested":semantic.get("source_declared_transform_tested") is True,
                      "declared_transform_match":semantic.get("source_declared_transform_match") is True})
        except Exception as e:
            obs.append(dict(status="UNPROVEN",reason="stream_not_prepared" if str(e)=="stream_not_prepared" else type(e).__name__))
    need(sum(counts.values())==len(before.keys()|after.keys()),"texture_accounting")
    return dict(source_slots=len(before),export_slots=len(after),slot_observations=dict(counts),
                unique_linked_texture2d=len(linked),top_mip_observations=obs,
                all_saved_texture_edges_and_uv_exact=counts["null_exact"]+counts["texture2d_pointer_and_uv_exact"]==len(before)==len(after)
                  and set(before)==set(after),
                all_linked_top_mips_observed=bool(obs) and all(r["status"] in ("MATCH","MISMATCH") for r in obs),
                extra_provider_bytes=0)

def observe_material(a,selected,tx,out):
    need(len(selected)==2 and len({tuple(c["source_keys"][2]) for c in selected})==1
         and len({tuple(c["export_keys"][2]) for c in selected})==1,"selected_material_population")
    case=selected[0];mk=case["export_keys"][2];src=case["material"];key=case["source_keys"][2][1:]
    idx=resources.file_index(a.project,{mk[0]});need(set(idx)=={mk[0]},"material_meta_identity")
    body=resources.document(idx[mk[0]][0],mk[1],21)
    m=typed_material(body)
    out.update(typed_material_document_verified=True,material_value_observations=value_observations(src,m))
    out["material_values_exact"]=all(r["status"]=="MATCH" for r in out["material_value_observations"].values())
    try:out["texture_observations"]=texture_observations(a,src,m,key,mk[0],tx)
    except Exception as e:out["texture_observations"]=dict(status="UNPROVEN",reason=type(e).__name__)

def condition(names,key):
    need(len(names)==len(set(names)) and set(key)<=set(names) and all(re.fullmatch(r"[A-Za-z_]\w*",n) for n in names),"route_keyword_schema")
    return " && ".join(("" if n in key else "!")+"defined("+n+")" for n in names) or "1"

def remap_block(block,row,index):
    """Replace only the generated selector predicates, not any program text."""
    ns=[r["name"] for r in row["keyword_universe"]];keys=[r["enabled"] for r in row["routes"]]
    selectors=["GT_ORIGINAL_921_P%d_V%d"%(index,i) for i in range(1,len(keys))]
    need(len(keys)==COUNTS[index] and len({tuple(sorted(k)) for k in keys})==len(keys),"route_population")
    pragma="#pragma multi_compile __ "+" ".join(selectors)+"\n"
    need(block.count(pragma)==1,"selector_pragma")
    block=block.replace(pragma,"",1)
    for i,key in enumerate(keys):
        lead="#if " if not i else "#elif "
        old=lead+condition(selectors,[selectors[i-1]] if i else [])+"\n"
        new=lead+condition(ns,key)+"\n"
        need(block.count(old)==1,"selector_predicate")
        block=block.replace(old,new,1)
    need("GT_ORIGINAL_921_" not in block and block.count("#error Unmapped_original_keyword_set")==1,"unmapped_route_contract")
    return block

def remap_shader(raw,packet):
    matches=list(re.finditer(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",raw))
    need(len(matches)==len(packet)==4,"source_pass_population")
    chunks=[];pos=0
    for i,m in enumerate(matches):
        chunks.extend([raw[pos:m.start(1)],remap_block(m[1],packet[i],i)])
        pos=m.end(1)
    chunks.append(raw[pos:]);result="".join(chunks)
    need("GT_ORIGINAL_921_" not in result and result.count("#error Unmapped_original_keyword_set")==4,"candidate_route_contract")
    return result

def assemble(a,sh,load,tmp,out):
    obj=load(sh[0]).objects.get(sh[1])
    need(obj is not None and obj.type.name=="Shader","source_shader_class")
    tree=obj.read_typetree();parsed=tree["m_ParsedForm"]
    need(parsed["m_Name"]==variants.SOURCE_PROFILES["vegetation"][3],"source_shader_profile")
    ts=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(ts)==1,"source_program_table");table=ts[0]
    pairs,orphans,passes,unique=variants.enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,linker=linked_program,topology=TOPOLOGY)
    packet,stats=routes.keyword_routes(parsed,pairs,orphans,passes)
    need(tuple(stats["source_exact_keyword_routes_by_pass"])==COUNTS,"source_route_population")
    stage=tmp/"recovered"
    p=variants.stage_private(pairs,orphans,passes,unique,stage,translator=translate,source_parsed=parsed,shader="vegetation")
    need(p["all_distinct_original_D3D11_programs_translated"] is True,"source_program_translation")
    dirs={ident:"program-%03d"%i for i,ident in enumerate(unique)}
    for ident,name in dirs.items():
        need(hashlib.sha256((stage/name/"source.dxbc").read_bytes()).hexdigest()==ident[1],"source_program_bytes")
    param=variants.stage_parameter_records(pairs,orphans,passes,table,stage,dirs)
    need(param["original_variant_stages_with_parameter_records"]==74,"source_parameter_population")
    for row in packet:
        for route in row["routes"]:
            for s in ("vs","fs"):route[s]=dirs[route[s]]
    (stage/"original-private-keyword-routes.json").write_text(json.dumps(packet),encoding="utf8")
    layout,layout_stats=routes.shaderlab_layout(parsed,passes,expected_property_count=16)
    (stage/"original-private-layout.txt").write_text(layout,encoding="utf8")
    out.update(recovered_candidate_programs=58,recovered_candidate_parameter_records=74,original_layout_counts=layout_stats)
    out["phase"]="assemble_original_keyword_offline_candidate"
    raw=shaderlab.compose(stage,engine_keywords=False)
    mapped=remap_shader(raw,packet)
    need(pass_coverage(mapped)["passes_with_complete_program"]==4,"candidate_pass_coverage")
    full=[[r["enabled"] for r in row["routes"]] for row in packet]
    out["phase"]="compile_original_keyword_exact_entries"
    shaderlab.verify_entrypoints(mapped,stage,routes=full)
    out.update(offline_exact_source_keyword_entries_compiled=66,offline_source_keyword_routes=33,
               private_selectors_in_candidate=False,unmapped_routes_fail_closed=True,
               unity_keyword_declaration_contract_verified=False)
    return mapped.encode("utf8")

def hash_paths(paths):
    return {p:fingerprint(p) for p in paths}

def replace_bytes(path,data):
    need(path.is_file() and not path.is_symlink(),"candidate_target_path")
    fd,name=tempfile.mkstemp(prefix=".gt-rank-candidate-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data)
        os.chmod(name,path.stat().st_mode & 0o777)
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def same_other_groups(before,after,guid):
    expected={k:v for k,v in before if k!=guid};actual=dict(after)
    fields=("material_documents","renderer_slots","scene_slots","prefab_slots","other_slots","renderer_objects")
    return set(expected)==set(actual) and all(all(expected[k][f]==actual[k][f] for f in fields) for k in expected)

def transaction(a,sh,selected,raw,out):
    w1=json.loads(a.w1.read_text());mt=graph.trace_map(w1,{21,48})
    fid,guid,kind=mt[(48,*sh)]
    need(fid==4800000 and kind=="3","shader_pointer")
    idx=resources.file_index(a.project,{guid}|{g for c in selected for g,_ in c["export_keys"]})
    need(guid in idx,"candidate_shader_meta")
    target=idx[guid][0];meta=target.with_name(target.name+".meta")
    need(target.suffix==".shader" and meta.is_file() and not meta.is_symlink(),"candidate_target_path")
    old=fanout.snapshot(target,8*1024*1024);old_text=old.decode("utf-8-sig");new=raw.decode("utf8")
    need(0<len(raw)<=8*1024*1024 and "//DummyShaderTextExporter" in old_text
         and "//DummyShaderTextExporter" not in new and exported_shader_identity(old_text)==exported_shader_identity(new)
         and exported_shader_identity(new) is not None,"candidate_shader_identity")
    paths,_=fanout.registry.physical_entries(a.project/"Assets")
    protected={p for p in paths if p.suffix==".mat" or p.name.endswith(".shader.meta")}
    for c in selected:
        for g,_ in c["export_keys"]:
            need(g in idx,"selected_asset_meta")
            path=idx[g][0];protected.update((path,path.with_name(path.name+".meta")))
    need(target not in protected and meta in protected,"protected_scope")
    snap=hash_paths(protected)
    b,br=fanout.scan(a.project);group=dict(br).get(guid)
    need(group is not None and group["material_documents"]==14 and group["renderer_slots"]==254
         and b["counts"]["material_dummy"]==495 and b["counts"]["slot_dummy"]==3263,"before_fanout_population")
    try:
        replace_bytes(target,raw)
        need(target.read_bytes()==raw and hash_paths(protected)==snap,"candidate_protected_bytes")
        c,cr=fanout.scan(a.project)
        need(guid not in dict(cr) and same_other_groups(br,cr,guid),"other_dummy_group_drift")
        need(c["counts"]["material_dummy"]==481 and c["counts"]["slot_dummy"]==3009
             and c["material_documents"]==b["material_documents"] and c["renderer_documents"]==b["renderer_documents"]
             and c["counts"]["renderer_slots"]==b["counts"]["renderer_slots"]
             and c["dummy_shader_guid_targets"]==b["dummy_shader_guid_targets"]-1,"candidate_fanout_delta")
        out.update(offline_candidate_temporary_exact_guid_replace=True,protected_files_and_metas=len(snap),
                   protected_material_and_renderer_bytes_exact=True,
                   temporary_dummy_material_documents_before=495,temporary_dummy_material_documents_after=481,
                   temporary_dummy_renderer_slots_before=3263,temporary_dummy_renderer_slots_after=3009,
                   temporary_dummy_targets_removed=1,other_dummy_group_slot_and_document_counts_exact=True,
                   marker_delta_is_not_shader_or_gpu_equivalence=True)
    finally:
        replace_bytes(target,old)
        need(target.read_bytes()==old and hash_paths(protected)==snap,"candidate_rollback_bytes")
        r,rr=fanout.scan(a.project)
        need(r==b and rr==br,"candidate_rollback_scope")
        out["private_export_rollback_exact"]=True

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("original","manifest","project","w1","b02","renderer-trace","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    need(not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and not a.out.resolve().is_relative_to(a.original.resolve()) and not a.out.resolve().is_relative_to(a.project.resolve()),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="prior_receipt",**FALSE)
    safe={"prior_recovery_receipt","selected_material_population","material_meta_identity","typed_material_root",
          "material_saved_properties","texture_accounting","source_shader_class","source_shader_profile","source_program_table",
          "source_route_population","source_program_translation","source_program_bytes","source_parameter_population","route_keyword_schema",
          "route_population","selector_pragma","selector_predicate","unmapped_route_contract","source_pass_population","candidate_route_contract",
          "candidate_pass_coverage","shader_pointer","candidate_shader_meta","candidate_target_path","candidate_shader_identity",
          "selected_asset_meta","protected_scope","before_fanout_population","candidate_protected_bytes","other_dummy_group_drift",
          "candidate_fanout_delta","candidate_rollback_bytes","candidate_rollback_scope"}
    try:
        history()
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            out["phase"]="fresh_exact_active_graphs"
            sh,selected,load,tx=prior.selected_graphs(a,prior.history(),out)
            out["phase"]="typed_material_and_texture_observation"
            observe_material(a,selected,tx,out)
            out["phase"]="private_source_program_rematerialization"
            with tempfile.TemporaryDirectory(prefix="gt-rank2-private-",dir=a.out.parent) as temp:
                raw=assemble(a,sh,load,Path(temp),out)
                out["phase"]="temporary_export_shader_guid_transaction"
                transaction(a,sh,selected,raw,out)
        out.update(status=STATUS,phase="complete")
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe else "private_failure_"+type(e).__name__)
    with a.out.open("x",encoding="utf8") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_DISTINCT_RANK_CANDIDATE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
