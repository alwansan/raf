"""Prepare a real post-export integration boundary for the recovered rank2 assets.

Do not install the shared shader or convert its three texture GUIDs until every
actual same-export consumer is accounted for. This gate inventories all
Material21 documents referencing the exact Shader48 GUID (including prefabs),
and all physical Assets files containing the three texture GUIDs. Only private
source/export identities and file plans are used; aggregate evidence is safe.
No editor, draw replay, asset mutation, full-game build or player.
"""
import argparse,contextlib,json,re,struct
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_distinct_rank_natural_lod import audit as lod
from tools.gt_distinct_rank_expanded_cohort import audit as exp
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_distinct_rank_material_admission import audit as adm
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from tools.gt_shader_fanout import audit as fanout
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts import gt_original_921_all_variants as variants,gt_original_921_keyword_routes as routes,gt_original_921_shaderlab as shaderlab
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46587605386.json")
STATUS="OBSERVED_RANK2_POSTEXPORT_INTEGRATION_SCOPE"
CAP=512*1024**2
SCAN_CAP=12*1024**3
need=base.need

def history():
    d=json.loads(HISTORY.read_text());r=d["actual_report"]
    need(d["run"]==46587605386 and d["head"]=="c30e4e92b68e7d70a4ec5f0834e7500f3d7a196b"
         and d["conclusion"]==d["plan_conclusion"]==d["documentation_plan_conclusion"]=="success"
         and d["seven_controls_success"] is True and r["status"]==lod.STATUS
         and r["child_exit"]==r["unity_step_exit"]==0 and r["checkpoints"]==list(lod.PHASES)
         and r["actual_captures"]==72 and r["actual_views"]==8 and r["target_lod_level"]==1
         and r["natural_size_switch_directions"]==r["native_target_band_chromatic_directions"]==2
         and r["source_lod_runtime_contract_exact"] is True and r["source_lod_or_quality_mutated"] is False
         and r["forced_lod_selection"] is False and r["prior_invisible_baseline_reproduced_views"]==2
         and r["camera_rollback_exact"] is True and r["protected_export_bytes_unchanged"] is True
         and r["rollback_files_exact"] is True and r["shader_errors"]==0
         and r["all_prior_strict_views_accepted"] is False and r["white_mesh_repair_verified"] is False
         and sum(v["png_native_different_pixels"] for v in r["views"])==46
         and all(adm.accepted_row(r["material_"+k]) for k in ("a","b","restored")),"prior_lod")
    lod.history();exp.history()
    return r

def source_routes(src,sh):
    o=src.obj(sh,"Shader");t=o.read_typetree();parsed=t["m_ParsedForm"]
    need(parsed["m_Name"]==variants.SOURCE_PROFILES["vegetation"][3],"source_shader_profile")
    ts=[records(parts) for platform,parts in decoded_platforms(t) if platform==4]
    need(len(ts)==1,"source_program_table")
    pairs,orphans,passes,unique=variants.enumerate_all(parsed,ts[0],variants=stage_variants,permutation=variant_key,linker=linked_program,topology=adm.TOPOLOGY)
    packet,stats=routes.keyword_routes(parsed,pairs,orphans,passes)
    need(tuple(stats["source_exact_keyword_routes_by_pass"])==adm.COUNTS and len(unique)==58,"source_route_population")
    return packet

def saved_route_population(packet,saved):
    counts=[]
    for row in packet:
        universe={x["name"] for x in row["keyword_universe"]}
        # Require all saved keywords relevant to this pass in a paired source
        # route. This counts possible routes, NOT engine runtime selection.
        req=universe&saved
        counts.append(sum(req<=set(r["enabled"]) for r in row["routes"]))
    try:graph.select_route(packet,saved);first=True
    except (ValueError,TypeError,KeyError):first=False
    return counts,first

def reverse_trace(mt):
    out=defaultdict(list)
    for k,v in mt.items():
        if k[0]==21 and v[2] in ("2","3"):
            out[graph.native_key(v)].append(k[1:])
    return out

