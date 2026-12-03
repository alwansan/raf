"""Expand C to D with one genuine active original scene MeshRenderer per each
of the five exact source Shader48 materials. Select only manifest-pinned
serialized owners and referenced mesh/texture providers. Never infer that all
1772 consumers draw correctly. Same-run Android candidate proof remains
required. No production modification or private asset output.
"""
import argparse,contextlib,gc,json,shutil,subprocess,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import active_scene_shader_batch as batch
from tools.white_mesh_batch import active_scene_export as scene
from tools.white_mesh_batch import active_scene_shader_draw as draw
from tools.white_mesh_batch import active_scene_distinct_shader as distinct
from tools.white_mesh_batch import large_provider_reexport as large
from tools.white_mesh_batch import renderer_census as census
from tools.white_mesh_batch import all_owner_census as owners
from tools.white_mesh_batch import android_texture_import as imp
from tools.gt_rank2_b46_provenance import audit as old
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_shader_fanout import audit as fanout
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe,prestage
from tools.gt_distinct_rank_android_bundle import audit as bundle
from scripts import gt_zip2_payloads as zip2
from scripts import verify_exported_material_texture_links as reg
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.w1_probe_original_shader_links import resolve_pointer

HISTORY=Path("clients/WHITE_MESH/actual-47218156076.json")
MAX_EXTRA=2*1024**3
MAX_PROVIDER=1024**3
MAX_TOTAL=6*1024**3
STAGED="PREPARED_WM01_FIVE_MATERIAL_D_EXPORT"
CHECKED="OBSERVED_WM01_FIVE_MATERIAL_D_EXPORT"
PASS="OBSERVED_WM01_FIVE_MATERIAL_D_ANDROID_ADMITTED_ABA"
SAFE=set(batch.SAFE)|{"five_material_receipt","D_plan_identity","D_material_population","D_source_budget",
 "D_source_acquisition","D_scene_selection","D_export_instance","D_graph_identity","D_material_join",
 "D_mesh_geometry","D_candidate_commitment","D_source_inventory","D_rollback","D_source_descriptor"}

def need(ok,reason):
    if not ok:raise ValueError(reason)

def history():
    batch.history()
    h=old.load(HISTORY);s=h["stage"];v=h["verify"]
    need(h["run"]==47218156076 and h["job"]==144653006389 and h["head"]=="003b4fa0a04fdd2a9bd0f163719e49a71df663bd"
         and h["conclusion"]=="success" and h["cleanup_success"]
         and s["all_original_owner_material_census"]=={"exact_source_shader_materials":5,"other_source_shader_pointer":1551,"owners_scanned":82,"scanned_materials":1556}
         and s["C_source_material_join_counts"]=={"exact_original_and_C_shader_links":1,"not_in_C_or_ambiguous":4}
         and s["C_exact_shader_marker_delta"]["renderer_slots"]==14 and s["other_asset_files_protected"]==26211
         and s["scenes"]["counts"]["matching_renderers"]==1772
         and s["scenes"]["locally_active_matching_serialized_owners"]==23
         and s["scenes"]["distinct_locally_active_meshes"]==15
         and s["scenes"]["locally_active_shader_link_slot_counts"]=={"source_linked_export_shader":545,"source_shader_not_in_C":1227}
         and v["status"]==batch.PASS and v["fresh_distinct_candidate_android_bundle_and_exact_batch_ABA_verified"] is True
         and v["C_full_asset_and_fanout_rollback_exact"] is True and v["new_batch_renderer_draw_verified"] is False,"five_material_receipt")

