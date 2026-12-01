"""Expand source-only rank2 coverage beyond the previous two exact graphs.
Acquire ONLY serialized Mesh owners explicitly referenced by the 90 blocked
active scene slots, from the immutable ZIP2 manifest. Count exact typed Mesh
objects and source geometry/stream descriptors; no Unity/export, no new
texture or stream acquisition, no raw owners/IDs/values in the safe receipt.
"""
import argparse,contextlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_distinct_rank_scene_draw import audit as draw
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_top_resource_closure import prestage,probe as resources
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_top_original_renderer import probe as graph
from tools.gt_original_light_hierarchy.audit import Graph,local,kind
from scripts import gt_zip2_payloads as zip2,gt_verify_original_mesh_export as geo
from scripts import t3_original_renderer_shader_impact as original
from scripts import gt_original_921_all_variants as variants
from scripts.b21_scene_lightmap_links import PIN
from scripts.a12_probe_original_blur_passes import SHADER_OWNERS
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from tools.gt_top_engine_mip_import import audit as base
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46580240605.json")
OWNER_CAP=256*1024**2
SINGLE_CAP=128*1024**2
STATUS="OBSERVED_DISTINCT_RANK2_SOURCE_OWNER_CLOSURE"
need=base.need

def history():
    h=json.loads(HISTORY.read_text());r=h["actual_report"]
    need(h["run"]==46580240605 and h["head"]=="c6f454f24ead38e5e8b524f2349ef9999bf8736a"
         and h["conclusion"]==h["plan_conclusion"]==h["runner_conclusion"]==h["documentation_plan_conclusion"]=="success"
         and h["nine_scene_controls_success"] is True and r["status"]==draw.STATUS
         and r["child_exit"]==r["unity_step_exit"]==0 and r["actual_captures"]==36 and r["actual_pixel_observation_views"]==4
         and r["two_naturally_active_original_graphs_drawn"] is True and r["source_geometry_runtime_bytes_verified"] is True
         and r["original_scene_and_component_rollback_exact"] is True and r["protected_export_bytes_unchanged"] is True
         and all(v["exact_repeat"] and v["exact_pixel_rollback"] and v["B"]["chromatic"]>0 and v["B"]["error_magenta_like"]==0 for v in r["views"])
         and sum(v["png_native_different_pixels"] for v in r["views"])==1508
         and sum(v["B"]["chromatic"] for v in r["views"])==1430 and r["white_mesh_repair_verified"] is False,"prior_scene_draw")

def typed_keys(g,scene,owner,rid,mat,ext):
    # Same reciprocal source graph checks as mesh_source; only defer the
    # final Mesh owner read so we can plan exact acquisitions before fetching.
    d=g.body(rid)
    need(len(d["m_Materials"])==1 and resolve_pointer(scene,ext,d["m_Materials"][0])==mat,"source_single_material")
    need(owner is not None and rid in g.ids(owner),"renderer_owner_reciprocity")
    fs=[i for i in g.ids(owner) if kind(g.table[i])==("MeshFilter",33)]
    need(len(fs)==1,"source_filter_population")
    f=fs[0];fd=g.body(f)
    need(local(fd["m_GameObject"],g.table,{("GameObject",1)})==owner,"source_filter_owner")
    mesh=resolve_pointer(scene,ext,fd["m_Mesh"])
    need(mesh is not None,"source_mesh_null")
    return ((23,scene,rid),(33,scene,f),(21,*mat),(43,*mesh))

def owner_plan(groups,pins,records):
    rows=[]
    for owner,keys in sorted(groups.items(),key=lambda x:(-len(x[1]),x[0])):
        rel=prestage.exact_rel(owner);rec=records.get(rel)
        if owner in pins:
            need(rec is not None and (rec[1],rec[2])==pins[owner],"base_pin_drift")
            rows.append((owner,keys,rec,"base"));continue
        if rec is None or not re.fullmatch(r"sharedassets\d+\.assets|resources\.assets|globalgamemanagers\.assets|level\d+",owner):
            rows.append((owner,keys,rec,"not_admitted"));continue
        rows.append((owner,keys,rec,"eligible" if 0<rec[1]<=SINGLE_CAP else "owner_too_large"))
    return rows

def selection(rows):
    total=0;out=[]
    for owner,keys,rec,state in rows:
        if state=="eligible":
            if total+rec[1]<=OWNER_CAP:
                total+=rec[1];state="selected"
            else:state="aggregate_cap"
        out.append((owner,keys,rec,state))
    return out