def shader_materials(project,files,guid):
    found={}
    for p in sorted(files):
        if p.suffix.lower() not in fanout.SUFFIXES:continue
        with p.open("rb") as f:prefix=f.read(16)
        if not prefix.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"):continue
        raw=fanout.snapshot(p,fanout.MAX_FILE);text=raw.decode("utf-8-sig").replace("\r\n","\n")
        heads=list(re.finditer(r"(?m)^---[^\n]*$",text))
        for i,h in enumerate(heads):
            m=fanout.HEAD.fullmatch(h.group());need(m is not None,"yaml_header")
            if int(m[1])!=21 or m[3]:continue
            fid=fanout.integer(m[2]);body=text[h.end():heads[i+1].start() if i+1<len(heads) else len(text)]
            # Match the actual typed shader PPtr, not shader name.
            d=fanout.document(body,21)
            meta=fanout.snapshot(p.with_name(p.name+".meta"),4*1024*1024).decode("utf-8-sig")
            owner,folder=fanout.registry.meta_identity(meta)
            kind,target=fanout.pointer(d.get("m_Shader"),owner)
            if kind!="importer" or target!=(guid,4800000):continue
            k=(owner,fid);need(not folder and k not in found,"material_identity")
            found[k]=(p,candidate.typed_material(body))
    return found

def guid_hits(raw,guid):
    token=guid.encode("ascii")
    # Count every case-insensitive ASCII occurrence, including references
    # outside the canonical flow PPtr grammar. Any unclassified mention blocks.
    all_hits=len(re.findall(re.escape(token),raw,re.I))
    exact=len(re.findall(rb"\{\s*fileID:\s*2800000\s*,\s*guid:\s*"+re.escape(token)+rb"\s*,\s*type:\s*3\s*\}",raw))
    return all_hits,exact

def file_scan(files,texture_paths,approved):
    guids=sorted(texture_paths);rows={g:Counter() for g in guids};total=0
    for p in sorted(files):
        n=p.stat().st_size;need(n<=CAP and total+n<=SCAN_CAP,"reference_scan_budget")
        total+=n
        raw=fanout.snapshot(p,CAP)
        for g in guids:
            hits,exact=guid_hits(raw,g)
            if not hits:continue
            row=rows[g];row["ascii_guid_occurrences"]+=hits
            own=p==texture_paths[g].with_name(texture_paths[g].name+".meta")
            if own:
                declaration=len(re.findall(rb"(?m)^guid:\s*"+g.encode()+rb"[ \t]*\r?$",raw))
                need(declaration==1,"texture_meta_declaration")
                row["own_meta_declarations"]+=1
                hits-=1
            expected=approved.get((p,g),0)
            # Never treat other mentions as proven PPtrs. Only a whole-file
            # count matching source-proved TexEnv entries is admitted.
            if hits==expected and exact==expected:
                row["source_proved_texenv_occurrences"]+=expected
            else:
                row["unadmitted_occurrences"]+=hits
                row["unadmitted_files"]+=1
                row["unadmitted_canonical_type3_pptrs"]+=exact
                row["expected_texenv_in_unadmitted_files"]+=expected
    for g in guids:
        row=rows[g];expected=sum(n for (p,k),n in approved.items() if k==g)
        need(row["own_meta_declarations"]==1,"texture_meta_declaration")
        row["expected_proved_texenv_occurrences"]=expected
        row["all_proved_occurrences_observed"]=row["source_proved_texenv_occurrences"]==expected
        row["all_ascii_occurrences_classified"]=row["unadmitted_files"]==0 and row["all_proved_occurrences_observed"]
    return rows,total