def choose(rows,materials,plans,required,before,records):
    """Greedy minimum incremental bytes within explicit source budget.
    No row can stand in for a different material. Stable private tie-break."""
    chosen=[];names=set(required)
    def cost(ns):
        return sum(records["Raft_Data/"+n][1] for n in ns if n not in before)
    for m in sorted(materials):
        options=[]
        for c in rows:
            if tuple(c["material"])!=m:continue
            mesh=tuple(c["mesh"]);p=plans.get(mesh)
            if p is None:continue
            deps={c["scene"],mesh[0]}
            if p["stream"]:deps.add(p["stream"])
            options.append((cost(names|deps)-cost(names),records["Raft_Data/"+c["scene"]][1],c["scene"],c["renderer"],c,deps))
        need(bool(options),"D_scene_selection")
        q=min(options,key=lambda x:x[:4]);names.update(q[5]);chosen.append(q[4])
    need(cost(names)<=MAX_EXTRA and sum(x[0] for x in before.values())+cost(names)<=MAX_TOTAL,"D_source_budget")
    return chosen,names

def material_dependencies(keys,paths,records,before,out):
    import UnityPy
    names={k[0] for k in keys};tex=set();counts=Counter();cache={}
    def file(n):
        need(n in paths,"D_source_descriptor")
        if n not in cache:cache[n]=UnityPy.load(str(paths[n])).file
        return cache[n]
    for k in sorted(keys):
        f=file(k[0]);o=f.objects[k[1]];need(o.type.name=="Material","D_source_descriptor")
        orig=normalize_texenvs(o.read_typetree()["m_SavedProperties"]["m_TexEnvs"])
        for _,((fid,pid),uv) in orig.items():
            counts["saved_slots"]+=1
            if not pid:counts["null_slots"]+=1;continue
            target=resolve_pointer(k[0],[x.path for x in f.externals],{"m_FileID":fid,"m_PathID":pid})
            need(target is not None and target[0] in paths,"D_source_descriptor")
            names.add(target[0]);tex.add(target)
    for key in sorted(tex):
        o=file(key[0]).objects[key[1]];cls=o.type.value
        counts["class_"+str(cls)]+=1
        t=o.read_typetree(check_read=False);sd=t.get("m_StreamData")
        if sd is None:counts["no_stream_descriptor"]+=1;continue
        n=prestage.stream_name(sd.get("path"),sd.get("offset"),sd.get("size"))
        if n is None:counts["inline_or_empty_descriptor"]+=1;continue
        rec=records.get("Raft_Data/"+n)
        need(rec is not None and sd["offset"]+sd["size"]<=rec[1],"D_source_descriptor")
        if n not in before and rec[1]>MAX_PROVIDER:
            counts["provider_over_bound_targets"]+=1;continue
        names.add(n);counts["admitted_stream_targets"]+=1
    out.update(source_five_material_texture_dependencies=dict(counts),distinct_source_texture_targets=len(tex))
    cache.clear();gc.collect()
    return names,tex

