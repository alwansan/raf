"""Read-only bridge between the source-derived WM01 candidate and a FRESH
private Unity export. Exact source owner/path keys only, not a name/GUID guess.
Never install or authorize installation from this plan alone.
"""
import argparse,contextlib,json,tempfile
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_native_bundle as native
from tools.white_mesh_batch import wm01_direct_material_bundle as material

def key(k):
    direct.need(type(k) in (tuple,list) and len(k)==2 and type(k[0]) is str and bool(k[0]) and type(k[1]) is int and k[1]!=0,"direct_export_key")
    return tuple(k)

def keys_gate(p,run,pin):
    direct.need(p["run_id"]==run and p["candidate_sha256"]==pin,"direct_export_key")
    sh=key(p["shader"]);m=[key(k) for k in p["materials"]];t=[key(k) for k in p["textures"]]
    direct.need(len(m)==5 and len(t)==12 and m==sorted(set(m)) and t==sorted(set(t)) and len({sh,*m,*t})==18,"direct_export_key")
    return sh,m,t

def stage_keys(q,shader,materials,targets,run):
    p=dict(run_id=run,candidate_sha256=native.sha(q.parent/"candidate.shader"),shader=shader,materials=materials,textures=targets)
    keys_gate(p,run,p["candidate_sha256"])
    with (q/"source-keys.json").open("x") as f:json.dump(p,f,sort_keys=True)

def slot_join(expected,actual,target_refs):
    from tools.white_mesh_batch.bundle_material_refs import uv_bits
    direct.need(len(expected)==len(actual)==9 and set(actual)=={x["name"] for x in expected},"direct_export_slots")
    nonnull=null=0
    for x in expected:
        ptr,uv=actual[x["name"]]
        direct.need(uv_bits(uv)==x["uv_bits"],"direct_export_uv")
        if x["texture"]==-1:
            direct.need(tuple(ptr)==(0,"0"*32,0),"direct_export_slots");null+=1
        else:
            g,fid=target_refs[x["texture"]]
            direct.need(tuple(ptr)==(fid,g,3),"direct_export_slots");nonnull+=1
    return nonnull,null

def source_gate(private,run):
    from tools.white_mesh_batch import active_scene_distinct_shader as distinct
    from tools.gt_distinct_rank_android_bundle import audit as bundle
    p=private/"direct-native";raw=(private/"candidate.shader").read_bytes()
    source=(private/"source.json").read_bytes();engine=(private/"engine.json").read_bytes()
    s=json.loads(source);e=json.loads(engine);c=json.loads((private/"wm01-stage.json").read_text())
    pin=native.sha(private/"candidate.shader")
    sh,m,t=keys_gate(json.loads((p/"source-keys.json").read_text()),run,pin)
    direct.need(sh==(s["owner"],s["path_id"]) and s["zip2"]==distinct.ZIP2_SHA and c==dict(schema=1,run_id=run,shader_sha=pin,source_sha=bundle.digest(source),engine_sha=bundle.digest(engine),source_owner_sha=s["owner_sha256"],property_count=16)
        and e==bundle.bind(s,raw,e["passes"]),"direct_export_candidate")
    q=json.loads((p/"materials.json").read_text());material.packet_gate(q,run,pin)
    textures=json.loads((p/"input.json").read_text());native.packet_gate(textures,run,pin)
    direct.need(all(native.sha(p/x["raw_file"])==x["raw_sha256"] for x in textures["items"]),"direct_export_candidate")
    return raw,pin,sh,m,t,q,textures