def run(a,out):
    history()
    pre=json.loads(a.pre_receipt.read_text())
    need(pre["status"]==exp.PREP and pre["source_active_geometry_slots"]==92 and pre["source_meshes_geometry_authenticated"]==12,"expanded_prestage")
    src,sh,mat,tree,active_rows,groups,pins,old=exp.census(a)
    out["phase"]="authenticate_same_export_and_source_route_lattice"
    w,b,rt=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    exp.trace_contract.check(w,b,rt);mt=graph.trace_map(w,{21,48});tx=graph.trace_map(b,{28});inv=reverse_trace(mt)
    sf,sg,kind=mt[(48,*sh)];need(sf==4800000 and kind=="3","shader_identity")
    mapped,mk,sg2,_,_=exp.check_trace(a,sh,mat,active_rows,tree,out)
    need(sg==sg2,"shader_identity")
    packet=source_routes(src,sh)
    out.update(source_paired_routes_by_pass=[len(v["routes"]) for v in packet],source_programs_compiled_again=False)
    before,ranked=fanout.scan(a.project);group=dict(ranked).get(sg)
    need(group is not None and group["scene_slots"]==121,"source_export_group")
    files,_=fanout.registry.physical_entries(a.project/"Assets")
    docs=shader_materials(a.project,files,sg)
    need(len(docs)==group["material_documents"] and mk in docs,"material_census")
    targets=closure.texture_targets(src,mat,tree)
    known={k:graph.native_key(tx[(28,*k)]) for k in targets}
    need(len(known)==3 and len(set(known.values()))==3 and all(v[1]==2800000 for v in known.values()),"known_texture_identity")
    idx=resources.file_index(a.project,{v[0] for v in known.values()}|{sg})
    need(len(idx)==4 and all(idx[v[0]][0].suffix.lower()==".png" for v in known.values()),"known_texture_storage")
    texture_paths={v[0]:idx[v[0]][0] for v in known.values()}
    out.update(affected_material_documents=group["material_documents"],affected_serialized_renderer_slots=group["renderer_slots"],
        affected_scene_slots=group["scene_slots"],affected_prefab_slots=group["prefab_slots"],affected_other_slots=group["other_slots"],
        original_draw_cohort_material_documents=1,material_documents_outside_draw_cohort=len(docs)-1,
        prior_proven_texture_chains=3,preinstall_dummy_material_documents=before["counts"]["material_dummy"],
        preinstall_dummy_renderer_slots=before["counts"]["slot_dummy"])
    out["phase"]="all_shader_consumers_source_identity_values_texenv_routes"
    observations=[];approved=Counter();new_targets=set();all_targets=set();blocked_classes=Counter();source_cache={}
    for i,(k,(path,ex)) in enumerate(sorted(docs.items())):
        row=dict(material_index=i,previously_drawn_material=k==mk,source_trace_exact=False,source_shader_exact=False,
            scalar_values_exact=False,keywords_exact=False,paired_source_routes_possible=False,explicit_first_pass_route=False,
            texenv_slots=0,texenv_exact=0,known_native_texture_slots=0,unproven_nonnull_texture_slots=0,source_trace_candidates=len(inv[k]))
        observations.append(row)
        if len(inv[k])!=1:row["status"]="source_trace_missing_or_alias";continue
        sk=inv[k][0];row["source_trace_exact"]=True
        try:
            obj=src.obj(sk,"Material");t=obj.read_typetree()
            need(src.resolve(sk[0],t["m_Shader"])==sh,"material_shader_source")
            row["source_shader_exact"]=True
            saved=graph.keywords(t);row["keywords_exact"]=saved==graph.keywords(ex)
            row["scalar_values_exact"]=all(v["status"]=="MATCH" for v in candidate.value_observations(t,ex).values())
            pop,first=saved_route_population(packet,saved)
            row["paired_route_counts_by_pass"]=pop;row["paired_source_routes_possible"]=all(v>0 for v in pop)
            row["explicit_first_pass_route"]=first
            orig=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);actual=normalize_texenvs(ex["m_SavedProperties"]["m_TexEnvs"],exported=True)
            row["texenv_slots"]=len(orig);row["same_texenv_property_set"]=set(orig)==set(actual)
            for name,(ptr,uv) in sorted(orig.items()):
                if name not in actual:continue
                if ptr[1]:
                    try:
                        target=src.resolve(sk[0],dict(m_FileID=ptr[0],m_PathID=ptr[1]))
                        need(target is not None,"material_texture_source")
                        all_targets.add(target)
                        if target not in known:
                            row["unproven_nonnull_texture_slots"]+=1;new_targets.add(target)
                            try:
                                owner=src.file(target[0]);o=owner.objects.get(target[1])
                                kind=o.type.name if o is not None else "missing_object"
                                blocked_classes[kind if kind in ("Texture2D","Cubemap","Texture2DArray","Texture3D","RenderTexture","missing_object") else "other_class"]+=1
                            except Exception:blocked_classes["owner_unavailable"]+=1
                    except Exception:
                        row["unproven_nonnull_texture_slots"]+=1;continue
                try:
                    q=resources.check_texture_slot(orig[name],actual[name],sk[0],k[0],src.resolve,tx)
                    row["texenv_exact"]+=1
                    if q is not None and q[0] in known:
                        target,export,kind=q
                        need(export==known[target] and kind==3,"known_texture_pptr")
                        row["known_native_texture_slots"]+=1;approved[path,export[0]]+=1
                except (ValueError,TypeError,KeyError,AttributeError,IndexError):pass
            row["status"]="observed"
        except Exception as e:row["status"]="source_or_schema_unresolved";row["failure_type"]=type(e).__name__
    need(sum(x["previously_drawn_material"] for x in observations)==1,"material_population")
    out.update(material_observations=observations,source_material_trace_exact=sum(x["source_trace_exact"] for x in observations),
        source_material_shader_exact=sum(x["source_shader_exact"] for x in observations),
        material_scalar_values_exact=sum(x["scalar_values_exact"] for x in observations),
        material_saved_keywords_exact=sum(x["keywords_exact"] for x in observations),
        material_possible_source_routes_all_passes=sum(x["paired_source_routes_possible"] for x in observations),
        material_explicit_first_pass_route=sum(x["explicit_first_pass_route"] for x in observations),
        source_texenv_slots=sum(x["texenv_slots"] for x in observations),source_texenv_exact=sum(x["texenv_exact"] for x in observations),
        known_native_texenv_slots=sum(x["known_native_texture_slots"] for x in observations),
        distinct_observed_nonnull_texture_targets=len(all_targets),new_unproved_texture_targets=len(new_targets),
        new_texture_target_slot_classes=dict(blocked_classes))
    out["phase"]="physical_texture_guid_incoming_reference_census"
    refs,total=file_scan(files,texture_paths,approved)
    out.update(physical_files_scanned=len(files),physical_file_bytes_scanned=total,
        texture_guid_observations=[dict(texture_index=i,**dict(refs[g])) for i,g in enumerate(sorted(refs))],
        all_three_texture_guid_ascii_occurrences_classified=all(r["all_ascii_occurrences_classified"] for r in refs.values()))
    ready=all(x["status"]=="observed" and x["source_trace_exact"] and x["source_shader_exact"] and x["scalar_values_exact"]
              and x["keywords_exact"] and x["paired_source_routes_possible"] and x["explicit_first_pass_route"]
              and x.get("same_texenv_property_set") and x["texenv_slots"]==x["texenv_exact"] and x["unproven_nonnull_texture_slots"]==0 for x in observations)
    out.update(all_material_consumers_source_contract_exact=ready,
        native_reference_plan_admitted=ready and out["all_three_texture_guid_ascii_occurrences_classified"],
        # Even if the plan is admitted, real install needs native serialization
        # and complete transactional post-export and Unity verification.
        integration_install_performed=False,source_shader_runtime_keyword_selection_verified=False,
        binary_or_runtime_reference_closure_verified=False,production=False)
    out["status"]=STATUS;out["phase"]="complete"

SAFE={"prior_lod","expanded_prestage","source_shader_profile","source_program_table","source_route_population","yaml_header","material_identity","texture_meta_declaration","reference_scan_budget","shader_identity","source_export_group","material_census","known_texture_identity","known_texture_storage","material_population"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","out"):
        p.add_argument("--"+k,type=Path,required=k=="out")
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_renderer_draw_verified=False,original_game_runtime_verified=False,
        white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        history()
        with (a.out.parent/("gt-integration-scope-"+a.mode+"-private.log")).open("w") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            {"prepare":exp.prepare,"verify":run}[a.mode](a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE|exp.SAFE else "private_failure")
    base.dump(a.out,out);print("GT_DISTINCT_RANK_INTEGRATION_SCOPE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (exp.PREP,STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