def acquire(a,root,paths,records,before,names,out):
    wanted=sorted(set(names)-set(before))
    total=sum(records["Raft_Data/"+n][1] for n in wanted)
    need(total<=MAX_EXTRA and sum(x[0] for x in before.values())+total<=MAX_TOTAL
         and shutil.disk_usage(a.original).free>=2*total+3*1024**3,"D_source_budget")
    streams=[n for n in wanted if n not in paths]
    if streams:
        rels=["Raft_Data/"+n for n in streams]
        patterns=["/Raft/"+r+("/*" if records[r][0]=="split" else "") for r in rels]
        try:
            cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv",*patterns],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=900)
            need(cp.returncode==0,"D_source_acquisition")
            res=zip2.stage(a.manifest.parent,root/"streams",rels,byte_budget=MAX_EXTRA)
            need(res["files_selected"]==len(rels) and res["file_sha256_and_size_verified"] and not res["git_lfs_used"],"D_source_acquisition")
            for n in streams:paths[n]=root/"streams"/"Raft"/"Raft_Data"/n
        finally:
            cp=subprocess.run(["git","-C",str(a.manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv"],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
            need(cp.returncode==0,"D_source_acquisition")
    adds={}
    for n in wanted:
        rec=records["Raft_Data/"+n];p=paths[n];dst=a.original/"Raft_Data"/n
        need(zip2.fingerprint(p)==tuple(rec[1:]) and not dst.exists() and not dst.is_symlink(),"D_source_acquisition")
        with p.open("rb") as i,dst.open("xb") as o:shutil.copyfileobj(i,o,1024**2)
        need(zip2.fingerprint(dst)==tuple(rec[1:]),"D_source_acquisition")
        adds[n]=list(rec[1:])
    out.update(D_added_source_files=len(adds),D_added_source_bytes=total,D_added_stream_providers=len(streams))
    return adds

def prepare(a,out):
    history();p=old.load(a.private/"c-plan.json");s=old.load(a.bundle_private/"source.json");c=old.load(a.bundle_private/"wm01-stage.json")
    st=old.load(a.stage_receipt);src=probe.Source(a);before=large.stage_inventory(a,src)
    shader=tuple(p["shader"]);w,_,_,_=large.indexes(a)
    need(p["run_id"]==c["run_id"]==a.run_id and shader==(s["owner"],s["path_id"])
         and st["status"]==distinct.STAGED and before==dict(p["before_source"],**p["additions"])
         and c["shader_sha"]==imp.digest(a.bundle_private/"candidate.shader"),"D_plan_identity")
    with tempfile.TemporaryDirectory(prefix="wm01-D-source-private-",dir=a.out.parent) as d:
        root=Path(d);paths,records=owners.acquire(a,src,root,out)
        keys=batch.collect_materials(paths,records,shader,out)
        need(len(keys)==5 and tuple(p["candidate"]["material"]) in keys,"D_material_population")
        scope={k:(None,0,"source_linked_export_shader") for k in keys}
        rows,rejections=scene.collect(paths,scope)
        need(len(rows)==1771 and {tuple(x["material"]) for x in rows}==keys,"D_scene_selection")
        out["single_material_active_source_candidates"]=len(rows)
        cache={};reasons=Counter()
        for m in sorted({tuple(x["mesh"]) for x in rows}):
            plan,reason=scene.mesh_plan(a,paths,records,m);cache[m]=plan;reasons[reason]+=1
        out["distinct_mesh_descriptor_results"]=dict(reasons)
        required,tex=material_dependencies(keys,paths,records,before,out)
        selected,names=choose(rows,keys,cache,required,before,records)
        need(len(selected)==5 and len({tuple(x["material"]) for x in selected})==5,"D_scene_selection")
        out.update(selected_source_scene_graphs=5,selected_distinct_scene_owners=len({x["scene"] for x in selected}),
            selected_distinct_meshes=len({tuple(x["mesh"]) for x in selected}))
        adds=acquire(a,root,paths,records,before,names,out)
    src=probe.Source(a)
    need(large.stage_inventory(a,src)==dict(before,**adds),"D_source_inventory")
    plan=dict(schema=1,run_id=a.run_id,shader=list(shader),materials=sorted(keys),textures=sorted(tex),
        selected=selected,before=before,additions=adds,c_instance=w["export_instance"],candidate_sha=c["shader_sha"])
    (a.private/"d-plan.json").write_text(json.dumps(plan,sort_keys=True)+"\n")
    out.update(status=STAGED,phase="complete",D_exact_source_additions_verified=True)

def verify_export(a,out):
    history();p=old.load(a.private/"d-plan.json");src=candidate.Frozen(a)
    need(p["schema"]==1 and p["run_id"]==a.run_id and large.stage_inventory(a,src)==dict(p["before"],**p["additions"]),"D_source_inventory")
    shader=tuple(p["shader"]);keys={tuple(x) for x in p["materials"]};need(len(keys)==5,"D_material_population")
    c=old.load(a.bundle_private/"wm01-stage.json");raw=(a.bundle_private/"candidate.shader").read_bytes()
    need(c["run_id"]==a.run_id and bundle.digest(raw)==p["candidate_sha"]==c["shader_sha"],"D_candidate_commitment")
    w,ptr,guid,mats=large.indexes(a);t=old.load(a.renderer_trace)
    need(t["export_instance"]==w["export_instance"]!=p["c_instance"],"D_export_instance")
    rt=graph.trace_map(t,{23,33,43});mt=graph.trace_map(w,{21,48});sk=census.export_key(mt[(48,*shader)])
    pre,groups=fanout.scan(a.project)
    out["phase"]="D_exact_material_join"
    proved=batch.material_join(a,out,src,w,keys,sk,groups,shader)
    need(set(proved.values())==keys and len(proved)==5,"D_material_join")
    by_source={v:k for k,v in proved.items()};need(len(p["selected"])==5,"D_scene_selection")
    wanted=defaultdict(set);joins=[]
    for q in p["selected"]:
        scene.source_graph(src,q)
        rk=census.export_key(rt[(23,q["scene"],q["renderer"])])
        fk=census.export_key(rt[(33,q["scene"],q["filter"])])
        xk=census.export_key(rt[(43,*q["mesh"])])
        mk=by_source[tuple(q["material"])]
        for g,f in (rk,fk,xk,mk):wanted[g].add(f)
        joins.append((q,rk,fk,xk,mk))
    docs=graph.actual_docs(a.project,wanted);ix=probe.file_index(a.project,set(wanted))
    counts=Counter();mesh_checked=set();values=Counter()
    out["phase"]="D_selected_source_geometry"
    for q,rk,fk,xk,mk in joins:
        need(all(k in docs and docs[k][0]==cl for k,cl in ((rk,23),(fk,33),(xk,43),(mk,21))),"D_graph_identity")
        graph.check_links(docs[rk][1],docs[fk][1],docs[mk][1],rk[0],fk[0],mk,sk,xk)
        orig=src.obj(tuple(q["material"]),"Material").read_typetree()
        need(docs[rk][1]["m_Enabled"]=="1" and graph.keywords(orig)==graph.keywords(docs[mk][1]),"D_graph_identity")
        mv=candidate.value_observations(orig,candidate.typed_material(probe.document(ix[mk[0]][0],mk[1],21)))
        values.update(v["status"] for v in mv.values());out["D_nontexture_material_value_results"]=dict(values)
        need(all(v["status"]=="MATCH" for v in mv.values()),"draw_material_values")
        if xk not in mesh_checked:
            need(census.geometry(a,src,tuple(q["mesh"]),ix[xk[0]][0],xk[1])=="mesh_geometry_exact","D_mesh_geometry")
            mesh_checked.add(xk)
        counts["source_export_active_graph_exact"]+=1;out["D_selected_graph_counts"]=dict(counts)
    out["D_distinct_selected_mesh_geometry_exact"]=len(mesh_checked)
    batch.slot_census(a,out,src,proved,ptr,guid,mats)
    # Pixel semantics for all source-traced class28 targets. Other types or
    # missing/oversize streams remain explicit blockers, not implicit passes.
    tx=defaultdict(list)
    for row in w["objects"]:
        if row["class_id"]==28 and row["exportable"]:tx[old.row_source(row)].append(row)
    targets={tuple(x) for x in p["textures"]};target_rows={}
    for k in sorted(targets):
        if len(tx.get(k,[]))==1:target_rows[k]=tx[k][0]
    ti=probe.file_index(a.project,{old.row_pointer(x)[1] for x in target_rows.values()})
    pixels=Counter()
    for k in sorted(targets):
        if k not in target_rows:pixels["class28_trace_absent_or_other_class"]+=1;continue
        pp=old.row_pointer(target_rows[k])
        if pp[1] not in ti:pixels["physical_target_missing"]+=1;continue
        path,meta=ti[pp[1]]
        try:
            result=probe.texture_check(src,k,path,meta,pp[0],pp[2],semantic_observation=True)
            status=result["source_declared_export_semantics"]["status"]
            pixels[status if status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH") else "semantic_unproved"]+=1
        except Exception:pixels["source_pixel_unproved"]+=1
        out["D_source_top_pixel_observations"]=dict(pixels)
    out["D_source_top_pixel_observations"]=dict(pixels)
    out["D_all_texture_top_semantics_exact"]=pixels["RAW_MATCH"]+pixels["SOURCE_DECLARED_UNPACK_MATCH"]==len(targets)
    with tempfile.TemporaryDirectory(prefix="wm01-D-ABA-private-",dir=a.out.parent) as d:
        batch.transaction(a,out,sk,raw,pre,groups,Path(d))
    # Distinguish reused helper field labels from the previous C export.
    for k in tuple(out):
        if k.startswith("C_"):out["D_"+k[2:]]=out.pop(k)
        elif k=="every_C_dummy_material_in_target_group_source_identity_exact":out["every_D_dummy_material_in_target_group_source_identity_exact"]=out.pop(k)
    need(large.stage_inventory(a,src)==dict(p["before"],**p["additions"]),"D_source_inventory")
    out.update(status=CHECKED,phase="complete",D_five_original_material_shader_links_exact=True,
        D_source_bytes_reverified=True,marker_delta_is_not_visual_equivalence=True)
    (a.bundle_private/"wm01-D-stage.json").write_bytes(bundle.packed(dict(run_id=a.run_id,shader_sha=c["shader_sha"],report_sha=bundle.digest(bundle.packed(out)))))

def verify(a,out):
    history();c=draw.bind_fresh(a,out);r=old.load(a.D_receipt);p=old.load(a.bundle_private/"wm01-D-stage.json")
    need(p==dict(run_id=a.run_id,shader_sha=c["shader_sha"],report_sha=bundle.digest(bundle.packed(r)))
        and r["status"]==CHECKED and r["D_five_original_material_shader_links_exact"] is True
        and r["D_selected_graph_counts"]=={"source_export_active_graph_exact":5}
        and r["D_full_asset_and_fanout_rollback_exact"] is True and r["D_source_bytes_reverified"] is True,"D_candidate_commitment")
    out.update(status=PASS,phase="complete",D_five_original_material_shader_links_exact=True,
        D_selected_graph_counts=r["D_selected_graph_counts"],D_exact_shader_marker_delta=r["D_exact_shader_marker_delta"],
        D_same_shader_material_slot_closure_counts=r["D_same_shader_material_slot_closure_counts"],
        D_source_top_pixel_observations=r["D_source_top_pixel_observations"],
        D_all_texture_top_semantics_exact=r["D_all_texture_top_semantics_exact"],
        D_full_asset_and_fanout_rollback_exact=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","export","verify"))
    for n in ("original","manifest","project","w1","b02","renderer-trace","private","stage-receipt","bundle-private","bundle-receipt","D-receipt","out"):
        p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",android_device=False,original_game_runtime_verified=False,
        original_payload_exported=False,original_identifiers_exported=False,production=False,XAPK=False,
        new_batch_renderer_draw_verified=False,original_shader_installed_in_production=False,guard_relaxed=False)
    try:
        with (a.out.parent/("wm01-D-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"prepare":prepare,"export":verify_export,"verify":verify}[a.mode](a,out)
    except Exception as exc:
        out["status"]="INCONCLUSIVE";out["failure_reason"]=str(exc) if str(exc) in SAFE else "private_failure";out["failure_type"]=type(exc).__name__
    with a.out.open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("WM01_FIVE_MATERIAL_D_"+a.mode.upper()+" "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=={"prepare":STAGED,"export":CHECKED,"verify":PASS}[a.mode] else 2
if __name__=="__main__":raise SystemExit(main())
