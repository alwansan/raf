"""Private runtime probe contract. Authored until actual Android execution.
The host generates input from authenticated same-run integrated bundle and
private native binding config; expected sample values never enter player input.
Host compares private receipt to independent source-chain oracle.
"""
from pathlib import Path
import json
from tools.white_mesh_batch import d_android_native_bundle as pack
from tools.white_mesh_batch import d_native_binding as binding
d=pack.d;bundle=d.bundle;need=d.need

def make_input(cfg,run_id,bundle_sha):
    need(cfg["run_id"]==run_id and len(cfg["native_items"])==12 and len(cfg["materials"])==5,"runtime_input_population")
    rows=[]
    for x in cfg["native_items"]:
        rows.append({k:x[k] for k in ("label","raw_sha256","width","height","mips","format","srgb","source_sampler")}|{"levels":[{k:l[k] for k in ("level","width","height","points")} for l in x["levels"]]})
    need(len({x["label"] for x in rows})==12 and sum(x["mips"] for x in rows)==134 and sum(len(l["points"]) for x in rows for l in x["levels"])==6524,"runtime_input_population")
    mats=[{k:m[k] for k in ("saved_keywords","slots")} for m in cfg["materials"]]
    need(sum(not s["is_null"] for m in mats for s in m["slots"])==29 and sum(s["is_null"] for m in mats for s in m["slots"])==16,"runtime_input_population")
    return dict(run_id=run_id,bundle_sha256=bundle_sha,items=rows,materials=mats)

def validate(cfg,run_id,bundle_sha,input_bytes,r):
    expected=bundle.packed(make_input(cfg,run_id,bundle_sha))
    need(input_bytes==expected and r["run_id"]==run_id and r["input_sha256"]==bundle.digest(expected) and r["bundle_sha256"]==bundle_sha,"runtime_commitment")
    need(r["android_player"] is True and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["linear"] is True and r["compute_supported"] is True,"runtime_environment")
    need(r["shader_supported"] is True and r["shader_passes"]==4 and r["shader_properties"]==16,"runtime_shader")
    need(len(r["textures"])==12 and len(r["materials"])==5,"runtime_population")
    points=bad=0
    for item,row in zip(cfg["native_items"],r["textures"],strict=True):
        need(all(row[k] is True for k in ("readable","device_format_supported","sampler_exact")) and all(row[k]==item[k] for k in ("label","raw_sha256","width","height","mips","format","srgb")),"runtime_texture_identity")
        p,b=binding.native.compare(item,row,False);points+=p;bad+=b
    n=0
    for i,(m,row) in enumerate(zip(cfg["materials"],r["materials"],strict=True)):
        nn=sum(not s["is_null"] for s in m["slots"])
        need(row["ordinal"]==i and row["shader_identity"] is True and row["keywords_exact"] is True and row["nonnull"]==row["declared_texture_slots"]==row["runtime_pointer_uv_exact"]==nn,"runtime_material_identity")
        n+=nn
    need(points==6524 and bad==0 and n==29 and r["status"]=="OBSERVED" and r["phase"]=="complete" and not r.get("failure_category"),"runtime_gpu_oracle")
    return dict(status="OBSERVED_WM01_D_ANDROID_NATIVE_RUNTIME",native_textures=12,mips=134,gpu_points=points,gpu_mismatch_channels=bad,original_materials=5,runtime_texture_uv_edges=n,
                device_runtime_verified=True,original_renderer_draw_verified=False,original_game_runtime_verified=False,production=False,XAPK=False,original_payload_exported=False)