def mesh_payload(a,src,key,records):
    o=src.obj(key,"Mesh")
    t=o.read_typetree();name,offset,size=geo.source_stream_descriptor(t["m_StreamData"])
    if size:
        rec=records.get(prestage.exact_rel(name))
        need(rec is not None and offset+size<=rec[1],"mesh_stream_manifest_range")
        # Deliberately do not acquire a stream in this gate. Authenticate
        # referenced bytes only if already inside the base authenticated stage.
        f=a.original/"Raft_Data"/name
        if not f.is_file():return dict(geometry="stream_not_staged",stream=name,range_bytes=size)
    data=geo.source_geometry(t,a.original/"Raft_Data",records,set())
    need(len(data)==10 and data["vertex_count"]>0 and data["vertex_buffer"][0]>0 and data["index_buffer"][0]>0,"empty_mesh_geometry")
    return dict(geometry="source_bytes_authenticated",stream=name if size else None,range_bytes=size)

def material_inventory(src,materials,trees):
    counts=Counter();targets=set();unavailable=set()
    for key in materials:
        try:
            tree=trees[key]
            slots=normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
            counts["materials_with_saved_texture_schema"]+=1
            counts["texture_slots"]+=len(slots)
            for name,((fid,pid),uv) in slots.items():
                if not pid:counts["null_slots"]+=1;continue
                counts["nonnull_slots"]+=1
                target=src.resolve(key[0],dict(m_FileID=fid,m_PathID=pid))
                need(target is not None,"nonnull_texture_unresolved");targets.add(target)
                # No texture owner acquisition or stream decoding here.
                rel=prestage.exact_rel(target[0])
                if rel not in src.records:unavailable.add(target)
            counts["materials_with_texture_pointer_census"]+=1
        except Exception:counts["material_schema_or_pointer_unresolved"]+=1
    return dict(counts,distinct_nonnull_targets=len(targets),targets_outside_manifest=len(unavailable))