def run(a,out):
    from tools.white_mesh_batch.wm01_direct_raster import raster_history
    from tools.white_mesh_batch import active_scene_five_materials as cohort
    from tools.gt_rank2_b46_provenance import audit as old
    from tools.gt_top_original_renderer import probe as graph
    from tools.gt_top_resource_closure import probe
    from scripts.gt_install_original_particle108 import traced_shader
    from scripts.restore_builtin_shaders import exported_shader_identity
    from scripts.b45_install_original_blur import check_safe_ancestors
    from tools.gt_distinct_rank_candidate import audit as candidate
    from scripts import verify_exported_material_texture_links as reg
    raster_history()
    a.project=check_safe_ancestors(a.project)
    a.private=check_safe_ancestors(a.private)
    a.plan=check_safe_ancestors(a.plan)
    direct.need(a.project.is_dir() and a.project.name=="ExportedProject" and not a.plan.exists() and not a.plan.is_relative_to(a.project)
        and not a.private.is_relative_to(a.project),"direct_export_private")
    raw,pin,sh,ms,ts,mats,textures=source_gate(a.private,a.run_id)
    out["phase"]="fresh_typed_trace_join"
    w,b=[json.loads(x.read_text()) for x in (a.w1,a.b02)]
    old.trace_indexes(w,b)
    k={(48,*sh)}|{(21,*x) for x in ms}|{(28,*x) for x in ts}
    mapped=cohort.selected_trace(w,k,w1=True,out=out,label="direct_export_selected_trace")
    sk=mapped[(48,*sh)];mk=[mapped[(21,*x)] for x in ms];tk=[mapped[(28,*x)] for x in ts]
    direct.need(sk[1]==4800000 and all(f==2100000 for g,f in mk) and all(f==2800000 for g,f in tk),"direct_export_class")
    out["phase"]="physical_export_identity"
    idx=probe.file_index(a.project,{g for g,_ in [sk,*mk,*tk]})
    direct.need(len(idx)==18,"direct_export_class")
    target,meta=traced_shader(a.project/"Assets",w,sh)
    direct.need(target==idx[sk[0]][0] and target.suffix==".shader","direct_export_class")
    baseline=target.read_bytes()
    direct.need("DummyShaderTextExporter" in baseline.decode("utf-8-sig") and "DummyShaderTextExporter" not in raw.decode("utf8")
        and exported_shader_identity(baseline.decode("utf-8-sig"))==exported_shader_identity(raw.decode("utf8")) is not None,"direct_export_shader")
    for g,f in tk:
        path,metadata=idx[g]
        direct.need(path.suffix.lower()==".png" and reg.is_texture(path,metadata,f),"direct_export_class")
    wanted={g:{f} for g,f in mk};docs=graph.actual_docs(a.project,wanted)
    out["phase"]="physical_material_slots"
    n=z=0
    for i,(g,f) in enumerate(mk):
        direct.need((g,f) in docs and docs[g,f][0]==21,"direct_export_class")
        doc=docs[g,f][1];x=mats["materials"][i]
        direct.need(graph.actual_key(doc["m_Shader"],g)==sk and sorted(graph.keywords(doc))==x["keywords"],"direct_export_material")
        path=idx[g][0];direct.need(path.suffix==".mat","direct_export_class")
        slots=[v for fid,mg,v in old.material_slots(a.project,path.relative_to(a.project)) if fid==f and mg==g]
        direct.need(len(slots)==1,"direct_export_slots")
        nn,nz=slot_join(x["slots"],dict(slots[0]),tk);n+=nn;z+=nz
    direct.need(n==29 and z==16,"direct_export_slots")
    # Private plan is only a shader/texture pointer preimage. Other material
    # values, actual renderer/mesh graph, full fanout, native installation and
    # game before/after remain mandatory independent gates.
    def row(g,f):
        path,_=idx[g];meta=path.with_name(path.name+".meta")
        return dict(guid=g,file_id=f,asset_path=path.relative_to(a.project).as_posix(),asset_sha256=native.sha(path),meta_sha256=native.sha(meta))
    plan=dict(schema=1,run_id=a.run_id,export_instance=w["export_instance"],candidate_sha256=pin,shader=row(*sk),
        materials=[row(*x) for x in mk],textures=[row(*x) for x in tk],install_authorized=False)
    with a.plan.open("x") as f:json.dump(plan,f,sort_keys=True)
    out.update(status="PREPARED_WM01_DIRECT_EXPORT_POINTER_JOIN",phase="complete",source_shader_guid_resolved=True,source_material_shader_links_exact=5,
        source_texture_targets_typed=12,source_nonnull_slots_exact=29,source_null_slots_exact=16,source_uv_slots_exact=45,private_preimage_plan_written=True)

def main():
    p=argparse.ArgumentParser()
    for k in ("private","project","w1","b02","plan","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",install_authorized=False,original_assets_modified=False,full_same_export_identity_verified=False,
        full_material_numeric_equivalence_verified=False,original_renderer_graph_verified=False,full_fanout_verified=False,original_game_runtime_verified=False,original_payload_exported=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):run(a,out)
    except Exception as e:
        safe={"direct_export_key","direct_export_candidate","direct_export_private","direct_export_class","direct_export_shader","direct_export_material","direct_export_slots","direct_export_uv","direct_raster_actual_history"}
        out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in safe else "private_failure")
    a.out.write_text(json.dumps(out,sort_keys=True)+"\n");print("WM01_DIRECT_EXPORT_BRIDGE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]=="PREPARED_WM01_DIRECT_EXPORT_POINTER_JOIN" else 2
if __name__=="__main__":raise SystemExit(main())