def run(a,out):
    history();closure.history()
    out["phase"]="authenticate_base_rank2_source"
    private={};counts={}
    report=original.load_original(a.original,a.manifest,private_slot_counts=counts,private_source_graph=private)
    sh=variants.select_scene_shader(counts,report,"vegetation",get_tree=variants.authenticated_shader_reader(a.original))
    pins=dict(PIN);pins.update({k:SHADER_OWNERS[k] for k in (*original.SHADER_OWNERS_SELECTED,"globalgamemanagers.assets")})
    src=closure.SelectedSource(a)
    records=src.records
    edges=[e for e in private["edges"] if private["materials"].get(e[3])==sh]
    need(len(edges)==121,"rank2_population")
    groups=defaultdict(list);states=Counter();selected=[]
    out["phase"]="enumerate_exact_source_mesh_owner_dependencies"
    for scene in PIN:
        rows=[e for e in edges if e[0]==scene]
        if not rows:continue
        file=src.file(scene);g=Graph(list(file.objects.values()));ext=[x.path for x in file.externals]
        for _,rid,cls,mat in rows:
            status,owner=active.context(g,rid);states[status]+=1
            if status!="active":continue
            need(cls=="MeshRenderer","active_mesh_class")
            keys=typed_keys(g,scene,owner,rid,mat,ext)
            groups[keys[3][1]].append(keys);selected.append(keys)
        src.cache.pop(scene,None)
    need(states=={"active":92,"hierarchy_inactive":29} and len(selected)==92 and len({x[0] for x in selected})==92
         and sum(len(v) for o,v in groups.items() if o in pins)==2,"rank2_population")
    planned=selection(owner_plan(groups,pins,records))
    out.update(source_scene_slots=121,active_source_slots=92,inactive_source_slots=29,
        previous_base_active_slots=2,previous_blocked_active_slots=90,distinct_referenced_mesh_owners=len(groups),
        additional_owner_count=sum(o not in pins for o in groups),
        additional_manifest_owner_bytes=sum(rec[1] for o,_,rec,_ in planned if o not in pins and rec is not None),
        owner_acquisition_byte_budget=OWNER_CAP,owner_single_byte_cap=SINGLE_CAP,
        planned_additional_owner_bytes=sum(rec[1] for _,_,rec,state in planned if state=="selected"))
    out["phase"]="authenticate_only_referenced_mesh_owners_and_payload_descriptors"
    observed=[];typed=[];allmesh={};streams={};class_counts=Counter()
    for i,(owner,keys,rec,state) in enumerate(planned):
        row=dict(owner_index=i,active_slots=len(keys),distinct_meshes=len({x[3] for x in keys}),planned_state=state,
                 manifest_bytes=rec[1] if rec is not None else None,typed_mesh_slots=0,geometry_authenticated_slots=0,stream_unstaged_slots=0)
        observed.append(row)
        if state not in ("base","selected"):
            row["result"]="not_acquired";continue
        try:
            if state=="selected":src.acquire(owner)
            f=src.file(owner)
            row["result"]="owner_authenticated"
            for k in keys:
                mesh=k[3][1:];obj=f.objects.get(mesh[1])
                if obj is None or obj.type.name!="Mesh":
                    class_counts["unresolved_mesh_class"]+=1;continue
                typed.append(k);row["typed_mesh_slots"]+=1
                if mesh not in allmesh:
                    try:allmesh[mesh]=mesh_payload(a,src,mesh,records)
                    except Exception:allmesh[mesh]=dict(geometry="source_geometry_unresolved",stream=None,range_bytes=0)
                obs=allmesh[mesh];class_counts[obs["geometry"]]+=1
                if obs["geometry"]=="source_bytes_authenticated":row["geometry_authenticated_slots"]+=1
                if obs["geometry"]=="stream_not_staged":
                    row["stream_unstaged_slots"]+=1
                    key=obs["stream"];rec2=records[prestage.exact_rel(key)]
                    if key not in streams:streams[key]=dict(bytes=rec2[1],meshes=set(),active_slots=0)
                    streams[key]["meshes"].add(mesh);streams[key]["active_slots"]+=1
            src.cache.pop(owner,None)
        except Exception as e:
            # Fixed phase/category only. No arbitrary exception text.
            row["result"]="owner_acquisition_or_reader_failed"
            row["failure_type"]=type(e).__name__
    out.update(owner_observations=observed,additional_owners_authenticated=len(src.staged),additional_owner_bytes_authenticated=src.total,
        typed_active_mesh_slots=len(typed),new_typed_active_mesh_slots=sum(x[3][1] not in pins for x in typed),
        remaining_active_slots_untyped=92-len(typed),distinct_typed_meshes=len(allmesh),
        distinct_meshes_with_authenticated_source_bytes=sum(x["geometry"]=="source_bytes_authenticated" for x in allmesh.values()),
        geometry_slot_counts=dict(class_counts),distinct_unstaged_mesh_stream_providers=len(streams),
        unstaged_mesh_stream_provider_bytes=sum(x["bytes"] for x in streams.values()),
        anonymous_stream_dependencies=[dict(stream_index=i,provider_bytes=v["bytes"],distinct_meshes=len(v["meshes"]),active_slots=v["active_slots"]) for i,(_,v) in enumerate(sorted(streams.items()))],
        distinct_active_materials=len({x[2] for x in selected}),
        distinct_typed_mesh_materials=len({x[2] for x in typed}))
    out["phase"]="active_material_pointer_inventory"
    out["material_inventory"]=material_inventory(src,{x[2][1:] for x in selected},private["material_trees"])
    need(out["additional_owner_bytes_authenticated"]<=OWNER_CAP and out["typed_active_mesh_slots"]<=92
         and sum(x["active_slots"] for x in observed)==92,"coverage_accounting")
    # Receipt is observation even when cap or parser blocks providers.
    # Never label source-only class admission as export or rendering.
    out.update(status=STATUS,phase="complete",all_active_mesh_owners_and_types_verified=len(typed)==92,
        all_active_mesh_source_bytes_verified=len(typed)==92 and class_counts["source_bytes_authenticated"]==92,
        source_only=True,stream_acquisition_attempted=False,source_to_export_geometry_verified=False,
        same_export_graphs_verified=False,original_renderer_draw_verified=False,production=False)

SAFE={"prior_scene_draw","rank2_population","active_mesh_class","base_pin_drift","source_single_material","renderer_owner_reciprocity","source_filter_population","source_filter_owner","source_mesh_null","coverage_accounting"}
def main():
    p=argparse.ArgumentParser()
    for k in ("original","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",source_only=True,original_renderer_draw_verified=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False,original_payload_exported=False,original_identifiers_exported=False,production=False,android_device=False,XAPK=False)
    try:
        # Never let underlying private parser/fetch output reach CI stdout.
        with (a.out.parent/"gt-rank2-owner-private.log").open("w") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):run(a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    base.dump(a.out,out);print("GT_DISTINCT_RANK_OWNER_CLOSURE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
